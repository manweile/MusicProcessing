'''
@class TestCliArtProcessing
@file test_cli_art_processing.py
@author Gerald Manweiler

@brief Defines the CLI tests for art processing.

@details Verifies the behavior of the CLI for art processing.

@version 1.0.0
@date 2024-06-24

@copyright @showdate "%Y" GWN Software. All rights reserved.
'''

# Standard Modules
import os                                                   # for file and directory operations
import shutil                                               # for high-level file operations
import tempfile                                             # for creating temporary directories
import unittest                                             # for direct test-suite execution
from pathlib import Path                                    # for test-fixture path manipulation
from unittest import TestCase                               # for creating test cases
from unittest.mock import patch                             # for mocking objects in tests

# Local Module Methods
from tests.support import get_method_names                  # for direct test-suite construction

# Local Module Constants
from src.core.constants import ALBUM_ART                    # for album art directory
from src.core.constants import FOLDER_ART                   # for album-art fixture filenames
from src.core.constants import M3U_EXT                      # for M3U file-pattern extraction tests
from src.core.constants import MP3_EXT                      # for MP3 file-pattern extraction tests

from src.core.paths import RESOURCES_PATH                   # path to static resource files

from tests import TEST_FLAC_MYLES                           # for FLAC album-art extraction tests
from tests import TEST_M4A_DAVIS                            # for M4A album-art extraction tests
from tests import TEST_MP3_ABBA                             # for MP3 album-art extraction tests
from tests import TEST_MP3_COLLINS                          # for MP3 album-art extraction tests
from tests import TEST_MP3_CRUSH                            # for MP3 album-art extraction tests
from tests import TEST_MP3_NO_TAG                           # for audio file without embedded art tests
from tests import TEST_WMA_JOHN                             # for WMA stream album-art tests
from tests import TEST_M3U                                  # for invalid audio input tests
from tests import TEST_TEMP_ROOT                            # temporary root directory for tests
from tests import TEST_TEMP_PREPPED                         # temporary prepped directory for tests
from tests import TEST_TEMP_GENERATED                       # temporary generated directory for tests
from tests import TESTS_TLD                                 # for test music fixture paths

# Local Module Classes
from src.models.audio_info.audio_art import AudioArt        # for handling audio artwork

## @var art
# @brief AudioArt instance under test.
# @details Provides access to album-art functionality.
art = AudioArt()


