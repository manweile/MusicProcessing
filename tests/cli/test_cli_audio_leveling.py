'''
@class TestCliAudioLeveling
@file test_cli_audio_leveling.py
@author Gerald Manweiler

@brief Defines the CLI tests for audio leveling.

@details Verifies the behavior of the CLI for audio leveling. Equivalent of gui conversion unittests.

@version 1.0.0
@date 2026-11-27

@copyright @showdate "%Y" GWN Software. All rights reserved.
'''

# Standard Modules
import logging                                              # for warning-log assertions
import os                                                   # for file and directory operations
import shutil                                               # for high-level file operations
import tempfile                                             # for creating temporary directories
import unittest                                             # for direct test-suite execution
from pathlib import Path                                    # for object-oriented filesystem paths
from unittest import TestCase                               # for creating test cases
from unittest.mock import patch                             # for patched subprocess calls

# Local Module Methods
from tests.support import copy_fixtures                     # for copying test fixture files
from tests.support import copy_fixtures_with_sets           # for copying test fixture files with sets
from tests.support import get_method_names                  # for direct test-suite construction

# Local Module Constants
# from src.core.constants import FLAC_EXT                     # file extension for FLAC audio files
# from src.core.constants import FOLDER_ART                   # directory containing folder art images
# from src.core.constants import M3U_EXT                      # file extension for M3U playlist files
# from src.core.constants import MP3_EXT                      # file extension for MP3 audio files
from src.core.constants import MUSIC_TLD                    # top level directory for music files
from src.core.constants import LEVEL_EBU                    # EBU level for normalization
from src.core.constants import LEVEL_RMS                    # RMS level for normalization
from src.core.constants import LEVEL_PEAK                   # peak level for normalization
from src.core.constants import RESULT_DIR                   # directory for storing test results
from src.core.constants import RESULT_EXT                   # file extension for result files
from src.core.constants import TP                           # target peak level for normalization

from tests import TEST_MP3_10CC                             # for EBU dynamic leveling test input
from tests import TEST_MP3_ABBA                             # for dynamic normalization tests
from tests import TEST_MP3_CRUSH                            # for linear normalization tests
from tests import TEST_MP3_DIAMOND_RIO                      # for additional test coverage
from tests import TEST_MP3_LENNOX                           # for at-target-peak clip-check input
from tests import TEST_MP3_SHORE                            # for RMS leveling test input
from tests import TEST_WAV_NONE                             # for extant test input
from tests import TEST_TEMP_ROOT                            # temporary root directory for tests
from tests import TEST_TEMP_GENERATED                       # temporary generated directory for tests
from tests import TEST_TEMP_CONVERTED                       # temporary converted directory for tests
from tests import TEST_TEMP_LEVELED                         # temporary leveled directory for tests
from tests import TESTS_TLD                                 # top level directory for tests

# Local Module Classes
from src.models.audio_normalize import AudioNormalization   # for audio normalization

## @var normalization
# @brief AudioNormalization instance under test.
# @details Provides access to normalization functionality.
normalization = AudioNormalization()


