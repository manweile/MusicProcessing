'''
@class TestAudioMetadata
@file test_models_audio_metadata.py
@author Gerald Manweiler

@brief Defines the test audio metadata class.

@details Tests AudioMetadata helper functions behaviors.

@version 1.0.0
@date 2026-09-22

@copyright @showdate "%Y" GWN Software. All rights reserved.
'''

# Standard Modules
import copy                                                 # for creating deep copies of objects
import os                                                   # for operating-system path operations
import json                                                 # for JSON handling
import re                                                   # for regular expression matching
import unittest                                             # for unit testing framework
from json import JSONDecodeError                            # for handling JSON decode errors
from subprocess import CompletedProcess                     # for handling completed subprocesses
from subprocess import run                                  # for independently querying ffprobe
from unittest import TestCase                               # for creating test cases
from unittest.mock import patch                             # for patching objects in tests

# Third Party Modules
import mutagen                                              # for handling various audio metadata formats
from mutagen.mp3 import HeaderNotFoundError                 # for handling missing MPEG frames

# Local Module Methods
from tests.support import get_method_names                  # for direct test-suite construction

# Local Module Constants
from src.core.constants import AUDIO_FILES                  # directory containing audio files
from src.core.constants import UTF8                         # utf-8 encoding constant

from tests import TEST_FLAC_CREAM_BADGE                     # test data for FLAC Cream badge
from tests import TEST_FLAC_CREAM_POLITICIAN                # test data for FLAC Cream audio file
from tests import TEST_M4A_DAVIS                            # test data for M4A Davis audio f
from tests import TEST_M4A_EAGLES                           # test data for M4A Eagles audio file
from tests import TEST_MP3_ABBA                             # test data for MP3 ABBA audio file
from tests import TEST_MP3_CRUSH                            # test data for MP3 Crush audio file
from tests import TEST_MP3_NO_AUDIO                         # test data for MP3 with no audio content
from tests import TEST_MP3_NO_METADATA                      # test data for MP3 with no metadata
from tests import TEST_WMA_CCR                              # test data for WMA CCR audio file
from tests import TEST_WMA_JOHN                             # test data for WMA John audio file

# Local Module Classes
from src.models.audio_info import AudioMetadata             # class for accessing audio metadata

## @var metadata
# @brief AudioMetadata instance under test.
# @details Provides access to audio metadata functionality.
metadata = AudioMetadata()


