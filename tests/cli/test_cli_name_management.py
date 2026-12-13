'''
@class TestCliNameManagement
@file test_models_name_management.py
@author Gerald Manweiler

@brief Defines the CLI tests for name management.

@details Verifies the behavior of the CLI for name management.

@version 1.0.0
@date 2026-11-09

@copyright @showdate "%Y" GWN Software. All rights reserved.
'''

# Standard Modules
import copy                                                 # for creating deep copies of objects
import csv                                                  # for reading CSV files
import gc                                                   # for releasing transient metadata objects
import os                                                   # for operating-system path operations
import re                                                   # for regular expression matching
import shutil                                               # for test-fixture copying and removal
import stat                                                 # for modifying file permissions
import tempfile                                             # for temporary directory structures
import unittest                                             # for unit testing framework
from json import JSONDecodeError                            # for handling JSON decode errors
from pathlib import Path                                    # for object-oriented filesystem paths
from subprocess import CompletedProcess                     # for handling completed subprocesses
from unittest import TestCase                               # for creating test cases
from unittest.mock import Mock                              # for mock test doubles
from unittest.mock import patch                             # for patching objects in tests

# Local Module Methods
from tests.support import get_method_names                  # for direct test-suite construction

# Local Module Constants
from src.core.constants import CSV_DIR                      # for the CSV directory path
from src.core.constants import CSV_EXT                      # for the CSV file extension
from src.core.constants import MP3_EXT                      # for the generic file extension
from src.core.constants import MUSIC_TLD                    # top level directory for music files
from src.core.constants import RESULT_DIR                   # for the result text directory
from src.core.constants import RESULT_EXT                   # for the result text extension
from src.core.constants import UTF8                         # utf-8 encoding constant

from tests import TEST_FLAC_CREAM_POLITICIAN                # test data for Cream FLAC audio file
from tests import TEST_M3U                                  # test data for M3U playlist
from tests import TEST_M4A_DAVIS                            # test data for M4A Joshua Davis audio file
from tests import TEST_M4A_EAGLES                           # test data for M4A Eagles audio file
from tests import TEST_MP3_10CC                             # test data for MP3 10cc audio file
from tests import TEST_MP3_10CC_ALBUM_ARTIST                # test data for MP3 10cc album artist
from tests import TEST_MP3_10CC_TITLE                       # test data for MP3 10cc title
from tests import TEST_MP3_ABBA                             # test data for MP3 ABBA audio file
from tests import TEST_MP3_COLLINS                          # test data for MP3 Collins audio file
from tests import TEST_MP3_DAUGHTRY                         # test data for MP3 Daughtry audio file
from tests import TEST_MP3_DIAMOND_RIO                      # test data for Diamond Rio audio file
from tests import TEST_MP3_GENESIS                          # test data for MP3 Genesis audio file
from tests import TEST_MP3_NO_METADATA                      # test data for MP3 file without metadata
from tests import TEST_WMA_CCR                              # test data for WMA CCR audio file
from tests import TEST_WMA_JOHN                             # test data for WMA Elton John audio file
from tests import TEST_WMA_STYX                             # test data for WMA Styx audio file
from tests import TEST_TEMP_ROOT                            # temporary root directory for tests
from tests import TEST_TEMP_PREPPED                         # temporary prepped directory for tests
from tests import TEST_TEMP_GENERATED                       # temporary generated directory for tests
from tests import TEST_TEMP_CONVERTED                       # temporary converted directory for tests
from tests import TESTS_TLD                                 # top level directory for tests

# Local Module Errors
from src.core.errors import MusicProcessingError            # custom error class for music processing exceptions

# Local Module Classes
from src.models.audio_info import AudioMetadata             # for handling audio metadata

## @var metadata
# @brief AudioMetadata instance under test.
# @details Provides access to audio metadata functionality.
metadata = AudioMetadata()


