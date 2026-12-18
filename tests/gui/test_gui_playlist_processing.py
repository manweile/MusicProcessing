'''
@class TestGuiPlaylistProcessing
@file test_gui_playlist_processing.py
@author Gerald Manweiler

@brief Defines the GUI tests for playlist processing.

@details Verifies the behavior of the GUI for playlist processing.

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
from unittest import TestCase                               # for creating test cases
from unittest.mock import patch                             # for mocking objects in tests

# Third-Party Modules
import wx                                                   # for wxPython GUI components

# Local Module Methods
from tests.support import copy_fixtures                     # for copying test fixtures to temporary directories
from tests.support import get_method_names                  # for direct test-suite construction
from tests.support import get_wx_app                        # for shared wx application instance

# Local Module Constants
from tests import TEST_FLAC_CREAM_POLITICIAN                # test data for Cream FLAC audio file
from tests import TEST_M4A_DAVIS                            # test data for M4A Joshua Davis audio file
from tests import TEST_M4A_EAGLES                           # test data for M4A Eagles audio file
from tests import TEST_MP3_10CC                             # test data for MP3 10cc audio file
from tests import TEST_MP3_ABBA                             # test data for MP3 ABBA audio file
from tests import TEST_MP3_GENESIS                          # test data for MP3 Genesis audio file
from tests import TEST_MP3_NO_METADATA                      # test data for MP3 file without metadata
from tests import TEST_WMA_CCR                              # test data for WMA CCR audio file
from tests import TEST_WMA_JOHN                             # test data for WMA Elton John audio file
from tests import TESTS_TLD                                 # test music directory

from src.core.constants import CSV_DIR                      # for the CSV directory path
from src.core.constants import CSV_EXT                      # for the CSV file extension

# Local Module Classes
from src.gui.wx_app import MainFrame                        # for the main GUI frame class

from src.models.audio_info import AudioArt                  # for handling audio artwork
from src.models.audio_info import AudioMetadata             # for handling audio metadata
from src.models.audio_info import AudioPlaylist             # for handling audio playlists
from src.models.audio_info import AudioUtilities            # for audio utility functions
from src.models.audio_normalize import AudioNormalization   # for audio normalization
from src.models.dir_processing import DirectoryProcessing   # for directory processing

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


class TestGuiPlaylistProcessing(TestCase):
    ''''
    @brief Tests for the GUI playlist processing functionality.

    @details Verifies that the GUI correctly handles playlist processing operations.<br>
    Consequently, suite only needs minimal test cases & fixtures to verify GUI behavior.<br>
    The playlist processing model testing is handled in the corresponding cli and model helper tests.
    '''

    def _destroy_frame(self):
        '''
        @brief Destroys the MainFrame instance if it exists.

        @details Ensures proper cleanup of the GUI frame to prevent resource leaks.

        @param self {TestGuiPlaylistProcessing} Test instance containing the frame to destroy.
        '''

        if self.frame:
            self.frame.Destroy()
            wx.YieldIfNeeded()


    def _wait_until(self, predicate, timeout=10):
        '''
        @brief Waits until a specified condition is met or a timeout occurs.

        @details Continuously checks the provided predicate function until it returns True or the timeout is reached.<br>
        Yields to the GUI event loop to keep the interface responsive.

        @param self {TestGuiPlaylistProcessing} Test instance invoking the wait.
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
        @brief Initializes data for for the GUI playlist processing tests.

        @details Initializes the wx.App instance and sets up the list of source file paths to be used in the tests.

        @param cls {TestGuiPlaylistProcessing} Test class receiving shared fixtures.
        '''

        # reuse the wx.App instance for the GUI tests, else could get a segmentation fault due to multiple wx.App instances
        cls.app = get_wx_app()

        # @todo add necessary paths here, such as source file paths for playlist processing tests


    def setUp(self):
        '''
        @brief Sets up the test environment for each test method.

        @details Creates temporary directories for prepped and generated files, patches the GENERATED_PATH, and initializes the MainFrame instance.

        @param self {TestGuiPlaylistProcessing} Test instance receiving the setup environment.
        '''

        temp_dir = tempfile.TemporaryDirectory(prefix="musicprocessing-gui-")
        self.addCleanup(temp_dir.cleanup)

        # @todo add any additional setup required for playlist processing tests, such as preparing source files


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


    def test_update_playlist_file_uses_its_destination(self):
        '''
        @brief Tests the destination passed when updating a playlist file.

        @details Verifies the file-specific destination is used instead of the directory-walk destination.

        @test Happy path and default destination.

        @param self {TestGuiPlaylistProcessing} Test instance.
        '''

        with tempfile.TemporaryDirectory() as temp_dir:
            playlist_file = os.path.join(temp_dir, "playlist.m3u")
            file_destination = os.path.join(temp_dir, "file-destination")
            os.mkdir(file_destination)
            with open(playlist_file, "w"):
                pass

            self.frame.updatePlaylistFileSrcPath.SetValue(playlist_file)
            self.frame.updatePlaylistDestPath.SetValue(temp_dir)

            for destination in (file_destination, ""):
                with self.subTest(destination=destination):
                    self.frame.updatePlaylistFileDestPath.SetValue(destination)
                    with patch.object(self.frame.taskRunner, "run_task") as run_task:
                        event = wx.CommandEvent(wx.EVT_BUTTON.typeId, self.frame.updatePlaylistFile.GetId())
                        self.frame.updatePlaylistFile.GetEventHandler().ProcessEvent(event)

                    run_task.assert_called_once_with(
                        self.frame.eventHandlers.playlist.update_playlist, playlist_file, destination or None
                    )


    def test_update_playlist_file_destination_browses_for_directory(self):
        '''
        @brief Tests the playlist file destination browse button.

        @details Verifies the button opens the directory browser for the file-specific destination.

        @test Happy path.

        @param self {TestGuiPlaylistProcessing} Test instance.
        '''

        with patch.object(self.frame.eventHandlers, "on_browse_dir") as browse_dir, \
                patch.object(self.frame.eventHandlers, "on_browse_file") as browse_file:
            event = wx.CommandEvent(wx.EVT_BUTTON.typeId, self.frame.updatePlaylistFileTarget.GetId())
            self.frame.updatePlaylistFileTarget.GetEventHandler().ProcessEvent(event)

        browse_file.assert_not_called()
        browse_dir.assert_called_once()
        self.assertIs(browse_dir.call_args.args[1], self.frame.updatePlaylistFileDestPath)


if __name__ == "__main__":
    '''
    @brief Run the TestGuiPlaylistProcessing test suite directly.

    @details Collects test methods, adds them to a suite, and executes the suite with a text runner.

    @note This test module can be run directly with `python tests/test_gui_playlist_processing.py`.

    @test Execution of the test suite.
    '''

    methods = get_method_names(TestGuiPlaylistProcessing)

    suite = unittest.TestSuite()
    for name in methods:
        suite.addTest(TestGuiPlaylistProcessing(name))

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)
