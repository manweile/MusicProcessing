'''
@class TestCliInformation
@file tests/cli/test_cli_information.py
@author Gerald Manweiler

@brief Defines the CLI tests for information retrieval.

@details Verifies the behavior of the CLI for retrieving media information.

@version 1.0.0
@date 2026-11-09

@copyright @showdate "%Y" GWN Software. All rights reserved.
'''

# Standard Modules
import os                                                   # for operating-system path operations
import re                                                   # for regular expression operations
import shutil                                               # for test-fixture copying and removal
import tempfile                                             # for temporary directory structures
import unittest                                             # for unit testing framework
from unittest import TestCase                               # for creating test cases
from unittest.mock import patch                             # for patching objects in tests

# Local Module Methods
from tests.support import copy_fixtures                     # for copying test fixtures to temporary directories
from tests.support import get_method_names                  # for direct test-suite construction

# Local Module Constants
from src.core.constants import CSV_DIR                      # for the CSV directory path
from src.core.constants import M3U_EXT                      # for the M3U playlist file extension
from src.core.constants import MP3_EXT                      # for the generic file extension
from src.core.constants import MUSIC_TLD                    # top level directory for music files
from src.core.constants import RESULT_DIR                   # for the result text directory
from src.core.constants import RESULT_EXT                   # for the result text file extension

from tests import TEST_FLAC_CREAM_BADGE                     # test data for FLAC Cream badge audio file
from tests import TEST_M4A_EAGLES                           # test data for M4A Eagles audio file
from tests import TEST_MP3_ABBA                             # test data for MP3 ABBA audio file
from tests import TEST_WMA_CCR                              # test data for WMA CCR audio file
from tests import TEST_TEMP_ROOT                            # temporary root directory for tests
from tests import TEST_TEMP_CONVERTED                       # temporary prepped directory for tests
from tests import TEST_TEMP_GENERATED                       # temporary generated directory for tests
from tests import TESTS_TLD                                 # top level directory for tests

# Local Module Classes
from src.models.audio_info import AudioMetadata             # for handling audio metadata

## @var metadata
# @brief AudioMetadata instance under test.
# @details Provides access to audio metadata functionality.
metadata = AudioMetadata()