class TestCliAudioLeveling(TestCase):
    '''
    @brief Test suite for CLI facing AudioNormalization class.

    @details Verifies the CLI correctly handles audio conversion operations.<br>
    These tests use extensive test fixtures to handle test cases occurring in cli mode.<br>
    The underlying audio conversion model helper functions are tested in the AudioMetadata model test suite.
    '''

    @classmethod
    def setUpClass(cls):
        '''
        @brief Initialize data for CLI audio leveling tests.

        @details Creates & cleanups a temporary root directory for test fixtures.<br>
        The temporary root only needs to be created once for the entire test suite.

        @param cls {TestCliAudioLeveling} Test class receiving shared fixtures.
        '''

        # only need to create temp source folder once and add it to post cleanup
        cls.temp_dir = tempfile.TemporaryDirectory(prefix=TEST_TEMP_ROOT)
        cls.addClassCleanup(cls.temp_dir.cleanup)

        # @todo original source from test models audio normalization suite
        # directory for "walk" type tests: D:\MusicProcessing\tests\NormalizedMusic
        # cls.normalized = os.path.join(TESTS_PATH, "NormalizedMusic")
        # @todo remove superseded by fixtures pattern
        # the path where converted files will be created D:\MusicProcessing\src\generated_files\Music
        # cls.norm_path = os.path.join(GENERATED_PATH, MUSIC_TLD)

        # @todo remove superseded by fixtures pattern
        # audio source files for walk tests; MUST have artist (fld) level in their directory structure; album (sld) is optional
        # cls.src_file_paths = [TEST_MP3_ABBA, TEST_MP3_CRUSH, TEST_MP3_SHORE]

        # @todo remove superseded by fixtures pattern
        #  for ebu normalization walk top level directory test
        # cls.normalized_results = []
        # cls.normalized_results.append(os.path.join(cls.norm_path, "Abba", "Waterloo", "ABBA-Waterloo.mp3"))
        # cls.normalized_results.append(os.path.join(cls.norm_path, "Crush", "Here", "Crush-Live.mp3"))
        # cls.normalized_results.append(
        #     os.path.join(
        #         cls.norm_path,
        #         "The Lord of the Rings",
        #         "The Two Towers",
        #         "Howard Shore-The Taming Of Smeagol.mp3",
        #     )
        # )

        # @todo remove superseded by fixtures pattern
        # copy input files to converted "walk" directory
        # for src_normalized in cls.src_file_paths:
        #     # get the audio file name w/o path
        #     # eg from D:\MusicProcessing\tests\Music\Abba\Waterloo\ABBA-Waterloo.mp3 -> ABBA-Waterloo.mp3
        #     file_name = os.path.basename(src_normalized)

        #     # get audio file parent path parts
        #     # eg D:\MusicProcessing\tests\Music\Abba\Waterloo
        #     # D:\, MusicProcessing, tests, Music, Abba, Waterloo
        #     file_path = Path(src_normalized)
        #     file_parent = file_path.parent
        #     path_parts = file_parent.parts

        #     # build up the artist & album path, from last 2 elements of file parent path parts
        #     # eg Abba, Waterloo -> Abba\Waterloo
        #     full_len = len(path_parts)
        #     artist_len = full_len - 2
        #     artist_album = ""
        #     for i in range(artist_len, full_len):
        #         artist_album = os.path.join(artist_album, path_parts[i])

        #     # create the destination directory
        #     # D:\MusicProcessing\tests\NormalizedMusic\Abba\Waterloo\
        #     dest_dir = os.path.join(cls.normalized, artist_album)
        #     os.makedirs(dest_dir, exist_ok=True)

        #     # create dest: D:\MusicProcessing\tests\NormalizedMusic\Abba\Waterloo\ABBA-Waterloo.mp3
        #     dest_path = os.path.join(dest_dir, file_name)

        #     # and copy
        #     shutil.copy(src_normalized, dest_path)

        # @todo remove moving to cli
        # cls.ebu_dynamic_src = TEST_MP3_ABBA
        # cls.ebu_dynamic_res = os.path.join(cls.norm_path, "Abba", "Waterloo", "ABBA-Waterloo.mp3")

        # @todo remove moving to cli
        # cls.ebu_linear_src = TEST_MP3_CRUSH
        # cls.ebu_linear_res = os.path.join(cls.norm_path, "Crush", "Here", "Crush-Live.mp3")

        # @todo remove moving to cli
        # cls.max_vol_src = TEST_MP3_X
        # cls.peak_max_vol_res = "X Ambassadors-Renegades.mp3 is already at target peak: -3.00 dB, peak normalization not needed"
        # cls.rms_max_vol_res = f"X Ambassadors-Renegades.mp3 is already at target rms: {float(TP):.2f} dB, rms normalization not needed"

        # @todo remove moving to cli/gui
        # cls.peak_src = TEST_MP3_CRUSH
        # cls.peak_res = os.path.join(cls.norm_path, "Crush", "Here", "Crush-Live.mp3")
        # cls.peak_clipping_res = f"clips by 1.0 dB in {cls.peak_res}"

        # @todo remove moving to cli
        # cls.rms_clipping_src = TEST_MP3_CRUSH
        # rms_clipping_path = os.path.join(cls.norm_path, "Crush", "Here", "Crush-Live.mp3")
        # cls.rms_clipping_res = f"clips by 11.00 dB in {rms_clipping_path}"

        # @todo remove both, moving to cli/gui
        # cls.rms_src = TEST_MP3_SHORE
        # cls.rms_res = os.path.join(cls.norm_path, "The Lord of the Rings", "The Two Towers", "Howard Shore-The Taming Of Smeagol.mp3")


    def setUp(self):
        '''
        @brief Sets up the test environment for each test method.

        @details Creates & cleanups temporary top level directories for test fixtures and outputs.<br>
        Individual test cases will use temporary top level directories to isolate their artifacts.<br>

        @note Not all test cases actually need all of the temporary top level directories.<br>
        It's just easier to do it for all test cases, the execution hit for test cases not requiring is minimal.

        @param self {TestCliAudioLeveling} Test instance receiving the setup environment.
        '''

        # create source folder for converted files and ensure cleanup after the test cases
        self.converted = os.path.join(self.temp_dir.name, TEST_TEMP_CONVERTED)
        os.makedirs(self.converted, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.converted, ignore_errors=True)

        # create optional target folder for leveled files and ensure cleanup after the test cases
        self.leveled = os.path.join(self.temp_dir.name, TEST_TEMP_LEVELED)
        os.makedirs(self.leveled, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.leveled, ignore_errors=True)

        # @todo mvc-refactoring will eventually change generated_files

        # create temp default output location; cleanup will handle directory itself & all subdirectories within it
        self.generated_files = os.path.join(self.temp_dir.name, TEST_TEMP_GENERATED)
        os.makedirs(self.generated_files, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.generated_files, ignore_errors=True)

        # create default output location where converted files will be stored
        self.music_dir = os.path.join(self.generated_files, MUSIC_TLD)
        os.makedirs(self.music_dir, exist_ok=True)

        # create result_files subdirectory where reports will be stored
        self.result_files_dir = os.path.join(self.generated_files, RESULT_DIR)
        os.makedirs(self.result_files_dir, exist_ok=True)

        # @todo mvc-refactoring will eventually change GENERATED_PATH

        # patch the GENERATED_PATH constant to point to the temporary generated directory
        # mock requires imported names must be patched where used, not where defined
        generated_path_patcher = patch("src.models.dir_processing.directory_processing.GENERATED_PATH", self.generated_files)
        generated_path_patcher.start()
        self.addCleanup(generated_path_patcher.stop)

        self.clip_check_file_name = normalization.clip_check_file.__name__
        self.clip_check_walk_name = normalization.clip_check_walk.__name__
        self.ebu_normalize_file_name = normalization.ebu_normalize_file.__name__
        self.peak_normalize_file_name = normalization.peak_normalize_file.__name__
        self.rms_normalize_file_name = normalization.rms_normalize_file.__name__
        self.level_normalize_walk_name = normalization.level_normalize_walk.__name__


    def test_clip_check_file(self):
        '''
        @brief Test for potential clipping and headroom analysis on a single file.

        @details Verifies the specified MP3 file is analyzed for potential clipping and headroom.

        @note Test coupled to actual ffmpeg loudnorm and volumedetect filter results for test fixture.<br>
        Test fixture must be mp3 audio file with valid headroom, leveling, and clipping characteristics.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixture = [TEST_MP3_DIAMOND_RIO]
        copy_fixtures(test_fixture, self.converted)

        # specify the source path for the test
        relative_file_path = os.path.relpath(TEST_MP3_DIAMOND_RIO, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        # report path to the output file
        report_path = os.path.join(self.result_files_dir, f"{self.clip_check_file_name}{RESULT_EXT}")

        normalization.clip_check_file(source)

        # verify output txt file exists
        self.assertTrue(os.path.exists(report_path))

        # verify file contains expected leveling information
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn("no headroom", content)
        self.assertIn("peak leveling adjustment", content)
        self.assertIn("rms clipping amount", content)
        self.assertIn("ebu linear leveling adjustment", content)


    def test_clip_check_walk(self):
        '''
        @brief Test for potential clipping and headroom analysis over a directory walk.

        @details Verifies all audio files analyzed for potential clipping and headroom.

        @note Test coupled to actual ffmpeg loudnorm and volumedetect filter results for test fixture.<br>
        Test fixture must be mp3 audio file with valid headroom, leveling, and clipping characteristics.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_10CC, TEST_MP3_DIAMOND_RIO, TEST_MP3_LENNOX, TEST_MP3_SHORE]
        copy_fixtures(test_fixtures, self.converted)

        # report path to the output file; clip check walk uses the same report file name as clip check file
        report_path = os.path.join(self.result_files_dir, f"{self.clip_check_file_name}{RESULT_EXT}")

        # call the function
        normalization.clip_check_walk(self.converted)

        # verify output txt file exists
        self.assertTrue(os.path.exists(report_path))

        # verify file contains expected leveling information
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn("headroom available", content)
        self.assertIn("no headroom", content)

        self.assertIn("peak leveling adjustment", content)
        self.assertIn("already at target peak", content)

        self.assertIn("rms leveling adjustment", content)
        self.assertIn("rms clipping amount", content)

        self.assertIn("ebu dynamic leveling required", content)
        self.assertIn("ebu linear leveling adjustment", content)

    # @todo import test models audio utilities clip check edge & error test cases here

    def test_clip_check_file_non_mp3(self):
        '''
        @brief Tests clip checking rejects files that are not MP3s.

        @details Verifies unsupported input raises ValueError before analysis begins.

        @note Test fixture must not be an MP3 file.<br>
        Test is coupled to function raised error and logged message.<br>
        Uses assertRaisesRegex to verify the ValueError and expected error message is raised for non-MP3 files.

        @test Error case.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        with self.assertRaisesRegex(ValueError, "is not an mp3"):
            normalization.clip_check_file(TEST_WAV_NONE)


    def test_ebu_level_dynamic(self):
        '''
        @brief Test dynamic EBU normalization for an audio file.

        @details Verifies dynamic EBU normalization creates the expected output file.

        @note Test fixture requires dynamic ebu leveling.<br>
        Test fixture must be mp3 file with valid headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the normalization process.<br>
        Does create a leveled mp3 file in the default target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_10CC]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_10CC, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        leveled_file = os.path.join(self.music_dir, relative_file_path)
        report_path = os.path.join(self.result_files_dir, f"{self.ebu_normalize_file_name}{RESULT_EXT}")
        input_path_basename = os.path.basename(source)

        normalization.ebu_normalize_file(source, target=None, show_spinner=False, progress=None)

        # verify leveled file and report file exist
        self.assertTrue(os.path.exists(leveled_file))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says dynamic EBU leveling was applied
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn(f"Successful dynamic normalization on {input_path_basename}", content)


    def test_ebu_level_linear(self):
        '''
        @brief Test linear EBU normalization for an audio file.

        @details Verifies linear EBU normalization creates the expected output file.

        @note Test fixture requires linear ebu leveling.<br>
        Test fixture must be mp3 file with valid headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the normalization process.<br>
        Does create a leveled mp3 file in the default target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_CRUSH]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_CRUSH, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        leveled_file = os.path.join(self.music_dir, relative_file_path)
        report_path = os.path.join(self.result_files_dir, f"{self.ebu_normalize_file_name}{RESULT_EXT}")
        input_path_basename = os.path.basename(source)

        normalization.ebu_normalize_file(source, target=None, show_spinner=False, progress=None)

        # verify leveled file and report file exist
        self.assertTrue(os.path.exists(leveled_file))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says dynamic EBU leveling was applied
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn(f"Successful linear normalization on {input_path_basename}", content)

    # @todo add ebu edge & error cases

    def test_peak_level_file(self):
        '''
        @brief Test peak normalization for an audio file.

        @details Verify peak normalization creates the expected output file.

        @note Test fixture requires peak leveling.<br>
        Test fixture must be mp3 file with valid headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the normalization process.<br>
        Does create a leveled mp3 file in the default target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_ABBA]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_ABBA, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        leveled_file = os.path.join(self.music_dir, relative_file_path)
        report_path = os.path.join(self.result_files_dir, f"{self.peak_normalize_file_name}{RESULT_EXT}")
        input_path_basename = os.path.basename(source)

        normalization.peak_normalize_file(source, target=None, show_spinner=False, progress=None)

        # verify leveled file and report file exist
        self.assertTrue(os.path.exists(leveled_file))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says peak leveling was applied
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn(f"Successful peak normalization on {input_path_basename}", content)

    # @todo use fixtures pattern
    @patch("src.models.audio_normalize.audio_normalization.TP", "2.0")
    def test_peak_normalize_file_clipping(self):
        '''
        @brief Test peak normalization when an unsafe target would clip.

        @details Verifies peak normalization logs a clipping warning.<br>
        Patching TP from -2.0 to +2.0 to simulate an unsafe target that would cause clipping.<br>
        Ensures peak normalization refuses a target that would cause clipping, regardless of the file's volume.

        @test Edge case.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        module = f"{normalization.__module__}"
        logger = logging.getLogger(module)

        with self.assertLogs(logger, level=logging.WARNING) as cm:
            normalization.peak_normalize_file(self.peak_src, None, show_spinner=False)

        # Normalize the case of the file paths for comparison
        self.assertIn(os.path.normcase(self.peak_clipping_res), os.path.normcase(cm.output[0]))

    # @todo use fixtures pattern
    @patch.object(AudioNormalization, "get_volume_info", return_value={"max_volume": float(TP) - 1.0})
    def test_peak_normalize_file_max_volume(self, mock_get_volume_info):
        '''
        @brief Test peak normalization when maximum volume is already reached.

        @details Verifies a mocked target peak causes peak normalization to log that no adjustment is needed.<br>
        Patch object AudioNormalization's get_volume_info method to simulate returning a maximum volume just below the target peak.<br>
        Ensures peak normalization detects that the file is already at maximum volume and logs an informational message.

        @test Edge case.

        @param self {TestCliAudioLeveling} The instance of the test class.
        @param mock_get_volume_info {Mock} Mocked volume-information provider returning the target peak.
        '''

        module = f"{normalization.__module__}"
        logger = logging.getLogger(module)

        with self.assertLogs(logger, level=logging.INFO) as cm:
            normalization.peak_normalize_file(self.max_vol_src, None, show_spinner=False)

        mock_get_volume_info.assert_called_once_with(self.max_vol_src)
        self.assertIn(self.peak_max_vol_res, cm.output[0])


    def test_rms_level_file(self):
        '''
        @brief Test RMS normalization for an audio file.

        @details Simulates user interaction and verifies RMS normalization creates the expected output file.

        @note Test fixture requires rms leveling.<br>
        Test fixture must be mp3 file with valid headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the normalization process.<br>
        Does create a leveled mp3 file in the default target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_SHORE]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_SHORE, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        leveled_file = os.path.join(self.music_dir, relative_file_path)
        report_path = os.path.join(self.result_files_dir, f"{self.rms_normalize_file_name}{RESULT_EXT}")
        input_path_basename = os.path.basename(source)

        normalization.rms_normalize_file(source, target=None, show_spinner=False, progress=None)

        # verify leveled file and report file exist
        self.assertTrue(os.path.exists(leveled_file))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says RMS leveling was applied
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn(f"Successful rms normalization on {input_path_basename}", content)

    # @todo use fixtures pattern
    def test_rms_normalize_file_clipping(self):
        '''
        @brief Test RMS normalization when output would clip.

        @details Verifies RMS normalization logs a clipping warning.

        @note The fixed bugs in rms normalize function still pass the test fixture, so mocking was not necessary.

        @test Edge case.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        module = f"{normalization.__module__}"
        logger = logging.getLogger(module)

        with self.assertLogs(logger, level=logging.WARNING) as cm:
            normalization.rms_normalize_file(self.rms_clipping_src, None, show_spinner=False)

        # Normalize the case of the file paths for comparison
        self.assertIn(os.path.normcase(self.rms_clipping_res), os.path.normcase(cm.output[0]))

    # @todo use fixtures pattern
    @patch.object(AudioNormalization, "get_volume_info", return_value={"mean_volume": float(TP), "max_volume": float(TP) - 1.0})
    def test_rms_normalize_max_volume(self, mock_get_volume_info):
        '''
        @brief Test RMS normalization when maximum volume is already reached.

        @details Verifies mocked RMS and peak levels cause normalization to log that no adjustment is needed.<br>
        Patch object AudioNormalization's get_volume_info method to simulate returning mean volume and maximum volume for the audio file.<br>
        Ensures the RMS normalization process detects that the file is already at target and logs an informational message.

        @test Edge case.

        @param self {TestCliAudioLeveling} The instance of the test class.
        @param mock_get_volume_info {Mock} Mocked volume-information provider.
        '''

        module = f"{normalization.__module__}"
        logger = logging.getLogger(module)

        with self.assertLogs(logger, level=logging.INFO) as cm:
            normalization.rms_normalize_file(self.max_vol_src, None, show_spinner=False)

        mock_get_volume_info.assert_called_once_with(self.max_vol_src)
        self.assertIn(self.rms_max_vol_res, cm.output[0])


    def test_level_file_with_target(self):
        '''
        @brief Test normalization for an audio file with a specified target directory.

        @details Verifies that peak normalization creates the expected output file.

        @note Test fixture requires peak leveling.<br>
        Test fixture must be mp3 file with valid headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the normalization process.<br>
        Does create a leveled mp3 file in the optional target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_ABBA]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_ABBA, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        leveled_file = os.path.join(self.leveled, relative_file_path)
        report_path = os.path.join(self.result_files_dir, f"{self.peak_normalize_file_name}{RESULT_EXT}")
        input_path_basename = os.path.basename(source)

        normalization.peak_normalize_file(source, self.leveled, show_spinner=False, progress=None)

        # verify leveled file and report file exist
        self.assertTrue(os.path.exists(leveled_file))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says peak leveling was applied
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn(f"Successful peak normalization on {input_path_basename}", content)


    def test_level_methods_non_mp3_files(self):
        '''
        @brief Tests all normalization methods reject files that are not MP3s.

        @details Verifies each MP3-only normalization method raises ValueError for unsupported input.

        @note Test fixture must not be an MP3 file.<br>
        Test is coupled to function raised error and logged message.<br>
        Uses assertRaisesRegex to verify the ValueError and expected error message is raised for non-MP3 files.

        @test Error case.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        methods = [
            normalization.ebu_normalize_file,
            normalization.peak_normalize_file,
            normalization.rms_normalize_file
        ]

        for method in methods:
            with self.subTest(method=method.__name__):
                with self.assertRaisesRegex(ValueError, "is not an mp3"):
                    method(TEST_WAV_NONE, show_spinner=False)


    def test_ebu_level_walk(self):
        '''
        @brief Test EBU normalization for all audio files in a directory.

        @details Verifies directory-walk EBU normalization creates every expected output file.

        @note Test fixtures must be mp3 file with valid ebu headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the specified normalization process.<br>
        Does create a leveled mp3 file in the default target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_10CC, TEST_MP3_CRUSH]
        copy_fixtures(test_fixtures, self.converted)

        normalization.level_normalize_walk(self.converted, LEVEL_EBU, target=None, show_spinner=False, progress=None)

        # level walk function will call ebu normalization internally, so need that report file to verify results
        report_path = os.path.join(self.result_files_dir, f"{self.ebu_normalize_file_name}{RESULT_EXT}")

        # verify leveled files exist
        for fixture in test_fixtures:
            relative_file_path = os.path.relpath(fixture, TESTS_TLD)
            leveled_file = os.path.join(self.music_dir, relative_file_path)
            self.assertTrue(os.path.exists(leveled_file))

        # report file will only have last processed file information
        self.assertTrue(os.path.exists(report_path))

        # verify the report says EBU leveling was applied
        with open(report_path, "r") as f:
            content = f.read()

        # report will have one of "Successful linear normalization" or "Successful dynamic normalization", depending which file was processed last
        self.assertRegex(content, r"Successful (linear|dynamic) normalization")


    def test_peak_level_walk(self):
        '''
        @brief Test peak normalization for all audio files in a directory.

        @details Verifies directory-walk peak normalization creates every expected output file.

        @note Test fixture requires peak leveling.<br>
        Test fixture must be mp3 file with valid headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the specified normalization process.<br>
        Does create a leveled mp3 file in the default target directory and creates a report file in default output directory.  @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_10CC, TEST_MP3_CRUSH]
        copy_fixtures(test_fixtures, self.converted)

        normalization.level_normalize_walk(self.converted, LEVEL_PEAK, target=None, show_spinner=False, progress=None)

        # level walk function will call peak normalization internally, so need that report file to verify results
        report_path = os.path.join(self.result_files_dir, f"{self.peak_normalize_file_name}{RESULT_EXT}")

        # verify leveled files exist
        for fixture in test_fixtures:
            relative_file_path = os.path.relpath(fixture, TESTS_TLD)
            leveled_file = os.path.join(self.music_dir, relative_file_path)
            self.assertTrue(os.path.exists(leveled_file))

        # report file will only have last processed file information
        self.assertTrue(os.path.exists(report_path))

        # verify the report says EBU leveling was applied
        with open(report_path, "r") as f:
            content = f.read()

        self.assertRegex(content, r"Successful peak normalization")


    def test_rms_level_walk(self):
        '''
        @brief Test RMS normalization for all audio files in a directory.

        @details Verifies directory-walk RMS normalization creates the expected output file.

        @note Test fixtures requires rms leveling.<br>
        Test fixture must be mp3 file with valid headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the specified normalization process.<br>
        Does create a leveled mp3 file in the default target directory and creates a report file in default output directory.  @test Happy path.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_SHORE]
        copy_fixtures(test_fixtures, self.converted)

        normalization.level_normalize_walk(self.converted, LEVEL_RMS, target=None, show_spinner=False, progress=None)

        # level walk function will call peak normalization internally, so need that report file to verify results
        report_path = os.path.join(self.result_files_dir, f"{self.rms_normalize_file_name}{RESULT_EXT}")

        # verify leveled files exist
        for fixture in test_fixtures:
            relative_file_path = os.path.relpath(fixture, TESTS_TLD)
            leveled_file = os.path.join(self.music_dir, relative_file_path)
            self.assertTrue(os.path.exists(leveled_file))

        # report file will only have last processed file information
        self.assertTrue(os.path.exists(report_path))

        # verify the report says rms leveling was applied
        with open(report_path, "r") as f:
            content = f.read()

        self.assertRegex(content, r"Successful rms normalization")


    def test_normalize_walk_with_target(self):
        '''
        @brief Test normalization for all audio files in a directory with a specified target directory.

        @details Verifies directory-walk normalization creates every expected output file.

        @note Using peak leveling for best test case execution time.<br>
        Test fixtures must be mp3 file with valid peak headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the specified normalization process.<br>
        Does create a leveled mp3 file in the optional target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_ABBA, TEST_MP3_CRUSH, TEST_MP3_SHORE]
        expected_files, expected_dirs = copy_fixtures_with_sets(test_fixtures, self.converted)

        normalization.level_normalize_walk(self.converted, LEVEL_PEAK, self.leveled, show_spinner=False)

        # collect all files and directories under the target path after normalization
        target_path = Path(self.leveled)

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


if __name__ == "__main__":
    '''
    @brief Run the TestCliAudioLeveling test suite directly.

    @details Collects test methods, adds them to a suite, and executes the suite with a text runner.

    @note This test module can be run directly with `python tests/test_cli_audio_leveling.py`.

    @test Execution of the test suite.
    '''

    methods = get_method_names(TestCliAudioLeveling)

    suite = unittest.TestSuite()
    for name in methods:
        suite.addTest(TestCliAudioLeveling(name))

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)