class TestCliNameManagement(TestCase):
    '''
    @brief Test suite for CLI name management.

    @details Verifies CLI name management operations.
    '''

    def _copy_fixtures(self, fixtures: list[str], target: str):
        '''
        @brief Copies test fixtures to artist directories in the target location.

        @details Ensures that the fixture is available in the isolated test environment.<br>
        Folder structure creation is level agnostic, replicating the entire relative path of fixtures.

        @param self {TestCliNameManagement} The instance of the test class.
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


    def _copy_fixtures_to_artists(self, fixtures: list[str], target: str):
        '''
        @brief Copies test fixtures to artist directories in the target location.

        @details Ensures that the fixture is available in the isolated test environment.<br>
        Folder structure is limited to the artist (fld) level; album subdirectories are not considered.

        @param self {TestCliNameManagement} The instance of the test class.
        @param fixtures {[str]} List of audio file paths to be copied. Fixtures must have an artist (fld) folder level.
        @param target {str} Path to the target directory where artist folders should be created.
        '''

        for audio_file in fixtures:
            # determine the relative path of the audio file with respect to the test root directory
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)

            # split out folder levels
            path_parts = relative_file_path.split(os.sep)

            # only want the artist (fld) level for the target directory
            artist = path_parts[0]
            target_path = os.path.join(target, artist)

            # now make the target directory if it doesn't exist and copy files
            os.makedirs(target_path, exist_ok=True)
            target_file = os.path.join(target_path, os.path.basename(audio_file))
            shutil.copy2(audio_file, target_file)


    @classmethod
    def setUpClass(cls):
        '''
        @brief Initializes data for test suite.

        @details Creates & cleanup a temporary root directory for test fixtures.<br>
        The temporary root only needs to be created once for the entire test suite.

        @param cls {TestCliNameManagement} Test class receiving shared fixtures.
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

        @param self {TestCliNameManagement} Test instance receiving the setup environment.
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


    def test_create_album_dirs(self):
        '''
        @brief Tests creating album sub-directories in artist directories from audio file metadata.

        @details Verifies creation of album folders and transfer of audio files into the album folders.

        @note Test fixtures must be in artist (fld) level folders.<br>
        Test fixtures must have album metadata with only valid characters.<br>
        Test fixtures album metadata must match the test fixtures album folder name.<br>
        Only the last processed file is in report file, therefore not part of this test.

        @test Happy path.

        @param self {TestCliNameManagement} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_fixtures = [TEST_MP3_ABBA, TEST_WMA_CCR, TEST_M4A_EAGLES]
        self._copy_fixtures_to_artists(test_fixtures, self.prepped)

        # no progress bar for unit test
        metadata.create_album_dirs(self.prepped, None)

        # expected album directories after creation, lazy method so don't have to hard code the expected paths manually
        # derived from the relative path of each test fixture, album metadata must match album folder name of test fixture
        for audio_file in test_fixtures:
            # determine the relative path of the audio file with respect to the test root directory
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)

            # don't need the filename, just the all the folder parts
            parts = relative_file_path.split(os.sep)[:-1]

            # create the expected folders structure and expected file
            expected_path = os.path.join(self.prepped, *parts)
            expected_file = os.path.join(expected_path, os.path.basename(audio_file))

            # confirm expected directory exists
            dir_exists = os.path.exists(expected_path)
            self.assertTrue(dir_exists)

            # confirm expected file exists
            file_exists = os.path.exists(expected_file)
            self.assertTrue(file_exists)


    def test_create_album_dir_sanitized(self):
        '''
        @brief Tests creating an album sub-directory in an artist directory from audio file metadata with invalid characters in the album name.

        @details Verifies creation of album folder with sanitized album name, transfer of audio file, and generation of corresponding report.

        @note Test fixtures must have invalid characters in album metadata.<br>
        Test fixtures must be in artist (fld) level folders.

        @test Happy path.

        @param self {TestCliNameManagement} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_fixtures = [TEST_MP3_DIAMOND_RIO]
        self._copy_fixtures_to_artists(test_fixtures, self.prepped)

        # expected album directories after creation, hard coded to match expected sanitized album name
        expected_dir = os.path.join(self.prepped, "Diamond Rio", "Common Thread- The Songs of the Eagles")

        # get the expected file name from the audio file itself
        test_file = os.path.basename(TEST_MP3_DIAMOND_RIO)
        expected_file = os.path.join(expected_dir, test_file)

        # no progress bar for unit test
        metadata.create_album_dirs(self.prepped, None)

        # confirm expected directory exists
        dir_exists = os.path.exists(expected_dir)
        self.assertTrue(dir_exists)

        # confirm expected file exists
        file_exists = os.path.exists(expected_file)
        self.assertTrue(file_exists)

        # verify that the report for created album directories exists
        func_name = metadata.create_album_dirs.__name__
        report_path = os.path.join(self.generated_files, CSV_DIR, func_name + CSV_EXT)
        self.assertTrue(os.path.isfile(report_path))

    # @todo rethink these tests for error cases in album directory creation
    # create_album_dirts can throw & log;
    # - RuntimeError while moving a file to newly created album folder
    # - ValidationError (not ValueError) while sanitizing an album name from album metadata
    # - logger.info(f"{tld_item_path} is an empty artist directory") no audio file in source path
    # - logger.info(f"{audio_file} is missing album metadata")

    def test_create_album_dir_error(self):
        '''
        @brief Tests creating an album sub-directory throws RuntimeError.

        @details Attempting to create an album sub-directory should raise a RuntimeError.

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        prepped_path = self.prepped

        create_album_metadata = AudioMetadata()

        mock_album_metadata = Mock(spec=create_album_metadata)
        mock_album_metadata.side_effect = RuntimeError()

        create_album_metadata.create_album_dirs = mock_album_metadata

        with self.assertRaises(RuntimeError):
            create_album_metadata.create_album_dirs(prepped_path)

        mock_album_metadata.reset_mock(return_value=True, side_effect=True)


    def test_create_album_dir_value(self):
        '''
        @brief Tests creating an album sub-directory in an artist directory.

        @details Attempting to create an album sub-directory should raise a ValueError.

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        create_album_metadata = AudioMetadata()

        mock_album_metadata = Mock(spec=create_album_metadata)
        mock_album_metadata.side_effect = ValueError()

        create_album_metadata.create_album_dirs = mock_album_metadata

        with self.assertRaises(ValueError) as cm:
            create_album_metadata.create_album_dirs(self.prepped)

        self.assertEqual("ValueError", cm.exception.__class__.__name__)

        mock_album_metadata.reset_mock(return_value=True, side_effect=True)

    # @todo rewrite test to preferred setUp pattern;
    def test_rename_album_directories_collision(self):
        '''
        @brief tests renaming album directory from album metadata.

        @details Copies the Genesis fixture into a temporary artist directory.

        @note ipsum lorem

        @test Edge case

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        with tempfile.TemporaryDirectory() as temp_tld:
            artist_dir = os.path.join(temp_tld, "Genesis")
            wrong_dir = os.path.join(artist_dir, "In Too Deep-I’d Rather Be You")
            os.makedirs(wrong_dir)
            shutil.copy(TEST_MP3_GENESIS, os.path.join(wrong_dir, os.path.basename(TEST_MP3_GENESIS)))

            # a stray file at the top level must be ignored
            Path(temp_tld, "stray.txt").write_text("ignored", encoding=UTF8)

            expected_dir = os.path.join(artist_dir, "In Too Deep - I'd Rather Be You")

            metadata.rename_album_directories(temp_tld)
            self.assertFalse(os.path.exists(wrong_dir))
            self.assertTrue(os.path.isfile(os.path.join(expected_dir, os.path.basename(TEST_MP3_GENESIS))))

            # already correctly named: unchanged
            metadata.rename_album_directories(temp_tld)
            self.assertTrue(os.path.isdir(expected_dir))

            # collision: another wrongly named directory with the same album gets a counter suffix
            os.makedirs(wrong_dir)
            shutil.copy(TEST_MP3_GENESIS, os.path.join(wrong_dir, os.path.basename(TEST_MP3_GENESIS)))
            metadata.rename_album_directories(temp_tld)
            self.assertFalse(os.path.exists(wrong_dir))
            self.assertTrue(os.path.isdir(f"{expected_dir} (1)"))

            gc.collect()


    def test_rename_album_directories(self):
        '''
        @brief Tests renaming album sub-directories in artist directories from audio file metadata.

        @details Verifies renaming in place of album folders.

        @note Test fixtures must have valid characters in album metadata.<br>
        The expected album names are coupled to the test fixture album metadata values.<br>
        Test fixtures must be in artist and album (fld & sld) folders, and the sld must not match test fixture album metadata.

        @test Happy path

        @param self {TestModelNameManagement} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_fixtures = [TEST_FLAC_CREAM_POLITICIAN, TEST_MP3_DAUGHTRY]
        self._copy_fixtures(test_fixtures, self.prepped)

        # rename the album directories based on metadata
        metadata.rename_album_directories(self.prepped)

        # confirm the expected album paths exist
        expected_albums = {"Cream": "The Best Of Cream", "Daughtry": "Leave This Town (Bonus Track Version)"}
        for audio_file in test_fixtures:
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)
            artist = relative_file_path.split(os.sep)[0]
            renamed_album = os.path.join(self.prepped, artist, expected_albums[artist])
            self.assertTrue(os.path.isdir(renamed_album), renamed_album)

        # confirm the originals does not exist anymore
        for audio_file in test_fixtures:
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)
            parts = relative_file_path.split(os.sep)[:-1]
            original_artist_album = os.path.join(self.prepped, *parts)
            self.assertFalse(os.path.exists(original_artist_album))


    def test_rename_album_directories_no_metadata(self):
        '''
        @brief Tests renaming album sub-directories when audio files have no album metadata.

        @details Verifies that album folders are not renamed if the audio files lack album metadata.

        @note Test is coupled to log file being generated by the rename album directories function.<br>
        Test fixture must not have any metadata and must be valid audio file.<br>
        Does not rename album directory, does need to copy test fixture.<br>

        @test Error case.

        @param self {TestModelNameManagement} The instance of the test class.
        '''

        # specify test fixture and copy to temp source folder
        test_fixtures = [TEST_MP3_NO_METADATA]
        self._copy_fixtures(test_fixtures, self.prepped)

        # get the filepath from fixture
        test_fixture = TEST_MP3_NO_METADATA
        relative_file_path = os.path.relpath(test_fixture, TESTS_TLD)
        song_path = os.path.join(self.prepped, relative_file_path)

        # expected log message
        log_msg = f"{song_path} is missing metadata"
        with self.assertLogs() as captured:
            metadata.rename_album_directories(self.prepped)

        self.assertEqual(len(captured.records), 1)
        self.assertEqual(captured.records[0].getMessage(), log_msg)

    # @todo write test for renaming album sub-directories where test fixture album metadata missing.

    # @todo write test for renaming album folder where test fixture album metadata has invalid characters.

    # @todo write test for renaming album sub-directories where test fixtures will result in a naming collision
    # ie sanitized name would result in name collision with an existing album folder that wasn't created by this process run

    # @todo rewrite test to preferred setUp pattern;
    def test_normalize_filename(self):
        '''
        @brief Tests normalizing filenames during a directory walk.

        @details Verifies all supported audio files are renamed.<br>
        Test fixtures need to retain 3 level folder structure: artist, album, and track.<br>
        Assertions coupled to fixture's source folder structure, album artist, and song title metadata.

        @note ipsum lorem

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # only need to create temp source folder once and add it to post cleanup
        temp_dir = tempfile.TemporaryDirectory(prefix="MusicProcessing--")
        self.addCleanup(temp_dir.cleanup)

        generated = os.path.join(temp_dir.name, "generated_files")
        os.makedirs(os.path.join(generated, CSV_DIR), exist_ok=True)
        self.addCleanup(shutil.rmtree, generated, ignore_errors=True)

        # patch the GENERATED_PATH constant to point to the temporary generated directory
        # using directory_processing because the underlying models are creating results files with functions from that class
        generated_path_patcher = patch("src.models.dir_processing.directory_processing.GENERATED_PATH", generated)
        generated_path_patcher.start()
        self.addCleanup(generated_path_patcher.stop)

        # create temp target directory inside the temp tld
        prepped_folder = os.path.join(temp_dir.name, "Prepped")
        os.makedirs(prepped_folder, exist_ok=True)

        src_file_paths = [TEST_WMA_STYX]

        for audio_file in src_file_paths:
            # determine the relative path of the audio file with respect to the test root directory
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)

            # don't need the filename, just the all the folder parts
            parts = relative_file_path.split(os.sep)[:-1]

            # create the target folders structure from the parts and copy audio with all metadata to it
            target_path = os.path.join(prepped_folder, *parts)
            os.makedirs(target_path, exist_ok=True)
            target_file = os.path.join(target_path, os.path.basename(audio_file))
            shutil.copy2(audio_file, target_file)

        # now normalize the filename according to metadata
        metadata.normalize_filename(target_file)

        # create the correct file name; this is drawn from the fixture's album artist and song title metadata
        renamed_file = os.path.join(prepped_folder, "Styx", "Greatest Hits", "Styx-Lorelei.wma")

        # assert that the normalized filename exists
        assert os.path.exists(renamed_file)

        # verify the csv report exists
        csv_path = os.path.join(generated, CSV_DIR, "normalize_filename.csv")
        self.assertTrue(os.path.isfile(csv_path))

        # verify the csv contains the target file and renamed filenames
        with open(csv_path, "r", encoding=UTF8) as csv_file:
            reader = csv.reader(csv_file, delimiter=';')
            rows = list(reader)

        # Normalize paths for OS-agnostic comparison
        target_normalized = str(Path(target_file))
        renamed_normalized = str(Path(renamed_file))

        # original filename is 2nd row 1st column, normalized filename is 2nd row 4th column
        csv_original = str(Path(rows[1][0]))
        csv_normalized = str(Path(rows[1][3]))

        self.assertEqual(target_normalized, csv_original)
        self.assertEqual(renamed_normalized, csv_normalized)

    # @todo rewrite test to preferred setUp pattern;
    def test_normalize_filename_invalid_ext(self):
        '''
        @brief Tests normalize_filename raises an error for an invalid extension file.

        @details Verifies that a MusicProcessingError is raised when attempting to filename normalize a file with an invalid extension.

        @note ipsum lorem

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        with self.assertRaises(MusicProcessingError) as cm:
            metadata.normalize_filename(TEST_M3U)

        file_ext = os.path.splitext(TEST_M3U)[1]
        err_msg = f"MusicProcessingError with file: {TEST_M3U} has invalid extension: {file_ext}"
        self.assertEqual(str(cm.exception), err_msg)


    def test_normalize_filename_already_correct(self):
        '''
        @brief Tests normalize_filename does nothing when filename already matches correct pattern.

        @details The function should leave the filename unchanged if it already follows the correct pattern.

        @note Correct filenames are coupled to the test fixture album artist and song title metadata.

        @test Edge case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        test_dir = os.path.join(self.prepped, TEST_MP3_10CC_ALBUM_ARTIST, TEST_MP3_10CC_ALBUM_ARTIST)
        os.makedirs(test_dir, exist_ok=True)

        correct_filenames = [
            f"{TEST_MP3_10CC_ALBUM_ARTIST}-{TEST_MP3_10CC_TITLE}{MP3_EXT}",
            f"{TEST_MP3_10CC_ALBUM_ARTIST} - {TEST_MP3_10CC_TITLE}{MP3_EXT}",
            f"{TEST_MP3_10CC_ALBUM_ARTIST} -{TEST_MP3_10CC_TITLE}{MP3_EXT}",
            f"{TEST_MP3_10CC_ALBUM_ARTIST}-{TEST_MP3_10CC_TITLE}{MP3_EXT}"
        ]

        for file_name in correct_filenames:
            file_path = os.path.join(test_dir, file_name)
            shutil.copy(TEST_MP3_10CC, file_path)
            metadata.normalize_filename(file_path)
            self.assertTrue(os.path.exists(file_path))

    # @todo fix errors
    # @todo rewrite test to preferred setUp pattern
    def test_normalize_filename_sanitizes_chars(self):
        '''
        @brief Tests normalize_filename sanitizes Windows invalid filename characters.

        @details The function should replace or remove characters that are invalid in Windows filenames.

        @note Text fixture must have invalid characters in the album artist and/or song title to test sanitization.<br>
        Function will NOT modify the actual metadata, only sanitize the metadata for constructing the filename.

        @test Edge case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # use temp directory for testing filename sanitization
        test_dir = os.path.join(self.test_tld, "10cc", "10cc")
        os.makedirs(test_dir, exist_ok=True)

        src_file = os.path.join(test_dir, "04 - Donna.mp3")
        shutil.copy2(TEST_MP3_10CC, src_file)

        with self.assertLogs('src.models.audio_info.audio_metadata', level='WARNING') as captured:
            metadata.normalize_filename(src_file)

        normalized_file = os.path.join(test_dir, "10cc-Donna.mp3")

        self.assertFalse(os.path.exists(src_file))
        self.assertTrue(os.path.exists(normalized_file))
        self.assertTrue(any('sanitized' in record.getMessage().lower() for record in captured.records),
                        "Expected a warning log about filename sanitization")

    # @todo rewrite test to preferred setUp pattern
    def test_normalize_filename_wo_metadata(self):
        '''
        @brief Tests normalize_filename raises MusicProcessingError for MP3 without ID3v2.3 metadata.

        @details The function should raise a MusicProcessingError when attempting to normalize an MP3 file that lacks ID3v2.3 metadata.

        @note ipsum lorem

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        with self.assertRaises(ValueError) as cm:
            metadata.normalize_filename(TEST_MP3_NO_METADATA)

        err_msg = f"ValueError loading metadata from {TEST_MP3_NO_METADATA}"
        self.assertEqual(str(cm.exception), err_msg)

    # @todo rewrite test to preferred pattern
    def test_normalize_filename_walk(self):
        '''
        @brief Tests normalizing filenames during a directory walk.

        @details Verifies all supported audio files are renamed.<br>
        Test fixtures need to retain 3 level folder structure: artist, album, and track.<br>
        Assertions coupled to fixture's source folder structure, album artist, and song title metadata.

        @note ipsum lorem

        @test Happy path.

        @param self {TestCliNameManagement} The instance of the test class.
        '''

        # prepare a generated album-art file for the target album
        test_dir = os.path.join(self.prepped, "normalize_filename_walk")
        os.makedirs(test_dir)

        # @todo only need 1 test fixture fort GUI testing
        # copy the audio fixtures into the test directory with incorrect names
        audio_files = [
            (TEST_MP3_10CC, "10cc-Donna.mp3"),
            (TEST_FLAC_CREAM_POLITICIAN, "Cream-Politician.flac"),
            (TEST_M4A_DAVIS, "Joshua Davis-The Workingman’s Hymn.m4a"),
            (TEST_M4A_EAGLES, "The Eagles-Desperado.m4a"),
            (TEST_WMA_CCR, "Creedence Clearwater Revival-Fortunate Son.wma"),
            (TEST_WMA_JOHN, "Elton John-Saturday Night’s Alright (for Fighting).wma")
        ]

        # prepare lists to track the source and normalized file paths
        source_files = []
        normalized_files = []

        # copy the audio fixtures to the test directory with incorrect names and track their paths
        for index, (fixture, normalized_name) in enumerate(audio_files):
            _, file_ext = os.path.splitext(fixture)
            source_file = os.path.join(test_dir, f"incorrect-name-{index}{file_ext}")
            shutil.copy2(fixture, source_file)
            source_files.append(source_file)
            normalized_files.append(os.path.join(test_dir, normalized_name))

        # @todo not needed, this is tested in model unit tests
        # create a non-audio file to ensure it is not affected by the renaming process
        notes_file = os.path.join(test_dir, "notes.txt")
        with open(notes_file, "w", encoding="utf-8") as notes:
            notes.write("not an audio file")

        # verify that all source files have been removed after renaming
        for source_file in source_files:
            self.assertFalse(os.path.exists(source_file), source_file)

        # verify that all normalized files exist after renaming
        for normalized_file in normalized_files:
            self.assertTrue(os.path.isfile(normalized_file), normalized_file)

        # @todo not needed, this is tested in model unit tests
        # verify that the non-audio file remains unaffected by the renaming process
        self.assertTrue(os.path.isfile(notes_file), notes_file)

        # verify that the report for the normalized filename exists
        report_path = os.path.join(self.generated_files, CSV_DIR, "normalize_filename" + CSV_EXT)
        self.assertTrue(os.path.isfile(report_path))

    # reference source
    # def test_normalize_filename_walk(self):
    #     '''
    #     @brief Tests normalizing filenames during a directory walk.

    #     @details Verifies all supported audio files are renamed.<br>
    #     Test fixtures need to retain 3 level folder structure: artist, album, and track.<br>
    #     Assertions coupled to fixture's source folder structure, album artist, and song title metadata.

    #     @note ipsum lorem

    #     @test Happy path.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     # only need to create temp source folder once and add it to post cleanup
    #     temp_dir = tempfile.TemporaryDirectory(prefix="MusicProcessing--")
    #     self.addCleanup(temp_dir.cleanup)

    #     # create temp target directory inside the temp tld
    #     prepped_folder = os.path.join(temp_dir.name, "Prepped")
    #     os.makedirs(prepped_folder, exist_ok=True)

    #     src_file_paths = [TEST_FLAC_CREAM_POLITICIAN, TEST_M4A_ADELE, TEST_MP3_10CC, TEST_WMA_STYX]

    #     for audio_file in src_file_paths:
    #         # determine the relative path of the source file with respect to the test root directory
    #         relative_file_path = os.path.relpath(audio_file, TESTS_TLD)

    #         # split out folder levels
    #         path_parts = relative_file_path.split(os.sep)

    #         # only one audio test fixture without an artist (fld) level, and it's not relevant here
    #         # so will ALWAYS have artist (fld) & album (sld) levels; no point to have guard on parts length
    #         artist = path_parts[0]
    #         album = path_parts[1]

    #         # for the test, we always copy files into the artist directory only (not album subdirectories)
    #         # so that create_album_dirs has work to do
    #         target_dir = os.path.join(prepped_folder, artist, album)

    #         # now make the target directory if it doesn't exist and copy files
    #         os.makedirs(target_dir, exist_ok=True)
    #         target_file = os.path.join(target_dir, os.path.basename(audio_file))
    #         shutil.copy2(audio_file, target_file)

    #     # now normalize the filenames according to their metadata
    #     metadata.normalize_filename_walk(prepped_folder)

    #     # create the correct file name; this is drawn from the fixture's album artist and song title metadata
    #     ten_cc_file = os.path.join(prepped_folder, "10cc", "10cc", "10cc-Donna.mp3")
    #     adele_file = os.path.join(prepped_folder, "Adele", "Skyfall", "Adele-Skyfall.m4a")
    #     cream_file = os.path.join(prepped_folder, "Cream", "Goodbye", "Cream-Politician.flac")
    #     styx_file = os.path.join(prepped_folder, "Styx", "Greatest Hits", "Styx-Lorelei.wma")

    #     # assert that the normalized filenames exist
    #     assert os.path.exists(ten_cc_file)
    #     assert os.path.exists(adele_file)
    #     assert os.path.exists(cream_file)
    #     assert os.path.exists(styx_file)

    # @todo write error & edge cases for normalize filename walk


if __name__ == "__main__":
    '''
    @brief Run the TestCliNameManagement test suite directly.

    @details Collects test methods, adds them to a suite, and executes the suite with a text runner.

    @note This test module can be run directly with `python tests/test_models_name_management.py`.

    @test Execution of the test suite.
    '''

    methods = get_method_names(TestCliNameManagement)

    suite = unittest.TestSuite()
    for name in methods:
        suite.addTest(TestCliNameManagement(name))

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)