class TestCliArtProcessing(TestCase):
    '''
    @brief Tests for the CLI art processing functionality.

    @details Verifies the CLI correctly handles audio art processing operations.<br>
    Consequently, suite needs extensive test cases & fixtures to verify CLI behavior.<br>
    The underlying audio art processing model helper functions are tested in the AudioArt model test suite.

    '''

    def _copy_fixtures(self, fixtures: list[str], target: str):
        '''
        @brief Copies a test fixture to the prepped temporary directory.

        @details Ensures that the fixture is available in the isolated test environment.<br>
        Folder structure creation is level agnostic, replicating the relative path from the test root directory.

        @param self {TestCliArtProcessing} The instance of the test class.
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


    @classmethod
    def setUpClass(cls):
        '''
        @brief Initializes data for for the CLI art processing tests.

        @details Creates & cleanups a temporary root directory for test fixtures.<br>
        The temporary root only needs to be created once for the entire test suite.

        @param cls {TestCliArtProcessing} Test class receiving shared fixtures.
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

        @param self {TestCliArtProcessing} Test instance receiving the setup environment.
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

        # @todo mvc-refactoring will be moving album art handling to a different location
        self.album_art = os.path.join(self.generated_files, ALBUM_ART)
        os.makedirs(self.album_art, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.album_art, ignore_errors=True)

        # @todo mvc-refactoring will eventually change GENERATED_PATH

        # patch the GENERATED_PATH constant to point to the temporary generated directory
        # mock requires imported names must be patched where used, not where defined
        generated_path_patcher = patch("src.models.audio_info.audio_art.GENERATED_PATH", self.generated_files)
        generated_path_patcher.start()
        self.addCleanup(generated_path_patcher.stop)

        # get the function names for reporting purposes
        self.extract_album_art_name = art.extract_album_art.__name__
        self.extract_walk_name = art.extract_walk.__name__
        self.set_album_art_name = art.set_album_art.__name__


    def test_extract_album_art(self):
        '''
        @brief Test album-art extraction from an audio file.

        @details Verifies extraction creates the expected album art file.

        @note Test fixture must have valid art metadata tag and data for the audio file type.<br>
        Does create a co-located art file, fixture must be copied to temporary directory.

        @test Happy path.

        @param self {TestCliArtProcessing} The instance of the test class.
        '''
        test_fixtures = [TEST_WMA_JOHN]
        self._copy_fixtures(test_fixtures, self.prepped)

        # set the source audio file for extraction and the expected album-art path
        relative_file_path = os.path.relpath(TEST_WMA_JOHN, TESTS_TLD)
        source = os.path.join(self.prepped, relative_file_path)

        expected_path = os.path.dirname(source)
        expected_art = os.path.join(expected_path, FOLDER_ART)

        art.extract_album_art(source)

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

        @param self {TestCliArtProcessing} The instance of the test class.
        '''

        input_audio = TEST_MP3_ABBA
        album_path = Path(input_audio).parent
        log_msg = f"{album_path} has a {FOLDER_ART}"

        with self.assertLogs(level="INFO") as captured:
            art.extract_album_art(input_audio)

        self.assertEqual(len(captured.records), 1)
        self.assertEqual(captured.records[0].getMessage(), log_msg)


    def test_extract_album_art_no_embedded_art(self):
        '''
        @brief Test album art extraction on audio file without stream or art metadata tag.

        @details Verifies art extraction reports absent album art.

        @note Test fixture must not have a valid art tag for any audio type supported by Mutagen library.<br>
        Does not create or modify any album art files, does not need to copy test fixture.<br>
        Test is coupled to extraction function log output for verification.

        @test Edge case.

        @param self {TestCliArtProcessing} The instance of the test class.
        '''

        input_audio = TEST_MP3_NO_TAG

        log_msg = f"No album art present in {input_audio}"

        with self.assertLogs(level="INFO") as captured:
            art.extract_album_art(input_audio)

        self.assertEqual(len(captured.records), 1)
        self.assertEqual(captured.records[0].getMessage(), log_msg)


    def test_extract_album_art_invalid_audio(self):
        '''
        @brief Test album art extraction from an invalid file.

        @details Verifies extraction logs a message for a non-audio playlist file.

        @note Test fixture must be one of either a non-audio file or an unsupported audio file type.<br>
        Does not create or modify any album art files, does not need to copy test fixture.<br>
        Test is coupled to extraction function log output for verification.

        @test Error case.

        @param self {TestCliArtProcessing} The instance of the test class.
        '''

        input_audio = TEST_M3U
        input_path = Path(input_audio)
        log_msg = f"{input_path.name} is not an audio file"

        with self.assertLogs(level="INFO") as captured:
            art.extract_album_art(input_audio)

        self.assertEqual(len(captured.records), 1)
        self.assertEqual(captured.records[0].getMessage(), log_msg)


    def test_extract_walk(self):
        '''
        @brief Test album-art extraction from all valid audio files.

        @details Verifies walk extraction creates artwork for prepared files without a pattern.

        @note Test fixtures must be one of each supported audio file type, with valid art metadata tag and data for the audio file type.<br>
        Does create a co-located art files, fixtures must be copied to temporary directory structures.

        @test Happy path.

        @param self {TestCliArtProcessing} The instance of the test class.
        '''

        test_fixtures = [TEST_FLAC_MYLES, TEST_M4A_DAVIS, TEST_MP3_CRUSH, TEST_WMA_JOHN]
        self._copy_fixtures(test_fixtures, self.prepped)

        art.extract_walk(self.prepped, None)

        # verify that the expected album-art files exist for all prepared source files
        for audio_file in test_fixtures:
            dir_name = os.path.dirname(audio_file)
            relative_file_path = os.path.relpath(dir_name, TESTS_TLD)
            album_dir = os.path.join(self.prepped, relative_file_path)
            expected_art = os.path.join(album_dir, FOLDER_ART)
            self.assertTrue(os.path.isfile(expected_art), expected_art)


    def test_extract_walk_pattern(self):
        '''
        @brief Test album-art extraction with an MP3 file pattern.

        @details Verifies walk extraction creates artwork only for matching pattern files.

        @note Test fixtures must be one of each supported audio file type, with valid art metadata tag and data for the audio file type.<br>
        Does create a co-located art files, fixtures must be copied to temporary directory structures.

        @test Happy path.

        @param self {TestCliArtProcessing} The instance of the test class.
        '''

        test_fixtures = [TEST_FLAC_MYLES, TEST_M4A_DAVIS, TEST_MP3_CRUSH, TEST_WMA_JOHN]
        self._copy_fixtures(test_fixtures, self.prepped)

        art.extract_walk(self.prepped, MP3_EXT)

        # verify that the expected album-art file exists for the MP3 album
        dir_name = os.path.dirname(TEST_MP3_CRUSH)
        relative_file_path = os.path.relpath(dir_name, TESTS_TLD)
        mp3_album_dir = os.path.join(self.prepped, relative_file_path)
        expected_art = os.path.join(mp3_album_dir, FOLDER_ART)
        self.assertTrue(os.path.isfile(expected_art))

        # verify that no album-art files exist for non-MP3 albums
        for audio_file in (TEST_FLAC_MYLES, TEST_M4A_DAVIS, TEST_WMA_JOHN):
            dir_name = os.path.dirname(audio_file)
            relative_file_path = os.path.relpath(dir_name, TESTS_TLD)
            album_dir = os.path.join(self.prepped, relative_file_path)
            expected_art = os.path.join(album_dir, FOLDER_ART)
            self.assertFalse(os.path.exists(expected_art))


    def test_extract_walk_pattern_invalid(self):
        '''
        @brief Test album-art extraction with an invalid file pattern.

        @details Verifies walk extraction logs an error for a playlist file extension.

        @note Does not create or modify any album art files, does not need to copy test fixture.<br>
        Test is coupled to extraction function log output for verification.<br>

        @test Error case.

        @param self {TestCliArtProcessing} The instance of the test class.
        '''

        log_msg = f"Pattern {M3U_EXT} is not for a valid audio file"

        with self.assertLogs() as captured:
            art.extract_walk(TESTS_TLD, M3U_EXT)

        self.assertEqual(len(captured.records), 1)
        self.assertEqual(captured.records[0].getMessage(), log_msg)


    def test_set_album_art(self):
        '''
        @brief Test setting album-art files in an audio directory.

        @details Verifies matching artwork is copied from resource album art directory.

        @note Audio test fixture must not have a valid art tag for the audio file type or have a co-located art file.<br>
        The art test fixture file name must correspond to the audio text fixture album name.<br>
        Both test fixtures must be copied to the appropriate temporary directories.<br>
        Does create a co-located art file for the album.<br>

        @test Happy path.

        @param self {TestCliArtProcessing} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_COLLINS]
        self._copy_fixtures(test_fixtures, self.prepped)

        # get the album name from the audio file test fixture
        album_name = os.path.basename(os.path.dirname(TEST_MP3_COLLINS))
        # copy art test fixture to temporary resource album art directory
        album_art_fixture = os.path.join(RESOURCES_PATH, ALBUM_ART, f"{album_name}.jpg")
        shutil.copy(album_art_fixture, self.album_art)

        art.set_album_art(self.prepped)

        # verify that the expected album art files exist for all prepared source files
        for audio_file in test_fixtures:
            dir_name = os.path.dirname(audio_file)
            relative_file_path = os.path.relpath(dir_name, TESTS_TLD)
            album_dir = os.path.join(self.prepped, relative_file_path)
            expected_art = os.path.join(album_dir, FOLDER_ART)
            self.assertTrue(os.path.isfile(expected_art), expected_art)


if __name__ == "__main__":
    '''
    @brief Run the TestCliArtProcessing test suite directly.

    @details Collects test methods, adds them to a suite, and executes the suite with a text runner.

    @note This test module can be run directly with `python tests/test_cli_art_processing.py`.

    @test Execution of the test suite.
    '''

    methods = get_method_names(TestCliArtProcessing)

    suite = unittest.TestSuite()
    for name in methods:
        suite.addTest(TestCliArtProcessing(name))

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)
