'''
@class TestGuiClipCheck
@file test_gui_clip_check.py
@author Gerald Manweiler

@brief Defines the GUI tests for clip checking.

@details Verifies the behavior of the GUI for clip checking.

@version 1.0.0
@date 2026-11-27

@copyright @showdate "%Y" GWN Software. All rights reserved.
'''

# Standard Modules
import os                                                   # for file and directory operations
import shutil                                               # for high-level file operations
import tempfile                                             # for creating temporary directories
import time                                                 # for time-related functions
import unittest                                             # for direct test-suite execution
# from pathlib import Path                                    # for test-fixture path manipulation
from unittest import TestCase                               # for creating test cases
from unittest.mock import patch                             # for patched subprocess calls

# Third Party Modules
import wx                                                   # for wxPython GUI components

# Local Module Methods
from tests.support import get_method_names                  # for direct test-suite construction
from tests.support import get_wx_app                        # for shared wx application instance

# Local Module Constants
from src.core.constants import MUSIC_TLD                    # for the default music target location
from src.core.constants import RESULT_DIR                   # for result text directory
from src.core.constants import RESULT_EXT                   # for result text extension

from tests import TEST_DIAMOND_RIO                          # for no-headroom clip-check input
from tests import TEST_LENNOX                               # for at-target-peak clip-check input
from tests import TEST_MP3_10CC                             # for EBU dynamic leveling test input
from tests import TEST_MP3_SMEAGOL                          # for RMS leveling test input
from tests import TESTS_TLD                                 # for audio utility fixture paths

# Local Module Classes
from src.gui.wx_app import MainFrame                        # for the main GUI frame class

from src.models.audio_info.audio_art import AudioArt        # for audio-art operations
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


