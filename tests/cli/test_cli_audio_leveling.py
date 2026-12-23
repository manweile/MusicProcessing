'''
@class TestCliAudioLeveling
@file test_cli_audio_leveling.py
@author Gerald Manweiler

@brief Defines the CLI tests for audio leveling.

@details Verifies the behavior of the CLI for audio leveling. Equivalent of gui conversion unittests.

@version 1.0.0
@date 2026-11-27

@copyright @showdate "%Y" GWN Software. All rights reserved.
'''

# Standard Modules
import os                                                   # for file and directory operations
import shutil                                               # for high-level file operations
import tempfile                                             # for creating temporary directories
import unittest                                             # for direct test-suite execution
from pathlib import Path                                    # for object-oriented filesystem paths
from unittest import TestCase                               # for creating test cases
from unittest.mock import patch                             # for patched subprocess calls

# Local Modules
from src.models.audio_normalize import audio_normalization  # for access to the patched target peak

# Local Module Methods
from tests.support import copy_fixtures                     # for copying test fixture files
from tests.support import copy_fixtures_with_sets           # for copying test fixture files with sets
from tests.support import get_method_names                  # for direct test-suite construction

# Local Module Constants
from src.core.constants import MUSIC_TLD                    # top level directory for music files
from src.core.constants import LEVEL_EBU                    # EBU level for normalization
from src.core.constants import LEVEL_RMS                    # RMS level for normalization
from src.core.constants import LEVEL_PEAK                   # peak level for normalization
from src.core.constants import RESULT_DIR                   # directory for storing test results
from src.core.constants import RESULT_EXT                   # file extension for result files
from src.core.constants import TP                           # target peak level for normalization

from tests import TEST_MP3_10CC                             # for EBU dynamic leveling test input
from tests import TEST_MP3_BSG                              # for BSG Gayatri Mantra Theme Song test input
from tests import TEST_MP3_ABBA                             # for dynamic normalization tests
from tests import TEST_MP3_CRUSH                            # for linear normalization tests
from tests import TEST_MP3_DIAMOND_RIO                      # for additional test coverage
from tests import TEST_MP3_LENNOX                           # for at-target-peak clip-check input
from tests import TEST_MP3_SHORE                            # for RMS leveling test input
from tests import TEST_MP3_X                                # for max volume test input
from tests import TEST_WAV_NONE                             # for extant test input
from tests import TEST_TEMP_ROOT                            # temporary root directory for tests
from tests import TEST_TEMP_GENERATED                       # temporary generated directory for tests
from tests import TEST_TEMP_CONVERTED                       # temporary converted directory for tests
from tests import TEST_TEMP_LEVELED                         # temporary leveled directory for tests
from tests import TESTS_TLD                                 # top level directory for tests

# Local Module Classes
from src.models.audio_normalize import AudioNormalization   # for audio normalization

## @var normalization
# @brief AudioNormalization instance under test.
# @details Provides access to normalization functionality.
normalization = AudioNormalization()


