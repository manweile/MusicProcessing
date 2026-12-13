'''
@class TestCliAudioConversion
@file test_cli_audio_conversion.py
@author Gerald Manweiler

@brief Defines the test CLI audio metadata conversion class.

@details Verifies the behavior of the CLI for audio conversion. Equivalent of gui conversion unittests.

@version 1.0.0
@date 2026-09-22

@copyright @showdate "%Y" GWN Software. All rights reserved.
'''

# Standard Modules
import os                                                   # for operating-system path operations
import shutil                                               # for test-fixture copying and removal
import tempfile                                             # for temporary directory structures
import unittest                                             # for unit testing framework
from pathlib import Path                                    # for object-oriented filesystem paths
from unittest import TestCase                               # for creating test cases
from unittest.mock import patch                             # for patching objects in tests

# Local Module Methods
from tests.support import get_method_names                  # for direct test-suite construction

# Local Module Constants
from src.core.constants import FLAC_EXT                     # file extension for FLAC audio files
from src.core.constants import FOLDER_ART                   # directory containing folder art images
from src.core.constants import M3U_EXT                      # file extension for M3U playlist files
from src.core.constants import MP3_EXT                      # file extension for MP3 audio files
from src.core.constants import MUSIC_TLD                    # top level directory for music files
from src.core.constants import RESULT_DIR                   # directory for storing test results
from src.core.constants import RESULT_EXT                   # file extension for result files

from tests import TEST_FLAC_CREAM_BADGE                     # test data for FLAC Cream badge
from tests import TEST_M4A_EAGLES                           # test data for M4A Eagles audio file
from tests import TEST_MP3_ABBA                             # test data for MP3 ABBA audio file
from tests import TEST_MP3_CRUSH                            # test data for MP3 Crush audio file
from tests import TEST_WMA_CCR                              # test data for WMA CCR audio file
from tests import TEST_TEMP_ROOT                            # temporary root directory for tests
from tests import TEST_TEMP_PREPPED                         # temporary prepped directory for tests
from tests import TEST_TEMP_GENERATED                       # temporary generated directory for tests
from tests import TEST_TEMP_CONVERTED                       # temporary converted directory for tests
from tests import TESTS_TLD                                 # top level directory for tests

# Local Module Errors
from src.core.errors import MusicProcessingError            # custom error class for music processing exceptions

# Local Module Classes
from src.models.audio_info import AudioMetadata             # class for accessing audio metadata

## @var metadata
# @brief AudioMetadata instance under test.
# @details Provides access to audio metadata functionality.
metadata = AudioMetadata()


