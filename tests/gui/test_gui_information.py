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
import shutil                                               # for high-level file operations
import tempfile                                             # for creating temporary directories
import time                                                 # for time-related functions
import unittest                                             # for direct test-suite execution
from unittest import TestCase                               # for creating test cases
from unittest.mock import patch                             # for mocking objects in tests

# Third-Party Modules
import wx                                                   # for wxPython GUI components

# Local Module Methods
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


class TestGuiInformation(TestCase):
    ''''
    @brief Tests for the GUI audio information functionality.

    @details Verifies that the GUI correctly handles audio information operations, including displaying metadata, artwork, and playlist details.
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
        cls.temp_dir = tempfile.TemporaryDirectory(prefix="MusicProcessing--")
        cls.addClassCleanup(cls.temp_dir.cleanup)

        # @todo add necessary paths here, such as source file paths for audio information tests
        # GUI tests are about the UI/UX functionality, not the underlying model processing, only need minimal test fixtures


    def setUp(self):
        '''
        @brief Sets up the test environment for each test method.

        @details Creates temporary directories for prepped and generated files, patches the GENERATED_PATH, and initializes the MainFrame instance.

        @param self {TestGuiInformation} Test instance receiving the setup environment.
        '''
        self.prepped = os.path.join(self.temp_dir.name, "Prepped")
        os.makedirs(self.prepped, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.prepped, ignore_errors=True)

        # @todo add any additional setup required for information tests, such as preparing source files
        # # copy in the fixtures
        # for audio_file in self.prepped_src_file_paths:
        #     # determine the relative path of the audio file with respect to the test root directory
        #     relative_file_path = os.path.relpath(audio_file, TESTS_TLD)

        #     # don't need the filename, just the all the folder parts
        #     parts = relative_file_path.split(os.sep)[:-1]

        #     # create the target folders structure from the parts and copy audio with all metadata to it
        #     target_path = os.path.join(self.prepped, *parts)
        #     os.makedirs(target_path, exist_ok=True)
        #     target_file = os.path.join(target_path, os.path.basename(audio_file))
        #     shutil.copy2(audio_file, target_file)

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


    # @todo fix errors
    # @todo rewrite test to preferred setUp pattern;
    # @todo port to gui framework
    # def test_get_media_info_walk(self):
    #     '''
    #     @brief Tests getting media info (codec, duration, size, bitrate...) for audio files in top level directory.

    #     @details The function should correctly retrieve media information for all audio files located in top level directory of the specified path.

    #     @note ipsum lorem
    #     Ffmpeg version may affect the number of keys returned by ffprobe, so minimum key counts are used for validation.

    #     @test Happy path.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     # use the ConvertedMusic dir
    #     metadata.get_media_info_walk(self.converted, None)

    #     txt_filename = "get_media_info_walk" + RESULT_EXT
    #     txt_path = os.path.join(self.txt_dir, txt_filename)

    #     output_exists = os.path.exists(txt_path)
    #     self.assertTrue(output_exists)

    #     # check for major values in the output text file
    #     with open(txt_path, "r") as f:
    #         lines = f.readlines()

    #     # Check that files are processed (file paths appear in output)
    #     self.assertTrue(any(self.mp3_line in line for line in lines), f"File not found in output: {self.mp3_line}")
    #     self.assertTrue(any(self.wma_line in line for line in lines), f"File not found in output: {self.wma_line}")
    #     self.assertTrue(any(self.m4a_line in line for line in lines), f"File not found in output: {self.m4a_line}")
    #     self.assertTrue(any(self.flac_line in line for line in lines), f"File not found in output: {self.flac_line}")

    #     # Check for minimum acceptable key counts (allowing for ffprobe version differences)
    #     # Older ffprobe versions output fewer fields so we check for minimum rather than exact counts
    #     file_key_thresholds = [
    #         (self.mp3_line, 37),
    #         (self.wma_line, 36),
    #         (self.m4a_line, 54),                            # Was 56 on Windows ffprobe; 54+ on Ubuntu is acceptable
    #         (self.flac_line, 54)                            # Was 56 on Windows ffprobe; 54+ on Ubuntu is acceptable
    #     ]

    #     # Check each expected file's key count against the minimum threshold
    #     for expected_file_path, minimum_key_count in file_key_thresholds:
    #         matching_output_line = None

    #         # Find the line in the output that corresponds to the expected file path
    #         for output_line in lines:
    #             if expected_file_path in output_line:
    #                 matching_output_line = output_line
    #                 break

    #         self.assertIsNotNone(matching_output_line, f"File not found in output: {expected_file_path}")

    #         # Extract key count from line like "path/to/file.ext has 37 keys"
    #         key_count_match = re.search(r'has (\d+) keys', matching_output_line)
    #         self.assertIsNotNone(key_count_match, f"Could not parse key count from: {matching_output_line}")

    #         key_count = int(key_count_match.group(1))
    #         result_text = f"File has {key_count} keys, expected at least {minimum_key_count}: {expected_file_path}"
    #         self.assertGreaterEqual(key_count, minimum_key_count, result_text)


    # @todo rewrite test to preferred setUp pattern;
    # @todo port to GUI test framework
    # def test_get_media_info_walk_pattern(self):
    #     '''
    #     @brief Tests getting media info (codec, duration, size, bitrate...) for audio files pattern.

    #     @details The function should correctly retrieve media information for all audio files matching the specified pattern
    #     within the top level directory of the specified path.

    #     @note ipsum lorem

    #     @test Happy path.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     # use the ConvertedMusic dir
    #     metadata.get_media_info_walk(self.converted, MP3_EXT)

    #     txt_filename = "get_media_info_walk" + RESULT_EXT
    #     txt_path = os.path.join(self.txt_dir, txt_filename)
    #     output_exists = os.path.exists(txt_path)

    #     self.assertTrue(output_exists)

    #     # check for major values in the output text file
    #     with open(txt_path, "r") as f:
    #         lines = f.readlines()

    #     # Check that files are processed (file paths appear in output)
    #     self.assertTrue(any(self.mp3_line in line for line in lines), f"File not found in output: {self.mp3_line}")

    #     # Check for minimum acceptable key counts (allowing for ffprobe version differences)
    #     # Older ffprobe versions output fewer fields so we check for minimum rather than exact counts
    #     file_key_thresholds = [(self.mp3_line, 37)]

    #     # Check each expected file's key count against the minimum threshold
    #     for expected_file_path, minimum_key_count in file_key_thresholds:
    #         matching_output_line = None

    #         # Find the line in the output that corresponds to the expected file path
    #         for output_line in lines:
    #             if expected_file_path in output_line:
    #                 matching_output_line = output_line
    #                 break

    #         self.assertIsNotNone(matching_output_line, f"File not found in output: {expected_file_path}")

    #         # Extract key count from line like "path/to/file.ext has 37 keys"
    #         key_count_match = re.search(r'has (\d+) keys', matching_output_line)
    #         self.assertIsNotNone(key_count_match, f"Could not parse key count from: {matching_output_line}")

    #         key_count = int(key_count_match.group(1))
    #         result_text = f"File has {key_count} keys, expected at least {minimum_key_count}: {expected_file_path}"
    #         self.assertGreaterEqual(key_count, minimum_key_count, result_text)


    # @todo port to gui framework
    # @todo fix errors
    # @todo rewrite test to preferred setUp pattern;
    # def test_get_tags_walk(self):
    #     '''
    #     @brief Tests getting tags for audio files.

    #     @details The function should correctly retrieve all mutagen metadata tags for audio files in the specified path.

    #     @note ipsum lorem
    #     @test Happy path.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     txt_filename = "get_tags_walk" + RESULT_EXT
    #     txt_path = os.path.join(self.txt_dir, txt_filename)

    #     metadata.get_tags_walk(self.converted, None)

    #     with open(txt_path, "r") as f:
    #         lines = f.readlines()

    #     self.assertIn(f"{self.mp3_line} has 9 MP3 tags\n", lines)
    #     self.assertIn(f"{self.wma_line} has 31 ASF tags\n", lines)
    #     self.assertIn(f"{self.m4a_line} has 32 MP4 tags\n", lines)
    #     self.assertIn(f"{self.flac_line} has 22 FLAC tags\n", lines)


    # @todo port to gui framework
    # @todo rewrite test to preferred setUp pattern;
    # def test_get_tags_walk_pattern(self):
    #     '''
    #     @brief Tests getting tags for audio files with input pattern.

    #     @details The function should correctly retrieve all metadata tags for audio files in the specified path.

    #     @note ipsum lorem

    #     @test Happy path.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     txt_filename = "get_tags_walk" + RESULT_EXT
    #     txt_path = os.path.join(self.txt_dir, txt_filename)

    #     metadata.get_tags_walk(self.converted, MP3_EXT)

    #     with open(txt_path, "r") as f:
    #         lines = f.readlines()

    #     self.assertIn(f"{self.mp3_line} has 9 MP3 tags\n", lines)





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
