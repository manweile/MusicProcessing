'''
@class TestGuiAudioConversion
@file test_gui_audio_conversion.py
@author Gerald Manweiler

@brief Defines the GUI tests audio conversion processing.

@details Verifies the behavior of the GUI for audio conversion processing.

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
from tests import TEST_TEMP_ROOT                            # temporary root directory for tests
from tests import TEST_TEMP_PREPPED                         # temporary prepped directory for tests
from tests import TEST_TEMP_GENERATED                       # temporary generated directory for tests
from tests import TEST_TEMP_CONVERTED                       # temporary converted directory for tests
from tests import TESTS_TLD                                 # test music directory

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


class TestGuiAudioConversion(TestCase):
    ''''
    @brief Tests for the GUI audio conversion functionality.

    @details Verifies the GUI correctly handles audio conversion operations.<br>
    Consequently, suite only needs minimal test cases & fixtures to verify GUI behavior.<br>
    The audio conversion processing model testing is handled in the corresponding cli and model helper tests.
    '''

    def _copy_all_fixtures(self, fixtures: list[str], target: str):
        '''
        @brief Copies an audio test fixture and its co-located folder art to the prepped temporary directory.

        @details Ensures that the fixtures are available in the isolated test environment.<br>
        Folder structure creation is level agnostic, replicating the relative path from the test root directory.

        @note Fixtures must have co-located folder art.<br>
        Function is coupled to temporary folder structures established in setUp method of the test class.

        @param self {TestGuiAudioConversion} The instance of the test class.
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

        @details Initializes the wx.App instance, creates & cleanups a temporary root directory for test fixtures.<br>
        The temporary root only needs to be created once for the entire test suite.

        @param cls {TestGuiAudioConversion} Test class receiving shared fixtures.
        '''

        # reuse the wx.App instance for the GUI tests, else could get a segmentation fault due to multiple wx.App instances
        cls.app = get_wx_app()

        # only need to create temp source folder once and add it to post cleanup
        cls.temp_dir = tempfile.TemporaryDirectory(prefix=TEST_TEMP_ROOT)
        cls.addClassCleanup(cls.temp_dir.cleanup)


    def setUp(self):
        '''
        @brief Sets up the test environment for each test method.

        @details Creates & cleanups temporary top level directories for test fixtures and outputs.<br>
        Individual test cases will use temporary top level directories to isolate their artifacts.<br>
        Initializes GUI components, event loop handling, and GUI cleanup for each test method.

        @note Not all test cases actually need all of the temporary top level directories.<br>
        It's just easier to do it for all test cases, the execution hit for test cases not requiring is minimal.

        @param self {TestGuiAudioConversion} Test instance receiving the setup environment.
        '''

        # create temp prepped folder for source files and ensure cleanup after the test cases
        self.prepped = os.path.join(self.temp_dir.name, TEST_TEMP_PREPPED)
        os.makedirs(self.prepped, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.prepped, ignore_errors=True)

        # create optional temp target folder for converted files and ensure cleanup after the test cases
        self.converted = os.path.join(self.temp_dir.name, TEST_TEMP_CONVERTED)
        os.makedirs(self.converted, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.converted, ignore_errors=True)

        # @todo mvc-refactoring will eventually change generated_files

        # create temp default output location; cleanup will handle directory itself & all subdirectories within it
        self.generated_files = os.path.join(self.temp_dir.name, TEST_TEMP_GENERATED)
        os.makedirs(self.generated_files, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.generated_files, ignore_errors=True)

        # create default output location where converted files will be stored
        self.music = os.path.join(self.generated_files, MUSIC_TLD)
        os.makedirs(self.music, exist_ok=True)

        # create result_files subdirectory where reports will be stored
        self.result_files_dir = os.path.join(self.generated_files, RESULT_DIR)
        os.makedirs(self.result_files_dir, exist_ok=True)

        # @todo mvc-refactoring will eventually change GENERATED_PATH

        # patch the GENERATED_PATH constant to point to the temporary generated directory
        # mock requires imported names must be patched where used, not where defined
        generated_path_patcher = patch("src.models.dir_processing.directory_processing.GENERATED_PATH", self.generated_files)
        generated_path_patcher.start()
        self.addCleanup(generated_path_patcher.stop)

        # get the function names for reporting purposes
        self.convert_file_name = metadata.convert_file.__name__
        self.convert_walk_name = metadata.convert_walk.__name__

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

        @details Verifies audio file was converted to mp3, created in default output location, and report file was generated.

        @note Test fixture must have a co-located album art file.<br>
        Test fixture audio file type must be supported for conversion.<br>
        Test fixture album folder name must match test fixture album metadata value.<br>
        Does create a converted mp3 file in the default target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestGuiAudioConversion} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_all_fixtures = [TEST_FLAC_CREAM_BADGE]
        self._copy_all_fixtures(test_all_fixtures, self.prepped)

        # specify the source and expected result files for conversion
        relative_file_path = os.path.relpath(TEST_FLAC_CREAM_BADGE, TESTS_TLD)
        source = os.path.join(self.prepped, relative_file_path)

        converted_mp3 = Path(relative_file_path).with_suffix(MP3_EXT)
        expected_audio = os.path.join(self.music, converted_mp3)

        report_path = os.path.join(self.result_files_dir, self.convert_file_name + RESULT_EXT)

        # find the source file path for the test
        path_control = self.frame.FindWindowByName("convertAudioFileSrcPath")
        convert_button = self.frame.FindWindowByName("convertAudioFile")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(convert_button)

        # set the source path in the GUI
        path_control.SetValue(source)
        # trigger the conversion by simulating a button click
        wx.PostEvent(convert_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # @todo get the func name instead
        # wait until the log indicates that conversion has completed
        self._wait_until(lambda: f"{self.convert_file_name} completed." in self.frame.mainLog.GetValue(), timeout=30)

        # verify that the expected converted file exists
        self.assertTrue(os.path.isfile(expected_audio), expected_audio)

        # verify the report file exists
        self.assertTrue(os.path.isfile(report_path), report_path)


    def test_convert_file_with_target(self):
        '''
        @brief Test case for converting an audio file with a specified target using the GUI.

        @details Verifies audio file was converted to mp3, created in optional output location, and report file was generated.

        @note Test fixture must have a co-located album art file.<br>
        Test fixture audio file type must be supported for conversion.<br>
        Test fixture album folder name must match test fixture album metadata value.<br>
        Does create a converted mp3 file in the optional target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestGuiAudioConversion} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_all_fixtures = [TEST_FLAC_CREAM_BADGE]
        self._copy_all_fixtures(test_all_fixtures, self.prepped)

        # specify the source, optional target, and expected result files for conversion
        relative_file_path = os.path.relpath(TEST_FLAC_CREAM_BADGE, TESTS_TLD)
        source = os.path.join(self.prepped, relative_file_path)
        target = os.path.join(self.music)

        # get the artist and album name dynamically, must handle any folder depth
        parts = relative_file_path.split(os.sep)[:-1]
        expected_path = os.path.join(target, *parts)
        expected_audio_name = os.path.basename(source).replace(FLAC_EXT, MP3_EXT)

        # set expected audio & report path
        expected_audio = os.path.join(expected_path, expected_audio_name)
        report_path = os.path.join(self.result_files_dir, self.convert_file_name + RESULT_EXT)

        # find the source & target path controls for the test
        path_control = self.frame.FindWindowByName("convertAudioFileSrcPath")
        target_control = self.frame.FindWindowByName("convertAudioFileDestPath")
        convert_button = self.frame.FindWindowByName("convertAudioFile")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(target_control)
        self.assertIsNotNone(convert_button)

        # set the source and target paths in the GUI
        path_control.SetValue(source)
        target_control.SetValue(target)
        # trigger the conversion by simulating a button click
        wx.PostEvent(convert_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that conversion has completed
        self._wait_until(lambda: f"{self.convert_file_name} completed." in self.frame.mainLog.GetValue(), timeout=30)

        # verify that the expected converted file exists
        self.assertTrue(os.path.isfile(expected_audio), expected_audio)

        # verify the report file exists
        self.assertTrue(os.path.isfile(report_path), report_path)


    def test_convert_walk(self):
        '''
        @brief Test case for converting an entire directory of audio files using the GUI.

        @details Verifies audio files were converted to mp3, created in default output location, and folder/files counts are correct.

        @note Test fixture must have a co-located album art file, and file types must be supported for conversion.<br>
        Test fixture audio file and co-located album art files must be copied to the temporary source folder.<br>
        Only last processed file is in report file, therefore not part of this test.<br>
        Does create converted mp3 files in the default output location.

        @test Happy path.

        @param self {TestGuiAudioConversion} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_fixtures = [TEST_FLAC_CREAM_BADGE]
        self._copy_all_fixtures(test_fixtures, self.prepped)

        # find the source & target path controls for the test
        path_control = self.frame.FindWindowByName("convertAudioSrcPath")
        convert_button = self.frame.FindWindowByName("convertAudioDir")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(convert_button)

        # set the source path in the GUI
        path_control.SetValue(self.prepped)
        # trigger the conversion by simulating a button click
        wx.PostEvent(convert_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # @todo get the func name instead
        # wait until the log indicates that conversion has completed
        self._wait_until(lambda: f"{self.convert_walk_name} completed." in self.frame.mainLog.GetValue(), timeout=30)

        # verify that converted files exist in the default output location
        for audio_file in test_fixtures:
            expected_mp3 = Path(os.path.relpath(audio_file, TESTS_TLD)).with_suffix(MP3_EXT)
            converted_file = os.path.join(self.music, expected_mp3)
            self.assertTrue(os.path.exists(converted_file))


    def test_convert_walk_with_target(self):
        '''
        @brief Test case for converting an entire directory of audio files with a specified target using the GUI.

        @details Verifies audio files were converted to mp3, created in optional output location, and folder/files counts are correct.

        @note Test fixture must have a co-located album art file, and file types must be supported for conversion.<br>
        Test fixture audio file and co-located album art files must be copied to the temporary source folder.<br>
        Only last processed file is in report file, therefore not part of this test.<br>
        Does create converted mp3 files in the optional output location.

        @test Happy path.

        @param self {TestGuiAudioConversion} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_fixtures = [TEST_FLAC_CREAM_BADGE]
        self._copy_all_fixtures(test_fixtures, self.prepped)

        # find the source & target path controls for the test
        path_control = self.frame.FindWindowByName("convertAudioSrcPath")
        target_control = self.frame.FindWindowByName("convertAudioDestPath")
        convert_button = self.frame.FindWindowByName("convertAudioDir")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(target_control)
        self.assertIsNotNone(convert_button)

        # set the source and target paths for conversion in the GUI
        path_control.SetValue(self.prepped)
        target_control.SetValue(self.converted)
        # trigger the conversion by simulating a button click
        wx.PostEvent(convert_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that conversion has completed
        self._wait_until(lambda: f"{self.convert_walk_name} completed." in self.frame.mainLog.GetValue(), timeout=30)

        # verify that converted files exist in the default output location
        for audio_file in test_fixtures:
            expected_mp3 = Path(os.path.relpath(audio_file, TESTS_TLD)).with_suffix(MP3_EXT)
            converted_file = os.path.join(self.converted, expected_mp3)
            self.assertTrue(os.path.exists(converted_file))


    def test_convert_walk_pattern(self):
        '''
        @brief Test audio conversion from all valid audio files with a specified type.

        @details Verifies specified audio files were converted to mp3, created in default output location, and folder/files counts are correct.

        @note Test fixture must have a co-located album art file, and file types must be supported for conversion.<br>
        Test fixture audio file and co-located album art files must be copied to the temporary source folder.<br>
        Only last processed file is in report file, therefore not part of this test.<br>
        Does create converted mp3 file in the optional output location.

        @test Happy path.

        @param self {TestGuiAudioConversion} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_fixtures = [TEST_FLAC_CREAM_BADGE]
        # don't care about the returned expected files and directories for this test
        self._copy_all_fixtures(test_fixtures, self.prepped)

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
        self._wait_until(lambda: f"{self.convert_walk_name} completed." in self.frame.mainLog.GetValue(), timeout=30)

        # verify that converted files exist in the default output location
        for audio_file in test_fixtures:
            expected_mp3 = Path(os.path.relpath(audio_file, TESTS_TLD)).with_suffix(MP3_EXT)
            converted_file = os.path.join(self.music, expected_mp3)
            self.assertTrue(os.path.exists(converted_file))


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
