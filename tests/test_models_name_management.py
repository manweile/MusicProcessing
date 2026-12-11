'''
@class TestModelsNameManagement
@file test_models_name_management.py
@author Gerald Manweiler

@brief Defines the GUI tests for name management.

@details Verifies the behavior of the GUI for name management.

@version 1.0.0
@date 2026-11-09

@copyright @showdate "%Y" GWN Software. All rights reserved.
'''

# Standard Modules
import os                                                   # for file and directory operations
import shutil                                               # for high-level file operations
import tempfile                                             # for creating temporary directories
import time                                                 # for time-related functions
import unittest                                             # for direct test-suite execution
from pathlib import Path                                    # for test-fixture path manipulation
from unittest import TestCase                               # for creating test cases
from unittest.mock import patch                             # for mocking objects in tests

# Local Module Methods
from tests.support import get_method_names                  # for direct test-suite construction

# Local Module Constants
from src.core.constants import CSV_DIR                      # for the CSV directory path
from src.core.constants import CSV_EXT                      # for the CSV file extension
from src.core.constants import MUSIC_TLD                    # top level directory for music files
from src.core.constants import RESULT_DIR                   # for the result text directory
from src.core.constants import RESULT_EXT                   # for the result text extension

from tests import TEST_FLAC_CREAM_POLITICIAN                # test data for Cream FLAC audio file
from tests import TEST_M4A_DAVIS                            # test data for M4A Joshua Davis audio file
from tests import TEST_M4A_EAGLES                           # test data for M4A Eagles audio file
from tests import TEST_MP3_10CC                             # test data for MP3 10cc audio file
from tests import TEST_MP3_ABBA                             # test data for MP3 ABBA audio file
from tests import TEST_MP3_COLLINS                          # test data for MP3 Collins audio file
from tests import TEST_MP3_DAUGHTRY                         # test data for MP3 Daughtry audio file
from tests import TEST_MP3_DIAMOND_RIO                      # test data for Diamond Rio audio file
from tests import TEST_MP3_GENESIS                          # test data for MP3 Genesis audio file
from tests import TEST_MP3_NO_METADATA                      # test data for MP3 file without metadata
from tests import TEST_WMA_CCR                              # test data for WMA CCR audio file
from tests import TEST_WMA_JOHN                             # test data for WMA Elton John audio file
from tests import TEST_TEMP_ROOT                            # temporary root directory for tests
from tests import TEST_TEMP_PREPPED                         # temporary prepped directory for tests
from tests import TEST_TEMP_GENERATED                       # temporary generated directory for tests
from tests import TEST_TEMP_CONVERTED                       # temporary converted directory for tests
from tests import TESTS_TLD                                 # top level directory for tests

# Local Module Classes
from src.models.audio_info import AudioMetadata             # for handling audio metadata

## @var metadata
# @brief AudioMetadata instance under test.
# @details Provides access to audio metadata functionality.
metadata = AudioMetadata()


