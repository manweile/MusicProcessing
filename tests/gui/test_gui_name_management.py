'''
@class TestGuiNameManagement
@file test_gui_name_management.py
@author Gerald Manweiler

@brief Defines the GUI tests for name management.

@details Verifies the behavior of the GUI for name management.

@version 1.0.0
@date 2026-11-09

@copyright @showdate "%Y" GWN Software. All rights reserved.
'''

# Standard Modules
import csv                                                  # for reading CSV files
import os                                                   # for file and directory operations
import shutil                                               # for high-level file operations
import tempfile                                             # for creating temporary directories
import time                                                 # for time-related functions
import unittest                                             # for direct test-suite execution
from pathlib import Path                                    # for object-oriented filesystem paths
from unittest import TestCase                               # for creating test cases
from unittest.mock import patch                             # for mocking objects in tests

# Third-Party Modules
import wx                                                   # for wxPython GUI components

# Local Module Methods
from tests.support import copy_fixtures                     # for copying test fixtures to temporary directories
from tests.support import copy_fixtures_to_artists          # for copying test fixtures to artist directories
from tests.support import get_method_names                  # for direct test-suite construction
from tests.support import get_wx_app                        # for shared wx application instance

# Local Module Constants
from src.core.constants import CSV_DIR                      # for the CSV directory path
from src.core.constants import CSV_EXT                      # for the CSV file extension
from src.core.constants import MUSIC_TLD                    # top level directory for music files
from src.core.constants import RESULT_DIR                   # for the result text directory
# from src.core.constants import RESULT_EXT                   # for the result text extension
from src.core.constants import UTF8                         # utf-8 encoding constant

from tests import TEST_FLAC_CREAM_POLITICIAN                # test data for Cream FLAC audio file
from tests import TEST_M4A_ADELE                            # test data for M4A Adele audio file
# from tests import TEST_M4A_DAVIS                            # test data for M4A Joshua Davis audio file
# from tests import TEST_M4A_EAGLES                           # test data for M4A Eagles audio file
from tests import TEST_MP3_10CC                             # test data for MP3 10cc audio file
from tests import TEST_MP3_ABBA                             # test data for MP3 ABBA audio file
# from tests import TEST_MP3_COLLINS                          # test data for MP3 Collins audio file
from tests import TEST_MP3_DAUGHTRY                         # test data for MP3 Daughtry audio file
# from tests import TEST_MP3_GENESIS                          # test data for MP3 Genesis audio file
# from tests import TEST_MP3_NO_METADATA                      # test data for MP3 file without metadata
# from tests import TEST_WMA_CCR                              # test data for WMA CCR audio file
# from tests import TEST_WMA_JOHN                             # test data for WMA Elton John audio file
from tests import TEST_WMA_STYX                             # test data for WMA Styx audio file
from tests import TEST_TEMP_ROOT                            # temporary root directory for tests
from tests import TEST_TEMP_PREPPED                         # temporary prepped directory for tests
from tests import TEST_TEMP_GENERATED                       # temporary generated directory for tests
from tests import TESTS_TLD                                 # test music directory

# Local Module Classes
from src.gui.wx_app import MainFrame                        # for the main GUI frame class

from src.models.audio_info.audio_art import AudioArt        # for handling audio artwork
# for handling audio metadata
from src.models.audio_info.audio_metadata import AudioMetadata
# for handling audio playlists
from src.models.audio_info.audio_playlist import AudioPlaylist
# for audio utility functions
from src.models.audio_info.audio_utilities import AudioUtilities
# for audio normalization
from src.models.audio_normalize.audio_normalization import AudioNormalization
# for directory processing
from src.models.dir_processing.directory_processing import DirectoryProcessing

## @var art
# @brief AudioArt instance under test.
# @details Provides access to album-art functionality.
art = AudioArt()

## @var metadata
# @brief AudioMetadata instance under test.
# @details Provides access to audio metadata functionality.
metadata = AudioMetadata()

## @var normalization
# @brief AudioNormalization instance under test.
# @details Provides access to normalization functionality.
normalization = AudioNormalization()

## @var playlist
# @brief AudioPlaylist instance under test.
# @details Provides access to playlist parsing and path-update functionality.
playlist = AudioPlaylist()

## @var utilities
# @brief AudioUtilities instance under test.
# @details Provides access to audio utility functionality.
utilities = AudioUtilities()

## @var directory
# @brief DirectoryProcessing instance under test.
# @details Provides access to directory processing functionality.
directory = DirectoryProcessing()