class TestAudioMetadata(TestCase):
    '''
    @brief Test suite for AudioMetadata class.

    @details Verifies AudioMetadata underlying helper functions behavior.<br>
    User facing CLI and GUI interactions are tested separately in their respective test suites.
    '''

    ## @name Private Methods
    # @{
    def test_update_id3(self):
        '''
        @brief tests updating an id3 tags dictionary with newest year and disc value.

        @details Verifies that the ID3 tags dictionary is correctly updated with the newest year and disc value.

        @note Test case data is couple to ABBA test fixture metadata.<br>
        Does not require a test fixture.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        id3_input_tags = {
            "TALB": "Waterloo",
            "TPE2": "ABBA",
            "TPE1": "ABBA",
            "TCOM": "Benny Andersson/Björn Ulvaeus/Stig Anderson",
            "TCON": "Pop",
            "TPUB": "Polydor",
            "TIT2": "Waterloo",
            "TRCK": "1",
            "TYER": "1963"
        }

        # set of date values to determine the newest year for the ID3 tags
        id3_date_values = set(["1973", "1974"])

        # need name mangling to access private method
        id3_tags = metadata._AudioMetadata__update_id3(id3_date_values, id3_input_tags)

        # add expected date and tpos to expected output
        id3_output_tags = copy.deepcopy(id3_input_tags)
        id3_output_tags["TYER"] = '1974'
        id3_output_tags["TPOS"] = "1/1"
        self.assertDictEqual(id3_tags, id3_output_tags)

        # change tags i/o dicts tpos values to test function NOT adding default tpos value
        id3_input_tags["TPOS"] = "2/3"
        id3_output_tags["TPOS"] = "2/3"
        id3_tags = metadata._AudioMetadata__update_id3(id3_date_values, id3_input_tags)
        self.assertDictEqual(id3_tags, id3_output_tags)
    # @}

    ## @name Public Helper Methods
    # @{
    def test_has_art_tag_true(self):
        '''
        @brief Tests checking if an audio file has an embedded album art tag.

        @details The function should correctly identify if the specified audio file contains an embedded album art tag.

        @note The test fixtures must have valid art metadata.<br>
        No artifacts are created, and the test case does not require test fixture isolation.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        test_fixtures = [TEST_FLAC_CREAM_POLITICIAN, TEST_MP3_CRUSH, TEST_M4A_DAVIS, TEST_WMA_JOHN]

        for audio_file in test_fixtures:
            self.assertTrue(metadata.has_art_tag(audio_file))


    def test_has_art_tag_false(self):
        '''
        @brief Tests checking if an audio file has an embedded album art tag.

        @details The function should correctly identify if the specified audio file contains an embedded album art tag.

        @note The test fixtures must not have valid art metadata.<br>
        No artifacts are created, and the test case does not require test fixture isolation.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        has_art = metadata.has_art_tag(TEST_MP3_NO_METADATA)
        self.assertFalse(has_art)
    # @}

    ## @name Internal Helper Methods
    # @{
    def test_get_ffprobe_tags(self):
        '''
        @brief Tests getting media tags.

        @details The function should correctly retrieve all metadata tags from the specified audio file.

        @note The test fixture must have valid metadata.<br>
        No artifacts are created, and the test case does not require test fixture isolation.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        results_dict = metadata.get_ffprobe_tags(TEST_MP3_CRUSH)

        ffprobe_cli = ["ffprobe", "-v", "error", "-of", "json", "-show_entries", "format_tags", TEST_MP3_CRUSH]
        result = run(ffprobe_cli, capture_output=True, text=True).stdout
        data = json.loads(result)

        # extract generic tags from ffprobe output
        media_tags = None
        if "format" in data and "tags" in data["format"]:
            media_tags = data["format"]["tags"]

        self.assertDictEqual(results_dict, media_tags)


    @patch('src.models.audio_info.audio_metadata.SubprocessUtilities.subprocess_run')
    def test_get_ffprobe_tags_json_error(self, mock_subprocess_run):
        '''
        @brief Test media-tag parsing with invalid JSON output.

        @details Verifies invalid mocked ffprobe JSON raises a JSON decode error.<br>

        @note The test fixtures must have valid metadata.<br>
        Test is coupled to test fixture metadata and function raised JSON decode error.<br>
        No artifacts are created, and the test case does not require test fixture isolation.<br>
        Patching SubprocessUtilities.subprocess_run return value to provide an invalid JSON output.

        @code{.text}
        ffprobe -v quiet -of json -show_entries format_tags "Crush/Here/Crush-Live.mp3"
        @endcode

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        @param mock_subprocess_run {Mock} Patched subprocess runner returning invalid JSON.

        @exception JSONDecodeError Mocked ffprobe output is not valid JSON.
        '''

        mock_subprocess_run.return_value = CompletedProcess(
            args=[
                'ffprobe', '-v', 'quiet', '-of', 'json', '-show_entries', 'format_tags',
                'Crush/Here/Crush-Live.mp3'
            ],
            returncode=0,
            stdout=(
                '{\n'
                '  "format": {\n'
                '    "tags": {\n'
                '      "title": "Live",\n'
                '      "artist": "Crush",\n'
                '      "track": "1/12",\n'
                '      "album": "Here",\n'
                '      "disc": "1/1",\n'
                '      "genre": "Pop",\n'
                '      "album_artist": "Crush",\n'
                '      "composer": "Paul Lamb",\n'
                '      "publisher": "Sonic Records",\n'
                '      "originalyear": "2002",\n'
                '      "date": "2002"\n'
                '    }\n'
                '  }\n'
                '\n'                                        # should be '}\n', missing close brace causes JSONDecodeError with lineno=18
            ),
            stderr=''
        )

        media_tags = None

        with self.assertRaises(JSONDecodeError) as cm:
            media_tags = metadata.get_ffprobe_tags(TEST_MP3_CRUSH)

        self.assertIsNone(media_tags)
        self.assertEqual("JSONDecodeError", cm.exception.__class__.__name__)
        self.assertEqual(18, cm.exception.lineno)


    def test_get_media_info(self):
        '''
        @brief Test getting media info of an audio file.

        @details Verifies media information and field counts from the given audio file.

        @note The test fixture must be valid audio file with valid metadata.<br>
        No artifacts are created, and the test case does not require test fixture isolation.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        results_dict = metadata.get_media_info(TEST_MP3_CRUSH)

        ffprobe_cli = ['ffprobe', '-v', 'error', '-show_format', '-show_streams', TEST_MP3_CRUSH]
        ffprobe_output = run(ffprobe_cli, check=True, capture_output=True, encoding=UTF8).stdout

        ffprobe_keys = set()
        for line in ffprobe_output.splitlines():
            # equal sign denotes a key-value pair; applies to both outer keys and inner dict keys; also strips out any specifiers [...]
            if '=' in line:
                # get the key eg index=0, key = index
                any_key = line.partition('=')[0]
                ffprobe_keys.add(any_key)

        # extract primary keys from ffprobe output; inner dicts like TAG: and DISPOSITION: are included as primary keys
        primary_keys = set()
        for ffprobe_key in ffprobe_keys:
            # get just the primary key eg probe_score=51, key = probe_score
            primary_key = ffprobe_key.partition(':')[0]
            primary_keys.add(primary_key)

        # extract inner tag dict values from ffprobe output
        tag_keys = set()
        for ffprobe_key in ffprobe_keys:
            if ffprobe_key.startswith('TAG:'):
                # get the key eg TAG:genre, key = genre
                tag_key = ffprobe_key.partition(':')[2]
                tag_keys.add(tag_key)

        # extract inner disposition dict values from ffprobe output
        disposition_keys = set()
        for ffprobe_key in ffprobe_keys:
            if ffprobe_key.startswith('DISPOSITION:'):
                # get the disposition key eg DISPOSITION:default, key = default
                disposition_key = ffprobe_key.partition(':')[2]
                disposition_keys.add(disposition_key)

        self.assertEqual(len(primary_keys), len(results_dict))
        self.assertEqual(len(tag_keys), len(results_dict['TAG']))
        self.assertEqual(len(disposition_keys), len(results_dict['DISPOSITION']))

        self.assertSetEqual(primary_keys, set(results_dict))
        self.assertSetEqual(tag_keys, set(results_dict['TAG']))
        self.assertSetEqual(disposition_keys, set(results_dict['DISPOSITION']))


    def test_get_media_info_no_metadata(self):
        '''
        @brief Tests media-info retrieval for an audio file without metadata tags.

        @details Verifies that ffprobe returns audio information without common descriptive tags.

        @note Test fixture should be valid audio file without metadata tags.<br>
        FFprobe may report an encoder tag even when the file has no metadata tags.<br>
        No artifacts are created, and the test case does not require test fixture isolation.

        @test Edge case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        results_dict = metadata.get_media_info(TEST_MP3_NO_METADATA)

        self.assertEqual(TEST_MP3_NO_METADATA, results_dict['filename'])
        self.assertEqual('mp3', results_dict['format_name'])
        self.assertEqual('mp3', results_dict['codec_name'])
        self.assertEqual('audio', results_dict['codec_type'])

        # expected for mp3 without metadata
        self.assertEqual('1', results_dict['nb_streams'])
        self.assertEqual('0', results_dict['DISPOSITION']['attached_pic'])

        # ffprobe added metadata artefact
        self.assertEqual('Lavf', results_dict['TAG']['encoder'])
        self.assertEqual(1, len(results_dict['TAG']))


    def test_get_media_info_invalid_content(self):
        '''
        @brief Tests media-info retrieval for a file with invalid audio content.

        @details Verifies that an ffprobe failure is propagated for a file with invalid audio content.

        @note Test is coupled to expected ffprobe error message.<br>
        The fixture must have valid audio type and not contain valid audio data.<br>
        No artifacts are created, and the test case does not require test fixture isolation.

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        invalid_audio = TEST_MP3_NO_AUDIO

        with self.assertRaisesRegex(RuntimeError, 'RuntimeError running command') as cm:
            metadata.get_media_info(invalid_audio)

        self.assertIn(os.path.basename(invalid_audio), str(cm.exception))
        self.assertIn('stderr:', str(cm.exception))


    @patch('src.models.audio_info.audio_metadata.re')
    @patch('src.models.audio_info.audio_metadata.subprocess_utils.popen_pipe')
    def test_get_media_info_regex_error(self, mock_popen_pipe, mock_re):
        '''
        @brief Tests media-info retrieval when regex compilation fails.

        @details Verifies that a regex error is propagated to the caller.

        @note The test fixture must be valid audio file with valid metadata.<br>
        No artifacts are created, and the test case does not require test fixture isolation.
        Patching the `subprocess_utils.popen_pipe` and `re` modules to simulate ffprobe output and regex compilation errors.

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        @param mock_popen_pipe {Mock} Patched ffprobe output.
        @param mock_re {Mock} Patched regular-expression module.
        '''

        mock_popen_pipe.return_value = 'codec_name=mp3\n'
        mock_re.error = re.error
        mock_re.compile.side_effect = re.error('invalid pattern')

        with self.assertRaisesRegex(re.error, 'invalid pattern'):
            metadata.get_media_info(TEST_MP3_CRUSH)


    def test_get_metadata_class(self):
        '''
        @brief Test getting metadata class of any audio file.

        @details The function should correctly identify the metadata class of the given audio file.

        @note The test fixtures must be valid audio files.<br>
        No artifacts are created, and the test case does not require test fixture isolation.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        test_fixtures = [TEST_FLAC_CREAM_BADGE, TEST_M4A_EAGLES, TEST_MP3_ABBA, TEST_WMA_CCR]

        for audio_file in test_fixtures:
            audio_file_obj = mutagen.File(audio_file)
            expected_class = audio_file_obj.__class__.__name__

            metadata_class = metadata.get_metadata_class(audio_file)

            self.assertEqual(metadata_class, expected_class)


    def test_get_mutagen_tags(self):
        '''
        @brief Test getting tags for any type of audio file.

        @details The function should correctly retrieve metadata tags for various audio file formats.

        @note The test fixtures must have valid metadata.<br>
        Expected tags counts are coupled to the specific test fixtures used.<br>
        No artifacts are created, and the test case does not require test fixture isolation.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        test_fixtures = [TEST_FLAC_CREAM_BADGE, TEST_M4A_EAGLES, TEST_MP3_ABBA, TEST_WMA_CCR]

        for audio_file in test_fixtures:
            tags = metadata.get_mutagen_tags(audio_file)

            tags_list = tags.values()

            if audio_file == TEST_M4A_EAGLES:
                self.assertTrue(len(tags_list) == 32)
            elif audio_file == TEST_MP3_ABBA:
                self.assertTrue(len(tags_list) == 9)
            elif audio_file == TEST_WMA_CCR:
                self.assertTrue(len(tags_list) == 30)
            elif audio_file == TEST_FLAC_CREAM_BADGE:
                self.assertTrue(len(tags_list) == 22)


    def test_get_mutagen_tags_wo_metadata(self):
        '''
        @brief Test getting tags for any type of audio file that is without metadata.

        @details The audio file specified does not contain any metadata tags, so the function is expected to return None.

        @note The test fixtures must not have any metadata.<br>
        No artifacts are created, and the test case does not require test fixture isolation.

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        tags = None

        tags = metadata.get_mutagen_tags(TEST_MP3_NO_METADATA)

        self.assertIsNone(tags)


    def test_load_any_file(self):
        '''
        @brief Tests attempt to load an audio file with mutagen.

        @details The function should correctly load valid audio files using mutagen.

        @note The test fixtures must be valid audio files.<br>
        No artifacts are created, and the test case does not require test fixture isolation.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        test_fixtures = [TEST_FLAC_CREAM_BADGE, TEST_M4A_EAGLES, TEST_MP3_ABBA, TEST_WMA_CCR]

        for audio_file in test_fixtures:
            loaded_file = metadata.load_any_file(audio_file)
            file_type = type(loaded_file).__name__
            self.assertTrue(file_type in AUDIO_FILES)


    def test_load_any_file_invalid_content(self):
        '''
        @brief Tests attempt to load an audio file with mutagen.

        @details Verifies that an error is raised when attempting to load a file with invalid audio content.

        @note Test is coupled to expected Mutagen HeaderNotFound error message.<br>
        The fixture must have valid audio type and not contain valid audio data.<br>
        No artifacts are created, and the test case does not require test fixture isolation.

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        invalid_audio = TEST_MP3_NO_AUDIO
        loaded_file = None

        with self.assertRaises(HeaderNotFoundError):
            loaded_file = metadata.load_any_file(invalid_audio)

        self.assertIsNone(loaded_file)


    def test_map_m4a_tags(self):
        '''
        @brief Tests mapping native m4a tags to preferred id3 format.

        @details The function should correctly map all relevant m4a tags to their corresponding ID3 tags.

        @note Test case data is coupled to Eagles test fixture metadata.<br>
        Does not require copying a test fixture.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        m4a_mapped = {
            'TALB': 'Desperado',
            'TPE2': 'The Eagles',
            'TPE1': 'The Eagles',
            'TCOM': 'Don Henley/Glenn Frey',
            'TCOP': '1973 Asylum Records',
            'TPOS': '1/1',
            'TCON': 'Rock',
            'TPUB': 'Asylum Records',
            'TIT2': 'Desperado',
            'TRCK': '5/11',
            'TYER': '1973'
        }

        input_tags = metadata.get_mutagen_tags(TEST_M4A_EAGLES)
        id3_tags = metadata.map_mp4_tags(input_tags)

        self.assertDictEqual(id3_tags, m4a_mapped)


    def test_map_flac_tags(self):
        '''
        @brief Tests mapping Cream-Badge FLAC tags to preferred ID3 format.

        @details The function should correctly map all relevant FLAC tags to their corresponding ID3 tags.

        @note Test case data is coupled to Cream Badge test fixture metadata.<br>
        Does not require copying a test fixture.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        flac_mapped = {
            'TALB': 'Goodbye',
            'TPE2': 'Cream',
            'TPE1': 'Cream',
            'TCOM': 'Eric Clapton',
            'TCOP': 'PMEDIA',
            'TCON': 'Pop, Rock',
            'TPUB': 'PMEDIA',
            'TIT2': 'Badge',
            'TRCK': '4',
            'TYER': '1969',
            'TPOS': '1/1'
        }

        input_tags = metadata.get_mutagen_tags(TEST_FLAC_CREAM_BADGE)
        id3_tags = metadata.map_flac_tags(input_tags)

        self.assertDictEqual(id3_tags, flac_mapped)


    def test_map_mp3_tags(self):
        '''
        @brief Tests mapping native mp3 tags to preferred id3 format.

        @details The function should correctly map all relevant MP3 tags to their corresponding ID3 tags.

        @note Test case data is coupled to ABBA test fixture metadata.<br>
        Does not require copying a test fixture.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        mp3_mapped = {
            "TALB": "Waterloo",
            "TPE2": "ABBA",
            "TPE1": "ABBA",
            "TCOM": "Benny Andersson/Björn Ulvaeus/Stig Anderson",
            "TCON": "Pop",
            "TPUB": "Polydor",
            "TIT2": "Waterloo",
            "TRCK": "1",
            "TYER": "1963",
            "TPOS": "1/1"
        }

        input_tags = metadata.get_mutagen_tags(TEST_MP3_ABBA)
        id3_tags = metadata.map_mp3_tags(input_tags)

        self.assertDictEqual(id3_tags, mp3_mapped)


    def test_map_wma_tags(self):
        '''
        @brief Tests mapping native wma tags to preferred id3 format.

        @details The function should correctly map all relevant WMA tags to their corresponding ID3 tags.

        @note Test case data is coupled to CCR test fixture metadata.<br>
        Does not require copying a test fixture.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        wma_mapped = {
            'TALB': 'Chronicle, Vol. 1',
            'TPE2': 'Creedence Clearwater Revival',
            'TPE1': 'Creedence Clearwater Revival',
            'TCOM': 'John Fogerty',
            'TCON': 'Classic Rock',
            'TPUB': 'Fantasy',
            'TIT2': 'Fortunate Son',
            'TRCK': 9,
            'TYER': '1976',
            'TPOS': '1/1'
        }

        input_tags = metadata.get_mutagen_tags(TEST_WMA_CCR)
        id3_tags = metadata.map_asf_tags(input_tags)

        self.assertDictEqual(id3_tags, wma_mapped)
    # @}


if __name__ == "__main__":
    '''
    @brief Run the AudioMetadata test suite directly.

    @details Collects test methods, adds them to a suite, and executes the suite with a text runner.

    @note This test module can be run directly with `python tests/test_models_audio_metadata.py`.

    @test Execution of the test suite.
    '''

    methods = get_method_names(TestAudioMetadata)

    suite = unittest.TestSuite()
    for name in methods:
        suite.addTest(TestAudioMetadata(name))

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)
