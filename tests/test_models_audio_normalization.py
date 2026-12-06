'''
@class TestAudioNormalization
@file test_models_audio_normalization.py
@author Gerald Manweiler

@brief Defines the test audio normalization class.

@details Tests audio normalization levels, volume analysis, and loudnorm JSON parsing behavior.

@version 1.0.0
@date 2026-09-22

@copyright @showdate "%Y" GWN Software. All rights reserved.
'''

# Standard Modules
import logging                                              # for warning-log assertions
import math                                                 # for bitrate comparison rounding
import os                                                   # for file-system path operations
import shutil                                               # for test-fixture copying and removal
import tempfile                                             # for temporary directory structures
import unittest                                             # for direct test-suite execution
from json import JSONDecodeError                            # for JSON parsing error assertions
from pathlib import Path                                    # for test-fixture path manipulation
from subprocess import CompletedProcess                     # for subprocess result fixtures
from unittest import TestCase                               # for test-case assertions and lifecycle hooks
from unittest.mock import Mock                              # for mock test doubles
from unittest.mock import patch                             # for patched subprocess calls

# Local Module Methods
from tests.support import get_method_names                  # for direct test-suite construction

# Local Module Constants
from src.core.constants import ILT                          # for loudness normalization targets
from src.core.constants import LEVEL_EBU                    # for EBU normalization target
from src.core.constants import LEVEL_PEAK                   # for peak-level normalization target
from src.core.constants import LEVEL_RMS                    # for RMS normalization target
from src.core.constants import LRA                          # for loudness-range normalization target
from src.core.constants import MUSIC_TLD                    # for generated music directory paths
from src.core.constants import TP                           # for true-peak normalization target

from src.core.paths import GENERATED_PATH                   # for generated output paths

from tests import TEST_M3U                                  # for invalid audio input tests
from tests import TEST_MP3_ABBA                             # for dynamic normalization tests
from tests import TEST_MP3_CRUSH                            # for linear normalization tests
from tests import TEST_MP3_SMEAGOL                          # for RMS normalization tests
from tests import TEST_MP3_X                                # for max-volume tests
from tests import TESTS_PATH                                # for normalized test-fixture paths
from tests import TESTS_TLD                                 # test music directory

# Local Module Errors
from src.core.errors import JSONOutputError                 # for loudnorm output parsing errors

# Local Module Classes
from src.models.audio_normalize import AudioNormalization   # for normalization functionality under test

## @var normalization
# @brief AudioNormalization instance under test.
# @details Provides access to normalization functionality.
normalization = AudioNormalization()