class TestGuiNameManagement(TestCase):
    '''
    @brief Tests for the GUI name management functionality.

    @details Verifies that the GUI correctly handles name management operations, including adding, editing, and removing album folders.
    '''

    def _destroy_frame(self):
        '''
        @brief Destroys the MainFrame instance if it exists.

        @details Ensures proper cleanup of the GUI frame to prevent resource leaks.

        @param self {TestGuiNameManagement} Test instance containing the frame to destroy.
        '''

        if self.frame:
            self.frame.Destroy()
            wx.YieldIfNeeded()


    def _wait_until(self, predicate, timeout=10):
        '''
        @brief Waits until a specified condition is met or a timeout occurs.

        @details Continuously checks the provided predicate function until it returns True or the timeout is reached.<br>
        Yields to the GUI event loop to keep the interface responsive.

        @param self {TestGuiNameManagement} Test instance invoking the wait.
        @param predicate {Callable} Function that returns a boolean indicating if the condition is met.
        @param timeout {int} Maximum time to wait in seconds (default is 10).
        '''

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:
            wx.YieldIfNeeded()
            if predicate():
                return

            time.sleep(0.01)

        self.fail(f"Condition was not met within {timeout} seconds")


    @classmethod
    def setUpClass(cls):
        '''
        @brief Initializes data for for the GUI name management tests.

        @details Initializes the wx.App instance and sets up the list of source file paths to be used in the tests.

        @note Test fixtures must have an artist (fld) folder level.

        @param cls {TestGuiNameManagement} Test class receiving shared fixtures.
        '''

        # reuse the wx.App instance for the GUI tests, else could get a segmentation fault due to multiple wx.App instances
        cls.app = get_wx_app()

        # only need to create temp source folder once and add it to post cleanup
        cls.temp_dir = tempfile.TemporaryDirectory(prefix=TEST_TEMP_ROOT)
        cls.addClassCleanup(cls.temp_dir.cleanup)


    def setUp(self):
        '''
        @brief Sets up the test environment for each test method.

        @details Creates temporary directories for prepped and generated files, patches the GENERATED_PATH, and initializes the MainFrame instance.

        @param self {TestGuiNameManagement} Test instance receiving the setup environment.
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
        self.music = os.path.join(self.generated_files, MUSIC_TLD)
        os.makedirs(self.music, exist_ok=True)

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

        self.create_album_dirs_name = metadata.create_album_dirs.__name__
        self.normalize_filename_name = metadata.normalize_filename.__name__
        self.normalize_filename_walk_name = metadata.normalize_filename_walk.__name__
        self.rename_album_directories_name = metadata.rename_album_directories.__name__

        # initialize the MainFrame instance for the GUI tests
        self.frame = MainFrame(
            None,
            art=AudioArt(),
            directory=DirectoryProcessing(),
            metadata=AudioMetadata(),
            normalization=AudioNormalization(),
            utilities=AudioUtilities(),
            playlist=AudioPlaylist(),
        )

        # yield to the GUI event loop to ensure the frame is fully initialized
        wx.YieldIfNeeded()
        # add cleanup to destroy the frame after the test completes
        self.addCleanup(self._destroy_frame)


    def test_create_album_dirs(self):
        '''
        @brief Tests creating an album sub-directory in an artist directory.

        @details Simulates user interaction to verify creation of album folders and transfer of audio files into the album folders.

        @note Test fixtures must be in artist (fld) level folders.<br>
        Test fixtures must have album metadata with only valid characters.<br>
        Test fixtures album metadata must match the test fixtures album folder name.<br>
        Only the last processed file is in report file, therefore not part of this test.

        @test Happy path.

        @param self {TestGuiNameManagement} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_fixtures = [TEST_MP3_ABBA]
        copy_fixtures_to_artists(test_fixtures, self.prepped)

        # find the path control and add button for adding album folders
        path_control = self.frame.FindWindowByName("addAlbumsPath")
        add_button = self.frame.FindWindowByName("addAlbums")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(add_button)

        # set the path control value to the prepped directory and simulate clicking the add button
        path_control.SetValue(self.prepped)

        wx.PostEvent(add_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that album directories have been created
        self._wait_until(lambda: f"{self.create_album_dirs_name} completed." in self.frame.mainLog.GetValue())

        # expected album directories after creation, lazy method so don't have to hard code the expected paths manually
        # derived from the relative path of each test fixture, that's why album metadata must match album folder name of test fixture
        expected_rows = []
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

            # determine the original file path before it was moved to the album directory
            original_file = os.path.join(self.prepped, parts[0], os.path.basename(audio_file))
            expected_rows.append([original_file, parts[-1], parts[-1]])

        # read and verify the report file contains the expected rows
        report_path = os.path.join(self.csv_files_dir, self.create_album_dirs_name + CSV_EXT)
        with open(report_path, 'r', encoding=UTF8, newline='') as report_file:
            report_file.readline()
            reader = csv.reader(report_file, delimiter=';')
            next(reader)
            self.assertCountEqual(list(reader), expected_rows)


    def test_rename_album_directories(self):
        '''
        @brief tests renaming album directory from album metadata.

        @details Simulates user interaction to verify renaming in place of album folders.

        @note Test fixtures must have valid characters in album metadata.<br>
        The expected album names are coupled to the test fixture album metadata values.<br>
        Test fixtures must be in tld/fld/sld folders, and the sld must not match test fixture album metadata.

        @test Happy path

        @param self {TestGuiNameManagement} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_fixtures = [TEST_FLAC_CREAM_POLITICIAN, TEST_MP3_DAUGHTRY]
        copy_fixtures(test_fixtures, self.prepped)

        # find the path control and button for renaming album folders
        path_control = self.frame.FindWindowByName("renameAlbumsPath")
        rename_button = self.frame.FindWindowByName("renameAlbums")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(rename_button)

        # set the path control value to the prepped directory
        path_control.SetValue(self.prepped)
        wx.PostEvent(rename_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that the renaming process has completed
        self._wait_until(lambda: f"{self.rename_album_directories_name} completed." in self.frame.mainLog.GetValue())

        # confirm the expected album paths exist
        expected_albums = {"Cream": "The Best Of Cream", "Daughtry": "Leave This Town (Bonus Track Version)"}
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


    def test_normalize_filename(self):
        '''
        @brief Tests renaming an audio files using their album artist and title metadata.

        @details Simulates user interaction to verify that an audio file is renamed according to its album artist and title metadata.

        @note Test is coupled to fixture's source folder structure, album artist, and song title metadata.

        @test Happy path.

        @param self {TestGuiNameManagement} The instance of the test class.
        '''
        test_fixtures = [TEST_WMA_STYX]
        copy_fixtures(test_fixtures, self.prepped)

        # now normalize the filename according to metadata
        relative_file_path = os.path.relpath(TEST_WMA_STYX, TESTS_TLD)
        song_path = os.path.join(self.prepped, relative_file_path)

        # find the path control and button for renaming a single audio file
        path_control = self.frame.FindWindowByName("renameAudioFilePath")
        rename_button = self.frame.FindWindowByName("renameAudioFile")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(rename_button)

        # set the path control value and simulate clicking the rename button
        path_control.SetValue(song_path)
        wx.PostEvent(rename_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that the renaming process has completed
        self._wait_until(lambda: f"{self.normalize_filename_name} completed." in self.frame.mainLog.GetValue())

        # create the correct file name; this is drawn from the fixture's album artist and song title metadata
        renamed_file = os.path.join(self.prepped, "Styx", "Greatest Hits", "Styx-Lorelei.wma")

        # assert that the normalized filename exists
        self.assertTrue(os.path.isfile(renamed_file))

        # verify the csv report exists
        csv_path = os.path.join(self.csv_files_dir, self.normalize_filename_name + CSV_EXT)
        self.assertTrue(os.path.isfile(csv_path))

        # verify the csv contains the target file and renamed filenames
        with open(csv_path, "r", encoding=UTF8) as csv_file:
            reader = csv.reader(csv_file, delimiter=';')
            rows = list(reader)

        # Normalize paths for OS-agnostic comparison
        original = str(Path(song_path))
        normalized = str(Path(renamed_file))

        # create csv function 1st row is the separator declaration, 2nd row is the header, 3rd row contains the data
        # original filename is 3rd row 1st column, normalized filename is 3rd row 4th column
        csv_original = str(Path(rows[2][0]))
        csv_normalized = str(Path(rows[2][3]))

        self.assertEqual(original, csv_original)
        self.assertEqual(normalized, csv_normalized)


    def test_normalize_filename_walk(self):
        '''
        @brief Tests normalizing filenames during a directory walk.

        @details Simulates user interaction to verify all supported audio files are renamed.<br>

        @note Test is coupled to fixture's source folder structure, album artist, and song title metadata.

        @test Happy path.

        @param self {TestGuiNameManagement} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_10CC]
        copy_fixtures(test_fixtures, self.prepped)

        # find the path control and button for renaming files
        path_control = self.frame.FindWindowByName("renameFilesPath")
        rename_button = self.frame.FindWindowByName("renameFiles")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(rename_button)

        # set the path control value and simulate clicking the rename button
        path_control.SetValue(self.prepped)
        wx.PostEvent(rename_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that filename normalization has completed
        self._wait_until(lambda: f"{self.normalize_filename_walk_name} completed." in self.frame.mainLog.GetValue())

        # create the correct file name; this is drawn from the fixture's artist & album folders and song title metadata
        ten_cc_file = os.path.join(self.prepped, "10cc", "10cc", "10cc-Donna.mp3")

        # assert that the normalized filenames exist
        assert os.path.exists(ten_cc_file)


if __name__ == "__main__":
    '''
    @brief Run the TestGuiNameManagement test suite directly.

    @details Collects test methods, adds them to a suite, and executes the suite with a text runner.

    @note This test module can be run directly with `python tests/test_gui_name_management.py`.

    @test Execution of the test suite.
    '''

    methods = get_method_names(TestGuiNameManagement)

    suite = unittest.TestSuite()
    for name in methods:
        suite.addTest(TestGuiNameManagement(name))

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)
