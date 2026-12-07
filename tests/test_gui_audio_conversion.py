'''
@class TestGuiAudioConversion
@file test_gui_audio_conversion.py
@author Gerald Manweiler

@brief Defines the GUI tests for audio conversion.

@details Verifies the behavior of the GUI for audio conversion.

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
from pathlib import Path                                    # for object-oriented filesystem paths
from unittest import TestCase                               # for creating test cases
from unittest.mock import patch                             # for mocking objects in tests

# Third-Party Modules
import wx                                                   # for wxPython GUI components

# Local Module Methods
from tests.support import get_method_names                  # for direct test-suite construction
from tests.support import get_wx_app                        # for shared wx application instance

# Local Module Constants
from src.core.constants import FLAC_EXT                     # file extension for FLAC audio files
from src.core.constants import FOLDER_ART                   # directory containing folder art images
from src.core.constants import MP3_EXT                      # file extension for MP3 audio files
from src.core.constants import MUSIC_TLD                    # for the default music target location
from src.core.constants import RESULT_DIR                   # for the CSV directory path
from src.core.constants import RESULT_EXT                   # for the CSV file extension

from tests import TEST_FLAC_CREAM_BADGE                     # test data for FLAC Cream badge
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


class TestGuiAudioConversion(TestCase):
    ''''
    @brief Tests for the GUI audio conversion functionality.

    @details Verifies that the GUI correctly handles audio conversion operations.<br>
    Testing the conversion process itself is handled in the corresponding model tests.
    '''

    def _destroy_frame(self):
        '''
        @brief Destroys the MainFrame instance if it exists.

        @details Ensures proper cleanup of the GUI frame to prevent resource leaks.

        @param self {TestGuiAudioConversion} Test instance containing the frame to destroy.
        '''

        if self.frame:
            self.frame.Destroy()
            wx.YieldIfNeeded()


    def _wait_until(self, predicate, timeout=10):
        '''
        @brief Waits until a specified condition is met or a timeout occurs.

        @details Continuously checks the provided predicate function until it returns True or the timeout is reached.<br>
        Yields to the GUI event loop to keep the interface responsive.

        @param self {TestGuiAudioConversion} Test instance invoking the wait.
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
        @brief Initializes data for for the GUI audio conversion tests.

        @details Initializes the wx.App instance and sets up the list of source file paths to be used in the test suite.<br>
        Tests are about GUI functionality, not the underlying conversion logic, so only need minimal set of source files for the tests.

        @param cls {TestGuiAudioConversion} Test class receiving shared fixtures.
        '''

        # reuse the wx.App instance for the GUI tests, else could get a segmentation fault due to multiple wx.App instances
        cls.app = get_wx_app()

        # only need to create temp source folder once and add it to post cleanup
        cls.temp_dir = tempfile.TemporaryDirectory(prefix="musicprocessing-gui-")
        cls.addClassCleanup(cls.temp_dir.cleanup)

        # test fixture must have co-located art file
        # GUI tests are about the UI/UX functionality, not the underlying model processing, only need minimal test fixtures
        cls.prepped_src_file_paths = [TEST_FLAC_CREAM_BADGE]


    def setUp(self):
        '''
        @brief Sets up the test environment for each test method.

        @details Specific test case setup, initialization, yielding to the GUI event loop, and cleanup of GUI components for each test method.

        @param self {TestGuiAudioConversion} Test instance receiving the setup environment.
        '''

        # create temp prepped folder for source files and ensure cleanup after the test cases
        self.prepped = os.path.join(self.temp_dir.name, "Prepped")
        os.makedirs(self.prepped, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.prepped, ignore_errors=True)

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

        # create optional temp target folder for converted files and ensure cleanup after the test cases
        self.target = os.path.join(self.temp_dir.name, "Converted")
        os.makedirs(self.target, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.target, ignore_errors=True)

        # @todo figure why "src.core.paths.GENERATED_PATH" causes failures in this test setup
        # patch the GENERATED_PATH constant to point to the temporary generated directory
        # using directory_processing because the underlying models are creating results files with functions from that class
        # @todo note that mvc-refactoring will eventually send results files to src/output/csv_files and result_files
        generated_path_patcher = patch("src.models.dir_processing.directory_processing.GENERATED_PATH", self.generated_files)
        generated_path_patcher.start()
        # ensure the GENERATED_PATH patch is cleaned up after the test cases
        self.addCleanup(generated_path_patcher.stop)

        # populate the prepped source directory with the source files and track expected files and directories paths
        self.expected_files = set()
        self.expected_dirs = set()

        # copy in the fixtures
        for audio_file in self.prepped_src_file_paths:
            # determine the relative path of the audio file with respect to the test root directory
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)

            # track the expected mp3 files
            expected_mp3 = Path(relative_file_path).with_suffix(MP3_EXT)
            self.expected_files.add(expected_mp3)

            # don't need the filename, just the all the folder parts
            parts = relative_file_path.split(os.sep)[:-1]

            # track the expected directories
            for i in range(1, len(parts) + 1):
                self.expected_dirs.add(Path(os.path.join(*parts[:i])))

            # create the target folders structure from the parts and copy audio with all metadata to it
            target_path = os.path.join(self.prepped, *parts)
            os.makedirs(target_path, exist_ok=True)
            target_file = os.path.join(target_path, os.path.basename(audio_file))
            shutil.copy2(audio_file, target_file)

            # copy the folder art into the target directory
            audio_cover = os.path.join(os.path.dirname(audio_file), FOLDER_ART)
            shutil.copy2(audio_cover, os.path.join(target_path, FOLDER_ART))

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


    def test_convert_file(self):
        '''
        @brief Test case for converting an audio file.

        @details Verifies audio file was converted to mp3, created in default output location, and report file was generated.<br>
        Test fixture must have co-located art file.

        @test Happy path.

        @param self {TestGUIAudioConversion} The instance of the test class.
        '''

        # find the source file path for the test
        path_control = self.frame.FindWindowByName("convertAudioFileSrcPath")
        convert_button = self.frame.FindWindowByName("convertAudioFile")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(convert_button)

        # specify the source and expected result files for conversion
        source = os.path.join(self.prepped, os.path.relpath(TEST_FLAC_CREAM_BADGE, TESTS_TLD))
        expected_audio = os.path.join(self.music_dir, "Cream", "Goodbye", "Cream-Badge.mp3")
        report_path = os.path.join(self.result_files_dir, "convert_file" + RESULT_EXT)

        # set the source path in the GUI
        path_control.SetValue(source)
        # trigger the conversion by simulating a button click
        wx.PostEvent(convert_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))
        # wait until the log indicates that conversion has completed
        self._wait_until(lambda: "convert_file completed." in self.frame.mainLog.GetValue(), timeout=30)

        # verify that the expected converted file exists
        self.assertTrue(os.path.isfile(expected_audio), expected_audio)

        # verify the report file exists
        self.assertTrue(os.path.isfile(report_path), report_path)


    def test_convert_file_with_target(self):
        '''
        @brief Test case for converting an audio file with a specified target using the GUI.

        @details Verifies audio file was converted to mp3, created in optional output location, and report file was generated.<br>
        Test fixture must have co-located art file.

        @test Happy path.

        @param self {TestGUIAudioConversion} The instance of the test class.
        '''

        # find the source & target path controls for the test
        path_control = self.frame.FindWindowByName("convertAudioFileSrcPath")
        target_control = self.frame.FindWindowByName("convertAudioFileDestPath")
        convert_button = self.frame.FindWindowByName("convertAudioFile")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(target_control)
        self.assertIsNotNone(convert_button)

        # specify the source, optional target, and expected result files for conversion
        relative_file_path = os.path.relpath(TEST_FLAC_CREAM_BADGE, TESTS_TLD)
        source = os.path.join(self.prepped, relative_file_path)
        target = os.path.join(self.music_dir)

        # get the artist and album name dynamically, must handle any folder depth
        parts = relative_file_path.split(os.sep)[:-1]
        expected_path = os.path.join(self.music_dir, *parts)
        expected_audio_name = os.path.basename(source).replace(".flac", ".mp3")

        # set expected audio & report path
        expected_audio = os.path.join(expected_path, expected_audio_name)
        report_path = os.path.join(self.result_files_dir, "convert_file" + RESULT_EXT)

        # set the source and target paths in the GUI
        path_control.SetValue(source)
        target_control.SetValue(target)
        # trigger the conversion by simulating a button click
        wx.PostEvent(convert_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))
        # wait until the log indicates that conversion has completed
        self._wait_until(lambda: "convert_file completed." in self.frame.mainLog.GetValue(), timeout=30)

        # verify that the expected converted file exists
        self.assertTrue(os.path.isfile(expected_audio), expected_audio)

        # verify the report file exists
        self.assertTrue(os.path.isfile(report_path), report_path)


    def test_convert_walk(self):
        '''
        @brief Test case for converting an entire directory of audio files using the GUI.

        @details Verifies audio files were converted to mp3, created in default output location, and folder/files counts are correct.<br>
        Test fixture must have co-located art file.

        @test Happy path.

        @param self {TestGUIAudioConversion} The instance of the test class.
        '''

        # find the source & target path controls for the test
        path_control = self.frame.FindWindowByName("convertAudioSrcPath")
        convert_button = self.frame.FindWindowByName("convertAudioDir")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(convert_button)

        # set the source path in the GUI
        path_control.SetValue(self.prepped)
        # trigger the conversion by simulating a button click
        wx.PostEvent(convert_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))
        # wait until the log indicates that conversion has completed
        self._wait_until(lambda: "convert_walk completed." in self.frame.mainLog.GetValue(), timeout=30)

        # collect all files and directories under the target path after conversion
        target_path = Path(self.music_dir)
        # list all entries under the target path recursively
        entries = list(target_path.rglob("*"))
        # separate the entries into files and directories relative to the target path
        leveled_files = {entry.relative_to(target_path) for entry in entries if entry.is_file()}
        leveled_dirs = {entry.relative_to(target_path) for entry in entries if entry.is_dir()}

        # verify the number of files and directories matches the expected count
        self.assertEqual(len(leveled_files), len(self.expected_files))
        self.assertEqual(len(leveled_dirs), len(self.expected_dirs))

        # verify the actual files and directories match the expected ones
        self.assertEqual(leveled_files, self.expected_files)
        self.assertEqual(leveled_dirs, self.expected_dirs)


    def test_convert_walk_with_target(self):
        '''
        @brief Test case for converting an entire directory of audio files with a specified target using the GUI.

        @details Verifies audio files were converted to mp3, created in optional output location, and folder/files counts are correct.<br>
        Test fixture must have co-located art file.

        @test Happy path.

        @param self {TestGUIAudioConversion} The instance of the test class.
        '''

        # find the source & target path controls for the test
        path_control = self.frame.FindWindowByName("convertAudioSrcPath")
        target_control = self.frame.FindWindowByName("convertAudioDestPath")
        convert_button = self.frame.FindWindowByName("convertAudioDir")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(target_control)
        self.assertIsNotNone(convert_button)

        # set the source and target paths for conversion in the GUI
        path_control.SetValue(self.prepped)
        target_control.SetValue(self.target)
        # trigger the conversion by simulating a button click
        wx.PostEvent(convert_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))
        # wait until the log indicates that conversion has completed
        self._wait_until(lambda: "convert_walk completed." in self.frame.mainLog.GetValue(), timeout=30)

        # collect all files and directories under the target path after conversion
        target_path = Path(self.target)
        # list all entries under the target path recursively
        entries = list(target_path.rglob("*"))
        # separate the entries into files and directories relative to the target path
        leveled_files = {entry.relative_to(target_path) for entry in entries if entry.is_file()}
        leveled_dirs = {entry.relative_to(target_path) for entry in entries if entry.is_dir()}

        # verify the number of files and directories matches the expected count
        self.assertEqual(len(leveled_files), len(self.expected_files))
        self.assertEqual(len(leveled_dirs), len(self.expected_dirs))

        # verify the actual files and directories match the expected ones
        self.assertEqual(leveled_files, self.expected_files)
        self.assertEqual(leveled_dirs, self.expected_dirs)


    def test_convert_walk_with_type(self):
        '''
        @brief Test audio conversion from all valid audio files with a specified type.

        @details Verifies specified audio files were converted to mp3, created in default output location, and folder/files counts are correct.<br>
        Test fixture must have co-located art file.

        @test Happy path.

        @param self {TestGuiAudioConversion} The instance of the test class.
        '''

        # find the source & target path controls for the test
        path_control = self.frame.FindWindowByName("convertAudioSrcPath")
        choice_control = self.frame.FindWindowByName("convertAudioChoice")
        convert_button = self.frame.FindWindowByName("convertAudioDir")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(choice_control)
        self.assertIsNotNone(convert_button)

        # set the source and file extension for conversion
        path_control.SetValue(self.prepped)
        choice_control.SetStringSelection(FLAC_EXT)
        # trigger the conversion by simulating a button click
        wx.PostEvent(convert_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))
        # wait until the log indicates that conversion has completed
        self._wait_until(lambda: "convert_walk completed." in self.frame.mainLog.GetValue(), timeout=30)

        # specify the expected result files for conversion
        expected_audio = os.path.join(self.music_dir, "Cream", "Goodbye", "Cream-Badge.mp3")
        report_path = os.path.join(self.result_files_dir, "convert_file" + RESULT_EXT)

        # verify that the expected converted file exists
        self.assertTrue(os.path.isfile(expected_audio), expected_audio)

        # verify the report file exists
        self.assertTrue(os.path.isfile(report_path), report_path)


if __name__ == "__main__":
    '''
    @brief Run the TestGuiAudioConversion test suite directly.

    @details Collects test methods, adds them to a suite, and executes the suite with a text runner.

    @note This test module can be run directly with `python tests/test_gui_audio_conversion.py`.

    @test Execution of the test suite.
    '''

    methods = get_method_names(TestGuiAudioConversion)

    suite = unittest.TestSuite()
    for name in methods:
        suite.addTest(TestGuiAudioConversion(name))

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)