class TestCliInformation(TestCase):
    '''
    @brief Test suite for CLI information retrieval.

    @details Verifies CLI information operations.
    '''

    @classmethod
    def setUpClass(cls):
        '''
        @brief Initializes data for test suite.

        @details Creates & cleanup a temporary root directory for test fixtures.<br>
        The temporary root only needs to be created once for the entire test suite.

        @param cls {TestCliInformation} Test class receiving shared fixtures.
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

        @param self {TestCliInformation} Test instance receiving the setup environment.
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

        # create default output music location where converted audio will be stored
        self.music = os.path.join(self.generated_files, MUSIC_TLD)
        os.makedirs(self.music, exist_ok=True)

        # create default output CSV location where CSV reports will be stored
        self.csv_files_dir = os.path.join(self.generated_files, CSV_DIR)
        os.makedirs(self.csv_files_dir, exist_ok=True)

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


    def test_get_media_info_walk(self):
        '''
        @brief Tests getting media info (codec, duration, size, bitrate...) for audio files in top level directory.

        @details The function should correctly retrieve media information for all audio files in specified path.

        @note Ffmpeg version may affect the number of keys returned by ffprobe, so minimum key counts are used for validation.<br>
        Test is coupled to expected manual ffprobe key counts for test fixtures.

        @test Happy path.

        @param self {TestCliInformation} The instance of the test class.
        '''

        test_fixtures = [TEST_FLAC_CREAM_BADGE, TEST_M4A_EAGLES, TEST_MP3_ABBA, TEST_WMA_CCR]
        copy_fixtures(test_fixtures, self.converted)

        metadata.get_media_info_walk(self.converted, None)

        mp3_line = os.path.join(self.converted, os.path.relpath(TEST_MP3_ABBA, TESTS_TLD))
        wma_line = os.path.join(self.converted, os.path.relpath(TEST_WMA_CCR, TESTS_TLD))
        m4a_line = os.path.join(self.converted, os.path.relpath(TEST_M4A_EAGLES, TESTS_TLD))
        flac_line = os.path.join(self.converted, os.path.relpath(TEST_FLAC_CREAM_BADGE, TESTS_TLD))

        txt_filename = self.get_media_info_walk_name + RESULT_EXT
        txt_path = os.path.join(self.result_files_dir, txt_filename)
        output_exists = os.path.exists(txt_path)
        self.assertTrue(output_exists)

        # check for major values in the output text file
        with open(txt_path, "r") as f:
            lines = f.readlines()

        # Check that files are processed (file paths appear in output)
        self.assertTrue(any(mp3_line in line for line in lines), f"File not found in output: {mp3_line}")
        self.assertTrue(any(wma_line in line for line in lines), f"File not found in output: {wma_line}")
        self.assertTrue(any(m4a_line in line for line in lines), f"File not found in output: {m4a_line}")
        self.assertTrue(any(flac_line in line for line in lines), f"File not found in output: {flac_line}")

        # Check for minimum acceptable key counts (allowing for ffprobe version differences)
        # Older ffprobe versions output fewer fields so we check for minimum rather than exact counts
        file_key_thresholds = [
            (mp3_line, 37),
            (wma_line, 36),
            (m4a_line, 54),                            # Was 56 on Windows ffprobe; 54+ on Ubuntu is acceptable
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

            self.assertIsNotNone(matching_output_line, f"File not found in output: {expected_file_path}")

            # Extract key count from line like "path/to/file.ext has 37 keys"
            key_count_match = re.search(r'has (\d+) keys', matching_output_line)
            self.assertIsNotNone(key_count_match, f"Could not parse key count from: {matching_output_line}")

            key_count = int(key_count_match.group(1))
            result_text = f"File has {key_count} keys, expected at least {minimum_key_count}: {expected_file_path}"
            self.assertGreaterEqual(key_count, minimum_key_count, result_text)


    def test_get_media_info_walk_pattern(self):
        '''
        @brief Tests getting media info (codec, duration, size, bitrate...) for audio files pattern.

        @details The function should correctly retrieve media information for all audio files matching the specified pattern in specified path.

        @note Ffmpeg version may affect the number of keys returned by ffprobe, so minimum key counts are used for validation.<br>
        Test is coupled to expected manual ffprobe key counts for test fixtures.

        @test Happy path.

        @param self {TestCliInformation} The instance of the test class.
        '''

        test_fixtures = [TEST_FLAC_CREAM_BADGE, TEST_M4A_EAGLES, TEST_MP3_ABBA, TEST_WMA_CCR]
        copy_fixtures(test_fixtures, self.converted)

        metadata.get_media_info_walk(self.converted, None)

        mp3_line = os.path.join(self.converted, os.path.relpath(TEST_MP3_ABBA, TESTS_TLD))

        metadata.get_media_info_walk(self.converted, MP3_EXT)

        txt_filename = self.get_media_info_walk_name + RESULT_EXT
        txt_path = os.path.join(self.result_files_dir, txt_filename)

        output_exists = os.path.exists(txt_path)
        self.assertTrue(output_exists)

        # check for major values in the output text file
        with open(txt_path, "r") as f:
            lines = f.readlines()

        # Check that files are processed (file paths appear in output)
        self.assertTrue(any(mp3_line in line for line in lines), f"File not found in output: {mp3_line}")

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

            self.assertIsNotNone(matching_output_line, f"File not found in output: {expected_file_path}")

            # Extract key count from line like "path/to/file.ext has 37 keys"
            key_count_match = re.search(r'has (\d+) keys', matching_output_line)
            self.assertIsNotNone(key_count_match, f"Could not parse key count from: {matching_output_line}")

            key_count = int(key_count_match.group(1))
            result_text = f"File has {key_count} keys, expected at least {minimum_key_count}: {expected_file_path}"
            self.assertGreaterEqual(key_count, minimum_key_count, result_text)


    def test_get_media_info_walk_invalid_pattern(self):
        '''
        @brief Tests getting media info with an invalid pattern.

        @details The function should handle cases where the specified file pattern does not match any audio files.

        @note Test is coupled to results file being empty.

        @test Error case.

        @param self {TestCliInformation} The instance of the test class.
        '''

        test_fixtures = [TEST_FLAC_CREAM_BADGE, TEST_M4A_EAGLES, TEST_MP3_ABBA, TEST_WMA_CCR]
        copy_fixtures(test_fixtures, self.converted)

        metadata.get_media_info_walk(self.converted, M3U_EXT)

        txt_filename = self.get_media_info_walk_name + RESULT_EXT
        txt_path = os.path.join(self.result_files_dir, txt_filename)
        output_exists = os.path.exists(txt_path)
        file_size = os.path.getsize(txt_path)

        self.assertTrue(output_exists)
        self.assertEqual(file_size, 0)


    def test_get_tags_walk(self):
        '''
        @brief Tests getting tags for audio files.

        @details The function should correctly retrieve all mutagen metadata tags for audio files in the specified path.

        @note Test fixture tag counts coupled to test fixtures.

        @test Happy path.

        @param self {TestCliInformation} The instance of the test class.
        '''

        test_fixtures = [TEST_FLAC_CREAM_BADGE, TEST_M4A_EAGLES, TEST_MP3_ABBA, TEST_WMA_CCR]
        copy_fixtures(test_fixtures, self.converted)

        metadata.get_tags_walk(self.converted, None)

        mp3_line = os.path.join(self.converted, os.path.relpath(TEST_MP3_ABBA, TESTS_TLD))
        wma_line = os.path.join(self.converted, os.path.relpath(TEST_WMA_CCR, TESTS_TLD))
        m4a_line = os.path.join(self.converted, os.path.relpath(TEST_M4A_EAGLES, TESTS_TLD))
        flac_line = os.path.join(self.converted, os.path.relpath(TEST_FLAC_CREAM_BADGE, TESTS_TLD))

        txt_filename = self.get_tags_walk_name + RESULT_EXT
        txt_path = os.path.join(self.result_files_dir, txt_filename)
        output_exists = os.path.exists(txt_path)
        self.assertTrue(output_exists)

        with open(txt_path, "r") as f:
            lines = f.readlines()

        self.assertIn(f"{mp3_line} has 9 MP3 tags\n", lines)
        self.assertIn(f"{wma_line} has 31 ASF tags\n", lines)
        self.assertIn(f"{m4a_line} has 32 MP4 tags\n", lines)
        self.assertIn(f"{flac_line} has 22 FLAC tags\n", lines)


    def test_get_tags_walk_pattern(self):
        '''
        @brief Tests getting tags for audio files with input pattern.

        @details The function should correctly retrieve all metadata tags for audio files in the specified path.

        @note Test fixture tag counts coupled to test fixtures.

        @test Happy path.

        @param self {TestCliInformation} The instance of the test class.
        '''

        test_fixtures = [TEST_FLAC_CREAM_BADGE, TEST_M4A_EAGLES, TEST_MP3_ABBA, TEST_WMA_CCR]
        copy_fixtures(test_fixtures, self.converted)

        mp3_line = os.path.join(self.converted, os.path.relpath(TEST_MP3_ABBA, TESTS_TLD))

        metadata.get_tags_walk(self.converted, MP3_EXT)

        txt_filename = self.get_tags_walk_name + RESULT_EXT
        txt_path = os.path.join(self.result_files_dir, txt_filename)
        output_exists = os.path.exists(txt_path)
        self.assertTrue(output_exists)

        with open(txt_path, "r") as f:
            lines = f.readlines()

        self.assertIn(f"{mp3_line} has 9 MP3 tags\n", lines)


    def test_get_tags_walk_invalid_pattern(self):
        '''
        @brief Tests getting tags with an invalid pattern.

        @details The function should handle cases where the specified file pattern does not match any audio files.

        @note Test is coupled to results file being empty.

        @test Error case.

        @param self {TestCliInformation} The instance of the test class.
        '''

        test_fixtures = [TEST_FLAC_CREAM_BADGE, TEST_M4A_EAGLES, TEST_MP3_ABBA, TEST_WMA_CCR]
        copy_fixtures(test_fixtures, self.converted)

        metadata.get_tags_walk(self.converted, M3U_EXT)

        txt_filename = self.get_tags_walk_name + RESULT_EXT
        txt_path = os.path.join(self.result_files_dir, txt_filename)
        output_exists = os.path.exists(txt_path)
        file_size = os.path.getsize(txt_path)

        self.assertTrue(output_exists)
        self.assertEqual(file_size, 0)



if __name__ == "__main__":
    '''
    @brief Run the TestCliInformation test suite directly.

    @details Collects test methods, adds them to a suite, and executes the suite with a text runner.

    @note This test module can be run directly with `python tests/test_models_name_management.py`.

    @test Execution of the test suite.
    '''

    methods = get_method_names(TestCliInformation)

    suite = unittest.TestSuite()
    for name in methods:
        suite.addTest(TestCliInformation)

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)

