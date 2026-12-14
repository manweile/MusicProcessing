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
import csv                                                  # for reading CSV files
import gc                                                   # for releasing transient metadata objects
import os                                                   # for operating-system path operations
import re                                                   # for regular expression matching
import shutil                                               # for test-fixture copying and removal
import stat                                                 # for modifying file permissions
import tempfile                                             # for temporary directory structures
import unittest                                             # for unit testing framework
from json import JSONDecodeError                            # for handling JSON decode errors
from pathlib import Path                                    # for object-oriented filesystem paths
from subprocess import CompletedProcess                     # for handling completed subprocesses
from subprocess import run                                  # for independently querying ffprobe
from unittest import TestCase                               # for creating test cases
from unittest.mock import Mock                              # for mock test doubles
from unittest.mock import patch                             # for patching objects in tests

# Third Party Modules
import mutagen                                              # for handling various audio metadata formats
from mutagen._util import MutagenError                      # for handling mutagen-specific errors

# Local Module Methods
from src.cli import progress
from tests.support import get_method_names                  # for direct test-suite construction
from tests.support import FakeProgress                      # recording progress reporter

# Local Module Constants
from src.core.constants import AUDIO_FILES                  # directory containing audio files
from src.core.constants import CSV_DIR                      # directory containing CSV files
from src.core.constants import CSV_EXT                      # file extension for CSV files
from src.core.constants import FLAC_EXT                     # file extension for FLAC audio files
from src.core.constants import FOLDER_ART                   # directory containing folder art images
from src.core.constants import M3U_EXT                      # file extension for M3U playlist files
from src.core.constants import MP3_EXT                      # file extension for MP3 audio files
from src.core.constants import MUSIC_TLD                    # top level directory for music files
from src.core.constants import PLAYLIST_EXTS                # supported playlist file extensions
from src.core.constants import RESULT_DIR                   # directory for storing test results
from src.core.constants import RESULT_EXT                   # file extension for result files
from src.core.constants import UTF8                         # utf-8 encoding constant

from src.core.paths import GENERATED_PATH                   # path to generated files

from tests import TEST_FLAC_CREAM_BADGE                     # test data for FLAC Cream badge
from tests import TEST_FLAC_CREAM_POLITICIAN                # test data for FLAC Cream audio file
from tests import TEST_FLAC_MYLES                           # test data for FLAC Myles audio file
from tests import TEST_M3U                                  # test data for M3U playlist
from tests import TEST_M4A_ADELE                            # test data for M4A Adele audio file
from tests import TEST_M4A_DAVIS                            # test data for M4A Davis audio f
from tests import TEST_M4A_EAGLES                           # test data for M4A Eagles audio file
from tests import TEST_MP3_10CC                             # test data for MP3 10CC audio f
from tests import TEST_MP3_ABBA                             # test data for MP3 ABBA audio file
from tests import TEST_MP3_CRUSH                            # test data for MP3 Crush audio file
from tests import TEST_MP3_DIAMOND_RIO                      # test data for Diamond Rio audio file
from tests import TEST_MP3_GENESIS                          # test data for MP3 Genesis audio file
from tests import TEST_MP3_NO_TAG                           # test data for MP3 with no tag
from tests import TEST_MP3_NO_METADATA                      # test data for MP3 with no metadata
from tests import TESTS_PATH                                # path directory for tests
from tests import TEST_TEMP_ROOT                            # temporary root directory for tests
from tests import TEST_TEMP_PREPPED                         # temporary prepped directory for tests
from tests import TEST_TEMP_GENERATED                       # temporary generated directory for tests
from tests import TEST_TEMP_CONVERTED                       # temporary converted directory for tests
from tests import TESTS_TLD                                 # top level directory for tests
from tests import TEST_WAV_NONE                             # test data for WAV with no metadata
from tests import TEST_WMA_CCR                              # test data for WMA CCR audio file
from tests import TEST_WMA_JOHN                             # test data for WMA John audio file
from tests import TEST_WMA_STYX                             # test data for WMA Styx audio file