class TestGuiClipCheck(TestCase):
    '''
    @brief Tests the GUI clip-check controls.

    @details Verifies that clip-check controls respond to user interactions.
    '''

    def _destroy_frame(self):
        '''
        @brief Destroys the MainFrame instance if it exists.

        @details Ensures proper cleanup of the GUI frame to prevent resource leaks.

        @param self {TestGuiClipCheck} Test instance containing the frame to destroy.
        '''

        if self.frame:
            self.frame.Destroy()
            wx.YieldIfNeeded()


    def _wait_until(self, predicate, timeout=10):
        '''
        @brief Waits until a specified condition is met or a timeout occurs.

        @details Continuously checks the provided predicate function until it returns True or the timeout is reached.<br>
        Yields to the GUI event loop to keep the interface responsive.

        @param self {TestGuiAudioLeveling} Test instance invoking the wait.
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
        @brief Initializes data for for the GUI audio leveling tests.

        @details Initializes the wx.App instance and sets up the list of source file paths to be used in the test suite.

        @param cls {TestGuiAudioLeveling} Test class receiving shared fixtures.
        '''

        # reuse the wx.App instance for the GUI tests, else could get a segmentation fault due to multiple wx.App instances
        cls.app = get_wx_app()

        # only need to create temp source folder once and add it to post cleanup
        cls.temp_dir = tempfile.TemporaryDirectory(prefix="musicprocessing-gui-")
        cls.addClassCleanup(cls.temp_dir.cleanup)

        # test fixtures, must be MP3 files, set must include MP3 files that give full range of results for clip check tests
        # GUI tests are about the UI/UX functionality, not the underlying model processing, only need minimal test fixtures
        cls.converted_src_file_paths = [TEST_DIAMOND_RIO]


    def setUp(self):
        '''
        @brief Sets up the test environment for each test method.

        @details Specific test case setup, initialization, yielding to the GUI event loop, and cleanup of GUI components for each test method.

        @param self {TestGuiAudioLeveling} Test instance receiving the setup environment.
        '''

        # create source folder for converted files and ensure cleanup after the test cases
        self.converted = os.path.join(self.temp_dir.name, "Converted")
        os.makedirs(self.converted, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.converted, ignore_errors=True)

        # create temp default output location; cleanup will handle directory itself & all subdirectories within it
        self.generated_files = os.path.join(self.temp_dir.name, "generated_files")
        os.makedirs(self.generated_files, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.generated_files, ignore_errors=True)

        # create default output location where converted files will be stored
        self.music_dir = os.path.join(self.generated_files, MUSIC_TLD)
        os.makedirs(self.music_dir, exist_ok=True)

        # create result_files subdirectory where reports will be stored
        self.result_files_dir = os.path.join(self.generated_files, RESULT_DIR)
        os.makedirs(self.result_files_dir, exist_ok=True)

        # @todo figure why "src.core.paths.GENERATED_PATH" causes failures in this test setup
        # patch the GENERATED_PATH constant to point to the temporary generated directory
        # using directory_processing because the underlying models are creating results files with functions from that class
        # @todo note that mvc-refactoring will eventually send results files to src/output/csv_files and result_files
        generated_path_patcher = patch("src.models.dir_processing.directory_processing.GENERATED_PATH", self.generated_files)
        generated_path_patcher.start()
        # ensure the GENERATED_PATH patch is cleaned up after the test cases
        self.addCleanup(generated_path_patcher.stop)

        # copy in the fixtures
        for audio_file in self.converted_src_file_paths:
            # determine the relative path of the audio file with respect to the test root directory
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)

            # don't need the filename, just the all the folder parts
            parts = relative_file_path.split(os.sep)[:-1]

            # create the target folders structure from the parts and copy audio with all metadata to it
            target_path = os.path.join(self.converted, *parts)
            os.makedirs(target_path, exist_ok=True)
            target_file = os.path.join(target_path, os.path.basename(audio_file))
            shutil.copy2(audio_file, target_file)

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


    def test_clip_check_walk(self):
        '''
        @brief Test for potential clipping and headroom analysis over a directory walk.

        @details Verifies the utility processes all audio fixtures in the top-level music directory.

        @test Happy path.

        @param self {TestGuiAudioLeveling} The instance of the test class.
        '''

        # find the source path controls for the test
        path_control = self.frame.FindWindowByName("clipCheckPath")
        clip_check_button = self.frame.FindWindowByName("clipCheckDir")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(clip_check_button)

        # set the source path in the GUI
        path_control.SetValue(self.converted)
        # trigger the clip check by simulating a button click
        wx.PostEvent(clip_check_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))
        # wait until the log indicates that clip check has completed
        self._wait_until(lambda: "clip_check_walk completed." in self.frame.mainLog.GetValue(), timeout=20)

        # report path to the output file
        report_path = os.path.join(self.result_files_dir, f"clip_check_file{RESULT_EXT}")

        # verify output txt file exists
        self.assertTrue(os.path.exists(report_path))

        # verify file contains expected leveling information
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn("no headroom", content)
        self.assertIn("peak leveling adjustment", content)
        self.assertIn("rms clipping amount", content)
        self.assertIn("ebu linear leveling adjustment", content)


    def test_clip_check_file(self):
        '''
        @brief Test for potential clipping and headroom analysis on a single file.

        @details Verifies the utility processes an individual audio fixture in the top-level music directory.

        @test Happy path.

        @param self {TestGuiClipCheck} The instance of the test class.
        '''

        # find the source path controls for the test
        path_control = self.frame.FindWindowByName("clipCheckFilePath")
        clip_check_button = self.frame.FindWindowByName("clipCheckFile")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(clip_check_button)

        # set the source path in the GUI
        converted_file = os.path.join(self.converted, "Diamond Rio", "Diamond Rio-Lyin' Eyes.mp3")
        path_control.SetValue(converted_file)
        # trigger the clip check by simulating a button click
        wx.PostEvent(clip_check_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))
        # wait until the log indicates that clip check has completed
        self._wait_until(lambda: "clip_check_file completed." in self.frame.mainLog.GetValue(), timeout=20)

        # report path to the output file
        report_path = os.path.join(self.result_files_dir, f"clip_check_file{RESULT_EXT}")

        # verify output txt file exists
        self.assertTrue(os.path.exists(report_path))

        # verify file contains expected leveling information
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn("no headroom", content)
        self.assertIn("peak leveling adjustment", content)
        self.assertIn("rms clipping amount", content)
        self.assertIn("ebu linear leveling adjustment", content)


if __name__ == "__main__":
    '''
    @brief Run the TestGuiClipCheck test suite directly.

    @details Collects test methods, adds them to a suite, and executes the suite with a text runner.

    @note This test module can be run directly with `python tests/test_gui_clip_check.py`.

    @test Execution of the test suite.
    '''

    methods = get_method_names(TestGuiClipCheck)

    suite = unittest.TestSuite()
    for name in methods:
        suite.addTest(TestGuiClipCheck(name))

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)
