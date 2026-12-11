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

    @details Verifies AudioMetadata model helper functions behavior.<br>
    CLI and GUI interactions are tested separately in their respective test suites.
    '''

    def _copy_all_fixtures(self, fixtures: list[str], target: str):
        '''
        @brief Copies an audio test fixture and its co-located folder art to the prepped temporary directory.

        @details Ensures that the fixture is available in the isolated test environment.<br>
        Folder structure creation is level agnostic, replicating the relative path from the test root directory.

        @note Fixtures must have co-located folder art.<br>
        Function is coupled to temporary folder structures established in setUp method of the test class.

        @param self {TestCliAudioConversion} The instance of the test class.
        @param fixtures {[str]} Path to the fixture files residing under test top-level directory.
        @param target {str} Path to the target directory where fixtures should be copied.
        '''

        for audio_file in fixtures:
            # determine the relative path of the audio file with respect to the test root directory
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)

            # don't need the filename, just the all the folder parts
            parts = relative_file_path.split(os.sep)[:-1]

            # create the target folders structure from the parts and copy audio with all metadata to it
            target_path = os.path.join(self.prepped, *parts)
            os.makedirs(target_path, exist_ok=True)
            target_file = os.path.join(target_path, os.path.basename(audio_file))
            shutil.copy2(audio_file, target_file)

            # copy the folder art into the target directory
            audio_cover = os.path.join(os.path.dirname(audio_file), FOLDER_ART)
            shutil.copy2(audio_cover, os.path.join(target_path, FOLDER_ART))


    @classmethod
    def setUpClass(cls):
        '''
        @brief Initialize data for test suite.

        @details Creates & cleanup a temporary root directory for test fixtures.<br>
        The temporary root only needs to be created once for the entire test suite.

        @param cls {TestAudioMetadata} Test class receiving shared fixtures.
        '''

        # the top level directory path where files will be created - D:\MusicProcessing\src\generated_files\Music
        cls.test_tld = os.path.join(GENERATED_PATH, MUSIC_TLD)
        # directory for text result files - D:\MusicProcessing\src\generated_files\Result
        cls.txt_dir = os.path.join(GENERATED_PATH, RESULT_DIR)
        cls.genre_report = os.path.join(cls.txt_dir, "update_genres" + RESULT_EXT)

        # Conversion & Metadata Walk Tests Setup
        # The conversion tests are DESTRUCTIVE, therefore need exact copies of the original files
        # The audio files will change type during conversion, and the art files will be consumed in the process

        # directory for conversion & get metadata "walk" type tests: D:\MusicProcessing\tests\ConvertedMusic
        cls.converted = os.path.join(TESTS_PATH, "ConvertedMusic")

        # For conversion test that only needs a single mp3 file
        cls.mp3_result = os.path.join(cls.test_tld, "Abba", "Waterloo", "ABBA-Waterloo.mp3")

        # audio filenames for conversion tests assertions, no point in duplicating the single mp3 path creation logic
        cream_path = os.path.join(cls.test_tld, "Cream", "Goodbye", "Cream-Badge.mp3")
        eagles_path = os.path.join(cls.test_tld, "The Eagles", "Desperado", "The Eagles-Desperado.mp3")
        ccr_path = os.path.join(cls.test_tld, "Creedence Clearwater Revival", "Chronicle, Vol. 1", "Creedence Clearwater Revival-Fortunate Son.mp3")
        cls.converted_results = [cream_path, eagles_path, cls.mp3_result, ccr_path]

        # audio filenames for tag walk tests assertions
        # not in a sequence, different tag walk tests have differing results dependent on the tag retrieval method (Mutagen vs ffprobe)
        cls.mp3_line = os.path.join(cls.converted, "Abba", "Waterloo", "ABBA-Waterloo.mp3")
        cls.wma_line = os.path.join(cls.converted, "Creedence Clearwater Revival", "Chronicle, Vol. 1",
                                    "Creedence Clearwater Revival-Fortunate Son.wma")
        cls.m4a_line = os.path.join(cls.converted, "The Eagles", "Desperado", "The Eagles-Desperado.m4a")
        cls.flac_line = os.path.join(cls.converted, "Cream", "Goodbye", "Cream-Badge.flac")

        # copy input files to converted directory
        # these files will be used for tests that walk directories - converting audio files and getting metadata information
        # for the audio file conversion tests, also have to copy the folder art and include it in the converted directory
        cls.converted_file_paths = [TEST_FLAC_CREAM_BADGE, TEST_M4A_EAGLES, TEST_MP3_ABBA, TEST_WMA_CCR]
        for src_converted in cls.converted_file_paths:
            # get the audio file name w/o path
            # eg from D:\MusicProcessing\tests\Music\The Eagles\Desperado\The Eagles-Desperado.m4a -> The Eagles-Desperado.m4a
            file_name = os.path.basename(src_converted)

            # get audio file parent path parts
            # D:\MusicProcessing\tests\Music\The Eagles\Desperado > D:\, MusicProcessing, tests, Music, The Eagles, Desperado
            file_path = Path(src_converted)
            file_parent = file_path.parent
            path_parts = file_parent.parts

            # build up the artist & album path, from last 2 elements of file parent path parts
            # The Eagles, Desperado -> The Eagles\Desperado
            full_len = len(path_parts)
            artist_len = full_len - 2
            artist_album = ""
            for i in range(artist_len, full_len):
                artist_album = os.path.join(artist_album, path_parts[i])

            # create the destination directory, create the destination path for the audio file, and copy the file
            # D:\MusicProcessing\tests\ConvertedMusic\The Eagles\Desperado\
            # D:\MusicProcessing\tests\ConvertedMusic\The Eagles\Desperado\The Eagles-Desperado.m4a
            dest_dir = os.path.join(cls.converted, artist_album)
            os.makedirs(dest_dir, exist_ok=True)
            dest_path = os.path.join(dest_dir, file_name)
            shutil.copy(src_converted, dest_path)

            # create source and destination Folder.jpg paths for audio file and copy
            # eg D:\MusicProcessing\tests\Music\The Eagles\Desperado\Folder.jpg
            # eg D:\MusicProcessing\tests\ConvertedMusic\The Eagles\Desperado\Folder.jpg
            src_jpg = os.path.join(TESTS_TLD, artist_album, FOLDER_ART)
            if os.path.exists(src_jpg):
                dest_jpg = os.path.join(dest_dir, FOLDER_ART)
                shutil.copy(src_jpg, dest_jpg)

        # Create Album Sub-Directory Tests Setup
        # Creating album sub-directories would pollute the test fixture Music directory, so we use a separate directory for these tests
        # We only have to create the artist directories, the album sub-directories will be created by the tests themselves

        cls.prepped = os.path.join(TESTS_PATH, "PreppedMusic")

        # expected results for create album test assertions
        eagles_album_path = os.path.join(cls.prepped, "The Eagles", "Desperado")
        abba_album_path = os.path.join(cls.prepped, "Abba", "Waterloo")
        ccr_album_path = os.path.join(cls.prepped, "Creedence Clearwater Revival", "Chronicle, Vol. 1")
        genesis_album_path = os.path.join(cls.prepped, "Genesis", "In Too Deep - I'd Rather Be You")
        cls.prepped_results = [eagles_album_path, abba_album_path, ccr_album_path, genesis_album_path]

        # copy input files to prepped directory
        # these files will be used for tests that use album metadata to create album sub-directories
        cls.prepped_src_file_paths = [TEST_M4A_EAGLES, TEST_MP3_ABBA, TEST_MP3_GENESIS, TEST_MP3_NO_METADATA, TEST_WMA_CCR]
        for src_prepped in cls.prepped_src_file_paths:
            # get audio file name w/o path:
            # D:\MusicProcessing\tests\Music\The Eagles\Desperado\The Eagles-Desperado.m4a > The Eagles-Desperado.m4a
            file_name = os.path.basename(src_prepped)

            # get audio file parent path parts
            # D:\MusicProcessing\tests\Music\The Eagles\Desperado > D:\, MusicProcessing, tests, Music, The Eagles, Desperado
            file_path = Path(src_prepped)
            file_parent = file_path.parent
            # don't want album, tests will create those, so trim parts list:
            # D:\, MusicProcessing, tests, Music, The Eagles
            path_parts = file_parent.parts[:-1]

            # build up the artist path, from last element of file parent path parts
            # The Eagles -> The Eagles
            full_len = len(path_parts)
            artist_len = full_len - 1
            artist = ""
            for i in range(artist_len, full_len):
                artist = os.path.join(artist, path_parts[i])

            # create the destination directory, create the destination path for the audio file, and copy the file
            # D:\MusicProcessing\tests\PreppedMusic\The Eagles
            # D:\MusicProcessing\tests\PreppedMusic\The Eagles\The Eagles-Desperado.m4a
            dest_dir = os.path.join(cls.prepped, artist)
            os.makedirs(dest_dir, exist_ok=True)
            dest_path = os.path.join(dest_dir, file_name)
            shutil.copy(src_prepped, dest_path)

        # Artist Genre Update Tests Setup
        # Genre tests modify the genre metadata of the audio files, so we need a separate directory to avoid affecting the original files
        # Easier than restoring the files after each test, or analyzing test interactions for conflicts and curating the test interactions
        # Genre tests also modify the genre csv file, so we need to work on a copy of it as well

        # Directory for artist genre update tests: D:\MusicProcessing\tests\GenreMusic
        cls.genre = os.path.join(TESTS_PATH, "GenreMusic")

        # Dictionary mapping test case names to their corresponding file paths within the genre test directory
        empty_mp3_path = os.path.join(cls.genre, "38 Special", "Teachers", "38 Special-Teacher Teacher.mp3")
        missing_mp3_path = os.path.join(
            cls.genre, "Bear McCreary", "Battlestar Galactica", "Bear McCreary - BSG Gayatri Mantra Theme Song.mp3"
        )
        multi_flac_path = os.path.join(cls.genre, "Cream", "Goodbye", "Cream-Badge.flac")
        recursive_flac_path = os.path.join(cls.genre, "Cream", "Goodbye", "02. Politician.flac")
        single_m4a_path = os.path.join(cls.genre, "The Eagles", "Desperado", "The Eagles-Desperado.m4a")
        single_wma_path = os.path.join(
            cls.genre, "Creedence Clearwater Revival", "Chronicle, Vol. 1", "Creedence Clearwater Revival-Fortunate Son.wma"
        )
        unmatched_mp3_path = os.path.join(cls.genre, "Daughtry", "Leave This Town", "Daughtry-No Surprise.mp3")
        cls.genre_files = {
            "empty_mp3": empty_mp3_path,
            "missing_mp3": missing_mp3_path,
            "multi_flac": multi_flac_path,
            "recursive_flac": recursive_flac_path,
            "single_m4a": single_m4a_path,
            "single_wma": single_wma_path,
            "unmatched_mp3": unmatched_mp3_path
        }

        # copy input files to genre directory
        # these files will be used for tests that update genre metadata from a CSV file
        teachers_path = os.path.join(TESTS_TLD, "38 Special", "Teachers", "38 Special-Teacher Teacher.mp3")
        battlestar_path = os.path.join(TESTS_TLD, "Bear McCreary", "Battlestar Galactica", "Bear McCreary - BSG Gayatri Mantra Theme Song.mp3")
        daughtry_path = os.path.join(TESTS_TLD, "Daughtry", "Leave This Town", "Daughtry-No Surprise.mp3")
        cls.genre_source_file_paths = [
            teachers_path,
            battlestar_path,
            TEST_FLAC_CREAM_POLITICIAN,
            TEST_FLAC_CREAM_BADGE,
            TEST_M4A_EAGLES,
            daughtry_path,
            TEST_WMA_CCR
        ]

        # Copy each source file to the genre test directory, preserving the artist/album subdirectory structure
        for src_genre in cls.genre_source_file_paths:
            # get audio filename w/o path
            file_name = os.path.basename(src_genre)

            # get audio file parent path parts
            file_parent = Path(src_genre).parent
            path_parts = file_parent.parts

            # build up the artist & album path, from last 2 elements of file parent path parts
            full_len = len(path_parts)
            artist_len = full_len - 2
            artist_album = ""
            for i in range(artist_len, full_len):
                artist_album = os.path.join(artist_album, path_parts[i])

            # create the destination directory, create the destination path for the audio file, and copy the file
            dest_dir = os.path.join(cls.genre, artist_album)
            os.makedirs(dest_dir, exist_ok=True)
            dest_path = os.path.join(dest_dir, file_name)
            os.makedirs(os.path.dirname(dest_path), exist_ok=True)
            shutil.copy(src_genre, dest_path)

        # copy the CSV file for genre update tests
        cls.genre_csv = os.path.join(cls.genre, "artist_genre_test.csv")
        test_csv_path = os.path.join(TESTS_PATH, "artist_genre_test.csv")
        shutil.copy(test_csv_path, cls.genre_csv)

        # only need to create temp source folder once and add it to post cleanup
        cls.temp_dir = tempfile.TemporaryDirectory(prefix=TEST_TEMP_ROOT)
        cls.addClassCleanup(cls.temp_dir.cleanup)


    @classmethod
    def tearDownClass(cls):
        '''
        @brief Clean up walk-test source files and directories.

        @details Removes converted, prepared, and genre-update fixture directories after the test suite completes.

        @param cls {type[TestAudioMetadata]} Test class containing shared fixture paths.
        '''

        def remove_readonly(function, path, exception):
            '''
            @brief Helper function to remove read-only files and directories.

            @details Changes the file permissions to writable before attempting to delete the file or directory.<br>
            Nested because it is only used within the context of the tearDownClass method and is not needed elsewhere.

            @param function {function} The function to call for removing the file or directory.
            @param path {str} The path to the file or directory to remove.

            @param exception {Exception} The exception raised during the removal attempt.
            '''

            os.chmod(path, stat.S_IWRITE)
            function(path)

        # Force garbage collection to clean up any lingering file handles or references before removing directories
        gc.collect()

        if os.path.exists(cls.converted):
            shutil.rmtree(cls.converted, onexc=remove_readonly)

        if os.path.exists(cls.prepped):
            shutil.rmtree(cls.prepped, onexc=remove_readonly)

        if os.path.exists(cls.genre):
            shutil.rmtree(cls.genre, onexc=remove_readonly)


    def setUp(self):
        '''
        @brief Sets up the test environment for each test method.

        @details Create & cleanup a temporary top level directory for test fixtures.<br>
        Individual test cases will create and use subdirectories within this temporary tld to isolate their artifacts.

        @note Not all test cases actually need the prepped, converted, & outputs directories.<br>
        It's just easier to do it for all test cases, the execution hit for test cases not requiring is minimal.

        @param self {TestAudioMetadata} Test instance receiving the setup environment.
        '''

        # create temp prepped folder for source files and ensure cleanup after the test cases
        self.prepped = os.path.join(self.temp_dir.name, TEST_TEMP_PREPPED)
        os.makedirs(self.prepped, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.prepped, ignore_errors=True)

        # @todo mvc-refactoring will eventually change generated_files

        # create temp default output location; cleanup will handle directory itself & all subdirectories within it
        self.generated_files = os.path.join(self.temp_dir.name, TEST_TEMP_GENERATED)
        os.makedirs(self.generated_files, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.generated_files, ignore_errors=True)

        # create default output music location where converted audio will be stored
        self.music_dir = os.path.join(self.generated_files, MUSIC_TLD)
        os.makedirs(self.music_dir, exist_ok=True)

        # create default output result location where reports will be stored
        self.result_files_dir = os.path.join(self.generated_files, RESULT_DIR)
        os.makedirs(self.result_files_dir, exist_ok=True)

        # create optional target folder for converted files and ensure cleanup after the test cases
        self.target = os.path.join(self.temp_dir.name, TEST_TEMP_CONVERTED)
        os.makedirs(self.target, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.target, ignore_errors=True)

        # @todo mvc-refactoring will eventually change GENERATED_PATH

        # patch the GENERATED_PATH constant to point to the temporary generated directory
        # mock requires imported names must be patched where used, not where defined
        generated_path_patcher = patch("src.models.dir_processing.directory_processing.GENERATED_PATH", self.generated_files)
        generated_path_patcher.start()
        self.addCleanup(generated_path_patcher.stop)


    def tearDown(self):
        '''
        @brief Clean up generated audio files and directories.

        @details Removes generated normalization files after each test case.

        @param self {TestAudioMetadata} Test instance containing generated output paths.
        '''

        if os.path.exists(self.test_tld):
            shutil.rmtree(self.test_tld)


    # def test_convert_file(self):
    #     '''
    #     @brief Test converting a valid audio file to mp3 format.

    #     @details Verifies that a valid audio file is correctly converted to mp3 format in the default target directory.

    #     @note Test fixture must have a co-located album art file. Audio file type must be supported for conversion.
    #     Does create a converted mp3 file in the default target directory and creates a report file in default output directory.

    #     @test Happy path.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     # specify test fixture and copy to temp source folder
    #     test_all_fixtures = [TEST_FLAC_CREAM_BADGE]
    #     self._copy_all_fixtures(test_all_fixtures, self.prepped)

    #     # specify the source and expected result files for conversion
    #     relative_file_path = os.path.relpath(TEST_FLAC_CREAM_BADGE, TESTS_TLD)
    #     converted_mp3 = Path(relative_file_path).with_suffix(".mp3")

    #     source = os.path.join(self.prepped, relative_file_path)
    #     expected_audio = os.path.join(self.music_dir, converted_mp3)
    #     report_path = os.path.join(self.result_files_dir, "convert_file" + RESULT_EXT)

    #     # convert each prepped audio file, use default target, no spinner or progress
    #     metadata.convert_file(source, target=None, show_spinner=False, progress=None)

    #     # verify that the expected converted file exists
    #     self.assertTrue(os.path.isfile(expected_audio), expected_audio)

    #     # convert file always outputs a report on success, so verify the report file exists, but don't care what its contents are
    #     self.assertTrue(os.path.isfile(report_path), report_path)


    # def test_convert_file_with_target(self):
    #     '''
    #     @brief Test converting a valid audio file with a specified target path.

    #     @details The source audio file must have a co-located Folder.jpg file.

    #     @note ipsum lorem
    #     @test Happy path.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     # specify test fixture and copy to temp source folder
    #     test_all_fixtures = [TEST_FLAC_CREAM_BADGE]
    #     self._copy_all_fixtures(test_all_fixtures, self.prepped)

    #     # specify the source, optional target, and expected result files for conversion
    #     relative_file_path = os.path.relpath(TEST_FLAC_CREAM_BADGE, TESTS_TLD)
    #     source = os.path.join(self.prepped, relative_file_path)
    #     target = os.path.join(self.music_dir)

    #     # get the artist and album name dynamically, must handle any folder depth
    #     parts = relative_file_path.split(os.sep)[:-1]
    #     expected_path = os.path.join(self.music_dir, *parts)
    #     expected_audio_name = os.path.basename(source).replace(FLAC_EXT, MP3_EXT)

    #     # set expected audio & report path
    #     expected_audio = os.path.join(expected_path, expected_audio_name)
    #     report_path = os.path.join(self.result_files_dir, "convert_file" + RESULT_EXT)

    #     # convert each prepped audio file, use optional target, no spinner or progress
    #     metadata.convert_file(source, target, show_spinner=False, progress=None)

    #     # verify that the expected converted file exists
    #     self.assertTrue(os.path.isfile(expected_audio), expected_audio)

    #     # verify the report file exists
    #     self.assertTrue(os.path.isfile(report_path), report_path)


    # def test_convert_file_no_jpg(self):
    #     '''
    #     @brief Test attempting to convert an audio file that does not have a co-located Folder.jpg file.

    #     @details Verifies conversion reports absent co-located Folder.jpg file.

    #     @note Test fixture must not have co-located Folder.jpg file, and be a valid audio file.<br>
    #     Does not create a converted audio file, does not need to copy test fixtures.<br>
    #     Test is coupled to convert file function raised MusicProcessingError.

    #     @test Error case.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     input_path_parent = os.path.dirname(TEST_MP3_CRUSH)
    #     err_msg = f"album directory {input_path_parent} does not contain a {FOLDER_ART} file."

    #     with self.assertRaises(MusicProcessingError) as cm:
    #         # don't need optional target, no spinner or progress indication
    #         metadata.convert_file(TEST_MP3_CRUSH, target=None, show_spinner=False, progress=None)

    #     self.assertEqual(cm.exception.message, err_msg)


    # def test_convert_walk(self):
    #     '''
    #     @brief Test converting all valid audio files in a top level directory to MP3 format.

    #     @details Verifies audio files were converted to mp3, created in default output location.

    #     @note Test fixture must have a co-located album art file, and file types must be supported for conversion.<br>
    #     Test fixture audio file and co-located album art files must be copied to the temporary source folder.<br>
    #     Only last processed file is in report file, therefore not part of this test.<br>
    #     Does create converted mp3 files in the default output location.

    #     @test Happy path.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     # specify test fixture and copy to temp source folder
    #     test_fixtures = [TEST_FLAC_CREAM_BADGE, TEST_M4A_EAGLES, TEST_MP3_ABBA, TEST_WMA_CCR]
    #     self._copy_all_fixtures(test_fixtures, self.prepped)

    #     metadata.convert_walk(self.prepped, None, None, show_spinner=False, progress=None)

    #     # verify that converted files exist in the default output location
    #     for audio_file in test_fixtures:
    #         expected_mp3 = Path(os.path.relpath(audio_file, TESTS_TLD)).with_suffix(MP3_EXT)
    #         converted_file = os.path.join(self.music_dir, expected_mp3)
    #         self.assertTrue(os.path.exists(converted_file))


    # def test_convert_walk_with_target(self):
    #     '''
    #     @brief Test converting a valid audio files with a specified target path.

    #     @details Verifies audio files were converted to mp3, created in optional output location.

    #     @note Test fixture must have a co-located album art file, and file types must be supported for conversion.<br>
    #     Test fixture audio file and co-located album art files must be copied to the temporary source folder.<br>
    #     Only last processed file is in report file, therefore not part of this test.<br>
    #     Does create converted mp3 files in the default output location.

    #     @test Happy path.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     # specify test fixture and copy to temp source folder
    #     test_fixtures = [TEST_FLAC_CREAM_BADGE, TEST_M4A_EAGLES, TEST_MP3_ABBA, TEST_WMA_CCR]
    #     self._copy_all_fixtures(test_fixtures, self.prepped)

    #     metadata.convert_walk(self.prepped, None, self.converted, show_spinner=False, progress=None)

    #     # verify that converted files exist in the default output location
    #     for audio_file in test_fixtures:
    #         expected_mp3 = Path(os.path.relpath(audio_file, TESTS_TLD)).with_suffix(MP3_EXT)
    #         converted_file = os.path.join(self.converted, expected_mp3)
    #         self.assertTrue(os.path.exists(converted_file))


    # def test_convert_walk_pattern(self):
    #     '''
    #     @brief Test converting a valid audio file matching an input pattern to MP3 format.

    #     @details The audio files must have a co-located Folder.jpg file.

    #     @note ipsum lorem

    #     @test Happy path.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     # specify test fixture and copy to temp source folder
    #     test_fixtures = [TEST_FLAC_CREAM_BADGE, TEST_M4A_EAGLES, TEST_MP3_ABBA, TEST_WMA_CCR]
    #     self._copy_all_fixtures(test_fixtures, self.prepped)

    #     metadata.convert_walk(self.converted, MP3_EXT, None, show_spinner=False, progress=None)

    #     # specify the expected result files for conversion
    #     expected_mp3 = Path(os.path.relpath(TEST_MP3_ABBA, TESTS_TLD)).with_suffix(MP3_EXT)
    #     converted_file = os.path.join(self.converted, expected_mp3)
    #     report_path = os.path.join(self.result_files_dir, "convert_file" + RESULT_EXT)

    #     # verify that the expected converted file exists
    #     self.assertTrue(os.path.isfile(converted_file), converted_file)

    #     # verify the report file exists
    #     self.assertTrue(os.path.isfile(report_path), report_path)


    # def test_convert_walk_pattern_invalid(self):
    #     '''
    #     @brief Test try converting invalid file pattern to mp3 format.

    #     @details The file pattern does not correspond to a valid audio file, which should trigger an error.

    #     @note ipsum lorem

    #     @test Error case.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     log_msg = f"Pattern {M3U_EXT} is not for a valid audio file"

    #     with self.assertLogs() as captured:
    #         metadata.convert_walk(self.prepped, M3U_EXT, None, show_spinner=False, progress=None)

    #     self.assertEqual(len(captured.records), 1)
    #     self.assertEqual(captured.records[0].getMessage(), log_msg)


    def test_create_album_dir_sanitized(self):
        '''
        @brief Tests creating an album sub-directory in an artist directory.

        @details Double test, verifies creation of album folder with sanitized album name.

        @note Test fixture must not have album folder level and must have invalid characters in album metadata.
        Does create artefacts

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_DIAMOND_RIO]

        for audio_file in test_fixtures:
            # determine the relative path of the audio file with respect to the test root directory
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)

            # split out folder levels
            path_parts = relative_file_path.split(os.sep)

            # only one audio test fixture without an artist (fld) level, and it's not relevant here
            # so will ALWAYS have artist (fld) level; no point to have guard on parts length
            artist = path_parts[0]

            # for the test, we always copy files into the artist directory only (not album subdirectories) so that create_album_dirs has work to do
            target_dir = os.path.join(self.prepped, artist)

            # now make the target directory if it doesn't exist and copy files
            os.makedirs(target_dir, exist_ok=True)
            target_file = os.path.join(target_dir, os.path.basename(audio_file))
            shutil.copy2(audio_file, target_file)

        # expected album directories after creation
        expected_dir = os.path.join(self.prepped, "Diamond Rio", "Common Thread- The Songs of the Eagles")

        # get the expected file name from the audio file itself
        relative_file_path = os.path.relpath(TEST_MP3_DIAMOND_RIO, TESTS_TLD)
        test_mp3 = Path(relative_file_path).with_suffix(".mp3")
        expected_file = os.path.join(expected_dir, test_mp3.name)

        # no progress bar for unit test
        metadata.create_album_dirs(self.prepped, None)

        # confirm expected directory exists
        dir_exists = os.path.exists(expected_dir)
        self.assertTrue(dir_exists)

        # confirm expected file exists
        file_exists = os.path.exists(expected_file)
        self.assertTrue(file_exists)


    # @todo rethink these tests for error cases in album directory creation
    # create_album_dirts can throw & log;
    # - RuntimeError while moving a file to newly created album folder
    # - ValidationError (not ValueError) while sanitizing an album name from album metadata
    # - logger.info(f"{tld_item_path} is an empty artist directory") no audio file in source path
    # - logger.info(f"{audio_file} is missing album metadata")

    # def test_create_album_dir_error(self):
    #     '''
    #     @brief Tests creating an album sub-directory throws RuntimeError.

    #     @details Attempting to create an album sub-directory should raise a RuntimeError.

    #     @test Error case.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     prepped_path = self.prepped

    #     create_album_metadata = AudioMetadata()

    #     mock_album_metadata = Mock(spec=create_album_metadata)
    #     mock_album_metadata.side_effect = RuntimeError()

    #     create_album_metadata.create_album_dirs = mock_album_metadata

    #     with self.assertRaises(RuntimeError):
    #         create_album_metadata.create_album_dirs(prepped_path)

    #     mock_album_metadata.reset_mock(return_value=True, side_effect=True)


    # def test_create_album_dir_value(self):
    #     '''
    #     @brief Tests creating an album sub-directory in an artist directory.

    #     @details Attempting to create an album sub-directory should raise a ValueError.

    #     @test Error case.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     create_album_metadata = AudioMetadata()

    #     mock_album_metadata = Mock(spec=create_album_metadata)
    #     mock_album_metadata.side_effect = ValueError()

    #     create_album_metadata.create_album_dirs = mock_album_metadata

    #     with self.assertRaises(ValueError) as cm:
    #         create_album_metadata.create_album_dirs(self.prepped)

    #     self.assertEqual("ValueError", cm.exception.__class__.__name__)

    #     mock_album_metadata.reset_mock(return_value=True, side_effect=True)


    def test_get_mutagen_tags(self):
        '''
        @brief Test getting tags for any type of audio file.

        @details The function should correctly retrieve metadata tags for various audio file formats.

        @note ipsum lorem

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        for src_file in self.converted_file_paths:
            tags = metadata.get_mutagen_tags(src_file)
            tags_list = tags.values()
            if src_file == TEST_M4A_EAGLES:
                self.assertTrue(len(tags_list) == 32)
            elif src_file == TEST_MP3_ABBA:
                self.assertTrue(len(tags_list) == 9)
            elif src_file == TEST_WMA_CCR:
                self.assertTrue(len(tags_list) == 30)
            elif src_file == TEST_FLAC_CREAM_BADGE:
                self.assertTrue(len(tags_list) == 22)


    def test_get_mutagen_tags_wo_metadata(self):
        '''
        @brief Test getting tags for any type of audio file that is without metadata.

        @details The audio file specified does not contain any metadata tags, so the function is expected to return None.

        @note ipsum lorem

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        tags = None

        tags = metadata.get_mutagen_tags(TEST_MP3_NO_TAG)

        self.assertIsNone(tags)


    def test_get_media_info(self):
        '''
        @brief Tests returns dictionary with media info.

        @details The function should correctly retrieve media information such as codec, duration, size, and bitrate for the given audio file.

        @note ipsum lorem

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        results_dict = metadata.get_media_info(TEST_MP3_CRUSH)

        # check for required fields instead of exact dict match; this works with any ffprobe version (older or newer)
        required_fields = [
            'codec_name',
            'codec_long_name',
            'codec_type',
            'duration',
            'size',
            'bit_rate',
            'sample_rate',
            'channels',
            'format_name',
            'filename',
            'probe_score'
        ]

        # Verify that all required fields are present and not None in the results dictionary
        for field in required_fields:
            self.assertIn(field, results_dict, f"Missing required field '{field}' in media info")
            self.assertIsNotNone(results_dict[field], f"Field '{field}' is None")

        # Verify specific values for critical fields
        self.assertEqual(results_dict['codec_type'], 'video')
        self.assertIn('Crush-Live.mp3', results_dict['filename'])
        self.assertGreater(int(results_dict['size']), 0)
        self.assertGreater(float(results_dict['duration']), 0)


    @patch('src.models.audio_info.audio_metadata.SubprocessUtilities.popen_pipe')
    def test_get_media_info_regex_no_dict(self, mock_popen_pipe):
        '''
        @brief Test media-info parsing when nested dictionaries are absent.

        @details Verifies parsing retains values when mocked ffprobe output has no nested dictionaries.<br>

        @note ipsum lorem
        Patching SubprocessUtilities.popen_pipe return value to provide simplified ffprobe output without nested dictionaries.

        @test Edge case.

        @param self {TestAudioMetadata} The instance of the test class.
        @param mock_popen_pipe {Mock} Patched ffprobe pipe returning simplified output.
        '''

        results_dict = None
        mock_popen_pipe.return_value = f"[STREAM]\nindex=0\n[/STREAM]\n[FORMAT]\nfilename={TEST_MP3_ABBA}\n[/FORMAT]\n"
        results_dict = metadata.get_media_info(TEST_MP3_ABBA)
        expected_dict = {"index": "0", "filename": f"{TEST_MP3_ABBA}"}
        self.assertDictEqual(results_dict, expected_dict)

    # @todo rewrite test to preferred setUp pattern;
    def test_get_media_info_walk(self):
        '''
        @brief Tests getting media info (codec, duration, size, bitrate...) for audio files in top level directory.

        @details The function should correctly retrieve media information for all audio files located in top level directory of the specified path.

        @note ipsum lorem
        Ffmpeg version may affect the number of keys returned by ffprobe, so minimum key counts are used for validation.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # use the ConvertedMusic dir
        metadata.get_media_info_walk(self.converted, None)

        txt_filename = "get_media_info_walk" + RESULT_EXT
        txt_path = os.path.join(self.txt_dir, txt_filename)

        output_exists = os.path.exists(txt_path)
        self.assertTrue(output_exists)

        # check for major values in the output text file
        with open(txt_path, "r") as f:
            lines = f.readlines()

        # Check that files are processed (file paths appear in output)
        self.assertTrue(any(self.mp3_line in line for line in lines), f"File not found in output: {self.mp3_line}")
        self.assertTrue(any(self.wma_line in line for line in lines), f"File not found in output: {self.wma_line}")
        self.assertTrue(any(self.m4a_line in line for line in lines), f"File not found in output: {self.m4a_line}")
        self.assertTrue(any(self.flac_line in line for line in lines), f"File not found in output: {self.flac_line}")

        # Check for minimum acceptable key counts (allowing for ffprobe version differences)
        # Older ffprobe versions output fewer fields so we check for minimum rather than exact counts
        file_key_thresholds = [
            (self.mp3_line, 37),
            (self.wma_line, 36),
            (self.m4a_line, 54),                            # Was 56 on Windows ffprobe; 54+ on Ubuntu is acceptable
            (self.flac_line, 54)                            # Was 56 on Windows ffprobe; 54+ on Ubuntu is acceptable
        ]

        # Check each expected file's key count against the minimum threshold
        for expected_file_path, minimum_key_count in file_key_thresholds:
            matching_output_line = None

            # Find the line in the output that corresponds to the expected file path
            for output_line in lines:
                if expected_file_path in output_line:
                    matching_output_line = output_line
                    break

            self.assertIsNotNone(matching_output_line, f"File not found in output: {expected_file_path}")

            # Extract key count from line like "path/to/file.ext has 37 keys"
            key_count_match = re.search(r'has (\d+) keys', matching_output_line)
            self.assertIsNotNone(key_count_match, f"Could not parse key count from: {matching_output_line}")

            key_count = int(key_count_match.group(1))
            result_text = f"File has {key_count} keys, expected at least {minimum_key_count}: {expected_file_path}"
            self.assertGreaterEqual(key_count, minimum_key_count, result_text)

    # @todo rewrite test to preferred setUp pattern;
    def test_get_media_info_walk_invalid_pattern(self):
        '''
        @brief Tests getting media info with an invalid pattern.

        @details The function should handle cases where the specified file pattern does not match any audio files.

        @note ipsum lorem
        Extant result files must be overwritten to empty for the assertions to work correctly.<br>

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # use the ConvertedMusic dir
        metadata.get_media_info_walk(self.converted, M3U_EXT)

        txt_filename = "get_media_info_walk" + RESULT_EXT
        # @todo got a problem here; extant result files MUST be overwritten for the assertions to work correctly
        # would actually be better to do temp output location mocking like some of the GUI tests do
        # which will ensure only 1 result file is created per test run
        txt_path = os.path.join(self.txt_dir, txt_filename)
        output_exists = os.path.exists(txt_path)
        file_size = os.path.getsize(txt_path)

        self.assertTrue(output_exists)
        self.assertEqual(file_size, 0)

    # @todo rewrite test to preferred setUp pattern;
    def test_get_media_info_walk_pattern(self):
        '''
        @brief Tests getting media info (codec, duration, size, bitrate...) for audio files pattern.

        @details The function should correctly retrieve media information for all audio files matching the specified pattern
        within the top level directory of the specified path.

        @note ipsum lorem

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # use the ConvertedMusic dir
        metadata.get_media_info_walk(self.converted, MP3_EXT)

        txt_filename = "get_media_info_walk" + RESULT_EXT
        txt_path = os.path.join(self.txt_dir, txt_filename)
        output_exists = os.path.exists(txt_path)

        self.assertTrue(output_exists)

        # check for major values in the output text file
        with open(txt_path, "r") as f:
            lines = f.readlines()

        # Check that files are processed (file paths appear in output)
        self.assertTrue(any(self.mp3_line in line for line in lines), f"File not found in output: {self.mp3_line}")

        # Check for minimum acceptable key counts (allowing for ffprobe version differences)
        # Older ffprobe versions output fewer fields so we check for minimum rather than exact counts
        file_key_thresholds = [(self.mp3_line, 37)]

        # Check each expected file's key count against the minimum threshold
        for expected_file_path, minimum_key_count in file_key_thresholds:
            matching_output_line = None

            # Find the line in the output that corresponds to the expected file path
            for output_line in lines:
                if expected_file_path in output_line:
                    matching_output_line = output_line
                    break

            self.assertIsNotNone(matching_output_line, f"File not found in output: {expected_file_path}")

            # Extract key count from line like "path/to/file.ext has 37 keys"
            key_count_match = re.search(r'has (\d+) keys', matching_output_line)
            self.assertIsNotNone(key_count_match, f"Could not parse key count from: {matching_output_line}")

            key_count = int(key_count_match.group(1))
            result_text = f"File has {key_count} keys, expected at least {minimum_key_count}: {expected_file_path}"
            self.assertGreaterEqual(key_count, minimum_key_count, result_text)


    def test_get_ffprobe_tags(self):
        '''
        @brief Tests getting media tags.

        @details The function should correctly retrieve all metadata tags from the specified audio file.

        @note ipsum lorem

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

        @note ipsum lorem
        Patching SubprocessUtilities.subprocess_run return value to provide invalid JSON output.

        @code{.text}
        get
        ffprobe -v quiet -of json -show_entries format_tags "D:\\MusicProcessing\\tests\\Music\\Crush\\Here\\Crush-Live.mp3"
        @endcode

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        @param mock_subprocess_run {Mock} Patched subprocess runner returning invalid JSON.

        @exception JSONDecodeError Mocked ffprobe output is not valid JSON.
        '''

        mock_subprocess_run.return_value = CompletedProcess(
            args=[
                'ffprobe', '-v', 'quiet', '-of', 'json', '-show_entries', 'format_tags',
                'D:\\MusicProcessing\\tests\\Music\\Crush\\Here\\Crush-Live.mp3'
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

    # @todo rewrite test to preferred setUp pattern;
    def test_get_metadata_class(self):
        '''
        @brief Test getting metadata class of any audio file.

        @details The function should correctly identify the metadata class of the given audio file.

        @note ipsum lorem

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # walk through ConvertedMusic files
        for file_path in self.converted_file_paths:
            audio_file = mutagen.File(file_path)
            expected_class = audio_file.__class__.__name__
            metadata_class = metadata.get_metadata_class(file_path)
            self.assertEqual(metadata_class, expected_class)


    def test_get_metadata_class_invalid_fail(self):
        '''
        @brief Test try getting metadata class of invalid file.

        @details The function should raise a ValueError when attempting to get the metadata class of an invalid file.

        @note ipsum lorem

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        metadata_class = None
        with self.assertRaises(ValueError) as cm:
            metadata_class = metadata.get_metadata_class(TEST_M3U)

        self.assertIsNone(metadata_class)
        self.assertTrue("ValueError" in cm.exception.args[0])

    # @todo rewrite test to preferred setUp pattern;
    def test_get_tags_walk(self):
        '''
        @brief Tests getting tags for audio files.

        @details The function should correctly retrieve all mutagen metadata tags for audio files in the specified path.

        @note ipsum lorem
        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        txt_filename = "get_tags_walk" + RESULT_EXT
        txt_path = os.path.join(self.txt_dir, txt_filename)

        metadata.get_tags_walk(self.converted, None)

        with open(txt_path, "r") as f:
            lines = f.readlines()

        self.assertIn(f"{self.mp3_line} has 9 MP3 tags\n", lines)
        self.assertIn(f"{self.wma_line} has 31 ASF tags\n", lines)
        self.assertIn(f"{self.m4a_line} has 32 MP4 tags\n", lines)
        self.assertIn(f"{self.flac_line} has 22 FLAC tags\n", lines)

    # @todo rewrite test to preferred setUp pattern;
    def test_get_tags_walk_pattern(self):
        '''
        @brief Tests getting tags for audio files with input pattern.

        @details The function should correctly retrieve all metadata tags for audio files in the specified path.

        @note ipsum lorem

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        txt_filename = "get_tags_walk" + RESULT_EXT
        txt_path = os.path.join(self.txt_dir, txt_filename)

        metadata.get_tags_walk(self.converted, MP3_EXT)

        with open(txt_path, "r") as f:
            lines = f.readlines()

        self.assertIn(f"{self.mp3_line} has 9 MP3 tags\n", lines)


    def test_has_art_tag_true(self):
        '''
        @brief Tests checking if an audio file has an embedded album art tag.

        @details The function should correctly identify if the specified audio file contains an embedded album art tag.

        @note ipsum lorem

        @test Happy path audio file has embedded album art.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        flac_has_art = metadata.has_art_tag(TEST_FLAC_CREAM_POLITICIAN)
        mp3_has_art = metadata.has_art_tag(TEST_MP3_CRUSH)
        m4a_has_art = metadata.has_art_tag(TEST_M4A_DAVIS)
        wma_has_art = metadata.has_art_tag(TEST_WMA_JOHN)

        self.assertTrue(flac_has_art)
        self.assertTrue(mp3_has_art)
        self.assertTrue(m4a_has_art)
        self.assertTrue(wma_has_art)


    def test_has_art_tag_false(self):
        '''
        @brief Tests checking if an audio file has an embedded album art tag.

        @details The function should correctly identify if the specified audio file contains an embedded album art tag.

        @note ipsum lorem

        @test Happy path audio file has no embedded album art.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        has_art = metadata.has_art_tag(TEST_MP3_NO_TAG)
        self.assertFalse(has_art)


    def test_has_art_tag_invalid(self):
        '''
        @brief Tests checking if an audio file has an embedded album art tag.

        @details The function should raise a MusicProcessingError when the specified audio file has an invalid extension.

        @note ipsum lorem

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        has_art = None

        _, file_ext = os.path.splitext(TEST_M3U)
        err_msg = f"MusicProcessingError with file: {TEST_M3U} has invalid extension: {file_ext}"

        with self.assertRaises(MusicProcessingError) as cm:
            has_art = metadata.has_art_tag(TEST_M3U)

        self.assertIsNone(has_art)
        self.assertTrue(cm.exception.args[0], err_msg)

    # @todo rewrite test to preferred setUp pattern;
    def test_load_any_file(self):
        '''
        @brief Tests attempt to load an audio file with mutagen.

        @details The function should correctly load valid audio files using mutagen.

        @note ipsum lorem

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        for src_file in self.converted_file_paths:
            loaded_file = metadata.load_any_file(src_file)
            audio_class_name = loaded_file.__class__.__name__
            self.assertTrue(audio_class_name in AUDIO_FILES)


    def test_load_any_file_invalid(self):
        '''
        @brief Test loading a non-audio file with mutagen.

        @details The function should raise a ValueError when attempting to load a non-audio file.

        @note ipsum lorem

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        audio_file = None
        file_path = TEST_M3U

        with self.assertRaises(ValueError) as cm:
            audio_file = metadata.load_any_file(file_path)

        self.assertIsNone(audio_file)
        err_msg = f"ValueError loading {TEST_M3U} returned None"
        self.assertTrue(cm.exception.args[0], err_msg)


    def test_load_any_file_non_extant(self):
        '''
        @brief Tests attempt to load a nonextant audio file with mutagen File function.

        @details The function should raise a MutagenError when attempting to load a nonextant audio file.

        @note ipsum lorem
        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        audio_file = None
        file_path = TEST_WAV_NONE

        with self.assertRaises(MutagenError) as cm:
            audio_file = metadata.load_any_file(file_path)

        self.assertIsNone(audio_file)

        '''
        With a nonextant file, a mutagen load call will return a chained exception:
        MutagenError encapsulating a FileNotFoundError, so we check the exception context dunder,
        disable logging to prevent console clutter.
        '''
        self.assertIsInstance(cm.exception.__context__, FileNotFoundError)


    def test_map_m4a_tags(self):
        '''
        @brief Tests mapping native m4a tags to preferred id3 format.

        @details The function should correctly map all relevant m4a tags to their corresponding ID3 tags.

        @note ipsum lorem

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

        @note ipsum lorem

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

        @note ipsum lorem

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

        @note ipsum lorem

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

    # @todo rewrite test to preferred setUp pattern;
    def test_normalize_filename_walk(self):
        '''
        @brief Tests normalizing filenames during a directory walk.

        @details Verifies all supported audio files are renamed.<br>
        Test fixtures need to retain 3 level folder structure: artist, album, and track.<br>
        Assertions coupled to fixture's source folder structure, album artist, and song title metadata.

        @note ipsum lorem

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # only need to create temp source folder once and add it to post cleanup
        temp_dir = tempfile.TemporaryDirectory(prefix="MusicProcessing--")
        self.addCleanup(temp_dir.cleanup)

        # create temp target directory inside the temp tld
        prepped_folder = os.path.join(temp_dir.name, "Prepped")
        os.makedirs(prepped_folder, exist_ok=True)

        src_file_paths = [TEST_FLAC_CREAM_POLITICIAN, TEST_M4A_ADELE, TEST_MP3_10CC, TEST_WMA_STYX]

        for audio_file in src_file_paths:
            # determine the relative path of the source file with respect to the test root directory
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)

            # split out folder levels
            path_parts = relative_file_path.split(os.sep)

            # only one audio test fixture without an artist (fld) level, and it's not relevant here
            # so will ALWAYS have artist (fld) & album (sld) levels; no point to have guard on parts length
            artist = path_parts[0]
            album = path_parts[1]

            # for the test, we always copy files into the artist directory only (not album subdirectories)
            # so that create_album_dirs has work to do
            target_dir = os.path.join(prepped_folder, artist, album)

            # now make the target directory if it doesn't exist and copy files
            os.makedirs(target_dir, exist_ok=True)
            target_file = os.path.join(target_dir, os.path.basename(audio_file))
            shutil.copy2(audio_file, target_file)

        # now normalize the filenames according to their metadata
        metadata.normalize_filename_walk(prepped_folder)

        # create the correct file name; this is drawn from the fixture's album artist and song title metadata
        ten_cc_file = os.path.join(prepped_folder, "10cc", "10cc", "10cc-Donna.mp3")
        adele_file = os.path.join(prepped_folder, "Adele", "Skyfall", "Adele-Skyfall.m4a")
        cream_file = os.path.join(prepped_folder, "Cream", "Goodbye", "Cream-Politician.flac")
        styx_file = os.path.join(prepped_folder, "Styx", "Greatest Hits", "Styx-Lorelei.wma")

        # assert that the normalized filenames exist
        assert os.path.exists(ten_cc_file)
        assert os.path.exists(adele_file)
        assert os.path.exists(cream_file)
        assert os.path.exists(styx_file)

    # @todo rewrite test to preferred setUp pattern;
    def test_normalize_filename(self):
        '''
        @brief Tests normalizing filenames during a directory walk.

        @details Verifies all supported audio files are renamed.<br>
        Test fixtures need to retain 3 level folder structure: artist, album, and track.<br>
        Assertions coupled to fixture's source folder structure, album artist, and song title metadata.

        @note ipsum lorem

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # only need to create temp source folder once and add it to post cleanup
        temp_dir = tempfile.TemporaryDirectory(prefix="MusicProcessing--")
        self.addCleanup(temp_dir.cleanup)

        generated = os.path.join(temp_dir.name, "generated_files")
        os.makedirs(os.path.join(generated, CSV_DIR), exist_ok=True)
        self.addCleanup(shutil.rmtree, generated, ignore_errors=True)

        # patch the GENERATED_PATH constant to point to the temporary generated directory
        # using directory_processing because the underlying models are creating results files with functions from that class
        generated_path_patcher = patch("src.models.dir_processing.directory_processing.GENERATED_PATH", generated)
        generated_path_patcher.start()
        self.addCleanup(generated_path_patcher.stop)

        # create temp target directory inside the temp tld
        prepped_folder = os.path.join(temp_dir.name, "Prepped")
        os.makedirs(prepped_folder, exist_ok=True)

        src_file_paths = [TEST_WMA_STYX]

        for audio_file in src_file_paths:
            # determine the relative path of the audio file with respect to the test root directory
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)

            # don't need the filename, just the all the folder parts
            parts = relative_file_path.split(os.sep)[:-1]

            # create the target folders structure from the parts and copy audio with all metadata to it
            target_path = os.path.join(prepped_folder, *parts)
            os.makedirs(target_path, exist_ok=True)
            target_file = os.path.join(target_path, os.path.basename(audio_file))
            shutil.copy2(audio_file, target_file)

        # now normalize the filename according to metadata
        metadata.normalize_filename(target_file)

        # create the correct file name; this is drawn from the fixture's album artist and song title metadata
        renamed_file = os.path.join(prepped_folder, "Styx", "Greatest Hits", "Styx-Lorelei.wma")

        # assert that the normalized filename exists
        assert os.path.exists(renamed_file)

        # verify the csv report exists
        csv_path = os.path.join(generated, CSV_DIR, "normalize_filename.csv")
        self.assertTrue(os.path.isfile(csv_path))

        # verify the csv contains the target file and renamed filenames
        with open(csv_path, "r", encoding=UTF8) as csv_file:
            reader = csv.reader(csv_file, delimiter=';')
            rows = list(reader)

        # Normalize paths for OS-agnostic comparison
        target_normalized = str(Path(target_file))
        renamed_normalized = str(Path(renamed_file))

        # original filename is 2nd row 1st column, normalized filename is 2nd row 4th column
        csv_original = str(Path(rows[1][0]))
        csv_normalized = str(Path(rows[1][3]))

        self.assertEqual(target_normalized, csv_original)
        self.assertEqual(renamed_normalized, csv_normalized)


    def test_normalize_filename_invalid_ext(self):
        '''
        @brief Tests normalize_filename raises an error for an invalid extension file.

        @details Verifies that a MusicProcessingError is raised when attempting to filename normalize a file with an invalid extension.

        @note ipsum lorem

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        with self.assertRaises(MusicProcessingError) as cm:
            metadata.normalize_filename(TEST_M3U)

        file_ext = os.path.splitext(TEST_M3U)[1]
        err_msg = f"MusicProcessingError with file: {TEST_M3U} has invalid extension: {file_ext}"
        self.assertEqual(str(cm.exception), err_msg)

    # @todo rewrite test to preferred setUp pattern
    def test_normalize_filename_already_correct(self):
        '''
        @brief Tests normalize_filename does nothing when filename already matches correct pattern.

        @details The function should leave the filename unchanged if it already follows the correct pattern.

        @note ipsum lorem

        @test Edge case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        test_dir = os.path.join(self.test_tld, "10cc", "10cc")
        os.makedirs(test_dir, exist_ok=True)

        correct_filenames = [
            "10cc-Donna.mp3",
            "10cc - Donna.mp3",
            "10cc -Donna.mp3",
            "10cc- Donna.mp3",
        ]

        for fname in correct_filenames:
            file_path = os.path.join(test_dir, fname)
            shutil.copy(TEST_MP3_10CC, file_path)
            metadata.normalize_filename(file_path)
            self.assertTrue(os.path.exists(file_path))

    # @todo rewrite test to preferred setUp pattern
    def test_normalize_filename_sanitizes_chars(self):
        '''
        @brief Tests normalize_filename sanitizes Windows invalid filename characters.

        @details The function should replace or remove characters that are invalid in Windows filenames.

        @note Text fixture must have invalid characters in the album artist and/or song title to test sanitization.<br>
        Function will NOT modify the actual metadata, only sanitize the metadata for constructing the filename.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # use temp directory for testing filename sanitization
        test_dir = os.path.join(self.test_tld, "10cc", "10cc")
        os.makedirs(test_dir, exist_ok=True)

        src_file = os.path.join(test_dir, "04 - Donna.mp3")
        shutil.copy2(TEST_MP3_10CC, src_file)

        with self.assertLogs('src.models.audio_info.audio_metadata', level='WARNING') as captured:
            metadata.normalize_filename(src_file)

        normalized_file = os.path.join(test_dir, "10cc-Donna.mp3")

        self.assertFalse(os.path.exists(src_file))
        self.assertTrue(os.path.exists(normalized_file))
        self.assertTrue(any('sanitized' in record.getMessage().lower() for record in captured.records),
                        "Expected a warning log about filename sanitization")


    def test_normalize_filename_wo_metadata(self):
        '''
        @brief Tests normalize_filename raises MusicProcessingError for MP3 without ID3v2.3 metadata.

        @details The function should raise a MusicProcessingError when attempting to normalize an MP3 file that lacks ID3v2.3 metadata.

        @note ipsum lorem

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        with self.assertRaises(ValueError) as cm:
            metadata.normalize_filename(TEST_MP3_NO_METADATA)

        err_msg = f"ValueError loading metadata from {TEST_MP3_NO_METADATA}"
        self.assertEqual(str(cm.exception), err_msg)

    # @todo rewrite test to preferred setUp pattern;
    def test_rename_album_directories(self):
        '''
        @brief tests renaming album directory from album metadata.

        @details Copies the Genesis fixture into a temporary artist directory.

        @note ipsum lorem

        @test Happy path, already-correct name, and name collision.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        with tempfile.TemporaryDirectory() as temp_tld:
            artist_dir = os.path.join(temp_tld, "Genesis")
            wrong_dir = os.path.join(artist_dir, "In Too Deep-I’d Rather Be You")
            os.makedirs(wrong_dir)
            shutil.copy(TEST_MP3_GENESIS, os.path.join(wrong_dir, os.path.basename(TEST_MP3_GENESIS)))

            # a stray file at the top level must be ignored
            Path(temp_tld, "stray.txt").write_text("ignored", encoding=UTF8)

            expected_dir = os.path.join(artist_dir, "In Too Deep - I'd Rather Be You")

            metadata.rename_album_directories(temp_tld)
            self.assertFalse(os.path.exists(wrong_dir))
            self.assertTrue(os.path.isfile(os.path.join(expected_dir, os.path.basename(TEST_MP3_GENESIS))))

            # already correctly named: unchanged
            metadata.rename_album_directories(temp_tld)
            self.assertTrue(os.path.isdir(expected_dir))

            # collision: another wrongly named directory with the same album gets a counter suffix
            os.makedirs(wrong_dir)
            shutil.copy(TEST_MP3_GENESIS, os.path.join(wrong_dir, os.path.basename(TEST_MP3_GENESIS)))
            metadata.rename_album_directories(temp_tld)
            self.assertFalse(os.path.exists(wrong_dir))
            self.assertTrue(os.path.isdir(f"{expected_dir} (1)"))

            gc.collect()


    # @todo seriously considering removing update genre functionality entirely


    # def test_update_genres_from_csv(self):
    #     '''
    #     @brief Tests updating genres for supported audio files.

    #     @details Verifies whitespace-only, missing, single-value, and multi-value genres become one mapped value.

    #     @test Happy path.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     # Get tags from the empty MP3 file
    #     file_path = self.genre_files["empty_mp3"]
    #     tags = metadata.get_mutagen_tags(file_path)
    #     empty_genre = tags.get("TCON")

    #     # Verify that the empty genre tag is initially present but empty
    #     self.assertIsNotNone(empty_genre)
    #     self.assertFalse(empty_genre.text[0].strip())

    #     # Get tags from the missing MP3 file
    #     file_path = self.genre_files["missing_mp3"]
    #     tags = metadata.get_mutagen_tags(file_path)
    #     empty_genre = tags.get("TCON")

    #     # Verify that the genre tag for the missing MP3 file is initially absent
    #     self.assertIsNone(empty_genre)

    #     # Get tags from the multi FLAC file
    #     file_path = self.genre_files["multi_flac"]
    #     multi_file = metadata.load_any_file(file_path)
    #     multi_file.tags["genre"] = ["Pop", "Rock"]
    #     multi_file.save()

    #     # Set up a multi-value genre tag for testing
    #     self.assertIsNone(metadata.update_genres(self.genre, self.genre_csv))

    #     with open(self.genre_report, "r", encoding=UTF8) as report_file:
    #         report = report_file.read().splitlines()

    #     # Verify the report header for updated files
    #     self.assertEqual(report[0], "Updated files (6):")
    #     self.assertCountEqual(
    #         report[1:7],
    #         [
    #             self.genre_files["empty_mp3"],
    #             self.genre_files["missing_mp3"],
    #             self.genre_files["multi_flac"],
    #             self.genre_files["recursive_flac"],
    #             self.genre_files["single_m4a"],
    #             self.genre_files["single_wma"]
    #         ]
    #     )

    #     # Verify the report section for skipped artists
    #     self.assertEqual(report[7:], ["Skipped artists (1):", "Daughtry"])
    #     self.assertNotIn("Failures", report)
    #     self.assertNotIn("Unsupported files", report)

    #     # Verify that the genre tags have been correctly updated according to the CSV file
    #     self.assertEqual(metadata.get_mutagen_tags(self.genre_files["empty_mp3"])["TCON"].text, ["Southern Rock"])
    #     self.assertEqual(
    #         metadata.get_mutagen_tags(self.genre_files["missing_mp3"])["TCON"].text, ["Television/Film Score"]
    #     )

    #     # Verify that the multi-value genre tag has been correctly updated
    #     self.assertEqual(metadata.get_mutagen_tags(self.genre_files["multi_flac"])["genre"], ["Classic Rock"])

    #     # Verify that the recursive genre tag has been correctly updated
    #     self.assertEqual(metadata.get_mutagen_tags(self.genre_files["recursive_flac"])["genre"], ["Classic Rock"])

    #     # Verify that the single-value genre tag for M4A has been correctly updated
    #     self.assertEqual(metadata.get_mutagen_tags(self.genre_files["single_m4a"])["\xa9gen"], ["Classic Rock"])

    #     # Verify that the single-value genre tag for WMA has been correctly updated
    #     self.assertEqual(str(metadata.get_mutagen_tags(self.genre_files["single_wma"])["WM/Genre"][0]), "Swamp Rock")

    #     # Verify that the unmatched genre tag remains unchanged
    #     self.assertEqual(metadata.get_mutagen_tags(self.genre_files["unmatched_mp3"])["TCON"].text, ["Rock"])


    # @patch("src.models.audio_info.audio_metadata.logger.error")
    # @patch.object(AudioMetadata, "_AudioMetadata__set_genre")
    # def test_update_genres_from_csv_propagates_set_genre_failure(self, mock_set_genre, mock_logger_error):
    #     '''
    #     @brief Tests propagating a genre update failure.

    #     @details Verifies setter errors propagate instead of being collected in the report.<br>
    #     Patching logger.error to capture error messages during the test.<br>
    #     Patch object AudioMetadata.__set_genre is for simulating a failure during genre update.

    #     @test Error case.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     @param mock_set_genre {Mock} Mocked private genre setter.
    #     @param mock_logger_error {Mock} Mocked module error logger.
    #     '''

    #     # define the file path that will simulate a failure during genre update
    #     failed_file_path = self.genre_files["empty_mp3"]

    #     # Patch the __set_genre method to simulate a failure for the specified file path
    #     mock_set_genre.side_effect = lambda file_path, artist_genre: (
    #         (_ for _ in ()).throw(OSError("test error")) if file_path == failed_file_path else None
    #     )

    #     # attempt to update genres, expecting an OSError to be raised due to the simulated failure
    #     with self.assertRaisesRegex(OSError, "test error"):
    #         metadata.update_genres(self.genre, self.genre_csv)

    #     # verify that the error logger was called with the expected message and exception info
    #     mock_logger_error.assert_called_once_with("Exception OSError updating genres from CSV", exc_info=True)


    # def test_update_genres_from_csv_invalid_input(self):
    #     '''
    #     @brief Tests rejecting invalid genre-update inputs.

    #     @details Verifies invalid CSV content and missing paths do not modify copied audio files.

    #     @test Error case.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     # Prepare a valid CSV file for testing invalid input scenarios
    #     valid_csv_path = os.path.join(TESTS_PATH, "artist_genre_test.csv")
    #     self.addCleanup(shutil.copy, valid_csv_path, self.genre_csv)

    #     file_hashes = {}

    #     # Compute and store the initial hashes of the audio files to verify later that they remain unchanged
    #     for fixture_file in self.genre_files.values():
    #         with open(fixture_file, "rb") as audio_file:
    #             file_hashes[fixture_file] = hashlib.file_digest(audio_file, "sha256").hexdigest()

    #     # Define a set of invalid CSV contents to test error handling
    #     # blank test case: no genre specified
    #     # duplicate test case: same artist listed multiple times
    #     # header test case: incorrect CSV headers
    #     # unsorted test case: CSV entries not sorted by artist name
    #     invalid_csvs = {
    #         "blank": "artist name,artist genre\n38 Special,\n",
    #         "duplicate": "artist name,artist genre\n38 Special,Southern Rock\n38 Special,Rock\n",
    #         "header": "artist,genre\n38 Special,Southern Rock\n",
    #         "unsorted": "artist name,artist genre\nBear McCreary,Television/Film Score\n38 Special,Southern Rock\n"
    #     }

    #     # Iterate over each invalid CSV case and verify that it raises a ValueError
    #     for case_name, csv_contents in invalid_csvs.items():
    #         with self.subTest(case_name=case_name):
    #             with open(self.genre_csv, "w", encoding=UTF8, newline="") as csv_file:
    #                 csv_file.write(csv_contents)

    #             with self.assertRaises(ValueError):
    #                 metadata.update_genres(self.genre, self.genre_csv)

    #     # Verify that a missing music directory raises a ValueError
    #     with self.assertRaises(ValueError):
    #         metadata.update_genres(os.path.join(self.test_tld, "missing_music"), self.genre_csv)

    #     # Verify that a missing CSV file raises a ValueError
    #     with self.assertRaises(ValueError):
    #         metadata.update_genres(self.genre, os.path.join(self.test_tld, "missing.csv"))

    #     # Verify that the audio files remain unchanged by comparing their hashes
    #     for fixture_file, file_hash in file_hashes.items():
    #         with open(fixture_file, "rb") as audio_file:
    #             self.assertEqual(hashlib.file_digest(audio_file, "sha256").hexdigest(), file_hash)

    #     # Force garbage collection to ensure all file handles are released before test teardown
    #     gc.collect()


    def test_update_id3(self):
        '''
        @brief tests updating an id3 tags dictionary with newest year and disc value.

        @details Verifies that the ID3 tags dictionary is correctly updated with the newest year and disc value.

        @note ipsum lorem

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
            "TYER": "1900"
        }
        id3_date_values = set(["1962", "1963"])

        # need name mangling to access private method
        id3_tags = metadata._AudioMetadata__update_id3(id3_date_values, id3_input_tags)

        # add expected date and tpos to expected output
        id3_output_tags = copy.deepcopy(id3_input_tags)
        id3_output_tags["TYER"] = '1963'
        id3_output_tags["TPOS"] = "1/1"
        self.assertDictEqual(id3_tags, id3_output_tags)

        # change tags i/o dicts tpos values to test function NOT adding default tpos value
        id3_input_tags["TPOS"] = "2/3"
        id3_output_tags["TPOS"] = "2/3"
        id3_tags = metadata._AudioMetadata__update_id3(id3_date_values, id3_input_tags)
        self.assertDictEqual(id3_tags, id3_output_tags)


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
