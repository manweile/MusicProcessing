'''
@class TestGuiAudioLeveling
@file test_gui_audio_leveling.py
@author Gerald Manweiler

@brief Defines the GUI tests for audio leveling.

@details Verifies the behavior of the GUI for audio leveling.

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
from pathlib import Path                                    # for filesystem path manipulations
from unittest import TestCase                               # for creating test cases
from unittest.mock import patch                             # for patched subprocess calls

# Third Party Modules
import wx                                                   # for wxPython GUI components

# Local Module Methods
from tests.support import copy_fixtures                     # for copying test fixture files
from tests.support import copy_fixtures_with_sets           # for copying test fixture files with sets
from tests.support import get_method_names                  # for direct test-suite construction
from tests.support import get_wx_app                        # for shared wx application instance

# Local Module Constants
from src.core.constants import LEVEL_EBU                    # for EBU normalization level type
from src.core.constants import LEVEL_PEAK                   # for peak normalization level type
from src.core.constants import LEVEL_RMS                    # for RMS normalization level type
from src.core.constants import MUSIC_TLD                    # for the default music target location
from src.core.constants import RESULT_DIR                   # for result text directory
from src.core.constants import RESULT_EXT                   # for the CSV file extension

from tests import TEST_MP3_ABBA                             # for peak normalization tests
from tests import TEST_MP3_CRUSH                            # for linear ebu normalization tests
from tests import TEST_MP3_DIAMOND_RIO                      # for clip check tests
from tests import TEST_MP3_SHORE                            # for RMS leveling test input
from tests import TEST_TEMP_ROOT                            # temporary root directory for tests
from tests import TEST_TEMP_CONVERTED                       # temporary converted audio directory for tests
from tests import TEST_TEMP_GENERATED                       # temporary generated directory for tests
from tests import TEST_TEMP_LEVELED                         # temporary leveled audio directory for tests
from tests import TESTS_TLD                                 # for audio utility fixture paths

# Local Module Classes
from src.gui.wx_app import MainFrame                        # for the main GUI frame class

from src.models.audio_info import AudioArt                  # for handling audio artwork
from src.models.audio_info import AudioMetadata             # for handling audio metadata
from src.models.audio_info import AudioPlaylist             # for handling audio playlists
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

## @var directory
# @brief DirectoryProcessing instance under test.
# @details Provides access to directory processing functionality.
directory = DirectoryProcessing()


class TestGuiAudioLeveling(TestCase):
    '''
    @brief Tests the GUI audio-leveling controls.

    @details Verifies the GUI correctly handles audio leveling operations.<br>
    Consequently, suite only needs minimal test cases & fixtures to verify GUI behavior.<br>
    The audio leveling model testing is handled in the corresponding cli and model helper tests.
    '''

    def _destroy_frame(self):
        '''
        @brief Destroys the MainFrame instance if it exists.

        @details Ensures proper cleanup of the GUI frame to prevent resource leaks.

        @param self {TestGuiAudioLeveling} Test instance containing the frame to destroy.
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
        cls.temp_dir = tempfile.TemporaryDirectory(prefix=TEST_TEMP_ROOT)
        cls.addClassCleanup(cls.temp_dir.cleanup)

        # test fixtures, must be MP3 files, set must include a variety of MP3 files for clip check tests
        # GUI tests are about the UI/UX functionality, not the underlying model processing, only need minimal test fixtures
        # cls.converted_src_file_paths = [TEST_MP3_ABBA, TEST_MP3_CRUSH, TEST_MP3_SHORE]

        # @todo original source from test models audio normalization suite
        # directory for "walk" type tests: D:\MusicProcessing\tests\NormalizedMusic
        # cls.normalized = os.path.join(TESTS_PATH, "NormalizedMusic")
        # @todo remove superseded by fixtures pattern
        # the path where converted files will be created D:\MusicProcessing\src\generated_files\Music
        # cls.norm_path = os.path.join(GENERATED_PATH, MUSIC_TLD)

        # @todo remove superseded by fixtures pattern
        # audio source files for walk tests; MUST have artist (fld) level in their directory structure; album (sld) is optional
        # cls.src_file_paths = [TEST_MP3_ABBA, TEST_MP3_CRUSH, TEST_MP3_SHORE]

        # @todo remove superseded by fixtures pattern
        #  for ebu normalization walk top level directory test
        # cls.normalized_results = []
        # cls.normalized_results.append(os.path.join(cls.norm_path, "Abba", "Waterloo", "ABBA-Waterloo.mp3"))
        # cls.normalized_results.append(os.path.join(cls.norm_path, "Crush", "Here", "Crush-Live.mp3"))
        # cls.normalized_results.append(
        #     os.path.join(
        #         cls.norm_path,
        #         "The Lord of the Rings",
        #         "The Two Towers",
        #         "Howard Shore-The Taming Of Smeagol.mp3",
        #     )
        # )

        # @todo remove superseded by fixtures pattern
        # copy input files to converted "walk" directory
        # for src_normalized in cls.src_file_paths:
        #     # get the audio file name w/o path
        #     # eg from D:\MusicProcessing\tests\Music\Abba\Waterloo\ABBA-Waterloo.mp3 -> ABBA-Waterloo.mp3
        #     file_name = os.path.basename(src_normalized)

        #     # get audio file parent path parts
        #     # eg D:\MusicProcessing\tests\Music\Abba\Waterloo
        #     # D:\, MusicProcessing, tests, Music, Abba, Waterloo
        #     file_path = Path(src_normalized)
        #     file_parent = file_path.parent
        #     path_parts = file_parent.parts

        #     # build up the artist & album path, from last 2 elements of file parent path parts
        #     # eg Abba, Waterloo -> Abba\Waterloo
        #     full_len = len(path_parts)
        #     artist_len = full_len - 2
        #     artist_album = ""
        #     for i in range(artist_len, full_len):
        #         artist_album = os.path.join(artist_album, path_parts[i])

        #     # create the destination directory
        #     # D:\MusicProcessing\tests\NormalizedMusic\Abba\Waterloo\
        #     dest_dir = os.path.join(cls.normalized, artist_album)
        #     os.makedirs(dest_dir, exist_ok=True)

        #     # create dest: D:\MusicProcessing\tests\NormalizedMusic\Abba\Waterloo\ABBA-Waterloo.mp3
        #     dest_path = os.path.join(dest_dir, file_name)

        #     # and copy
        #     shutil.copy(src_normalized, dest_path)

        # @todo remove moving to cli
        # cls.ebu_dynamic_src = TEST_MP3_ABBA
        # cls.ebu_dynamic_res = os.path.join(cls.norm_path, "Abba", "Waterloo", "ABBA-Waterloo.mp3")

        # @todo remove moving to cli
        # cls.ebu_linear_src = TEST_MP3_CRUSH
        # cls.ebu_linear_res = os.path.join(cls.norm_path, "Crush", "Here", "Crush-Live.mp3")

        # @todo remove moving to cli
        # cls.max_vol_src = TEST_MP3_X
        # cls.peak_max_vol_res = "X Ambassadors-Renegades.mp3 is already at target peak: -3.00 dB, peak normalization not needed"
        # cls.rms_max_vol_res = f"X Ambassadors-Renegades.mp3 is already at target rms: {float(TP):.2f} dB, rms normalization not needed"

        # @todo remove moving to cli/gui
        # cls.peak_src = TEST_MP3_CRUSH
        # cls.peak_res = os.path.join(cls.norm_path, "Crush", "Here", "Crush-Live.mp3")
        # cls.peak_clipping_res = f"clips by 1.0 dB in {cls.peak_res}"

        # @todo remove moving to cli
        # cls.rms_clipping_src = TEST_MP3_CRUSH
        # rms_clipping_path = os.path.join(cls.norm_path, "Crush", "Here", "Crush-Live.mp3")
        # cls.rms_clipping_res = f"clips by 11.00 dB in {rms_clipping_path}"

        # @todo remove both, moving to cli/gui
        # cls.rms_src = TEST_MP3_SHORE
        # cls.rms_res = os.path.join(cls.norm_path, "The Lord of the Rings", "The Two Towers", "Howard Shore-The Taming Of Smeagol.mp3")


    def setUp(self):
        '''
        @brief Sets up the test environment for each test method.

        @details Creates & cleanups temporary top level directories for test fixtures and outputs.<br>
        Individual test cases will use temporary top level directories to isolate their artifacts.<br>
        Initializes GUI components, event loop handling, and GUI cleanup for each test method.

        @note Not all test cases actually need all of the temporary top level directories.<br>
        It's just easier to do it for all test cases, the execution hit for test cases not requiring is minimal.

        @param self {TestGuiAudioLeveling} Test instance receiving the setup environment.
        '''

        # create source folder for converted files and ensure cleanup after the test cases
        self.converted = os.path.join(self.temp_dir.name, TEST_TEMP_CONVERTED)
        os.makedirs(self.converted, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.converted, ignore_errors=True)

        # create optional target folder for leveled files and ensure cleanup after the test cases
        self.leveled = os.path.join(self.temp_dir.name, TEST_TEMP_LEVELED)
        os.makedirs(self.leveled, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.leveled, ignore_errors=True)

        # @todo mvc-refactoring will eventually change generated_files

        # create temp default output location; cleanup will handle directory itself & all subdirectories within it
        self.generated_files = os.path.join(self.temp_dir.name, TEST_TEMP_GENERATED)
        os.makedirs(self.generated_files, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.generated_files, ignore_errors=True)

        # create default output location where converted files will be stored
        self.music_dir = os.path.join(self.generated_files, MUSIC_TLD)
        os.makedirs(self.music_dir, exist_ok=True)

        # create result_files subdirectory where reports will be stored
        self.result_files_dir = os.path.join(self.generated_files, RESULT_DIR)
        os.makedirs(self.result_files_dir, exist_ok=True)

        # @todo mvc-refactoring will eventually change GENERATED_PATH

        # patch the GENERATED_PATH constant to point to the temporary generated directory
        # mock requires imported names must be patched where used, not where defined
        generated_path_patcher = patch("src.models.dir_processing.directory_processing.GENERATED_PATH", self.generated_files)
        generated_path_patcher.start()
        self.addCleanup(generated_path_patcher.stop)

        self.clip_check_file_name = normalization.clip_check_file.__name__
        self.clip_check_walk_name = normalization.clip_check_walk.__name__
        self.ebu_normalize_file_name = normalization.ebu_normalize_file.__name__
        self.peak_normalize_file_name = normalization.peak_normalize_file.__name__
        self.rms_normalize_file_name = normalization.rms_normalize_file.__name__
        self.level_normalize_walk_name = normalization.level_normalize_walk.__name__

        # initialize the MainFrame instance for the GUI tests
        self.frame = MainFrame(
            None,
            art=AudioArt(),
            directory=DirectoryProcessing(),
            metadata=AudioMetadata(),
            normalization=AudioNormalization(),
            playlist=AudioPlaylist(),
        )

        # yield to the GUI event loop to ensure the frame is fully initialized
        wx.YieldIfNeeded()
        # add cleanup to destroy the frame after the test completes
        self.addCleanup(self._destroy_frame)


    def test_clip_check_file(self):
        '''
        @brief Test for potential clipping and headroom analysis on a single file.

        @details Simulates user interaction to verify the specified MP3 file is analyzed for potential clipping and headroom.

        @note Test coupled to actual ffmpeg loudnorm and volumedetect filter results for test fixture.<br>
        Test fixture must be mp3 audio file with valid headroom, leveling, and clipping characteristics.

        @test Happy path.

        @param self {TestGuiAudioLeveling} The instance of the test class.
        '''

        test_fixture = [TEST_MP3_DIAMOND_RIO]
        copy_fixtures(test_fixture, self.converted)

        # specify the source path for the test
        relative_file_path = os.path.relpath(TEST_MP3_DIAMOND_RIO, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        # report path to the output file
        report_path = os.path.join(self.result_files_dir, f"{self.clip_check_file_name}{RESULT_EXT}")

        # find the source path controls for the test
        path_control = self.frame.FindWindowByName("clipCheckFilePath")
        clip_check_button = self.frame.FindWindowByName("clipCheckFile")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(clip_check_button)

        # set the source path in the GUI
        path_control.SetValue(source)
        # trigger the clip check by simulating a button click
        wx.PostEvent(clip_check_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that clip check has completed
        self._wait_until(lambda: f"{self.clip_check_file_name} completed." in self.frame.mainLog.GetValue(), timeout=20)

        # verify output txt file exists
        self.assertTrue(os.path.exists(report_path))

        # verify file contains expected leveling information
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn("no headroom", content)
        self.assertIn("peak leveling adjustment", content)
        self.assertIn("rms clipping amount", content)
        self.assertIn("ebu linear leveling adjustment", content)


    def test_clip_check_walk(self):
        '''
        @brief Test for potential clipping and headroom analysis over a directory walk.

        @details Simulates user interaction to verify all audio files analyzed for potential clipping and headroom.

        @note Test coupled to actual ffmpeg loudnorm and volumedetect filter results for test fixture.<br>
        Test fixture must be mp3 audio file with valid headroom, leveling, and clipping characteristics.

        @test Happy path.

        @param self {TestGuiAudioLeveling} The instance of the test class.
        '''

        test_fixture = [TEST_MP3_DIAMOND_RIO]
        copy_fixtures(test_fixture, self.converted)

        # report path to the output file; clip check walk uses the same report file name as clip check file
        report_path = os.path.join(self.result_files_dir, f"{self.clip_check_file_name}{RESULT_EXT}")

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
        self._wait_until(lambda: f"{self.clip_check_walk_name} completed." in self.frame.mainLog.GetValue(), timeout=20)

        # verify output txt file exists
        self.assertTrue(os.path.exists(report_path))

        # verify file contains expected leveling information
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn("no headroom", content)
        self.assertIn("peak leveling adjustment", content)
        self.assertIn("rms clipping amount", content)
        self.assertIn("ebu linear leveling adjustment", content)


    def test_ebu_level_file(self):
        '''
        @brief Test dynamic EBU normalization for an audio file.

        @details Simulates user interaction and verifies EBU normalization creates the expected output file.

        @note Test fixture requires linear ebu leveling.<br>
        Test fixture must be mp3 file with valid headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the normalization process.<br>
        Does create a leveled mp3 file in the default target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestGuiAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_CRUSH]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_CRUSH, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        leveled_file = os.path.join(self.music_dir, relative_file_path)
        report_path = os.path.join(self.result_files_dir, f"{self.ebu_normalize_file_name}{RESULT_EXT}")
        input_path_basename = os.path.basename(source)

        # find the source & file type controls for the test
        path_control = self.frame.FindWindowByName("levelAudioFileSrcPath")
        choice_control = self.frame.FindWindowByName("levelAudioFileChoice")
        level_button = self.frame.FindWindowByName("levelAudioFile")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(choice_control)
        self.assertIsNotNone(level_button)

        # set the source and level type for the test
        path_control.SetValue(source)
        choice_control.SetStringSelection(LEVEL_EBU)
        # trigger the conversion by simulating a button click
        wx.PostEvent(level_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that conversion has completed
        self._wait_until(lambda: f"{self.ebu_normalize_file_name} completed." in self.frame.mainLog.GetValue(), timeout=45)

        # verify leveled file and report file exist
        self.assertTrue(os.path.exists(leveled_file))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says dynamic EBU leveling was applied
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn(f"Successful linear normalization on {input_path_basename}", content)


    def test_peak_level_file(self):
        '''
        @brief Test peak normalization for an audio file.

        @details Simulates user interaction and verifies peak normalization creates the expected output file.

        @note Test fixture requires peak leveling.<br>
        Test fixture must be mp3 file with valid headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the normalization process.<br>
        Does create a leveled mp3 file in the default target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestGuiAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_ABBA]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_ABBA, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        leveled_file = os.path.join(self.music_dir, relative_file_path)
        report_path = os.path.join(self.result_files_dir, f"{self.peak_normalize_file_name}{RESULT_EXT}")
        input_path_basename = os.path.basename(source)

        # find the source & file type controls for the test
        path_control = self.frame.FindWindowByName("levelAudioFileSrcPath")
        choice_control = self.frame.FindWindowByName("levelAudioFileChoice")
        level_button = self.frame.FindWindowByName("levelAudioFile")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(choice_control)
        self.assertIsNotNone(level_button)

        # set the source, target and level type for the test
        path_control.SetValue(source)
        choice_control.SetStringSelection(LEVEL_PEAK)
        # trigger the conversion by simulating a button click
        wx.PostEvent(level_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that conversion has completed
        self._wait_until(lambda: f"{self.peak_normalize_file_name} completed." in self.frame.mainLog.GetValue(), timeout=45)

        # verify leveled file and report file exist
        self.assertTrue(os.path.exists(leveled_file))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says peak leveling was applied
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn(f"Successful peak normalization on {input_path_basename}", content)


    def test_rms_level_file(self):
        '''
        @brief Test RMS normalization for an audio file.

        @details Simulates user interaction and verifies RMS normalization creates the expected output file.

        @note Test fixture requires rms leveling.<br>
        Test fixture must be mp3 file with valid headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the normalization process.<br>
        Does create a leveled mp3 file in the default target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestGuiAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_SHORE]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_SHORE, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        leveled_file = os.path.join(self.music_dir, relative_file_path)
        report_path = os.path.join(self.result_files_dir, f"{self.rms_normalize_file_name}{RESULT_EXT}")
        input_path_basename = os.path.basename(source)

        # find the source & file type controls for the test
        path_control = self.frame.FindWindowByName("levelAudioFileSrcPath")
        choice_control = self.frame.FindWindowByName("levelAudioFileChoice")
        level_button = self.frame.FindWindowByName("levelAudioFile")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(choice_control)
        self.assertIsNotNone(level_button)

        # set the source, target and level type for the test
        path_control.SetValue(source)
        choice_control.SetStringSelection(LEVEL_RMS)
        # trigger the conversion by simulating a button click
        wx.PostEvent(level_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that conversion has completed
        self._wait_until(lambda: f"{self.rms_normalize_file_name} completed." in self.frame.mainLog.GetValue(), timeout=45)

        # verify leveled file and report file exist
        self.assertTrue(os.path.exists(leveled_file))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says RMS leveling was applied
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn(f"Successful rms normalization on {input_path_basename}", content)


    def test_level_file_with_target(self):
        '''
        @brief Test normalization for an audio file with a specified target directory.

        @details Simulates user interaction and verifies peak normalization creates the expected output file.

        @note Test fixture requires peak leveling.<br>
        Test fixture must be mp3 file with valid headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the normalization process.<br>
        Does create a leveled mp3 file in the optional target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestGuiAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_ABBA]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_ABBA, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        leveled_file = os.path.join(self.leveled, relative_file_path)
        report_path = os.path.join(self.result_files_dir, f"{self.peak_normalize_file_name}{RESULT_EXT}")
        input_path_basename = os.path.basename(source)

        # find the source & file type controls for the test
        path_control = self.frame.FindWindowByName("levelAudioFileSrcPath")
        target_control = self.frame.FindWindowByName("levelAudioFileDestPath")
        choice_control = self.frame.FindWindowByName("levelAudioFileChoice")
        level_button = self.frame.FindWindowByName("levelAudioFile")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(target_control)
        self.assertIsNotNone(choice_control)
        self.assertIsNotNone(level_button)

        # set the source, target and level type for the test
        path_control.SetValue(source)
        target_control.SetValue(self.leveled)
        choice_control.SetStringSelection(LEVEL_PEAK)
        # trigger the conversion by simulating a button click
        wx.PostEvent(level_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that conversion has completed
        self._wait_until(lambda: f"{self.peak_normalize_file_name} completed." in self.frame.mainLog.GetValue(), timeout=45)

        # verify leveled file and report file exist
        self.assertTrue(os.path.exists(leveled_file))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says peak leveling was applied
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn(f"Successful peak normalization on {input_path_basename}", content)


    def test_ebu_level_walk(self):
        '''
        @brief Test EBU normalization for all audio files in a directory.

        @details Simulates user interaction and verifies directory-walk EBU normalization creates every expected output file.

        @note Test fixture requires linear ebu leveling.<br>
        Test fixture must be mp3 file with valid headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the specified normalization process.<br>
        Does create a leveled mp3 file in the default target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestGuiAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_CRUSH]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_CRUSH, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        leveled_file = os.path.join(self.music_dir, relative_file_path)
        input_path_basename = os.path.basename(source)

        # find the source & file type controls for the test
        path_control = self.frame.FindWindowByName("levelAudioSrcPath")
        choice_control = self.frame.FindWindowByName("levelAudioChoice")
        level_button = self.frame.FindWindowByName("levelAudioDir")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(choice_control)
        self.assertIsNotNone(level_button)

        # set the source and level type for the test
        path_control.SetValue(self.converted)
        choice_control.SetStringSelection(LEVEL_EBU)
        # trigger the conversion by simulating a button click
        wx.PostEvent(level_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that conversion has completed
        self._wait_until(lambda: f"{self.level_normalize_walk_name} completed." in self.frame.mainLog.GetValue(), timeout=45)

        # level walk function will call ebu normalization internally, so need that report file to verify results
        report_path = os.path.join(self.result_files_dir, f"{self.ebu_normalize_file_name}{RESULT_EXT}")

        # verify leveled file and report file exist
        self.assertTrue(os.path.exists(leveled_file))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says linear EBU leveling was applied
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn(f"Successful linear normalization on {input_path_basename}", content)


    def test_peak_level_walk(self):
        '''
        @brief Test peak normalization for all audio files in a directory.

        @details Simulates user interaction and verifies directory-walk peak normalization creates every expected output file.

        @note Test fixture requires peak leveling.<br>
        Test fixture must be mp3 file with valid headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the specified normalization process.<br>
        Does create a leveled mp3 file in the default target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestGuiAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_ABBA]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_ABBA, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        leveled_file = os.path.join(self.music_dir, relative_file_path)
        input_path_basename = os.path.basename(source)

        # find the source & file type controls for the test
        path_control = self.frame.FindWindowByName("levelAudioSrcPath")
        choice_control = self.frame.FindWindowByName("levelAudioChoice")
        level_button = self.frame.FindWindowByName("levelAudioDir")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(choice_control)
        self.assertIsNotNone(level_button)

        # set the source and level type for the test
        path_control.SetValue(self.converted)
        choice_control.SetStringSelection(LEVEL_PEAK)
        # trigger the conversion by simulating a button click
        wx.PostEvent(level_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that conversion has completed
        self._wait_until(lambda: f"{self.level_normalize_walk_name} completed." in self.frame.mainLog.GetValue(), timeout=45)

        # level walk function will call peak normalization internally, so need that report file to verify results
        report_path = os.path.join(self.result_files_dir, f"{self.peak_normalize_file_name}{RESULT_EXT}")

        # verify leveled file and report file exist
        self.assertTrue(os.path.exists(leveled_file))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says peak normalization was applied
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn(f"Successful peak normalization on {input_path_basename}", content)


    def test_rms_level_walk(self):
        '''
        @brief Test RMS normalization for all audio files in a directory.

        @details Simulates user interaction and verifies directory-walk rms normalization creates the expected output file.

        @note Test fixture requires rms leveling.<br>
        Test fixture must be mp3 file with valid headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the specified normalization process.<br>
        Does create a leveled mp3 file in the default target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestGuiAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_SHORE]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_SHORE, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        leveled_file = os.path.join(self.music_dir, relative_file_path)
        input_path_basename = os.path.basename(source)

        # find the source & file type controls for the test
        path_control = self.frame.FindWindowByName("levelAudioSrcPath")
        choice_control = self.frame.FindWindowByName("levelAudioChoice")
        level_button = self.frame.FindWindowByName("levelAudioDir")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(choice_control)
        self.assertIsNotNone(level_button)

        # set the source and level type for the test
        path_control.SetValue(self.converted)
        choice_control.SetStringSelection(LEVEL_RMS)
        # trigger the conversion by simulating a button click
        wx.PostEvent(level_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that conversion has completed
        self._wait_until(lambda: f"{self.level_normalize_walk_name} completed." in self.frame.mainLog.GetValue(), timeout=45)

        # level walk function will call rms normalization internally, so need that report file to verify results
        report_path = os.path.join(self.result_files_dir, f"{self.rms_normalize_file_name}{RESULT_EXT}")

        # verify leveled file and report file exist
        self.assertTrue(os.path.exists(leveled_file))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says peak normalization was applied
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn(f"Successful rms normalization on {input_path_basename}", content)


    def test_level_walk_with_target(self):
        '''
        @brief Test normalization for all audio files in a directory with a specified target directory.

        @details Simulates user interaction and verifies that three source files are exported under their artist and album directories.

        @note Test fixtures requires peak leveling.<br>
        Test fixtures must be mp3 file with valid headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the specified normalization process.<br>
        Does create a leveled mp3 file in the optional target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestGuiAudioLeveling} The instance of the test class.
        '''

        # test_fixtures = [TEST_MP3_ABBA, TEST_MP3_CRUSH, TEST_MP3_SHORE]
        test_fixtures = [TEST_MP3_ABBA]

        expected_files, expected_dirs = copy_fixtures_with_sets(test_fixtures, self.converted)

        # find the source & file type controls for the test
        path_control = self.frame.FindWindowByName("levelAudioSrcPath")
        target_control = self.frame.FindWindowByName("levelAudioDestPath")
        choice_control = self.frame.FindWindowByName("levelAudioChoice")
        level_button = self.frame.FindWindowByName("levelAudioDir")

        self.assertIsNotNone(path_control)
        self.assertIsNotNone(choice_control)
        self.assertIsNotNone(target_control)
        self.assertIsNotNone(level_button)

        # set the source and level type for the test
        path_control.SetValue(self.converted)
        choice_control.SetStringSelection(LEVEL_PEAK)
        target_control.SetValue(self.leveled)
        # trigger the conversion by simulating a button click
        wx.PostEvent(level_button, wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_ANY))

        # wait until the log indicates that conversion has completed
        self._wait_until(lambda: f"{self.level_normalize_walk_name} completed." in self.frame.mainLog.GetValue(), timeout=45)

        # collect all files and directories under the target path after normalization
        target_path = Path(self.leveled)

        # list all entries under the target path recursively
        entries = list(target_path.rglob("*"))

        # separate the entries into files and directories relative to the target path
        leveled_files = {entry.relative_to(target_path) for entry in entries if entry.is_file()}
        leveled_dirs = {entry.relative_to(target_path) for entry in entries if entry.is_dir()}

        # verify the number of files and directories matches the expected count
        self.assertEqual(len(leveled_files), len(expected_files))
        self.assertEqual(len(leveled_dirs), len(expected_dirs))

        # verify the actual files and directories match the expected ones
        self.assertEqual(leveled_files, expected_files)
        self.assertEqual(leveled_dirs, expected_dirs)


if __name__ == "__main__":
    '''
    @brief Run the TestGuiAudioLeveling test suite directly.

    @details Collects test methods, adds them to a suite, and executes the suite with a text runner.

    @note This test module can be run directly with `python tests/test_gui_audio_leveling.py`.

    @test Execution of the test suite.
    '''

    methods = get_method_names(TestGuiAudioLeveling)

    suite = unittest.TestSuite()
    for name in methods:
        suite.addTest(TestGuiAudioLeveling(name))

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)