# Local Module Errors
from src.core.errors import MusicProcessingError            # custom error class for music processing exceptions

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

    # def _copy_all_fixtures(self, fixtures: list[str], target: str):
    #     '''
    #     @brief Copies an audio test fixture and its co-located folder art to the prepped temporary directory.

    #     @details Ensures that the fixture is available in the isolated test environment.<br>
    #     Folder structure creation is level agnostic, replicating the relative path from the test root directory.

    #     @note Fixtures must have co-located folder art.<br>
    #     Function is coupled to temporary folder structures established in setUp method of the test class.

    #     @param self {TestCliAudioConversion} The instance of the test class.
    #     @param fixtures {[str]} Path to the fixture files residing under test top-level directory.
    #     @param target {str} Path to the target directory where fixtures should be copied.
    #     '''

    #     for audio_file in fixtures:
    #         # determine the relative path of the audio file with respect to the test root directory
    #         relative_file_path = os.path.relpath(audio_file, TESTS_TLD)

    #         # don't need the filename, just the all the folder parts
    #         parts = relative_file_path.split(os.sep)[:-1]

    #         # create the target folders structure from the parts and copy audio with all metadata to it
    #         target_path = os.path.join(self.prepped, *parts)
    #         os.makedirs(target_path, exist_ok=True)
    #         target_file = os.path.join(target_path, os.path.basename(audio_file))
    #         shutil.copy2(audio_file, target_file)

    #         # copy the folder art into the target directory
    #         audio_cover = os.path.join(os.path.dirname(audio_file), FOLDER_ART)
    #         shutil.copy2(audio_cover, os.path.join(target_path, FOLDER_ART))


    # @classmethod
    # def setUpClass(cls):
    #     '''
    #     @brief Initialize data for test suite.

    #     @details Creates & cleanup a temporary root directory for test fixtures.<br>
    #     The temporary root only needs to be created once for the entire test suite.

    #     @param cls {TestAudioMetadata} Test class receiving shared fixtures.
    #     '''

    #     # the top level directory path where files will be created - D:\MusicProcessing\src\generated_files\Music
    #     cls.test_tld = os.path.join(GENERATED_PATH, MUSIC_TLD)
    #     # directory for text result files - D:\MusicProcessing\src\generated_files\Result
    #     cls.txt_dir = os.path.join(GENERATED_PATH, RESULT_DIR)
    #     cls.genre_report = os.path.join(cls.txt_dir, "update_genres" + RESULT_EXT)

    #     # Conversion & Metadata Walk Tests Setup
    #     # The conversion tests are DESTRUCTIVE, therefore need exact copies of the original files
    #     # The audio files will change type during conversion, and the art files will be consumed in the process

    #     # directory for conversion & get metadata "walk" type tests: D:\MusicProcessing\tests\ConvertedMusic
    #     cls.converted = os.path.join(TESTS_PATH, "ConvertedMusic")

    #     # For conversion test that only needs a single mp3 file
    #     cls.mp3_result = os.path.join(cls.test_tld, "Abba", "Waterloo", "ABBA-Waterloo.mp3")

    #     # audio filenames for conversion tests assertions, no point in duplicating the single mp3 path creation logic
    #     cream_path = os.path.join(cls.test_tld, "Cream", "Goodbye", "Cream-Badge.mp3")
    #     eagles_path = os.path.join(cls.test_tld, "The Eagles", "Desperado", "The Eagles-Desperado.mp3")
    #     ccr_path = os.path.join(cls.test_tld, "Creedence Clearwater Revival", "Chronicle, Vol. 1", "Creedence Clearwater Revival-Fortunate Son.mp3")
    #     cls.converted_results = [cream_path, eagles_path, cls.mp3_result, ccr_path]

    #     # audio filenames for tag walk tests assertions
    #     # not in a sequence, different tag walk tests have differing results dependent on the tag retrieval method (Mutagen vs ffprobe)
    #     cls.mp3_line = os.path.join(cls.converted, "Abba", "Waterloo", "ABBA-Waterloo.mp3")
    #     cls.wma_line = os.path.join(cls.converted, "Creedence Clearwater Revival", "Chronicle, Vol. 1",
    #                                 "Creedence Clearwater Revival-Fortunate Son.wma")
    #     cls.m4a_line = os.path.join(cls.converted, "The Eagles", "Desperado", "The Eagles-Desperado.m4a")
    #     cls.flac_line = os.path.join(cls.converted, "Cream", "Goodbye", "Cream-Badge.flac")

    #     # copy input files to converted directory
    #     # these files will be used for tests that walk directories - converting audio files and getting metadata information
    #     # for the audio file conversion tests, also have to copy the folder art and include it in the converted directory
    #     cls.converted_file_paths = [TEST_FLAC_CREAM_BADGE, TEST_M4A_EAGLES, TEST_MP3_ABBA, TEST_WMA_CCR]
    #     for src_converted in cls.converted_file_paths:
    #         # get the audio file name w/o path
    #         # eg from D:\MusicProcessing\tests\Music\The Eagles\Desperado\The Eagles-Desperado.m4a -> The Eagles-Desperado.m4a
    #         file_name = os.path.basename(src_converted)

    #         # get audio file parent path parts
    #         # D:\MusicProcessing\tests\Music\The Eagles\Desperado > D:\, MusicProcessing, tests, Music, The Eagles, Desperado
    #         file_path = Path(src_converted)
    #         file_parent = file_path.parent
    #         path_parts = file_parent.parts

    #         # build up the artist & album path, from last 2 elements of file parent path parts
    #         # The Eagles, Desperado -> The Eagles\Desperado
    #         full_len = len(path_parts)
    #         artist_len = full_len - 2
    #         artist_album = ""
    #         for i in range(artist_len, full_len):
    #             artist_album = os.path.join(artist_album, path_parts[i])

    #         # create the destination directory, create the destination path for the audio file, and copy the file
    #         # D:\MusicProcessing\tests\ConvertedMusic\The Eagles\Desperado\
    #         # D:\MusicProcessing\tests\ConvertedMusic\The Eagles\Desperado\The Eagles-Desperado.m4a
    #         dest_dir = os.path.join(cls.converted, artist_album)
    #         os.makedirs(dest_dir, exist_ok=True)
    #         dest_path = os.path.join(dest_dir, file_name)
    #         shutil.copy(src_converted, dest_path)

    #         # create source and destination Folder.jpg paths for audio file and copy
    #         # eg D:\MusicProcessing\tests\Music\The Eagles\Desperado\Folder.jpg
    #         # eg D:\MusicProcessing\tests\ConvertedMusic\The Eagles\Desperado\Folder.jpg
    #         src_jpg = os.path.join(TESTS_TLD, artist_album, FOLDER_ART)
    #         if os.path.exists(src_jpg):
    #             dest_jpg = os.path.join(dest_dir, FOLDER_ART)
    #             shutil.copy(src_jpg, dest_jpg)

    #     # Create Album Sub-Directory Tests Setup
    #     # Creating album sub-directories would pollute the test fixture Music directory, so we use a separate directory for these tests
    #     # We only have to create the artist directories, the album sub-directories will be created by the tests themselves

    #     cls.prepped = os.path.join(TESTS_PATH, "PreppedMusic")

    #     # expected results for create album test assertions
    #     eagles_album_path = os.path.join(cls.prepped, "The Eagles", "Desperado")
    #     abba_album_path = os.path.join(cls.prepped, "Abba", "Waterloo")
    #     ccr_album_path = os.path.join(cls.prepped, "Creedence Clearwater Revival", "Chronicle, Vol. 1")
    #     genesis_album_path = os.path.join(cls.prepped, "Genesis", "In Too Deep - I'd Rather Be You")
    #     cls.prepped_results = [eagles_album_path, abba_album_path, ccr_album_path, genesis_album_path]

    #     # copy input files to prepped directory
    #     # these files will be used for tests that use album metadata to create album sub-directories
    #     cls.prepped_src_file_paths = [TEST_M4A_EAGLES, TEST_MP3_ABBA, TEST_MP3_GENESIS, TEST_MP3_NO_METADATA, TEST_WMA_CCR]
    #     for src_prepped in cls.prepped_src_file_paths:
    #         # get audio file name w/o path:
    #         # D:\MusicProcessing\tests\Music\The Eagles\Desperado\The Eagles-Desperado.m4a > The Eagles-Desperado.m4a
    #         file_name = os.path.basename(src_prepped)

    #         # get audio file parent path parts
    #         # D:\MusicProcessing\tests\Music\The Eagles\Desperado > D:\, MusicProcessing, tests, Music, The Eagles, Desperado
    #         file_path = Path(src_prepped)
    #         file_parent = file_path.parent
    #         # don't want album, tests will create those, so trim parts list:
    #         # D:\, MusicProcessing, tests, Music, The Eagles
    #         path_parts = file_parent.parts[:-1]

    #         # build up the artist path, from last element of file parent path parts
    #         # The Eagles -> The Eagles
    #         full_len = len(path_parts)
    #         artist_len = full_len - 1
    #         artist = ""
    #         for i in range(artist_len, full_len):
    #             artist = os.path.join(artist, path_parts[i])

    #         # create the destination directory, create the destination path for the audio file, and copy the file
    #         # D:\MusicProcessing\tests\PreppedMusic\The Eagles
    #         # D:\MusicProcessing\tests\PreppedMusic\The Eagles\The Eagles-Desperado.m4a
    #         dest_dir = os.path.join(cls.prepped, artist)
    #         os.makedirs(dest_dir, exist_ok=True)
    #         dest_path = os.path.join(dest_dir, file_name)
    #         shutil.copy(src_prepped, dest_path)

    #     # Artist Genre Update Tests Setup
    #     # Genre tests modify the genre metadata of the audio files, so we need a separate directory to avoid affecting the original files
    #     # Easier than restoring the files after each test, or analyzing test interactions for conflicts and curating the test interactions
    #     # Genre tests also modify the genre csv file, so we need to work on a copy of it as well

    #     # Directory for artist genre update tests: D:\MusicProcessing\tests\GenreMusic
    #     cls.genre = os.path.join(TESTS_PATH, "GenreMusic")

    #     # Dictionary mapping test case names to their corresponding file paths within the genre test directory
    #     empty_mp3_path = os.path.join(cls.genre, "38 Special", "Teachers", "38 Special-Teacher Teacher.mp3")
    #     missing_mp3_path = os.path.join(
    #         cls.genre, "Bear McCreary", "Battlestar Galactica", "Bear McCreary - BSG Gayatri Mantra Theme Song.mp3"
    #     )
    #     multi_flac_path = os.path.join(cls.genre, "Cream", "Goodbye", "Cream-Badge.flac")
    #     recursive_flac_path = os.path.join(cls.genre, "Cream", "Goodbye", "02. Politician.flac")
    #     single_m4a_path = os.path.join(cls.genre, "The Eagles", "Desperado", "The Eagles-Desperado.m4a")
    #     single_wma_path = os.path.join(
    #         cls.genre, "Creedence Clearwater Revival", "Chronicle, Vol. 1", "Creedence Clearwater Revival-Fortunate Son.wma"
    #     )
    #     unmatched_mp3_path = os.path.join(cls.genre, "Daughtry", "Leave This Town", "Daughtry-No Surprise.mp3")
    #     cls.genre_files = {
    #         "empty_mp3": empty_mp3_path,
    #         "missing_mp3": missing_mp3_path,
    #         "multi_flac": multi_flac_path,
    #         "recursive_flac": recursive_flac_path,
    #         "single_m4a": single_m4a_path,
    #         "single_wma": single_wma_path,
    #         "unmatched_mp3": unmatched_mp3_path
    #     }

    #     # copy input files to genre directory
    #     # these files will be used for tests that update genre metadata from a CSV file
    #     teachers_path = os.path.join(TESTS_TLD, "38 Special", "Teachers", "38 Special-Teacher Teacher.mp3")
    #     battlestar_path = os.path.join(TESTS_TLD, "Bear McCreary", "Battlestar Galactica", "Bear McCreary - BSG Gayatri Mantra Theme Song.mp3")
    #     daughtry_path = os.path.join(TESTS_TLD, "Daughtry", "Leave This Town", "Daughtry-No Surprise.mp3")
    #     cls.genre_source_file_paths = [
    #         teachers_path,
    #         battlestar_path,
    #         TEST_FLAC_CREAM_POLITICIAN,
    #         TEST_FLAC_CREAM_BADGE,
    #         TEST_M4A_EAGLES,
    #         daughtry_path,
    #         TEST_WMA_CCR
    #     ]

    #     # Copy each source file to the genre test directory, preserving the artist/album subdirectory structure
    #     for src_genre in cls.genre_source_file_paths:
    #         # get audio filename w/o path
    #         file_name = os.path.basename(src_genre)

    #         # get audio file parent path parts
    #         file_parent = Path(src_genre).parent
    #         path_parts = file_parent.parts

    #         # build up the artist & album path, from last 2 elements of file parent path parts
    #         full_len = len(path_parts)
    #         artist_len = full_len - 2
    #         artist_album = ""
    #         for i in range(artist_len, full_len):
    #             artist_album = os.path.join(artist_album, path_parts[i])

    #         # create the destination directory, create the destination path for the audio file, and copy the file
    #         dest_dir = os.path.join(cls.genre, artist_album)
    #         os.makedirs(dest_dir, exist_ok=True)
    #         dest_path = os.path.join(dest_dir, file_name)
    #         os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    #         shutil.copy(src_genre, dest_path)

    #     # copy the CSV file for genre update tests
    #     cls.genre_csv = os.path.join(cls.genre, "artist_genre_test.csv")
    #     test_csv_path = os.path.join(TESTS_PATH, "artist_genre_test.csv")
    #     shutil.copy(test_csv_path, cls.genre_csv)

    #     # only need to create temp source folder once and add it to post cleanup
    #     cls.temp_dir = tempfile.TemporaryDirectory(prefix=TEST_TEMP_ROOT)
    #     cls.addClassCleanup(cls.temp_dir.cleanup)


    # def setUp(self):
    #     '''
    #     @brief Sets up the test environment for each test method.

    #     @details Create & cleanup a temporary top level directory for test fixtures.<br>
    #     Individual test cases will create and use subdirectories within this temporary tld to isolate their artifacts.

    #     @note Not all test cases actually need the prepped, converted, & outputs directories.<br>
    #     It's just easier to do it for all test cases, the execution hit for test cases not requiring is minimal.

    #     @param self {TestAudioMetadata} Test instance receiving the setup environment.
    #     '''

    #     # create temp prepped folder for source files and ensure cleanup after the test cases
    #     self.prepped = os.path.join(self.temp_dir.name, TEST_TEMP_PREPPED)
    #     os.makedirs(self.prepped, exist_ok=True)
    #     self.addCleanup(shutil.rmtree, self.prepped, ignore_errors=True)

    #     # create optional target folder for converted files and ensure cleanup after the test cases
    #     self.target = os.path.join(self.temp_dir.name, TEST_TEMP_CONVERTED)
    #     os.makedirs(self.target, exist_ok=True)
    #     self.addCleanup(shutil.rmtree, self.target, ignore_errors=True)

    #     # @todo mvc-refactoring will eventually change generated_files

    #     # create temp default output location; cleanup will handle directory itself & all subdirectories within it
    #     self.generated_files = os.path.join(self.temp_dir.name, TEST_TEMP_GENERATED)
    #     os.makedirs(self.generated_files, exist_ok=True)
    #     self.addCleanup(shutil.rmtree, self.generated_files, ignore_errors=True)

    #     # create default output music location where converted audio will be stored
    #     self.music_dir = os.path.join(self.generated_files, MUSIC_TLD)
    #     os.makedirs(self.music_dir, exist_ok=True)

    #     # create default output result location where csv reports will be stored
    #     self.csv_files_dir = os.path.join(self.generated_files, CSV_DIR)
    #     os.makedirs(self.csv_files_dir, exist_ok=True)

    #     # create default output result location where text reports will be stored
    #     self.result_files_dir = os.path.join(self.generated_files, RESULT_DIR)
    #     os.makedirs(self.result_files_dir, exist_ok=True)

    #     # @todo mvc-refactoring will eventually change GENERATED_PATH

    #     # patch the GENERATED_PATH constant to point to the temporary generated directory
    #     # mock requires imported names must be patched where used, not where defined
    #     generated_path_patcher = patch("src.models.dir_processing.directory_processing.GENERATED_PATH", self.generated_files)
    #     generated_path_patcher.start()
    #     self.addCleanup(generated_path_patcher.stop)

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

        has_art = metadata.has_art_tag(TEST_MP3_NO_TAG)
        self.assertFalse(has_art)
    # @}

    ## @name Internal Helper Methods
    # @{
    def test_get_ffprobe_tags(self):
        '''
        @brief Tests getting media tags.

        @details The function should correctly retrieve all metadata tags from the specified audio file.

        @note The test fixtures must have valid metadata.<br>
        Expected tags counts are coupled to the specific test fixtures used.<br>
        No artifacts are created, and the test case does not require test fixture isolation.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # no matter the os/environment, inner dict TAG is always same
        tag_dict = {
            'title': 'Live', 'artist': 'Crush', 'track': '1/12', 'album': 'Here', 'disc': '1/1', 'genre': 'Pop', 'TMED': 'CD', 'TORY': '2002',
            'MusicBrainz Release Track Id': '2475137d-6745-3951-a361-d4c29798f5d1', 'album_artist': 'Crush', 'TSO2': 'Crush', 'artist-sort': 'Crush',
            'composer': 'Paul Lamb', 'SCRIPT': 'Latn', 'publisher': 'Sonic Records', 'ARTISTS': 'Crush', 'ASIN': 'B000065PP6', 'originalyear': '2002',
            'BARCODE': '627915092229', 'CATALOGNUMBER': '2 50922', 'MusicBrainz Album Type': 'album', 'MusicBrainz Album Status': 'official',
            'MusicBrainz Album Release Country': 'CA', 'Acoustid Id': '4fdf7757-ba58-4a4b-a1df-1ad4d102a474',
            'MusicBrainz Album Id': '18f635aa-dc20-4fbf-a3f3-d63de3bd0fb6', 'MusicBrainz Artist Id': '6d5088d8-e756-47c4-84ae-bc675dee004f',
            'MusicBrainz Album Artist Id': '6d5088d8-e756-47c4-84ae-bc675dee004f',
            'MusicBrainz Release Group Id': 'a7927f70-2431-3a58-b7ae-48576808cec1', 'date': '2002'
        }

        media_tags = metadata.get_ffprobe_tags(TEST_MP3_CRUSH)

        self.assertDictEqual(media_tags, tag_dict)


    @patch('src.models.audio_info.audio_metadata.SubprocessUtilities.subprocess_run')
    def test_get_ffprobe_tags_json_error(self, mock_subprocess_run):
        '''
        @brief Test media-tag parsing with invalid JSON output.

        @details Verifies invalid mocked ffprobe JSON raises a JSON decode error.<br>

        @note The test fixtures must have valid metadata.<br>
        Expected tags counts are coupled to the specific test fixtures used.<br>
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

        # @todo add a direct ffprobe call to get expected results for comparison; refer to test_get_media_info

        '''
        PS D:/MusicProcessing/tests/Music/NoMetadata/Here> ffprobe -v error -show_format -show_streams "./No_tag_Crush-Live.mp3"
        [STREAM]
        index=0
        codec_name=mp3
        codec_long_name=MP3 (MPEG audio layer 3)
        profile=unknown
        codec_type=audio
        codec_tag_string=[0][0][0][0]
        codec_tag=0x0000
        sample_fmt=fltp
        sample_rate=44100
        channels=2
        channel_layout=stereo
        bits_per_sample=0
        initial_padding=0
        id=N/A
        r_frame_rate=0/0
        avg_frame_rate=0/0
        time_base=1/14112000
        start_pts=169280
        start_time=0.011995
        duration_ts=3470376960
        duration=245.916735
        bit_rate=128000
        max_bit_rate=N/A
        bits_per_raw_sample=N/A
        nb_frames=N/A
        nb_read_frames=N/A
        nb_read_packets=N/A
        DISPOSITION:default=0
        DISPOSITION:dub=0
        DISPOSITION:original=0
        DISPOSITION:comment=0
        DISPOSITION:lyrics=0
        DISPOSITION:karaoke=0
        DISPOSITION:forced=0
        DISPOSITION:hearing_impaired=0
        DISPOSITION:visual_impaired=0
        DISPOSITION:clean_effects=0
        DISPOSITION:attached_pic=0
        DISPOSITION:timed_thumbnails=0
        DISPOSITION:non_diegetic=0
        DISPOSITION:captions=0
        DISPOSITION:descriptions=0
        DISPOSITION:metadata=0
        DISPOSITION:dependent=0
        DISPOSITION:still_image=0
        DISPOSITION:multilayer=0
        TAG:encoder=Lavf
        [/STREAM]
        [FORMAT]
        filename=./No_tag_Crush-Live.mp3
        nb_streams=1
        nb_programs=0
        nb_stream_groups=0
        format_name=mp3
        format_long_name=MP2/3 (MPEG audio layer 2/3)
        start_time=0.011995
        duration=245.916735
        size=3934986
        bit_rate=128010
        probe_score=51
        [/FORMAT]
        '''

        results_dict = metadata.get_media_info(TEST_MP3_NO_METADATA)

        self.assertEqual(TEST_MP3_NO_METADATA, results_dict['filename'])
        self.assertEqual('mp3', results_dict['format_name'])
        self.assertEqual('mp3', results_dict['codec_name'])
        self.assertEqual('audio', results_dict['codec_type'])
        self.assertEqual('1', results_dict['nb_streams'])
        self.assertEqual('0', results_dict['DISPOSITION']['attached_pic'])

        tags = results_dict.get('TAG', {})
        for tag in ('title', 'artist', 'album'):
            with self.subTest(tag=tag):
                self.assertNotIn(tag, tags)


    def test_get_media_info_invalid_content(self):
        '''
        @brief Tests media-info retrieval for a file with invalid audio content.

        @details Verifies that an ffprobe failure is propagated for a file with an MP3 extension.

        @note Test is coupled to expected ffprobe error message.<br>
        The fixture must have valid audio type and contain invalid audio data.<br>
        No artifacts are created, and the test case does not require test fixture isolation.

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # @todo add to TESTS_MP3_NO_AUDIO to tests/__init__.py; create tests/Music/NoAudio/Here/ and move tests/No_audio_Crush-Live.mp3 to there
        invalid_audio = os.path.join(TESTS_PATH, 'No_audio_Crush-Live.mp3')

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


    # @odo add test get_metadata_class with valid audio file extension but no metadata ie use TEST_MP3_NO_METADATA


    # @odo add test get_metadata_class with valid audio file extension but invalid content ie use TESTS_MP3_NO_AUDIO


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

        tags = metadata.get_mutagen_tags(TEST_MP3_NO_TAG)

        self.assertIsNone(tags)


    # @odo add test get_mutagen_tags with valid audio file extension but invalid content ie use TESTS_MP3_NO_AUDIO


    def test_load_any_file(self):
        '''
        @brief Tests attempt to load an audio file with mutagen.

        @details The function should correctly load valid audio files using mutagen.

        @note ipsum lorem

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        test_fixtures = [TEST_FLAC_CREAM_BADGE, TEST_M4A_EAGLES, TEST_MP3_ABBA, TEST_WMA_CCR]

        for audio_file in test_fixtures:
            loaded_file = metadata.load_any_file(audio_file)
            file_type = type(loaded_file).__name__
            self.assertTrue(file_type in AUDIO_FILES)


    # @odo add test load_any_file with valid audio file extension but no metadata ie use TESTS_MP3_NO_AUDIO


    # @odo add test load_any_file with valid audio file extension but invalid content ie use TESTS_MP3_NO_AUDIO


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

        @note Test case data is coupled to ABBAtest fixture metadata.<br>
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