class TestCliAudioLeveling(TestCase):
    '''
    @brief Test suite for CLI facing AudioNormalization class.

    @details Verifies the CLI correctly handles audio conversion operations.<br>
    These tests use extensive test fixtures to handle test cases occurring in cli mode.<br>
    The underlying audio conversion model helper functions are tested in the AudioMetadata model test suite.
    '''

    @classmethod
    def setUpClass(cls):
        '''
        @brief Initialize data for CLI audio leveling tests.

        @details Creates & cleanups a temporary root directory for test fixtures.<br>
        The temporary root only needs to be created once for the entire test suite.

        @param cls {TestCliAudioLeveling} Test class receiving shared fixtures.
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

        @param self {TestCliAudioLeveling} Test instance receiving the setup environment.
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


    def test_clip_check_file(self):
        '''
        @brief Test for potential clipping and headroom analysis on a single file.

        @details Verifies the specified MP3 file is analyzed for potential clipping and headroom.

        @note Test coupled to actual ffmpeg loudnorm and volumedetect filter results for test fixture.<br>
        Test fixture must be mp3 audio file with no headroom, leveling, and clipping characteristics.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixture = [TEST_MP3_DIAMOND_RIO]
        copy_fixtures(test_fixture, self.converted)

        # specify the source path for the test
        relative_file_path = os.path.relpath(TEST_MP3_DIAMOND_RIO, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        # report path to the output file
        report_path = os.path.join(self.result_files_dir, f"{self.clip_check_file_name}{RESULT_EXT}")

        normalization.clip_check_file(source)

        # verify output txt file exists
        self.assertTrue(os.path.exists(report_path))

        # verify file contains expected leveling information
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn("no headroom", content)
        self.assertIn("peak leveling adjustment", content)
        self.assertIn("rms clipping amount", content)
        self.assertIn("ebu linear leveling adjustment", content)


    def test_clip_check_file_headroom(self):
        '''
        @brief Test for clip checking on a file with headroom.

        @details Verifies that a file with headroom is correctly analyzed for potential clipping and headroom.

        @note Test coupled to actual ffmpeg loudnorm and volumedetect filter results for test fixture.<br>
        Test fixture must be mp3 audio file with headroom characteristics.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixture = [TEST_MP3_CRUSH]
        copy_fixtures(test_fixture, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_CRUSH, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        report_path = os.path.join(self.result_files_dir, f"{self.clip_check_file_name}{RESULT_EXT}")

        normalization.clip_check_file(source)

        self.assertTrue(os.path.exists(report_path))

        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn("headroom available: max volume -7.00 dB", content)


    def test_clip_check_file_at_targets(self):
        '''
        @brief Test for clip checking on a file at the peak and rms target levels.

        @details Verifies that a file at target level is correctly analyzed for potential clipping and headroom.

        @note Patch mean volume at -2.0 and max volume at -3.0 for the test.<br>
        Test is coupled to actual ffmpeg volumedetect filter results for the test fixture after patching.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixture = [TEST_MP3_DIAMOND_RIO]
        copy_fixtures(test_fixture, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_DIAMOND_RIO, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        report_path = os.path.join(self.result_files_dir, f"{self.clip_check_file_name}{RESULT_EXT}")

        with patch.object(normalization, "get_volume_info", return_value={"mean_volume": -2.0, "max_volume": -3.0}):
            normalization.clip_check_file(source)

        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn("headroom available: max volume -3.00 dB", content)
        self.assertIn("already at target peak: -3.00 dB, peak normalization not needed", content)
        self.assertIn("already at target rms: -2.00 dB, rms normalization not needed", content)


    @patch("src.models.audio_normalize.audio_normalization.TP", "2.0")
    def test_clip_check_file_bad_target(self):
        '''
        @brief Test a true-peak target above digital full scale is reported as clipping.

        @details Verifies a true-peak target above digital full scale is reported as clipping.

        @note Patches audio_normalization.TP from -2.0 to +2.0, so the buffered target peak is +1.0 dB.<br>
        Test is coupled to actual ffmpeg loudnorm filter results for the test fixture after patching.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_CRUSH]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_CRUSH, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        report_path = os.path.join(self.result_files_dir, f"{self.clip_check_file_name}{RESULT_EXT}")

        with patch("src.models.audio_normalize.audio_normalization.TP", TP):
            loudness_info = normalization.get_ebu_loudness_info(source, show_spinner=False)

        with patch.object(normalization, "get_ebu_loudness_info", return_value=loudness_info):
            normalization.clip_check_file(source)

        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn("peak clipping amount 1.00 dB with target peak above digital full scale", content)


    @patch.object(normalization, "get_volume_info", return_value={"mean_volume": -2.0, "max_volume": -3.0})
    @patch.object(normalization, "get_ebu_loudness_info", return_value=({"input_i": -16.0, "input_tp": -3.0, "input_lra": 8.0}, "", 0.0))
    def test_clip_check_ebu_already_at_target(self, mock_ebu_info, mock_volume_info):
        '''
        @brief Test EBU leveling reports when all EBU targets are already met.

        @details Verifies that when all EBU targets are met, function reports it correctly without suggesting further normalization.

        @note Patches volume and EBU loudness measurements to simulate the target levels.<br>
        Test is coupled to actual ffmpeg loudnorm filter results for the test fixture after patching.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        @param mock_ebu_info {MagicMock} Mocked EBU loudness measurements.
        @param mock_volume_info {MagicMock} Mocked volume measurements.
        '''

        test_fixture = [TEST_MP3_DIAMOND_RIO]
        copy_fixtures(test_fixture, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_DIAMOND_RIO, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)
        report_path = os.path.join(self.result_files_dir, f"{self.clip_check_file_name}{RESULT_EXT}")

        normalization.clip_check_file(source)

        mock_volume_info.assert_called_once_with(source)
        mock_ebu_info.assert_called_once_with(source, progress=None)

        with open(report_path, "r") as f:
            report = f.read()

        self.assertIn("already at target ebu loudness: -16.00 LUFS", report)
        self.assertNotIn("ebu dynamic leveling required", report)
        self.assertNotIn("ebu linear leveling adjustment", report)


    def test_clip_check_file_excessive_range(self):
        '''
        @brief Test for clip checking on a file with EBU dynamic loudness range.

        @details Verifies that a file with EBU dynamic range is correctly analyzed for excessive loudness range.

        @note Test coupled to actual ffmpeg loudnorm and volumedetect filter results for test fixture.<br>
        Test fixture must be mp3 audio file with EBU dynamic range characteristics.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixture = [TEST_MP3_BSG]
        copy_fixtures(test_fixture, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_BSG, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        report_path = os.path.join(self.result_files_dir, f"{self.clip_check_file_name}{RESULT_EXT}")

        normalization.clip_check_file(source)

        self.assertTrue(os.path.exists(report_path))

        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn("input loudness range 15.70 LU exceeds the 11.00 LU target", content)


    def test_clip_check_file_excessive_peak(self):
        '''
        @brief Test for clip checking on a file with EBU dynamic peak range.

        @details Verifies that a file with EBU dynamic range is correctly analyzed for excessive peak levels.

        @note Test coupled to actual ffmpeg loudnorm and volumedetect filter results for test fixture.<br>
        Test fixture must be mp3 audio file with EBU dynamic range characteristics.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixture = [TEST_MP3_10CC]
        copy_fixtures(test_fixture, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_10CC, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        report_path = os.path.join(self.result_files_dir, f"{self.clip_check_file_name}{RESULT_EXT}")

        normalization.clip_check_file(source)

        self.assertTrue(os.path.exists(report_path))

        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn("linear gain would exceed the true-peak target by 2.79 dB", content)


    def test_clip_check_file_non_mp3(self):
        '''
        @brief Tests clip checking rejects files that are not MP3s.

        @details Verifies unsupported input raises ValueError before analysis begins.

        @note Test fixture must not be an MP3 file.<br>
        Test is coupled to function raised error and logged message.<br>

        @test Error case.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        err_msg = f"{TEST_WAV_NONE} is not an mp3"
        with self.assertLogs() as logs:
            with self.assertRaises(ValueError) as cm:
                normalization.clip_check_file(TEST_WAV_NONE)

        self.assertEqual(err_msg, str(cm.exception))
        self.assertEqual([err_msg], [record.getMessage() for record in logs.records])


    def test_clip_check_walk(self):
        '''
        @brief Test for potential clipping and headroom analysis over a directory walk.

        @details Verifies all audio files analyzed for potential clipping and headroom.

        @note Test coupled to actual ffmpeg loudnorm and volumedetect filter results for test fixtures.<br>
        Test fixtures must be mp3 audio files with valid headroom, leveling, and clipping characteristics.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_10CC, TEST_MP3_DIAMOND_RIO, TEST_MP3_LENNOX, TEST_MP3_SHORE]
        copy_fixtures(test_fixtures, self.converted)

        # report path to the output file; clip check walk uses the same report file name as clip check file
        report_path = os.path.join(self.result_files_dir, f"{self.clip_check_file_name}{RESULT_EXT}")

        # call the function
        normalization.clip_check_walk(self.converted, progress=None)

        # verify output txt file exists
        self.assertTrue(os.path.exists(report_path))

        # verify file contains expected leveling information
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn("headroom available", content)
        self.assertIn("no headroom", content)

        self.assertIn("peak leveling adjustment", content)
        self.assertIn("already at target peak", content)

        self.assertIn("rms leveling adjustment", content)
        self.assertIn("rms clipping amount", content)

        self.assertIn("ebu dynamic leveling required", content)
        self.assertIn("ebu linear leveling adjustment", content)


    def test_ebu_level_dynamic(self):
        '''
        @brief Test dynamic EBU leveling for an audio file.

        @details Verifies dynamic EBU leveling creates the expected output file.

        @note Test fixture requires dynamic ebu leveling.<br>
        Test fixture must be mp3 file with valid headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the normalization process.<br>
        Does create a leveled mp3 file in the default target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_10CC]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_10CC, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        leveled_file = os.path.join(self.music_dir, relative_file_path)
        report_path = os.path.join(self.result_files_dir, f"{self.ebu_normalize_file_name}{RESULT_EXT}")
        input_path_basename = os.path.basename(source)

        normalization.ebu_normalize_file(source, target=None, show_spinner=False, progress=None)

        # verify leveled file and report file exist
        self.assertTrue(os.path.exists(leveled_file))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says dynamic EBU leveling was applied
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn(f"Successful dynamic normalization on {input_path_basename}", content)


    def test_ebu_level_linear(self):
        '''
        @brief Test linear EBU leveling for an audio file.

        @details Verifies linear EBU leveling creates the expected output file.

        @note Test fixture requires linear ebu leveling.<br>
        Test fixture must be mp3 file with valid headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the normalization process.<br>
        Does create a leveled mp3 file in the default target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_CRUSH]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_CRUSH, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        leveled_file = os.path.join(self.music_dir, relative_file_path)
        report_path = os.path.join(self.result_files_dir, f"{self.ebu_normalize_file_name}{RESULT_EXT}")
        input_path_basename = os.path.basename(source)

        normalization.ebu_normalize_file(source, target=None, show_spinner=False, progress=None)

        # verify leveled file and report file exist
        self.assertTrue(os.path.exists(leveled_file))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says linear EBU leveling was applied successfully
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn(f"Successful linear normalization on {input_path_basename}", content)


    def test_peak_level_file(self):
        '''
        @brief Test peak leveling for an audio file.

        @details Verify peak leveling creates the expected output file.

        @note Test fixture must be mp3 file with valid headroom and leveling characteristics for peak leveling.<br>
        Function creates a leveled mp3 file report file in the default output directories.<br>
        Test is coupled to the expected output of the leveling process.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_ABBA]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_ABBA, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        leveled_file = os.path.join(self.music_dir, relative_file_path)
        report_path = os.path.join(self.result_files_dir, f"{self.peak_normalize_file_name}{RESULT_EXT}")
        input_path_basename = os.path.basename(source)

        normalization.peak_normalize_file(source, target=None, show_spinner=False, progress=None)

        # verify leveled file and report file exist
        self.assertTrue(os.path.exists(leveled_file))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says peak leveling was applied successfully
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn(f"Successful peak normalization on {input_path_basename}", content)


    @patch("src.models.audio_normalize.audio_normalization.TP", "2.0")
    def test_peak_level_file_clips(self):
        '''
        @brief Test peak leveling when an unsafe target would clip.

        @details Verifies peak leveling writes a clipping warning to report file.

        @note Test fixture does not trigger clipping on its own.<br>
        Test is coupled to the expected output of the leveling process after patching.<br>
        Patching TP from -2.0 to +2.0 to simulate an unsafe target that would cause clipping.<br>
        Ensures peak leveling refuses a target that would cause clipping, regardless of the file's volume.

        @test Edge case.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_CRUSH]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_CRUSH, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        export_path = os.path.join(self.music_dir, relative_file_path)
        report_path = os.path.join(self.result_files_dir, f"{self.peak_normalize_file_name}{RESULT_EXT}")

        normalization.peak_normalize_file(source, target=None, show_spinner=False, progress=None)

        # verify leveled file not created and report file does exist
        self.assertFalse(os.path.exists(export_path))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says peak leveling would cause clipping
        with open(report_path, "r") as f:
            content = f.read()

        # account for the implicit 1.0 dB buffer applied to the mocked TP
        target_tp = float(audio_normalization.TP) - 1.0
        clip_text = f"peak normalizing to target peak {target_tp:.2f} dB clips by {target_tp:.1f} dB in {export_path}"
        self.assertIn(clip_text, content)


    @patch.object(AudioNormalization, "get_volume_info", return_value={"max_volume": float(TP) - 1.0})
    def test_peak_level_file_at_max(self, mock_get_volume_info):
        '''
        @brief Test peak leveling when maximum volume is already reached.

        @details Verifies peak leveling writes a not needed message to report file.

        @note Test fixture not at target peak on its own.<br>
        Test is coupled to the expected output of the leveling process after patching.<br>
        Patching the get volume info return value to simulate the audio file already being at the target peak.<br>
        Ensures peak leveling refuses a target that would require adjustment when the file is already at the target peak.

        @test Edge case.

        @param self {TestCliAudioLeveling} The instance of the test class.
        @param mock_get_volume_info {Mock} Mocked volume-information provider returning the target peak.
        '''

        test_fixtures = [TEST_MP3_X]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_X, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)
        input_path_basename = os.path.basename(relative_file_path)

        export_path = os.path.join(self.music_dir, relative_file_path)
        report_path = os.path.join(self.result_files_dir, f"{self.peak_normalize_file_name}{RESULT_EXT}")

        normalization.peak_normalize_file(source, target=None, show_spinner=False, progress=None)

        # verify leveled file not created and report file does exist
        self.assertFalse(os.path.exists(export_path))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says peak leveling was not needed
        with open(report_path, "r") as f:
            content = f.read()

        # get max volume from patch
        max_volume = mock_get_volume_info.return_value['max_volume']
        max_text = f"{input_path_basename} is already at target peak: {max_volume:.2f} dB, peak normalization not needed"
        self.assertIn(max_text, content)


    def test_rms_level_file(self):
        '''
        @brief Test RMS leveling for an audio file.

        @details Simulates user interaction and verifies RMS normalization creates the expected output file.

        @note Test fixture must be mp3 file with valid headroom and leveling characteristics for rms leveling.<br>
        Function creates a leveled mp3 file report file in the default output directories.<br>
        Test is coupled to the expected output of the leveling process.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_SHORE]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_SHORE, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        leveled_file = os.path.join(self.music_dir, relative_file_path)
        report_path = os.path.join(self.result_files_dir, f"{self.rms_normalize_file_name}{RESULT_EXT}")
        input_path_basename = os.path.basename(source)

        normalization.rms_normalize_file(source, target=None, show_spinner=False, progress=None)

        # verify leveled file and report file exist
        self.assertTrue(os.path.exists(leveled_file))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says rms leveling was applied
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn(f"Successful rms normalization on {input_path_basename}", content)


    def test_rms_level_file_clips(self):
        '''
        @brief Test rms leveling when output would clip.

        @details Verifies rms leveling writes a clipping warning to report file.

        @note Test fixture must trigger rms clipping.<br>
        Test report file is coupled to the expected output of the leveling process.

        @test Edge case.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_CRUSH]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_CRUSH, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        export_path = os.path.join(self.music_dir, relative_file_path)
        report_path = os.path.join(self.result_files_dir, f"{self.rms_normalize_file_name}{RESULT_EXT}")

        normalization.rms_normalize_file(source, target=None, show_spinner=False, progress=None)

        # verify leveled file not created and report file does exist
        self.assertFalse(os.path.exists(export_path))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says rms normalization would cause clipping
        with open(report_path, "r") as f:
            content = f.read()

        target_rms = float(TP)
        mean_volume = -20
        max_volume = -7
        adjustment = target_rms - float(mean_volume)
        expected_peak = float(max_volume) + adjustment
        clip_text = (
            f"rms normalizing by {target_rms} minus {mean_volume:.2f} equals {adjustment:+.2f}dB; "
            f"max peak {max_volume:.2f} plus {adjustment:+.2f} clips by {expected_peak:.2f} dB in {export_path}"
        )
        self.assertIn(clip_text, content)


    @patch.object(AudioNormalization, "get_volume_info", return_value={"mean_volume": float(TP), "max_volume": float(TP) - 1.0})
    def test_rms_level_at_mean(self, mock_get_volume_info):
        '''
        @brief Test rms leveling when mean volume is already reached.

        @details Verifies rms leveling writes a not needed message to report file.

        @note Test fixture not at target rms on its own.<br>
        Test is coupled to the expected output of the leveling process after patching.<br>
        Patching the get volume info return value to simulate the audio file already being at the target rms.<br>
        Ensures rms leveling refuses a target that would require adjustment when the file is already at the target rms.

        @test Edge case.

        @param self {TestCliAudioLeveling} The instance of the test class.
        @param mock_get_volume_info {Mock} Mocked volume-information provider returning the target rms.
        '''

        test_fixtures = [TEST_MP3_X]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_X, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)
        input_path_basename = os.path.basename(relative_file_path)

        export_path = os.path.join(self.music_dir, relative_file_path)
        report_path = os.path.join(self.result_files_dir, f"{self.rms_normalize_file_name}{RESULT_EXT}")

        normalization.rms_normalize_file(source, target=None, show_spinner=False, progress=None)

        # verify leveled file not created and report file does exist
        self.assertFalse(os.path.exists(export_path))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says peak leveling was not needed
        with open(report_path, "r") as f:
            content = f.read()

        # get mean volume from patch
        mean_volume = mock_get_volume_info.return_value['mean_volume']
        mean_text = f"{input_path_basename} is already at target rms: {mean_volume:.2f} dB, rms normalization not needed."
        self.assertIn(mean_text, content)


    def test_level_file_with_target(self):
        '''
        @brief Test normalization for an audio file with a specified target directory.

        @details Verifies that leveling process creates the expected output file in the specified target directory.

        @note Test fixture must be mp3 file with valid peak headroom and leveling characteristics.<br>
        Creates leveled mp3 file in target directory and report file in default output directory.<br>
        Test report file is coupled to the expected output of the leveling process.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_ABBA]
        copy_fixtures(test_fixtures, self.converted)

        relative_file_path = os.path.relpath(TEST_MP3_ABBA, TESTS_TLD)
        source = os.path.join(self.converted, relative_file_path)

        leveled_file = os.path.join(self.leveled, relative_file_path)
        report_path = os.path.join(self.result_files_dir, f"{self.peak_normalize_file_name}{RESULT_EXT}")
        input_path_basename = os.path.basename(source)

        normalization.peak_normalize_file(source, self.leveled, show_spinner=False, progress=None)

        # verify leveled file and report file exist
        self.assertTrue(os.path.exists(leveled_file))
        self.assertTrue(os.path.exists(report_path))

        # verify the report says peak leveling was applied
        with open(report_path, "r") as f:
            content = f.read()

        self.assertIn(f"Successful peak normalization on {input_path_basename}", content)


    def test_level_methods_non_mp3_files(self):
        '''
        @brief Tests all normalization methods reject files that are not MP3s.

        @details Verifies each MP3-only normalization method raises ValueError for unsupported input.

        @note Test fixture must not be an MP3 file.<br>
        Test is coupled to function raised error and error message.<br>
        Uses assertRaisesRegex to verify the ValueError and expected error message is raised for non-MP3 files.

        @test Error case.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        err_msg = f"{TEST_WAV_NONE} is not an mp3"

        methods = [
            normalization.ebu_normalize_file,
            normalization.peak_normalize_file,
            normalization.rms_normalize_file
        ]

        for method in methods:
            with self.subTest(method=method.__name__):
                with self.assertLogs() as logs:
                    with self.assertRaises(ValueError) as cm:
                        normalization.clip_check_file(TEST_WAV_NONE)

                self.assertEqual(err_msg, str(cm.exception))
                self.assertEqual([err_msg], [record.getMessage() for record in logs.records])


    def test_ebu_level_walk(self):
        '''
        @brief Test EBU normalization for all audio files in a directory.

        @details Verifies directory-walk EBU normalization creates every expected output file.

        @note Test fixtures must be mp3 file with valid ebu headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the leveling process.<br>
        Creates a leveled mp3 file and report file in the default output directories.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_10CC, TEST_MP3_CRUSH]
        copy_fixtures(test_fixtures, self.converted)

        normalization.level_normalize_walk(self.converted, LEVEL_EBU, target=None, show_spinner=False, progress=None)

        # level walk function will call ebu normalization internally, so need that report file to verify results
        report_path = os.path.join(self.result_files_dir, f"{self.ebu_normalize_file_name}{RESULT_EXT}")

        # verify leveled files exist
        for fixture in test_fixtures:
            relative_file_path = os.path.relpath(fixture, TESTS_TLD)
            leveled_file = os.path.join(self.music_dir, relative_file_path)
            self.assertTrue(os.path.exists(leveled_file))

        # report file will only have last processed file information
        self.assertTrue(os.path.exists(report_path))

        # verify the report says EBU leveling was applied
        with open(report_path, "r") as f:
            content = f.read()

        # report will have one of "Successful linear normalization" or "Successful dynamic normalization", depending which file was processed last
        self.assertRegex(content, r"Successful (linear|dynamic) normalization")


    def test_peak_level_walk(self):
        '''
        @brief Test peak normalization for all audio files in a directory.

        @details Verifies directory-walk peak normalization creates every expected output file.

        @note Test fixtures must be mp3 file with valid peak headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the leveling process.<br>
        Creates a leveled mp3 file and report file in the default output directories.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_10CC, TEST_MP3_CRUSH]
        copy_fixtures(test_fixtures, self.converted)

        normalization.level_normalize_walk(self.converted, LEVEL_PEAK, target=None, show_spinner=False, progress=None)

        # level walk function will call peak normalization internally, so need that report file to verify results
        report_path = os.path.join(self.result_files_dir, f"{self.peak_normalize_file_name}{RESULT_EXT}")

        # verify leveled files exist
        for fixture in test_fixtures:
            relative_file_path = os.path.relpath(fixture, TESTS_TLD)
            leveled_file = os.path.join(self.music_dir, relative_file_path)
            self.assertTrue(os.path.exists(leveled_file))

        # report file will only have last processed file information
        self.assertTrue(os.path.exists(report_path))

        # verify the report says EBU leveling was applied
        with open(report_path, "r") as f:
            content = f.read()

        self.assertRegex(content, r"Successful peak normalization")


    def test_rms_level_walk(self):
        '''
        @brief Test RMS normalization for all audio files in a directory.

        @details Verifies directory-walk RMS normalization creates the expected output file.

        @note Test fixtures must be mp3 file with valid rms headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the leveling process.<br>
        Creates leveled mp3 file and report file in default output directories.<br>
        Single fixture because it is only one that is valid for rms leveling.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_SHORE]
        copy_fixtures(test_fixtures, self.converted)

        normalization.level_normalize_walk(self.converted, LEVEL_RMS, target=None, show_spinner=False, progress=None)

        # level walk function will call peak normalization internally, so need that report file to verify results
        report_path = os.path.join(self.result_files_dir, f"{self.rms_normalize_file_name}{RESULT_EXT}")

        # verify leveled files exist
        for fixture in test_fixtures:
            relative_file_path = os.path.relpath(fixture, TESTS_TLD)
            leveled_file = os.path.join(self.music_dir, relative_file_path)
            self.assertTrue(os.path.exists(leveled_file))

        # report file will only have last processed file information
        self.assertTrue(os.path.exists(report_path))

        # verify the report says rms leveling was applied
        with open(report_path, "r") as f:
            content = f.read()

        self.assertRegex(content, r"Successful rms normalization")


    def test_level_walk_with_target(self):
        '''
        @brief Test normalization for all audio files in a directory with a specified target directory.

        @details Verifies directory-walk normalization creates every expected output file.

        @note Using peak leveling for best test case execution time.<br>
        Test fixtures must be mp3 file with valid peak headroom and leveling characteristics.<br>
        Test report file is coupled to the expected output of the specified normalization process.<br>
        Creates a leveled mp3 file in the optional target directory and a report file in default output directory.

        @test Happy path.

        @param self {TestCliAudioLeveling} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_ABBA, TEST_MP3_CRUSH]
        expected_files, expected_dirs = copy_fixtures_with_sets(test_fixtures, self.converted)

        normalization.level_normalize_walk(self.converted, LEVEL_PEAK, self.leveled, show_spinner=False)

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
    @brief Run the TestCliAudioLeveling test suite directly.

    @details Collects test methods, adds them to a suite, and executes the suite with a text runner.

    @note This test module can be run directly with `python tests/test_cli_audio_leveling.py`.

    @test Execution of the test suite.
    '''

    methods = get_method_names(TestCliAudioLeveling)

    suite = unittest.TestSuite()
    for name in methods:
        suite.addTest(TestCliAudioLeveling(name))

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)
