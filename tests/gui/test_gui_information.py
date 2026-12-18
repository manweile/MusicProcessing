'''
@class TestGuiInformation
@file test_gui_information.py
@author Gerald Manweiler

@brief Defines the GUI tests for audio information.

@details Verifies the behavior of the GUI for audio information.

@version 1.0.0
@date 2026-11-09

@copyright @showdate "%Y" GWN Software. All rights reserved.
'''

# Standard Modules
import os                                                   # for file and directory operations
import re                                                   # for regular expression operations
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
from src.core.constants import MP3_EXT                      # for the generic file extension
from src.core.constants import RESULT_DIR                   # for the result text directory
from src.core.constants import RESULT_EXT                   # for the result text file extension

from tests import TEST_FLAC_CREAM_BADGE                     # test data for FLAC Cream badge audio file
from tests import TEST_MP3_ABBA                             # test data for MP3 ABBA audio file
from tests import TEST_TEMP_ROOT                            # temporary root directory for tests
from tests import TEST_TEMP_CONVERTED                       # temporary prepped directory for tests
from tests import TEST_TEMP_GENERATED                       # temporary generated directory for tests
from tests import TESTS_TLD                                 # top level directory for tests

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


class TestGuiInformation(TestCase):
    ''''
    @brief Tests for GUI audio information functionality.

    @details Verifies that the GUI correctly handles audio information operations.<br>
    Consequently, suite only needs minimal test cases & fixtures to verify GUI behavior.<br>
    The audio information model testing is handled in the corresponding cli and model helper tests.
    '''

    def _destroy_frame(self):
        '''
        @brief Destroys the MainFrame instance if it exists.

        @details Ensures proper cleanup of the GUI frame to prevent resource leaks.

        @param self {TestGuiInformation} Test instance containing the frame to destroy.
        '''

        if self.frame:
            self.frame.Destroy()
            wx.YieldIfNeeded()


    def _wait_until(self, predicate, timeout=10):
        '''
        @brief Waits until a specified condition is met or a timeout occurs.

        @details Continuously checks the provided predicate function until it returns True or the timeout is reached.<br>
        Yields to the GUI event loop to keep the interface responsive.

        @param self {TestGuiInformation} Test instance invoking the wait.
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
        @brief Initializes data for for the GUI audio information tests.

        @details Initializes the wx.App instance and sets up the list of source file paths to be used in the tests.

        @param cls {TestGuiInformation} Test class receiving shared fixtures.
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

        @param self {TestGuiInformation} Test instance receiving the setup environment.
        '''

        # create temp prepped folder for source files and ensure cleanup after the test cases
        self.converted = os.path.join(self.temp_dir.name, TEST_TEMP_CONVERTED)
        os.makedirs(self.converted, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.converted, ignore_errors=True)

        # @todo mvc-refactoring will eventually change generated_files

        # create temp default output location; cleanup will handle directory itself & all subdirectories within it
        self.generated_files = os.path.join(self.temp_dir.name, TEST_TEMP_GENERATED)
        os.makedirs(self.generated_files, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.generated_files, ignore_errors=True)

        # create default output result location where reports will be stored
        self.result_files_dir = os.path.join(self.generated_files, RESULT_DIR)
        os.makedirs(self.result_files_dir, exist_ok=True)

        # @todo mvc-refactoring will eventually change GENERATED_PATH

        # patch the GENERATED_PATH constant to point to the temporary generated directory
        # mock requires imported names must be patched where used, not where defined
        generated_path_patcher = patch("src.models.dir_processing.directory_processing.GENERATED_PATH", self.generated_files)
        generated_path_patcher.start()
        self.addCleanup(generated_path_patcher.stop)

        self.get_media_info_walk_name = metadata.get_media_info_walk.__name__
        self.get_tags_walk_name = metadata.get_tags_walk.__name__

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


    def test_get_media_info_walk(self):
        '''
        @brief Tests getting media info (codec, duration, size, bitrate...) for audio files in top level directory.

        @details The function should correctly retrieve media information for all audio files in specified path.

        @note Ffmpeg version may affect the number of keys returned by ffprobe, so minimum key counts are used for validation.<br>
        Test is coupled to expected manual ffprobe key counts for test fixtures.<br>
        Test is couple to isolated test fixture paths.

        @test Happy path.

        @param self {TestGuiInformation} The instance of the test class.
        '''

        test_fixtures = [TEST_FLAC_CREAM_BADGE]
        copy_fixtures(test_fixtures, self.converted)

        # find the path control and get media info button
        path_control = self.frame.FindWindowByName("mediaInfoPath")
        get_info_button = self.frame.FindWindowByName("mediaInfoDir")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(get_info_button)

        # set the path control and get media info button and simulate clicking get media info button
        path_control.SetValue(self.converted)
        wx.PostEvent(get_info_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that get media info has completed
        self._wait_until(lambda: f"{self.get_media_info_walk_name} completed." in self.frame.mainLog.GetValue())

        # set expected file paths for comparison in the output text file
        flac_line = os.path.join(self.converted, os.path.relpath(TEST_FLAC_CREAM_BADGE, TESTS_TLD))

        # verify report file exists
        txt_filename = self.get_media_info_walk_name + RESULT_EXT
        txt_path = os.path.join(self.result_files_dir, txt_filename)
        output_exists = os.path.exists(txt_path)
        self.assertTrue(output_exists)

        # check for major values in the output text file
        with open(txt_path, "r") as f:
            lines = f.readlines()

        # Check that files are processed (file paths appear in output)
        self.assertTrue(any(flac_line in line for line in lines))

        # Check for minimum acceptable key counts (allowing for ffprobe version differences)
        # Older ffprobe versions output fewer fields so we check for minimum rather than exact counts
        file_key_thresholds = [
            (flac_line, 54)                            # Was 56 on Windows ffprobe; 54+ on Ubuntu is acceptable
        ]

        # Check each expected file's key count against the minimum threshold
        for expected_file_path, minimum_key_count in file_key_thresholds:
            matching_output_line = None

            # Find the line in the output that corresponds to the expected file path
            for output_line in lines:
                if expected_file_path in output_line:
                    matching_output_line = output_line
                    break

            self.assertIsNotNone(matching_output_line)

            # Extract key count from line like "path/to/file.ext has 37 keys"
            key_count_match = re.search(r'has (\d+) keys', matching_output_line)
            self.assertIsNotNone(key_count_match)

            key_count = int(key_count_match.group(1))
            self.assertGreaterEqual(key_count, minimum_key_count)


    def test_get_media_info_walk_pattern(self):
        '''
        @brief Tests getting media info (codec, duration, size, bitrate...) for audio files pattern.

        @details The function should correctly retrieve media information for all audio files matching the specified pattern in specified path.

        @note Ffmpeg version may affect the number of keys returned by ffprobe, so minimum key counts are used for validation.<br>
        Test is coupled to expected manual ffprobe key counts for test fixtures.

        @test Happy path.

        @param self {TestGuiInformation} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_ABBA, TEST_FLAC_CREAM_BADGE]
        copy_fixtures(test_fixtures, self.converted)

        # find the path control, pattern choice, and get media info button
        path_control = self.frame.FindWindowByName("mediaInfoPath")
        pattern_choice = self.frame.FindWindowByName("mediaInfoChoice")
        get_info_button = self.frame.FindWindowByName("mediaInfoDir")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(pattern_choice)
        self.assertIsNotNone(get_info_button)

        # set the path control, select the MP3 pattern, and simulate clicking get media info button
        path_control.SetValue(self.converted)
        pattern_choice.SetStringSelection(MP3_EXT)
        wx.PostEvent(get_info_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that get media info has completed
        self._wait_until(lambda: f"{self.get_media_info_walk_name} completed." in self.frame.mainLog.GetValue())

        # set expected file paths for comparison in the output text file
        mp3_line = os.path.join(self.converted, os.path.relpath(TEST_MP3_ABBA, TESTS_TLD))
        flac_line = os.path.join(self.converted, os.path.relpath(TEST_FLAC_CREAM_BADGE, TESTS_TLD))

        # verify report file exists
        txt_filename = self.get_media_info_walk_name + RESULT_EXT
        txt_path = os.path.join(self.result_files_dir, txt_filename)
        output_exists = os.path.exists(txt_path)
        self.assertTrue(output_exists)

        # check for major values in the output text file
        with open(txt_path, "r") as f:
            lines = f.readlines()

        # check that files are processed (file paths appear in output)
        self.assertTrue(any(mp3_line in line for line in lines))

        # check that non-pattern files are not included in the report
        self.assertFalse(any(flac_line in line for line in lines))

        # Check for minimum acceptable key counts (allowing for ffprobe version differences)
        # Older ffprobe versions output fewer fields so we check for minimum rather than exact counts
        file_key_thresholds = [(mp3_line, 37)]

        # Check each expected file's key count against the minimum threshold
        for expected_file_path, minimum_key_count in file_key_thresholds:
            matching_output_line = None

            # Find the line in the output that corresponds to the expected file path
            for output_line in lines:
                if expected_file_path in output_line:
                    matching_output_line = output_line
                    break

            self.assertIsNotNone(matching_output_line)

            # Extract key count from line like "path/to/file.ext has 37 keys"
            key_count_match = re.search(r'has (\d+) keys', matching_output_line)
            self.assertIsNotNone(key_count_match)

            key_count = int(key_count_match.group(1))
            self.assertGreaterEqual(key_count, minimum_key_count)


    def test_get_tags_walk(self):
        '''
        @brief Tests getting tags for audio files.

        @details The function should correctly retrieve all mutagen metadata tags for audio files in the specified path.

        @note Test fixture tag counts coupled to test fixtures.

        @test Happy path.

        @param self {TestGuiInformation} The instance of the test class.
        '''

        test_fixtures = [TEST_FLAC_CREAM_BADGE]
        copy_fixtures(test_fixtures, self.converted)

        # find the path control and get tag info button
        path_control = self.frame.FindWindowByName("mediaTagsPath")
        get_tags_button = self.frame.FindWindowByName("mediaTagsDir")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(get_tags_button)

        # set the path control and get tags info button and simulate clicking get tags info button
        path_control.SetValue(self.converted)
        wx.PostEvent(get_tags_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that get tags info has completed
        self._wait_until(lambda: f"{self.get_tags_walk_name} completed." in self.frame.mainLog.GetValue())

        flac_line = os.path.join(self.converted, os.path.relpath(TEST_FLAC_CREAM_BADGE, TESTS_TLD))

        txt_filename = self.get_tags_walk_name + RESULT_EXT
        txt_path = os.path.join(self.result_files_dir, txt_filename)
        output_exists = os.path.exists(txt_path)
        self.assertTrue(output_exists)

        with open(txt_path, "r") as f:
            lines = f.readlines()

        self.assertIn(f"{flac_line} has 22 FLAC tags\n", lines)


    def test_get_tags_walk_pattern(self):
        '''
        @brief Tests getting tags for audio files with input pattern.

        @details The function should correctly retrieve all metadata tags for audio files in the specified path.

        @note Test fixture tag counts coupled to test fixtures.

        @test Happy path.

        @param self {TestGuiInformation} The instance of the test class.
        '''

        test_fixtures = [TEST_FLAC_CREAM_BADGE, TEST_MP3_ABBA]
        copy_fixtures(test_fixtures, self.converted)

        # find the path control, pattern choice, and get tag info button
        path_control = self.frame.FindWindowByName("mediaTagsPath")
        pattern_choice = self.frame.FindWindowByName("mediaTagsChoice")
        get_tags_button = self.frame.FindWindowByName("mediaTagsDir")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(pattern_choice)
        self.assertIsNotNone(get_tags_button)

        # set the path control, select the pattern, and simulate clicking get tags info button
        path_control.SetValue(self.converted)
        pattern_choice.SetStringSelection(MP3_EXT)
        wx.PostEvent(get_tags_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that get tags info has completed
        self._wait_until(lambda: f"{self.get_tags_walk_name} completed." in self.frame.mainLog.GetValue())

        flac_line = os.path.join(self.converted, os.path.relpath(TEST_FLAC_CREAM_BADGE, TESTS_TLD))
        mp3_line = os.path.join(self.converted, os.path.relpath(TEST_MP3_ABBA, TESTS_TLD))

        txt_filename = self.get_tags_walk_name + RESULT_EXT
        txt_path = os.path.join(self.result_files_dir, txt_filename)
        output_exists = os.path.exists(txt_path)
        self.assertTrue(output_exists)

        with open(txt_path, "r") as f:
            lines = f.readlines()

        self.assertNotIn(f"{flac_line} has 22 FLAC tags\n", lines)
        self.assertIn(f"{mp3_line} has 9 MP3 tags\n", lines)


if __name__ == "__main__":
    '''
    @brief Run the TestGuiInformation test suite directly.

    @details Collects test methods, adds them to a suite, and executes the suite with a text runner.

    @note This test module can be run directly with `python tests/test_gui_information.py`.

    @test Execution of the test suite.
    '''

    methods = get_method_names(TestGuiInformation)

    suite = unittest.TestSuite()
    for name in methods:
        suite.addTest(TestGuiInformation(name))

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)