class TestCliAudioConversion(TestCase):
    '''
    @brief Test suite for CLI facing AudioMetadata class.

    @details Verifies the CLI correctly handles audio conversion operations.<br>
    These tests use extensive test fixtures to handle test cases occurring in cli mode.<br>
    The underlying audio conversion model helper functions are tested in the AudioMetadata model test suite.
    '''

    def _copy_all_fixtures(self, fixtures: list[str], target: str):
        '''
        @brief Copies an audio test fixture and its co-located folder art to the prepped temporary directory.

        @details Ensures that the fixture is available in the isolated test environment.<br>
        Folder structure creation is level agnostic, replicating the relative path from the test root directory.

        @note Fixtures must have co-located folder art.<br>
        Function is coupled to temporary folder structures established in setUp method of the test class.

        @param self {TestCliAudioConversion} The instance of the test class.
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


    @classmethod
    def setUpClass(cls):
        '''
        @brief Initialize data for CLI audio conversion tests.

        @details Creates & cleanups a temporary root directory for test fixtures.<br>
        The temporary root only needs to be created once for the entire test suite.

        @param cls {TestCliAudioConversion} Test class receiving shared fixtures.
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

        @param self {TestCliAudioConversion} Test instance receiving the setup environment.
        '''

        # create temp prepped folder for source files and ensure cleanup after the test cases
        self.prepped = os.path.join(self.temp_dir.name, TEST_TEMP_PREPPED)
        os.makedirs(self.prepped, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.prepped, ignore_errors=True)

        # create optional target folder for converted files and ensure cleanup after the test cases
        self.converted = os.path.join(self.temp_dir.name, TEST_TEMP_CONVERTED)
        os.makedirs(self.converted, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.converted, ignore_errors=True)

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

        # @todo mvc-refactoring will eventually change GENERATED_PATH

        # patch the GENERATED_PATH constant to point to the temporary generated directory
        # mock requires imported names must be patched where used, not where defined
        generated_path_patcher = patch("src.models.dir_processing.directory_processing.GENERATED_PATH", self.generated_files)
        generated_path_patcher.start()
        self.addCleanup(generated_path_patcher.stop)

        # get the function names for reporting purposes
        self.convert_file_name = metadata.convert_file.__name__


    def test_convert_file(self):
        '''
        @brief Test converting a valid audio file to mp3 format.

        @details Verifies audio file was converted to mp3, created in default output location, and report file was generated.

        @note Test fixture must have a co-located album art file.<br>
        Test fixture audio file type must be supported for conversion.<br>
        Test fixture album folder name must match test fixture album metadata value.<br>
        Does create a converted mp3 file in the default target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestCliAudioConversion} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_all_fixtures = [TEST_FLAC_CREAM_BADGE]
        self._copy_all_fixtures(test_all_fixtures, self.prepped)

        # specify the source and expected result files for conversion
        relative_file_path = os.path.relpath(TEST_FLAC_CREAM_BADGE, TESTS_TLD)
        source = os.path.join(self.prepped, relative_file_path)

        converted_mp3 = Path(relative_file_path).with_suffix(".mp3")
        expected_audio = os.path.join(self.music, converted_mp3)

        report_path = os.path.join(self.result_files_dir, self.convert_file_name + RESULT_EXT)

        # convert each prepped audio file, use default target, no spinner or progress
        metadata.convert_file(source, target=None, show_spinner=False, progress=None)

        # verify that the expected converted file exists
        self.assertTrue(os.path.isfile(expected_audio), expected_audio)

        # convert file always outputs a report on success, so verify the report file exists, but don't care what its contents are
        self.assertTrue(os.path.isfile(report_path), report_path)


    def test_convert_file_with_target(self):
        '''
        @brief Test converting a valid audio file with a specified target path.

        @details The source audio file must have a co-located Folder.jpg file.

        @note Test fixture must have a co-located album art file.<br>
        Test fixture audio file type must be supported for conversion.<br>
        Test fixture album folder name must match test fixture album metadata value.<br>
        Does create a converted mp3 file in the optional target directory and creates a report file in default output directory.

        @test Happy path.

        @param self {TestCliAudioConversion} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_all_fixtures = [TEST_FLAC_CREAM_BADGE]
        self._copy_all_fixtures(test_all_fixtures, self.prepped)

        # specify the source, optional target, and expected result files for conversion
        relative_file_path = os.path.relpath(TEST_FLAC_CREAM_BADGE, TESTS_TLD)
        source = os.path.join(self.prepped, relative_file_path)
        target = os.path.join(self.converted)

        # get the artist and album name dynamically, must handle any folder depth
        parts = relative_file_path.split(os.sep)[:-1]
        expected_path = os.path.join(target, *parts)
        expected_audio_name = os.path.basename(source).replace(FLAC_EXT, MP3_EXT)

        # set expected audio & report path
        expected_audio = os.path.join(expected_path, expected_audio_name)
        report_path = os.path.join(self.result_files_dir, self.convert_file_name + RESULT_EXT)

        # convert each prepped audio file, use optional target, no spinner or progress
        metadata.convert_file(source, target, show_spinner=False, progress=None)

        # verify that the expected converted file exists
        self.assertTrue(os.path.isfile(expected_audio), expected_audio)

        # verify the report file exists
        self.assertTrue(os.path.isfile(report_path), report_path)


    def test_convert_file_no_jpg(self):
        '''
        @brief Test attempting to convert an audio file that does not have a co-located Folder.jpg file.

        @details Verifies conversion reports absent co-located Folder.jpg file.

        @note Test fixture must not have co-located Folder.jpg file, and be a valid audio file.<br>
        Does not create a converted audio file, does not need to copy test fixtures.<br>
        Test is coupled to convert file function raised MusicProcessingError.

        @test Error case.

        @param self {TestCliAudioConversion} The instance of the test class.
        '''

        input_path_parent = os.path.dirname(TEST_MP3_CRUSH)
        err_msg = f"album directory {input_path_parent} does not contain a {FOLDER_ART} file."

        with self.assertRaises(MusicProcessingError) as cm:
            # don't need optional target, no spinner or progress indication
            metadata.convert_file(TEST_MP3_CRUSH, target=None, show_spinner=False, progress=None)

        self.assertEqual(cm.exception.message, err_msg)


    def test_convert_walk(self):
        '''
        @brief Test converting all valid audio files in a top level directory to MP3 format.

        @details Verifies audio files were converted to mp3, created in default output location.

        @note Test fixture must have a co-located album art file, and file types must be supported for conversion.<br>
        Test fixture audio file and co-located album art files must be copied to the temporary source folder.<br>
        Only last processed file is in report file, therefore not part of this test.<br>
        Does create converted mp3 files in the default output location.

        @test Happy path.

        @param self {TestCliAudioConversion} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_fixtures = [TEST_MP3_ABBA, TEST_FLAC_CREAM_BADGE, TEST_WMA_CCR, TEST_M4A_EAGLES]
        self._copy_all_fixtures(test_fixtures, self.prepped)

        metadata.convert_walk(self.prepped, None, None, show_spinner=False, progress=None)

        # verify that converted files exist in the default output location
        for audio_file in test_fixtures:
            expected_mp3 = Path(os.path.relpath(audio_file, TESTS_TLD)).with_suffix(MP3_EXT)
            converted_file = os.path.join(self.music, expected_mp3)
            self.assertTrue(os.path.exists(converted_file))


    def test_convert_walk_with_target(self):
        '''
        @brief Test converting a valid audio files with a optional target path.

        @details Verifies audio files were converted to mp3, created in optional output location.

        @note Test fixture must have a co-located album art file, and file types must be supported for conversion.<br>
        Test fixture audio file and co-located album art files must be copied to the temporary source folder.<br>
        Only last processed file is in report file, therefore not part of this test.<br>
        Does create converted mp3 files in the optional output location.

        @test Happy path.

        @param self {TestCliAudioConversion} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_fixtures = [TEST_MP3_ABBA, TEST_FLAC_CREAM_BADGE, TEST_WMA_CCR, TEST_M4A_EAGLES]
        self._copy_all_fixtures(test_fixtures, self.prepped)

        metadata.convert_walk(self.prepped, None, self.converted, show_spinner=False, progress=None)

        # verify that converted files exist in the default output location
        for audio_file in test_fixtures:
            expected_mp3 = Path(os.path.relpath(audio_file, TESTS_TLD)).with_suffix(MP3_EXT)
            converted_file = os.path.join(self.converted, expected_mp3)
            self.assertTrue(os.path.exists(converted_file))


    def test_convert_walk_pattern(self):
        '''
        @brief Test converting a valid audio file matching an input pattern to MP3 format.

        @details Verifies audio files of specified types are converted to mp3, created in optional output location.

        @note Test fixture must have a co-located album art file, and file types must be supported for conversion.<br>
        Test fixture audio file and co-located album art files must be copied to the temporary source folder.<br>
        Only last processed file is in report file, therefore not part of this test.<br>
        Does create converted mp3 file in the optional output location.

        @test Happy path.

        @param self {TestCliAudioConversion} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_fixtures = [TEST_MP3_ABBA, TEST_FLAC_CREAM_BADGE, TEST_WMA_CCR, TEST_M4A_EAGLES]
        self._copy_all_fixtures(test_fixtures, self.prepped)

        metadata.convert_walk(self.prepped, MP3_EXT, self.converted, show_spinner=False, progress=None)

        # specify the expected result files for conversion
        expected_mp3 = Path(os.path.relpath(TEST_MP3_ABBA, TESTS_TLD)).with_suffix(MP3_EXT)
        converted_file = os.path.join(self.converted, expected_mp3)

        # verify that the expected converted file exists
        self.assertTrue(os.path.isfile(converted_file), converted_file)


    def test_convert_walk_pattern_invalid(self):
        '''
        @brief Test try converting invalid file pattern to mp3 format.

        @details Verifies invalid file pattern triggers an error.

        @note Test is coupled to log file being generated by the convert walk function.<br>
        Does not require a test fixture.

        @test Error case.

        @param self {TestCliAudioConversion} The instance of the test class.
        '''

        log_msg = f"Pattern {M3U_EXT} is not for a valid audio file"

        with self.assertLogs() as captured:
            metadata.convert_walk(self.prepped, M3U_EXT, None, show_spinner=False, progress=None)

        self.assertEqual(len(captured.records), 1)
        self.assertEqual(captured.records[0].getMessage(), log_msg)


if __name__ == "__main__":
    '''
    @brief Run the TestCliAudioConversion test suite directly.

    @details Collects test methods, adds them to a suite, and executes the suite with a text runner.

    @note This test module can be run directly with `python tests/test_models_conversion.py`.

    @test Execution of the test suite.
    '''

    methods = get_method_names(TestCliAudioConversion)

    suite = unittest.TestSuite()
    for name in methods:
        suite.addTest(TestCliAudioConversion(name))

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)