class TestAudioNormalization(TestCase):
    '''
    @brief Tests AudioNormalization class functions.

    @details Verifies normalization, volume analysis, and error handling for audio fixtures.
    '''

    @classmethod
    def setUpClass(cls):
        '''
        @brief Initialize data for test suite.

        @details Creates shared fixture paths, expected results, and subprocess values for the test suite.

        @code{.text}
        loudnorm command line
        ffmpeg -hide_banner -i TEST_MP3_ABBA -vn -af loudnorm=I={ILT}:TP={TP}:LRA={LRA}:print_format=json -f null -

        -hide_banner; reduce output clutter
        -i TEST_MP3_ABBA; the input audio file
        -vn; disable video streams
        -af loudnorm=I={ILT}:TP={TP}:LRA={LRA}:print_format=json; apply loudnorm filter with specified targets and output in json format
        -f null -; output to null format (don't create a file)
        @endcode

        @param cls {type[TestAudioNormalization]} Test class receiving shared fixtures.
        '''

        # directory for "walk" type tests: D:\MusicProcessing\tests\NormalizedMusic
        cls.normalized = os.path.join(TESTS_PATH, "NormalizedMusic")
        # the path where converted files will be created D:\MusicProcessing\src\generated_files\Music
        cls.norm_path = os.path.join(GENERATED_PATH, MUSIC_TLD)

        # audio source files for walk tests; MUST have artist (fld) level in their directory structure; album (sld) is optional
        cls.src_file_paths = [TEST_MP3_ABBA, TEST_MP3_CRUSH, TEST_MP3_SMEAGOL]

        #  for ebu normalization walk top level directory test
        cls.normalized_results = []
        cls.normalized_results.append(os.path.join(cls.norm_path, "Abba", "Waterloo", "ABBA-Waterloo.mp3"))
        cls.normalized_results.append(os.path.join(cls.norm_path, "Crush", "Here", "Crush-Live.mp3"))
        cls.normalized_results.append(
            os.path.join(
                cls.norm_path,
                "The Lord of the Rings",
                "The Two Towers",
                "Howard Shore-The Taming Of Smeagol.mp3",
            )
        )

        # copy input files to converted "walk" directory
        for src_normalized in cls.src_file_paths:
            # get the audio file name w/o path
            # eg from D:\MusicProcessing\tests\Music\Abba\Waterloo\ABBA-Waterloo.mp3 -> ABBA-Waterloo.mp3
            file_name = os.path.basename(src_normalized)

            # get audio file parent path parts
            # eg D:\MusicProcessing\tests\Music\Abba\Waterloo
            # D:\, MusicProcessing, tests, Music, Abba, Waterloo
            file_path = Path(src_normalized)
            file_parent = file_path.parent
            path_parts = file_parent.parts

            # build up the artist & album path, from last 2 elements of file parent path parts
            # eg Abba, Waterloo -> Abba\Waterloo
            full_len = len(path_parts)
            artist_len = full_len - 2
            artist_album = ""
            for i in range(artist_len, full_len):
                artist_album = os.path.join(artist_album, path_parts[i])

            # create the destination directory
            # D:\MusicProcessing\tests\NormalizedMusic\Abba\Waterloo\
            dest_dir = os.path.join(cls.normalized, artist_album)
            os.makedirs(dest_dir, exist_ok=True)

            # create dest: D:\MusicProcessing\tests\NormalizedMusic\Abba\Waterloo\ABBA-Waterloo.mp3
            dest_path = os.path.join(dest_dir, file_name)

            # and copy
            shutil.copy(src_normalized, dest_path)

        cls.bit_src = TEST_MP3_CRUSH
        cls.bit_res = 129156

        cls.ebu_dynamic_src = TEST_MP3_ABBA
        cls.ebu_dynamic_res = os.path.join(cls.norm_path, "Abba", "Waterloo", "ABBA-Waterloo.mp3")

        cls.ebu_linear_src = TEST_MP3_CRUSH
        cls.ebu_linear_res = os.path.join(cls.norm_path, "Crush", "Here", "Crush-Live.mp3")

        cls.json_decode_msg = "Expecting ',' delimiter"

        cls.max_vol_src = TEST_MP3_X
        cls.peak_max_vol_res = "X Ambassadors-Renegades.mp3 is already at target peak: -3.00 dB, peak normalization not needed"
        cls.rms_max_vol_res = f"X Ambassadors-Renegades.mp3 is already at target rms: {float(TP):.2f} dB, rms normalization not needed"

        cls.peak_src = TEST_MP3_CRUSH
        cls.peak_res = os.path.join(cls.norm_path, "Crush", "Here", "Crush-Live.mp3")
        cls.peak_clipping_res = f"clips by 1.0 dB in {cls.peak_res}"

        cls.rms_clipping_src = TEST_MP3_CRUSH
        rms_clipping_path = os.path.join(cls.norm_path, "Crush", "Here", "Crush-Live.mp3")
        cls.rms_clipping_res = f"clips by 11.00 dB in {rms_clipping_path}"

        cls.rms_src = TEST_MP3_SMEAGOL
        cls.rms_res = os.path.join(cls.norm_path, "The Lord of the Rings", "The Two Towers", "Howard Shore-The Taming Of Smeagol.mp3")

        cls.sample_rate_src = TEST_MP3_ABBA
        cls.sample_rate_res = 44100

        cls.vol_err_src = TEST_M3U

        cls.vol_info_src = TEST_MP3_CRUSH
        cls.vol_info_res = {'mean_volume': -19.9, 'max_volume': -6.7}

        cls.input_process = CompletedProcess(
            args=[
                'ffmpeg',
                '-hide_banner',
                '-i', f'{TEST_MP3_ABBA}',
                '-vn',
                '-af', (f"loudnorm=I={ILT}:TP={TP}:LRA={LRA}:print_format=json"),
                '-f', 'null', '-'
            ],
            returncode=0,
            stdout='',
            # tests using stderr are expected to fill in needed values
            stderr=""
        )


    @classmethod
    def tearDownClass(cls):
        '''
        @brief Clean up normalized test-fixture directories.

        @details Removes the prepared normalization directory after the test suite completes.

        @param cls {type[TestAudioNormalization]} Test class containing shared fixture paths.
        '''

        if os.path.exists(cls.normalized):
            shutil.rmtree(cls.normalized)


    def tearDown(self):
        '''
        @brief Clean up generated audio files and directories.

        @details Removes generated normalization output after each test case.

        @param self {TestAudioNormalization} The instance of the test class.
        '''

        if os.path.exists(self.norm_path):
            shutil.rmtree(self.norm_path)


    def test_ebu_normalize_dynamic(self):
        '''
        @brief Test dynamic EBU normalization for an audio file.

        @details Verifies dynamic EBU normalization creates the expected output file.

        @test Happy path.

        @param self {TestAudioNormalization} The instance of the test class.
        '''

        normalization.ebu_normalize_file(self.ebu_dynamic_src, None, show_spinner=False)
        self.assertTrue(os.path.exists(self.ebu_dynamic_res))


    def test_ebu_normalize_linear(self):
        '''
        @brief Test linear EBU normalization for an audio file.

        @details Verifies linear EBU normalization creates the expected output file.

        @test Happy path.

        @param self {TestAudioNormalization} The instance of the test class.
        '''

        normalization.ebu_normalize_file(self.ebu_linear_src, None, show_spinner=False)
        self.assertTrue(os.path.exists(self.ebu_linear_res))


    def test_normalization_methods_reject_non_mp3_files(self):
        '''
        @brief Tests normalization methods reject files that are not MP3s.

        @details Verifies each MP3-only normalization method raises ValueError for unsupported input.

        @test Error case.

        @param self {TestAudioNormalization} The instance of the test class.
        '''

        methods = [
            normalization.ebu_normalize_file,
            normalization.peak_normalize_file,
            normalization.rms_normalize_file
        ]

        for method in methods:
            with self.subTest(method=method.__name__):
                with self.assertRaisesRegex(ValueError, "is not an mp3"):
                    method("not-an-mp3.wav", show_spinner=False)


    def test_get_bit_rate(self):
        '''
        @brief Test audio bitrate retrieval.

        @details Verifies the retrieved bitrate matches the expected fixture bitrate.

        @test Happy path.

        @param self {TestAudioNormalization} The instance of the test class.
        '''

        bit_rate = normalization.get_bit_rate(self.bit_src)

        res_bitrate = math.floor(bit_rate / 1000)
        exp_bitrate = math.floor(self.bit_res / 1000)

        self.assertEqual(res_bitrate, exp_bitrate)


    # @patch('src.models.audio_normalize.audio_normalization.SubprocessUtilities.subprocess_run')
    # def test_get_bit_rate_decode_error(self, mock_subprocess_run):
    #     '''
    #     @brief Test bitrate retrieval with invalid JSON output.

    #     @details Verifies malformed mocked ffprobe output raises a JSON decode error.<br>
    #     Patching audio normalization SubprocessUtilities.subprocess_run call to return invalid JSON.

    #     @code{.text}
    #     get bit rate command
    #     ffprobe -v quiet -print_format json -show_entries format=bit_rate self.bit_src

    #     -v quiet; reduce clutter
    #     -print_format json; output in json format
    #     -show_entries format=bit_rate; get just the bit rate
    #     self.bit_src; the path to the media file to be analyzed.
    #     @endcode

    #     @test Error case.

    #     @param self {TestAudioNormalization} The instance of the test class.
    #     @param mock_subprocess_run {Mock} Patched subprocess runner returning invalid JSON.

    #     @exception JSONDecodeError Mocked ffprobe output is not valid JSON.
    #     '''

    #     bit_rate = None
    #     # missing close brace in stdout causes JSONDecodeError
    #     mock_subprocess_run.return_value = CompletedProcess(
    #         args=['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_entries', 'format=bit_rate', f'{self.bit_src}'],
    #         returncode=0,
    #         stdout='{"format": {"bit_rate": "129156"}',
    #         stderr=''
    #     )

    #     with self.assertRaises(JSONDecodeError) as cm:
    #         bit_rate = normalization.get_bit_rate(self.bit_src)

    #     self.assertIsNone(bit_rate)
    #     self.assertEqual("JSONDecodeError", cm.exception.__class__.__name__)
    #     self.assertEqual(self.json_decode_msg, cm.exception.msg)

    #     # reset the mock to clear previous call history and side effects
    #     mock_subprocess_run.reset_mock(return_value=True, side_effect=True)


    # def test_get_bit_rate_index_error(self):
    #     '''
    #     @brief Test bitrate retrieval with an index error.

    #     @details Verifies the mocked bitrate method propagates an index error.

    #     @test Error case.

    #     @param self {TestAudioNormalization} The instance of the test class.

    #     @exception IndexError Mocked bitrate retrieval has no indexed result.
    #     '''

    #     bit_rate = None
    #     bit_rate_normalization = AudioNormalization()

    #     mock_get_bit_rate = Mock(spec=bit_rate_normalization)
    #     mock_get_bit_rate.side_effect = IndexError()

    #     bit_rate_normalization.get_bit_rate = mock_get_bit_rate

    #     with self.assertRaises(IndexError) as cm:
    #         bit_rate = bit_rate_normalization.get_bit_rate(self.bit_src)

    #     self.assertIsNone(bit_rate)
    #     self.assertEqual("IndexError", cm.exception.__class__.__name__)

    #     mock_get_bit_rate.reset_mock(return_value=True, side_effect=True)


    def test_get_sample_rate(self):
        '''
        @brief Test audio sample-rate retrieval.

        @details Verifies the retrieved sample rate matches the expected fixture value.

        @test Happy path.

        @param self {TestAudioNormalization} The instance of the test class.
        '''

        sample_rate = normalization.get_sample_rate(self.sample_rate_src)
        self.assertEqual(self.sample_rate_res, sample_rate)


    # @patch('src.models.audio_normalize.audio_normalization.SubprocessUtilities.subprocess_run')
    # def test_get_sample_rate_decode_error(self, mock_subprocess_run):
    #     '''
    #     @brief Test sample-rate retrieval with invalid JSON output.

    #     @details Verifies malformed mocked ffprobe output raises a JSON decode error.<br>
    #     Patching audio normalization SubprocessUtilities.subprocess_run call to return invalid JSON.

    #     @code{.text}
    #     get sample rate command
    #     ffprobe -v quiet -select_streams a:0 -show_entries stream=sample_rate -of json self.sample_rate_src

    #     -v quiet: reduce clutter
    #     -select_streams a:0; only want audio stream
    #     -show_entries stream=sample_rate; we only get the one entry specified
    #     -of json; to output in json format
    #     self.sample_rate_src; the path to the audio file to be analyzed.
    #     @endcode

    #     @test Error case.

    #     @param self {TestAudioNormalization} The instance of the test class.
    #     @param mock_subprocess_run {Mock} Patched subprocess runner returning invalid JSON.
    #     '''

    #     sample_rate = None
    #     # missing close brace in stdout causes JSONDecodeError
    #     mock_subprocess_run.return_value = CompletedProcess(
    #         args=[
    #             'ffprobe',
    #             '-v', 'quiet',
    #             '-select_streams', 'a:0',
    #             '-show_entries', 'stream=sample_rate',
    #             '-of', 'json',
    #             f'{self.sample_rate_src}'
    #         ],
    #         returncode=0,
    #         stdout='{"programs": [], "stream_groups": [], "streams": [{"sample_rate": "44100"}]',
    #         stderr=''
    #     )

    #     with self.assertRaises(JSONDecodeError) as cm:
    #         sample_rate = normalization.get_sample_rate(self.sample_rate_src)

    #     self.assertIsNone(sample_rate)
    #     self.assertEqual("JSONDecodeError", cm.exception.__class__.__name__)
    #     self.assertEqual(self.json_decode_msg, cm.exception.msg)

    #     # reset the mock to clear previous call history and side effects
    #     mock_subprocess_run.reset_mock(return_value=True, side_effect=True)


    # def test_get_sample_rate_index_error(self):
    #     '''
    #     @brief Test sample-rate retrieval with an index error.

    #     @details Verifies the mocked sample-rate method propagates an index error.

    #     @test Error case.

    #     @param self {TestAudioNormalization} The instance of the test class.

    #     @exception IndexError Mocked sample-rate retrieval has no indexed result.
    #     '''

    #     sample_rate = None
    #     sample_rate_normalization = AudioNormalization()

    #     mock_get_sample_rate = Mock(spec=sample_rate_normalization)
    #     mock_get_sample_rate.side_effect = IndexError()

    #     sample_rate_normalization.get_sample_rate = mock_get_sample_rate

    #     with self.assertRaises(IndexError) as cm:
    #         sample_rate = sample_rate_normalization.get_sample_rate(self.sample_rate_src)

    #     self.assertIsNone(sample_rate)
    #     self.assertEqual("IndexError", cm.exception.__class__.__name__)

    #     mock_get_sample_rate.reset_mock(return_value=True, side_effect=True)


    def test_get_volume_info(self):
        '''
        @brief Test audio volume information retrieval.

        @details Verifies the mean and maximum volume values match the expected fixture data.

        @test Happy path.

        @param self {TestAudioNormalization} The instance of the test class.
        '''

        volumes = normalization.get_volume_info(self.vol_info_src)
        self.maxDiff = None
        self.assertDictEqual(volumes, self.vol_info_res)


    def test_loudnorm_json_parse(self):
        '''
        @brief Test parsing loudnorm JSON from ffmpeg stderr.

        @details Verifies valid loudnorm stderr JSON is converted to the expected dictionary.

        @test Happy path.

        @param self {TestAudioNormalization} The instance of the test class.
        '''

        test_process = self.input_process
        # stderr to confirm parser correctly skips non-JSON content (metadata with braces) before the actual JSON block
        test_process.stderr = (
            'metadata with braces {in tag}\n'
            '{\n'
            '\t"input_i" : "-16.52",\n'
            '\t"input_tp" : "-3.42",\n'
            '\t"input_lra" : "2.20",\n'
            '\t"input_thresh" : "-26.93",\n'
            '\t"output_i" : "-15.83",\n'
            '\t"output_tp" : "-2.00",\n'
            '\t"output_lra" : "1.40",\n'
            '\t"output_thresh" : "-26.03",\n'
            '\t"normalization_type" : "dynamic",\n'
            '\t"target_offset" : "-0.17"\n'
            '}\n'
        )

        # need name mangling to access private method
        output_data = normalization._AudioNormalization__loudnorm_json_parse(test_process)
        expected_data = {
            "input_i": "-16.52",
            "input_tp": "-3.42",
            "input_lra": "2.20",
            "input_thresh": "-26.93",
            "output_i": "-15.83",
            "output_tp": "-2.00",
            "output_lra": "1.40",
            "output_thresh": "-26.03",
            "normalization_type": "dynamic",
            "target_offset": "-0.17"
        }
        self.assertDictEqual(output_data, expected_data)


    def test_loudnorm_json_parse_decode_error(self):
        '''
        @brief Test loudnorm JSON parsing with malformed JSON.

        @details Verifies malformed loudnorm stderr JSON raises a JSON decode error.

        @test Error case.

        @param self {TestAudioNormalization} The instance of the test class.

        @exception JSONDecodeError Loudnorm stderr contains malformed JSON.
        '''

        test_process = self.input_process
        # the stderr json string has an extra closing curly to trigger a JSONDecodeError
        test_process.stderr = (
            '{\n'
            '\t"input_i" : "-16.52",\n'
            '\t"input_tp" : "-3.42",\n'
            '\t"input_lra" : "2.20",\n'
            '\t"input_thresh" : "-26.93",\n'
            '\t"output_i" : "-15.83",\n'
            '\t"output_tp" : "-2.00",\n'
            '\t"output_lra" : "1.40",\n'
            '\t"output_thresh" : "-26.03",\n'
            '\t"normalization_type" : "dynamic",\n'
            '\t"target_offset" : "-0.17"\n'
            '}\n}'
        )

        output_data = None
        with self.assertRaises(JSONDecodeError) as cm:
            # need name mangling to access private method
            output_data = normalization._AudioNormalization__loudnorm_json_parse(test_process)

        self.assertIsNone(output_data)
        self.assertEqual("JSONDecodeError", cm.exception.__class__.__name__)
        self.assertEqual("Extra data", cm.exception.msg)


    def test_loudnorm_json_parse_find_error(self):
        '''
        @brief Test loudnorm JSON parsing without a complete JSON object.

        @details Verifies incomplete loudnorm stderr output raises a JSON output error.

        @test Error case.

        @param self {TestAudioNormalization} The instance of the test class.

        @exception JSONOutputError Loudnorm stderr has no complete JSON object.
        '''

        test_process = self.input_process
        # the stderr json string is missing a curly brace to trigger a JSONOutputError
        test_process.stderr = (
            '{\n'
            '\t"input_i" : "-16.52",\n'
            '\t"input_tp" : "-3.42",\n'
            '\t"input_lra" : "2.20",\n'
            '\t"input_thresh" : "-26.93",\n'
            '\t"output_i" : "-15.83",\n'
            '\t"output_tp" : "-2.00",\n'
            '\t"output_lra" : "1.40",\n'
            '\t"output_thresh" : "-26.03",\n'
            '\t"normalization_type" : "dynamic",\n'
            '\t"target_offset" : "-0.17"\n'
            '\n'
        )

        output_data = None
        with self.assertRaises(JSONOutputError) as cm:
            # need name mangling to access private method
            output_data = normalization._AudioNormalization__loudnorm_json_parse(test_process)

        self.assertIsNone(output_data)
        self.assertEqual("JSONOutputError", cm.exception.__class__.__name__)
        err_msg = f"JSONOutputError could not find JSON output in subprocess stderr\n{test_process.stderr}"
        self.assertEqual(err_msg, cm.exception.message)


    def test_normalize_file_with_target(self):
        '''
        @brief Test normalization for an audio file with a specified target directory.

        @details Verifies that normalization correctly exports the file to the target directory.

        @test Happy path.

        @param self {TestAudioNormalization} The instance of the test class.
        '''

        # create temp tld and add it to post cleanup
        temp_dir = tempfile.TemporaryDirectory(prefix="musicprocessing-unittest--")
        self.addCleanup(temp_dir.cleanup)

        # create temp target directory inside the temp tld
        temp_target = os.path.join(temp_dir.name, "Leveled")
        os.makedirs(temp_target, exist_ok=True)

        normalization.peak_normalize_file(self.peak_src, temp_target, show_spinner=False)

        leveled_file = os.path.join(temp_target, "Crush", "Here", "Crush-Live.mp3")
        audio_exists = os.path.exists(leveled_file)
        self.assertTrue(audio_exists)


    def test_normalize_walk_with_target(self):
        '''
        @brief Test normalization for all audio files in a directory with a specified target directory.

        @details Verifies that three source files are exported under their artist and album directories.

        @test Happy path.

        @param self {TestAudioNormalization} The instance of the test class.
        '''

        # create temp directory and add it to post cleanup
        temp_dir = tempfile.TemporaryDirectory(prefix="musicprocessing-unittest--")
        self.addCleanup(temp_dir.cleanup)

        # create temp source directory inside the temp tld
        converted_src = os.path.join(temp_dir.name, "Converted")
        os.makedirs(converted_src, exist_ok=True)

        # populate the converted source directory with the source files and track expected files and directories paths
        expected_files = set()
        expected_dirs = set()

        for audio_file in self.src_file_paths:
            # determine the relative path of the source file with respect to the test root directory
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)
            # track the expected files
            expected_files.add(Path(relative_file_path))

            # split out folder levels
            path_parts = relative_file_path.split(os.sep)

            # only one audio test fixture without an artist (fld) level, and it's not relevant here
            # so will ALWAYS have artist (fld) level; no point to have guard on parts length
            artist = path_parts[0]
            expected_dirs.add(Path(artist))

            # album (sld) is optional; still need proper target directory structure
            if len(path_parts) == 3:
                album = path_parts[1]
                expected_dirs.add(Path(os.path.join(artist, album)))
                target_dir = os.path.join(converted_src, artist, album)
            elif len(path_parts) == 2:
                target_dir = os.path.join(converted_src, artist)

            # now make the target directory if it doesn't exist
            os.makedirs(target_dir, exist_ok=True)
            shutil.copy2(audio_file, os.path.join(target_dir, os.path.basename(audio_file)))

        # create temp target directory inside the temp tld
        temp_target = os.path.join(temp_dir.name, "Leveled")
        os.makedirs(temp_target, exist_ok=True)

        normalization.level_normalize_walk(converted_src, LEVEL_PEAK, temp_target, show_spinner=False)

        # collect all files and directories under the target path after normalization
        target_path = Path(temp_target)
        # list all entries under the target path recursively
        entries = list(target_path.rglob("*"))
        # separate the entries into files and directories relative to the target path
        leveled_files = {entry.relative_to(target_path) for entry in entries if entry.is_file()}
        leveled_dirs = {entry.relative_to(target_path) for entry in entries if entry.is_dir()}

        # verify the number of files and directories matches the expected count
        self.assertEqual(len(leveled_files), len(expected_files))
        self.assertEqual(len(leveled_dirs), len(expected_dirs))
        # verify the actual files and directories match the expected ones
        self.assertEqual(leveled_files, expected_files)
        self.assertEqual(leveled_dirs, expected_dirs)


    def test_normalize_walk_ebu(self):
        '''
        @brief Test EBU normalization for all audio files in a directory.

        @details Verifies directory-walk EBU normalization creates every expected output file.

        @test Happy path.

        @param self {TestAudioNormalization} The instance of the test class.
        '''

        normalization.level_normalize_walk(self.normalized, LEVEL_EBU, None, show_spinner=False)

        for audio_file in self.normalized_results:
            audio_exists = os.path.exists(audio_file)
            self.assertTrue(audio_exists)


    def test_normalize_walk_peak(self):
        '''
        @brief Test peak normalization for all audio files in a directory.

        @details Verifies directory-walk peak normalization creates the expected output file.

        @test Happy path.

        @param self {TestAudioNormalization} The instance of the test class.
        '''

        normalization.level_normalize_walk(self.normalized, LEVEL_PEAK, None, show_spinner=False)

        audio_exists = os.path.exists(self.peak_res)
        self.assertTrue(audio_exists)


    def test_normalize_walk_rms(self):
        '''
        @brief Test RMS normalization for all audio files in a directory.

        @details Verifies directory-walk RMS normalization creates the expected output file.

        @test Happy path.

        @param self {TestAudioNormalization} The instance of the test class.
        '''

        normalization.level_normalize_walk(self.normalized, LEVEL_RMS, None, show_spinner=False)

        audio_exists = os.path.exists(self.rms_res)
        self.assertTrue(audio_exists)


    def test_peak_normalize_file(self):
        '''
        @brief Test peak normalization for an audio file.

        @details Verifies peak normalization creates the expected output file.

        @test Happy path.

        @param self {TestAudioNormalization} The instance of the test class.
        '''

        normalization.peak_normalize_file(self.peak_src, None, show_spinner=False)
        self.assertTrue(os.path.exists(self.peak_res))


    # @patch("src.models.audio_normalize.audio_normalization.TP", "2.0")
    # def test_peak_normalize_file_clipping(self):
    #     '''
    #     @brief Test peak normalization when an unsafe target would clip.

    #     @details Verifies peak normalization logs a clipping warning.<br>
    #     Patching TP from -2.0 to +2.0 to simulate an unsafe target that would cause clipping.<br>
    #     Ensures peak normalization refuses a target that would cause clipping, regardless of the file's volume.

    #     @test Edge case.

    #     @param self {TestAudioNormalization} The instance of the test class.
    #     '''

    #     module = f"{normalization.__module__}"
    #     logger = logging.getLogger(module)

    #     with self.assertLogs(logger, level=logging.WARNING) as cm:
    #         normalization.peak_normalize_file(self.peak_src, None, show_spinner=False)

    #     # Normalize the case of the file paths for comparison
    #     self.assertIn(os.path.normcase(self.peak_clipping_res), os.path.normcase(cm.output[0]))


    # @patch.object(AudioNormalization, "get_volume_info", return_value={"max_volume": float(TP) - 1.0})
    # def test_peak_normalize_file_max_volume(self, mock_get_volume_info):
    #     '''
    #     @brief Test peak normalization when maximum volume is already reached.

    #     @details Verifies a mocked target peak causes peak normalization to log that no adjustment is needed.<br>
    #     Patch object AudioNormalization's get_volume_info method to simulate returning a maximum volume just below the target peak.<br>
    #     Ensures peak normalization detects that the file is already at maximum volume and logs an informational message.

    #     @test Edge case.

    #     @param self {TestAudioNormalization} The instance of the test class.
    #     @param mock_get_volume_info {Mock} Mocked volume-information provider returning the target peak.
    #     '''

    #     module = f"{normalization.__module__}"
    #     logger = logging.getLogger(module)

    #     with self.assertLogs(logger, level=logging.INFO) as cm:
    #         normalization.peak_normalize_file(self.max_vol_src, None, show_spinner=False)

    #     mock_get_volume_info.assert_called_once_with(self.max_vol_src)
    #     self.assertIn(self.peak_max_vol_res, cm.output[0])


    def test_rms_normalize_file(self):
        '''
        @brief Test RMS normalization for an audio file.

        @details Verifies RMS normalization creates the expected output file.

        @test Happy path.

        @param self {TestAudioNormalization} The instance of the test class.
        '''

        normalization.rms_normalize_file(self.rms_src, None, show_spinner=False)
        self.assertTrue(os.path.exists(self.rms_res))


    # def test_rms_normalize_file_clipping(self):
    #     '''
    #     @brief Test RMS normalization when output would clip.

    #     @details Verifies RMS normalization logs a clipping warning.

    #     @note The fixed bugs in rms normalize function still pass the test fixture, so mocking was not necessary.

    #     @test Edge case.

    #     @param self {TestAudioNormalization} The instance of the test class.
    #     '''

    #     module = f"{normalization.__module__}"
    #     logger = logging.getLogger(module)

    #     with self.assertLogs(logger, level=logging.WARNING) as cm:
    #         normalization.rms_normalize_file(self.rms_clipping_src, None, show_spinner=False)

    #     # Normalize the case of the file paths for comparison
    #     self.assertIn(os.path.normcase(self.rms_clipping_res), os.path.normcase(cm.output[0]))


    # @patch.object(AudioNormalization, "get_volume_info", return_value={"mean_volume": float(TP), "max_volume": float(TP) - 1.0})
    # def test_rms_normalize_max_volume(self, mock_get_volume_info):
    #     '''
    #     @brief Test RMS normalization when maximum volume is already reached.

    #     @details Verifies mocked RMS and peak levels cause normalization to log that no adjustment is needed.<br>
    #     Patch object AudioNormalization's get_volume_info method to simulate returning mean volume and maximum volume for the audio file.<br>
    #     Ensures the RMS normalization process detects that the file is already at target and logs an informational message.

    #     @test Edge case.

    #     @param self {TestAudioNormalization} The instance of the test class.
    #     @param mock_get_volume_info {Mock} Mocked volume-information provider.
    #     '''

    #     module = f"{normalization.__module__}"
    #     logger = logging.getLogger(module)

    #     with self.assertLogs(logger, level=logging.INFO) as cm:
    #         normalization.rms_normalize_file(self.max_vol_src, None, show_spinner=False)

    #     mock_get_volume_info.assert_called_once_with(self.max_vol_src)
    #     self.assertIn(self.rms_max_vol_res, cm.output[0])


if __name__ == "__main__":
    '''
    @brief Run the AudioNormalization test suite directly.

    @details Collects test methods, adds them to a suite, and executes the suite with a text runner.

    @note This test module can be run directly with `python tests/test_models_audio_normalization.py`.

    @test Execution of the test suite.

    '''

    methods = get_method_names(TestAudioNormalization)

    suite = unittest.TestSuite()
    for name in methods:
        suite.addTest(TestAudioNormalization(name))

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)
