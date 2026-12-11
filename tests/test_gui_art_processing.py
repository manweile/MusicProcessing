'''
@class TestGuiArtProcessing
@file test_gui_art_processing.py
@author Gerald Manweiler

@brief Defines the GUI tests for art processing.

@details Verifies the behavior of the GUI for art processing.

@version 1.0.0
@date 2024-06-24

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

# Third-Party Modules
import wx                                                   # for wxPython GUI components

# Local Module Methods
from tests.support import get_method_names                  # for direct test-suite construction
from tests.support import get_wx_app                        # for shared wx application instance

# Local Module Constants
from src.core.constants import ALBUM_ART                    # for album art directory
from src.core.constants import FOLDER_ART                   # for album-art fixture filenames
from src.core.constants import MP3_EXT                      # for MP3 file-pattern extraction tests
from src.core.constants import MUSIC_TLD                    # top level directory for music files
from src.core.constants import RESULT_DIR                   # directory for storing test results
from src.core.constants import RESULT_EXT                   # file extension for result files

from src.core.paths import RESOURCES_PATH                   # path to static resource files

from tests import TEST_FLAC_MYLES                           # for FLAC album-art extraction tests
from tests import TEST_M4A_DAVIS                            # for M4A album-art extraction tests
from tests import TEST_MP3_ABBA                             # for MP3 album-art extraction tests
from tests import TEST_MP3_COLLINS                          # for MP3 album-art extraction tests
from tests import TEST_MP3_CRUSH                            # for MP3 album-art extraction tests
from tests import TEST_WMA_JOHN                             # for WMA stream album-art tests
from tests import TEST_TEMP_ROOT                            # temporary root directory for tests
from tests import TEST_TEMP_PREPPED                         # temporary prepped directory for tests
from tests import TEST_TEMP_GENERATED                       # temporary generated directory for tests
from tests import TEST_TEMP_CONVERTED                       # temporary converted directory for tests
from tests import TESTS_TLD                                 # for test music fixture paths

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


class TestGuiArtProcessing(TestCase):
    '''
    @brief Tests for the GUI art processing functionality.

    @details Verifies that the GUI correctly handle art processing operations, including art extraction and setting.
    '''

    def _copy_fixtures(self, fixtures: list[str], target: str):
        '''
        @brief Copies a test fixture to the prepped temporary directory.

        @details Ensures that the fixture is available in the isolated test environment.<br>
        Folder structure creation is level agnostic, replicating the relative path from the test root directory.

        @param self {TestAudioArt} The instance of the test class.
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


    def _destroy_frame(self):
        '''
        @brief Destroys the MainFrame instance if it exists.

        @details Ensures proper cleanup of the GUI frame to prevent resource leaks.

        @param self {TestGuiArtProcessing} Test instance containing the frame to destroy.
        '''

        if self.frame:
            self.frame.Destroy()
            wx.YieldIfNeeded()


    def _wait_until(self, predicate, timeout=10):
        '''
        @brief Waits until a specified condition is met or a timeout occurs.

        @details Continuously checks the provided predicate function until it returns True or the timeout is reached.<br>
        Yields to the GUI event loop to keep the interface responsive.

        @param self {TestGuiArtProcessing} Test instance invoking the wait.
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
        @brief Initializes data for for the GUI art processing tests.

        @details Initializes the wx.App instance and sets up the list of source file paths to be used in the tests.

        @param cls {TestGuiArtProcessing} Test class receiving shared fixtures.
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

        @note Not all test cases actually need all of the temporary top level directories.<br>
        It's just easier to do it for all test cases, the execution hit for test cases not requiring is minimal.

        @param self {TestGuiArtProcessing} Test instance receiving the setup environment.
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

        # create default output result location where reports will be stored
        self.result_files_dir = os.path.join(self.generated_files, RESULT_DIR)
        os.makedirs(self.result_files_dir, exist_ok=True)

        # create optional target folder for converted files and ensure cleanup after the test cases
        self.converted = os.path.join(self.temp_dir.name, TEST_TEMP_CONVERTED)
        os.makedirs(self.converted, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.converted, ignore_errors=True)

        # @todo mvc-refactoring will eventually change GENERATED_PATH

        # patch the GENERATED_PATH constant to point to the temporary generated directory
        # mock requires imported names must be patched where used, not where defined
        generated_path_patcher = patch("src.models.dir_processing.directory_processing.GENERATED_PATH", self.generated_files)
        generated_path_patcher.start()
        self.addCleanup(generated_path_patcher.stop)

        # get the function names for reporting purposes
        self.extract_album_art_name = art.extract_album_art.__name__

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


    def test_extract_album_art(self):
        '''
        @brief Test album-art extraction from an audio file.

        @details Simulates user interaction to verify extraction creates the expected album-art file.

        @note Test fixture must have valid art metadata tag and data for the audio file type.<br>
        Does create a co-located art file, fixture must be copied to temporary directory.

        @test Happy path.

        @param self {TestGuiArtProcessing} The instance of the test class.
        '''

        test_fixtures = [TEST_WMA_JOHN]
        self._copy_fixtures(test_fixtures, self.prepped)

        # find the path control and extract button for album-art extraction
        path_control = self.frame.FindWindowByName("extractArtFilePath")
        extract_button = self.frame.FindWindowByName("extractArtFile")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(extract_button)

        # set the source audio file for extraction and the expected album-art path
        relative_file_path = os.path.relpath(TEST_WMA_JOHN, TESTS_TLD)
        source = os.path.join(self.prepped, relative_file_path)

        expected_path = os.path.dirname(source)
        expected_art = os.path.join(expected_path, FOLDER_ART)

        # set the path control value to the source audio file and simulate clicking the extract button
        path_control.SetValue(source)
        wx.PostEvent(extract_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that album-art extraction has completed
        self._wait_until(lambda: f"{self.extract_album_art_name} completed." in self.frame.mainLog.GetValue())

        # verify that the expected album-art file exists
        self.assertTrue(os.path.isfile(expected_art), expected_art)


    def test_extract_album_art_exists(self):
        '''
        @brief Test album art extraction when album art already exists.

        @details Verifies extraction logs that the co-located Folder.jpg already exists.

        @note Test fixture must have a co-located art file, and preferably not have embedded art metadata.<br>
        Does not create or modify any album art files, does not need to copy test fixture.<br>
        Test is coupled to extraction function log output for verification.

        @test Edge case.

        @param self {TestAudioArt} The instance of the test class.
        '''

        input_audio = TEST_MP3_ABBA

        album_path = Path(input_audio).parent
        log_msg = f"{album_path} has a {FOLDER_ART}"

        # find the path control and extract button for album-art extraction
        path_control = self.frame.FindWindowByName("extractArtFilePath")
        extract_button = self.frame.FindWindowByName("extractArtFile")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(extract_button)

        # set the path control value to the source audio file and simulate clicking the extract button
        path_control.SetValue(input_audio)

        with self.assertLogs("src.models.audio_info.audio_art", level="INFO") as captured:
            wx.PostEvent(extract_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))
            self._wait_until(lambda: f"{self.extract_album_art_name} completed." in self.frame.mainLog.GetValue())

        self.assertEqual(len(captured.records), 1)
        self.assertEqual(captured.records[0].getMessage(), log_msg)


    def test_extract_walk(self):
        '''
        @brief Test album-art extraction from all valid audio files.

        @details Simulates user interaction to verify walk extraction creates artwork for prepared files without a pattern.

        @note Test fixtures must be one of each supported audio file type, with valid art metadata tag and data for the audio file type.<br>
        Does create a co-located art files, fixtures must be copied to temporary directory structures.

        @test Happy path.

        @param self {TestGuiArtProcessing} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_CRUSH]
        self._copy_fixtures(test_fixtures, self.prepped)

        # find the path control and extract button for album-art extraction from a directory
        path_control = self.frame.FindWindowByName("extractArtPath")
        extract_button = self.frame.FindWindowByName("extractArtDir")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(extract_button)

        # set the path control value to the prepared directory and simulate clicking the extract button
        path_control.SetValue(self.prepped)
        wx.PostEvent(extract_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # @todo get the func name instead
        # wait until the log indicates that walk extraction has completed
        self._wait_until(lambda: "extract_walk completed." in self.frame.mainLog.GetValue())

        # verify that the expected album art files exist for all prepared source files
        for source in test_fixtures:
            album_dir = os.path.join(self.prepped, os.path.relpath(os.path.dirname(source), TESTS_TLD))
            expected_art = os.path.join(album_dir, FOLDER_ART)
            self.assertTrue(os.path.isfile(expected_art), expected_art)


    def test_extract_walk_pattern(self):
        '''
        @brief Test album-art extraction with an MP3 file pattern.

        @details Simulates user interaction to verify walk extraction creates artwork only for matching prepared MP3 files.

        @note Test fixtures must be one of each supported audio file type, with valid art metadata tag and data for the audio file type.<br>
        Does create a co-located art files, fixtures must be copied to temporary directory structures.

        @test Happy path.

        @param self {TestGuiArtProcessing} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_CRUSH]
        self._copy_fixtures(test_fixtures, self.prepped)

        # find the path control, pattern choice, and extract button for album-art extraction from a directory
        path_control = self.frame.FindWindowByName("extractArtPath")
        pattern_choice = self.frame.FindWindowByName("extractArtChoice")
        extract_button = self.frame.FindWindowByName("extractArtDir")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(pattern_choice)
        self.assertIsNotNone(extract_button)

        # set the path control value, select the MP3 pattern, and simulate clicking the extract button
        path_control.SetValue(self.prepped)
        pattern_choice.SetStringSelection(MP3_EXT)
        wx.PostEvent(extract_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # @todo get the func name instead
        # wait until the log indicates that walk extraction has completed
        self._wait_until(lambda: "extract_walk completed." in self.frame.mainLog.GetValue())

        # verify that the expected album-art file exists for the MP3 album
        mp3_album_dir = os.path.join(self.prepped, os.path.relpath(os.path.dirname(TEST_MP3_CRUSH), TESTS_TLD))
        self.assertTrue(os.path.isfile(os.path.join(mp3_album_dir, FOLDER_ART)))

        # verify that no album-art files exist for non-MP3 albums
        for source in (TEST_FLAC_MYLES, TEST_M4A_DAVIS, TEST_WMA_JOHN):
            album_dir = os.path.join(self.prepped, os.path.relpath(os.path.dirname(source), TESTS_TLD))
            self.assertFalse(os.path.exists(os.path.join(album_dir, FOLDER_ART)))


    def test_set_album_art(self):
        '''
        @brief Test setting album-art files in an audio directory.

        @details Simulates user interaction to verify existing artwork is retained and matching artwork is copied from an isolated fixture.

        @note Audio test fixture must not have a valid art tag for the audio file type or have a co-located art file.<br>
        The art test fixture file name must correspond to the audio text fixture album name.<br>
        Does create a co-located art file, fixture must be copied to temporary directory.<br>
        Patch the GENERATED_PATH constant to point to the temporary generated directory.

        @test Happy path.

        @param self: (TestGuiArtProcessing) The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_COLLINS]
        self._copy_fixtures(test_fixtures, self.prepped)

        # @todo mvc-refactoring will eventually change generated_files

        # create temp default resource location; cleanup will handle directory itself & all subdirectories within it
        generated_files = os.path.join(self.temp_dir.name, "generated_files")
        album_art = os.path.join(generated_files, ALBUM_ART)
        os.makedirs(album_art, exist_ok=True)
        self.addCleanup(shutil.rmtree, generated_files, ignore_errors=True)

        # @todo get the album name from test fixture
        # copy in album art file fixture from repository resources
        album_art_fixture = os.path.join(RESOURCES_PATH, ALBUM_ART, "Best Of The Blues, Vol. 1.jpg")
        shutil.copy(album_art_fixture, album_art)

        # @todo mvc-refactoring will eventually change GENERATED_PATH

        # mock requires imported names must be patched where used, not where defined
        generated_path_patcher = patch("src.models.audio_info.audio_art.GENERATED_PATH", generated_files)
        generated_path_patcher.start()
        self.addCleanup(generated_path_patcher.stop)

        art.set_album_art(self.prepped)

        # find the path control and button for setting album art
        path_control = self.frame.FindWindowByName("setArtPath")
        set_button = self.frame.FindWindowByName("setArtDir")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(set_button)

        # set the path control value to the prepped directory and trigger the set album art action
        path_control.SetValue(self.prepped)
        wx.PostEvent(set_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # @todo get the func name instead
        # wait until the set_album_art process completes as indicated in the main log
        self._wait_until(lambda: "set_album_art completed." in self.frame.mainLog.GetValue())

        # verify that the expected album art files exist for all prepared source files
        for audio_file in test_fixtures:
            album_dir = os.path.join(self.prepped, os.path.relpath(os.path.dirname(audio_file), TESTS_TLD))
            expected_art = os.path.join(album_dir, FOLDER_ART)
            self.assertTrue(os.path.isfile(expected_art), expected_art)


if __name__ == "__main__":
    '''
    @brief Run the TestGuiArtProcessing test suite directly.

    @details Collects test methods, adds them to a suite, and executes the suite with a text runner.

    @note This test module can be run directly with `python tests/test_gui_art_processing.py`.

    @test Execution of the test suite.
    '''

    methods = get_method_names(TestGuiArtProcessing)

    suite = unittest.TestSuite()
    for name in methods:
        suite.addTest(TestGuiArtProcessing(name))

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)