class TestModelsNameManagement(TestCase):
    ''''
    @brief Test suite for AudioMetadata class.

    @details Verifies AudioMetadata name management operations.
    '''

    def _copy_fixtures(self, fixtures: list[str], target: str):
        '''
        @brief Copies test fixtures to artist directories in the target location.

        @details Ensures that the fixture is available in the isolated test environment.<br>
        Folder structure creation is level agnostic, replicating the entire relative path of fixtures.

        @param self {TestModelsNameManagement} The instance of the test class.
        @param fixtures {[str]} Path to the fixture file. Entries must be absolute path residing under test top-level directory (TESTS_TLD).
        @param target {str} Path to the target directory where fixtures should be copied.
        '''

        for audio_file in fixtures:
            # determine the relative path of the audio file with respect to the test root directory
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)

            # don't need the filename, just the all the folder parts
            parts = relative_file_path.split(os.sep)[:-1]

            # create the target folders structure from the parts and copy audio with all metadata to it
            target_path = os.path.join(target, *parts)
            os.makedirs(target_path, exist_ok=True)
            target_file = os.path.join(target_path, os.path.basename(audio_file))
            shutil.copy2(audio_file, target_file)


    def _copy_fixtures_to_artists(self, fixtures: list[str], target: str):
        '''
        @brief Copies test fixtures to artist directories in the target location.

        @details Ensures that the fixture is available in the isolated test environment.<br>
        Folder structure is limited to the artist (fld) level; album subdirectories are not considered.

        @param self {TestModelsNameManagement} The instance of the test class.
        @param fixtures {[str]} List of audio file paths to be copied. Fixtures must have an artist (fld) folder level.
        @param target {str} Path to the target directory where artist folders should be created.
        '''

        for audio_file in fixtures:
            # determine the relative path of the audio file with respect to the test root directory
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)

            # split out folder levels
            path_parts = relative_file_path.split(os.sep)

            # only want the artist (fld) level for the target directory
            artist = path_parts[0]
            target_path = os.path.join(target, artist)

            # now make the target directory if it doesn't exist and copy files
            os.makedirs(target_path, exist_ok=True)
            target_file = os.path.join(target_path, os.path.basename(audio_file))
            shutil.copy2(audio_file, target_file)


    @classmethod
    def setUpClass(cls):
        '''
        @brief Initializes data for test suite.

        @details Creates & cleanup a temporary root directory for test fixtures.<br>
        The temporary root only needs to be created once for the entire test suite.

        @param cls {TestModelsNameManagement} Test class receiving shared fixtures.
        '''

        # only need to create temp source folder once and add it to post cleanup
        cls.temp_dir = tempfile.TemporaryDirectory(prefix=TEST_TEMP_ROOT)
        cls.addClassCleanup(cls.temp_dir.cleanup)


    def setUp(self):
        '''
        @brief Sets up the test environment for each test method.

        @details Creates & cleanups temporary top level directories for test fixtures and outputs.<br>
        Individual test cases will use temporary top level directories to isolate their artifacts.<br>

        @note Not all test cases actually need all of the temporary top level directories.<br>
        It's just easier to do it for all test cases, the execution hit for test cases not requiring is minimal.

        @param self {TestModelsNameManagement} Test instance receiving the setup environment.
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

        # create default output CSV location where CSV reports will be stored
        self.csv_files_dir = os.path.join(self.generated_files, CSV_DIR)
        os.makedirs(self.csv_files_dir, exist_ok=True)

        # create default output result location where reports will be stored
        self.result_files_dir = os.path.join(self.generated_files, RESULT_DIR)
        os.makedirs(self.result_files_dir, exist_ok=True)

        # @todo mvc-refactoring will eventually change GENERATED_PATH

        # patch the GENERATED_PATH constant to point to the temporary generated directory
        # mock requires imported names must be patched where used, not where defined
        generated_path_patcher = patch("src.models.dir_processing.directory_processing.GENERATED_PATH", self.generated_files)
        generated_path_patcher.start()
        self.addCleanup(generated_path_patcher.stop)


    def test_create_album_dirs(self):
        '''
        @brief Tests creating album sub-directories in artist directories from audio file metadata.

        @details Verifies creation of album folders and transfer of audio files into the album folders.

        @note Test fixtures must be in artist (fld) level folders.<br>
        Test fixtures must have album metadata with only valid characters.<br>
        Test fixtures album metadata must match the test fixtures album folder name.<br>
        Only the last processed file is in report file, therefore not part of this test.

        @test Happy path.

        @param self {TestModelsNameManagement} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_fixtures = [TEST_MP3_ABBA, TEST_WMA_CCR, TEST_M4A_EAGLES]
        self._copy_fixtures_to_artists(test_fixtures, self.prepped)

        # no progress bar for unit test
        metadata.create_album_dirs(self.prepped, None)

        # expected album directories after creation, lazy method so don't have to hard code the expected paths manually
        # derived from the relative path of each test fixture, album metadata must match album folder name of test fixture
        for audio_file in test_fixtures:
            # determine the relative path of the audio file with respect to the test root directory
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)

            # don't need the filename, just the all the folder parts
            parts = relative_file_path.split(os.sep)[:-1]

            # create the expected folders structure and expected file
            expected_path = os.path.join(self.prepped, *parts)
            expected_file = os.path.join(expected_path, os.path.basename(audio_file))

            # confirm expected directory exists
            dir_exists = os.path.exists(expected_path)
            self.assertTrue(dir_exists)

            # confirm expected file exists
            file_exists = os.path.exists(expected_file)
            self.assertTrue(file_exists)


    def test_create_album_dir_sanitized(self):
        '''
        @brief Tests creating an album sub-directory in an artist directory from audio file metadata with invalid characters in the album name.

        @details Verifies creation of album folder with sanitized album name, transfer of audio file, and generation of corresponding report.

        @note Test fixtures must have invalid characters in album metadata.<br>
        Test fixtures must be in artist (fld) level folders.

        @test Happy path.

        @param self {TestModelsNameManagement} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_fixtures = [TEST_MP3_DIAMOND_RIO]
        self._copy_fixtures_to_artists(test_fixtures, self.prepped)

        # expected album directories after creation, hard coded to match expected sanitized album name
        expected_dir = os.path.join(self.prepped, "Diamond Rio", "Common Thread- The Songs of the Eagles")

        # get the expected file name from the audio file itself
        test_file = os.path.basename(TEST_MP3_DIAMOND_RIO)
        expected_file = os.path.join(expected_dir, test_file)

        # no progress bar for unit test
        metadata.create_album_dirs(self.prepped, None)

        # confirm expected directory exists
        dir_exists = os.path.exists(expected_dir)
        self.assertTrue(dir_exists)

        # confirm expected file exists
        file_exists = os.path.exists(expected_file)
        self.assertTrue(file_exists)

        # verify that the report for created album directories exists
        func_name = metadata.create_album_dirs.__name__
        report_path = os.path.join(self.generated_files, CSV_DIR, func_name + CSV_EXT)
        self.assertTrue(os.path.isfile(report_path))


    def test_rename_album_folders(self):
        '''
        @brief Tests renaming album sub-directories in artist directories from audio file metadata.

        @details Verifies renaming in place of album folders.

        @note Test fixtures must have valid characters in album metadata.<br>
        The expected album names are coupled to the test fixture album metadata values.<br>
        Test fixtures must be in artist and album (fld & sld) folders, and the sld must not match test fixture album metadata.

        @test Happy path

        @param self {TestModelNameManagement} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_fixtures = [TEST_FLAC_CREAM_POLITICIAN, TEST_MP3_DAUGHTRY]
        self._copy_fixtures(test_fixtures, self.prepped)

        # rename the album directories based on metadata
        metadata.rename_album_directories(self.prepped)

        # confirm the expected album paths exist
        expected_albums = {"Cream": "The Best of Cream", "Daughtry": "Leave This Town (Bonus Track Version)"}
        for audio_file in test_fixtures:
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)
            artist = relative_file_path.split(os.sep)[0]
            renamed_album = os.path.join(self.prepped, artist, expected_albums[artist])
            self.assertTrue(os.path.isdir(renamed_album), renamed_album)

        # confirm the originals does not exist anymore
        for audio_file in test_fixtures:
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)
            parts = relative_file_path.split(os.sep)[:-1]
            original_artist_album = os.path.join(self.prepped, *parts)
            self.assertFalse(os.path.exists(original_artist_album))


    def test_rename_album_dirs_no_metadata(self):
        '''
        @brief Tests renaming album sub-directories when audio files have no album metadata.

        @details Verifies that album folders are not renamed if the audio files lack album metadata.

        @note Test is coupled to log file being generated by the rename album directories function.<br>
        Test fixture must not have any metadata and must be valid audio file.<br>
        Does not rename album directory, does need to copy test fixture.<br>

        @test Error case.

        @param self {TestModelNameManagement} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_fixtures = [TEST_MP3_NO_METADATA]
        self._copy_fixtures(test_fixtures, self.prepped)

        # get the filepath from fixture
        test_fixture = TEST_MP3_NO_METADATA
        relative_file_path = os.path.relpath(test_fixture, TESTS_TLD)
        song_path = os.path.join(self.prepped, relative_file_path)

        # expected log message
        log_msg = f"{song_path} is missing metadata"
        with self.assertLogs() as captured:
            metadata.rename_album_directories(self.prepped)

        self.assertEqual(len(captured.records), 1)
        self.assertEqual(captured.records[0].getMessage(), log_msg)






    # @todo write test for renaming album sub-directories where test fixture album metadata missing.

    # @todo write test for renaming album folder where test fixture album metadata has invalid characters.

    # @todo write test for renaming album sub-directories where test fixtures will result in a naming collision
    # ie sanitized name would result in name collision with an existing album folder that wasn't created by this process run


    # # @todo rewrite test to preferred pattern, use unit test test_normalize_filename_walk when it is edited
    # def test_rename_files_walk(self):
    #     '''
    #     @brief Tests normalizing filenames during a directory walk.

    #     @details Verifies all supported audio files are renamed.

    #     @test Happy path.

    #     @param self {TestGuiNameManagement} The instance of the test class.
    #     '''

    #     # prepare a generated album-art file for the target album
    #     test_dir = os.path.join(self.prepped, "normalize_filename_walk")
    #     os.makedirs(test_dir)

    #     # @todo only need 1 test fixture fort GUI testing
    #     # copy the audio fixtures into the test directory with incorrect names
    #     audio_files = [
    #         (TEST_MP3_10CC, "10cc-Donna.mp3"),
    #         (TEST_FLAC_CREAM_POLITICIAN, "Cream-Politician.flac"),
    #         (TEST_M4A_DAVIS, "Joshua Davis-The Workingman’s Hymn.m4a"),
    #         (TEST_M4A_EAGLES, "The Eagles-Desperado.m4a"),
    #         (TEST_WMA_CCR, "Creedence Clearwater Revival-Fortunate Son.wma"),
    #         (TEST_WMA_JOHN, "Elton John-Saturday Night’s Alright (for Fighting).wma")
    #     ]

    #     # prepare lists to track the source and normalized file paths
    #     source_files = []
    #     normalized_files = []

    #     # copy the audio fixtures to the test directory with incorrect names and track their paths
    #     for index, (fixture, normalized_name) in enumerate(audio_files):
    #         _, file_ext = os.path.splitext(fixture)
    #         source_file = os.path.join(test_dir, f"incorrect-name-{index}{file_ext}")
    #         shutil.copy2(fixture, source_file)
    #         source_files.append(source_file)
    #         normalized_files.append(os.path.join(test_dir, normalized_name))

    #     # @todo not needed, this is tested in model unit tests
    #     # create a non-audio file to ensure it is not affected by the renaming process
    #     notes_file = os.path.join(test_dir, "notes.txt")
    #     with open(notes_file, "w", encoding="utf-8") as notes:
    #         notes.write("not an audio file")

    #     # verify that all source files have been removed after renaming
    #     for source_file in source_files:
    #         self.assertFalse(os.path.exists(source_file), source_file)

    #     # verify that all normalized files exist after renaming
    #     for normalized_file in normalized_files:
    #         self.assertTrue(os.path.isfile(normalized_file), normalized_file)

    #     # @todo not needed, this is tested in model unit tests
    #     # verify that the non-audio file remains unaffected by the renaming process
    #     self.assertTrue(os.path.isfile(notes_file), notes_file)

    #     # verify that the report for the normalized filename exists
    #     report_path = os.path.join(self.generated_files, CSV_DIR, "normalize_filename" + CSV_EXT)
    #     self.assertTrue(os.path.isfile(report_path))


    # # @todo rewrite test to preferred setUp pattern; import from unit test test_normalize_filename when it has been edited
    # def test_rename_file(self):
    #     '''
    #     @brief Tests renaming an audio file using its album artist and title metadata.

    #     @details Verifies that an audio file is renamed according to its album artist and title metadata.

    #     @test Happy path.

    #     @param self {TestModelsNameManagement} The instance of the test class.
    #     '''

    #     # prepare the test directory for renaming a single audio file
    #     test_dir = os.path.join(self.prepped, "rename_single_file")
    #     os.makedirs(test_dir)

    #     # define the source and normalized file paths for the test
    #     wrong_file = os.path.join(test_dir, "incorrect-name.mp3")
    #     normalized_file = os.path.join(test_dir, "10cc-Donna.mp3")
    #     shutil.copy2(TEST_MP3_10CC, wrong_file)

    #     self.assertFalse(os.path.exists(wrong_file), wrong_file)
    #     self.assertTrue(os.path.isfile(normalized_file), normalized_file)

    #     # verify that the report for the normalized filename exists
    #     report_path = os.path.join(self.generated_files, CSV_DIR, "normalize_filename" + CSV_EXT)
    #     self.assertTrue(os.path.isfile(report_path))



if __name__ == "__main__":
    '''
    @brief Run the TestGuiNameManagement test suite directly.

    @details Collects test methods, adds them to a suite, and executes the suite with a text runner.

    @note This test module can be run directly with `python tests/test_models_name_management.py`.

    @test Execution of the test suite.
    '''

    methods = get_method_names(TestModelsNameManagement)

    suite = unittest.TestSuite()
    for name in methods:
        suite.addTest(TestModelsNameManagement(name))

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)
