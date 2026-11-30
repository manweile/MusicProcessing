'''
@class TestAudioMetadata
@file test_models_audio_metadata.py
@author Gerald Manweiler

@brief Defines the test audio metadata class.

@details Tests AudioMetadata reading, conversion, mapping, and file-name normalization behavior.

@version 1.0.0
@date 2026-09-22

@copyright @showdate "%Y" GWN Software. All rights reserved.
'''

# Standard Modules
import copy                                                 # for creating deep copies of objects
import gc                                                   # for releasing transient metadata objects
import hashlib                                              # for validating fixture files remain unchanged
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
from unittest.mock import call                              # for expected mock calls
from unittest.mock import patch                             # for patching objects in tests

# Third Party Modules
import mutagen                                              # for handling various audio metadata formats
from mutagen._util import MutagenError                      # for handling mutagen-specific errors

# Local Module Methods
from tests.support import get_method_names                  # for direct test-suite construction
from tests.support import FakeProgress                      # recording progress reporter

# Local Module Constants
from src.core.constants import AUDIO_FILES                  # directory containing audio files
from src.core.constants import CSV_DIR                      # directory containing CSV files
from src.core.constants import CSV_EXT                      # file extension for CSV files
from src.core.constants import FLAC_EXT                     # file extension for FLAC audio files
from src.core.constants import FOLDER_ART                   # directory containing folder art images
from src.core.constants import M4A_EXT                      # file extension for M4A audio files
from src.core.constants import MP3_EXT                      # file extension for MP3 audio files
from src.core.constants import MUSIC_TLD                    # top level directory for music files
from src.core.constants import PLAYLIST_EXTS                # supported playlist file extensions
from src.core.constants import RESULT_DIR                   # directory for storing test results
from src.core.constants import RESULT_EXT                   # file extension for result files
from src.core.constants import WMA_EXT                      # file extension for WMA audio files
from src.core.constants import UTF8                         # utf-8 encoding constant

from src.core.paths import GENERATED_PATH                   # path to generated files

from tests import TEST_FLAC_CREAM                           # test data for FLAC Cream audio file
from tests import TEST_FLAC_CREAM_ALBUM_ARTIST              # test data for FLAC Cream album artist
from tests import TEST_FLAC_CREAM_BADGE                     # test data for FLAC Cream badge
from tests import TEST_FLAC_CREAM_TITLE                     # test data for FLAC Cream title
from tests import TEST_M3U                                  # test data for M3U playlist
from tests import TEST_M4A_DAVIS                            # test data for M4A Davis audio file
from tests import TEST_M4A_DAVIS_ALBUM_ARTIST               # test data for M4A Davis album artist
from tests import TEST_M4A_DAVIS_TITLE                      # test data for M4A Davis title
from tests import TEST_M4A_EAGLES                           # test data for M4A Eagles audio file
from tests import TEST_MP3_10CC                             # test data for MP3 10CC audio file
from tests import TEST_MP3_10CC_ALBUM_ARTIST                # test data for MP3 10CC album artist
from tests import TEST_MP3_10CC_TITLE                       # test data for MP3 10CC title
from tests import TEST_MP3_ABBA                             # test data for MP3 ABBA audio file
from tests import TEST_MP3_CRUSH                            # test data for MP3 Crush audio file
from tests import TEST_MP3_GENESIS                          # test data for MP3 Genesis audio file
from tests import TEST_MP3_NO_TAG                           # test data for MP3 with no tag
from tests import TEST_MP3_NO_METADATA                      # test data for MP3 with no metadata
from tests import TESTS_PATH                                # path directory for tests
from tests import TESTS_TLD                                 # top level directory for tests
from tests import TEST_WAV_NONE                             # test data for WAV with no metadata
from tests import TEST_WMA_CCR                              # test data for WMA CCR audio file
from tests import TEST_WMA_JOHN                             # test data for WMA John audio file
from tests import TEST_WMA_JOHN_ALBUM_ARTIST                # test data for WMA John album artist
from tests import TEST_WMA_JOHN_TITLE                       # test data for WMA John title

# Local Module Errors
from src.core.errors import MusicProcessingError            # custom error class for music processing exceptions

# Local Module Classes
from src.models.audio_info import AudioMetadata             # class for accessing audio metadata

## @var metadata
# @brief AudioMetadata instance under test.
# @details Provides access to audio metadata functionality.
metadata = AudioMetadata()


class TestAudioMetadata(TestCase):
    '''
    @brief Test suite for AudioMetadata class.

    @details Verifies AudioMetadata behavior across supported music-file fixtures.
    '''

    @classmethod
    def setUpClass(cls):
        '''
        @brief Initialize data for test suite.

        @details Creates shared fixture paths, expected results, and metadata values for the test suite.

        @param cls {TestAudioMetadata} Test class receiving shared fixtures.
        '''

        # the top level directory path where files will be created - D:\MusicProcessing\src\generated_files\Music
        cls.test_tld = os.path.join(GENERATED_PATH, MUSIC_TLD)
        # directory for text result files - D:\MusicProcessing\src\generated_files\Result
        cls.txt_dir = os.path.join(GENERATED_PATH, RESULT_DIR)
        cls.genre_report = os.path.join(cls.txt_dir, "update_genres" + RESULT_EXT)

        # Conversion & Metadata Walk Tests Setup
        # The conversion tests are DESTRUCTIVE, therefore need exact copies of the original files
        # The audio files will change type during conversion, and the art files will be consumed in the process

        # directory for conversion & get metadata "walk" type tests: D:\MusicProcessing\tests\ConvertedMusic
        cls.converted = os.path.join(TESTS_PATH, "ConvertedMusic")

        # For conversion test that only needs a single mp3 file
        cls.mp3_result = os.path.join(cls.test_tld, "Abba", "Waterloo", "ABBA-Waterloo.mp3")

        # audio filenames for conversion tests assertions, no point in duplicating the single mp3 path creation logic
        cream_path = os.path.join(cls.test_tld, "Cream", "Goodbye", "Cream-Badge.mp3")
        eagles_path = os.path.join(cls.test_tld, "The Eagles", "Desperado", "The Eagles-Desperado.mp3")
        ccr_path = os.path.join(cls.test_tld, "Creedence Clearwater Revival", "Chronicle, Vol. 1", "Creedence Clearwater Revival-Fortunate Son.mp3")
        cls.converted_results = [cream_path, eagles_path, cls.mp3_result, ccr_path]

        # audio filenames for tag walk tests assertions
        # not in a sequence, different tag walk tests have differing results dependent on the tag retrieval method (Mutagen vs ffprobe)
        cls.mp3_line = os.path.join(cls.converted, "Abba", "Waterloo", "ABBA-Waterloo.mp3")
        cls.wma_line = os.path.join(cls.converted, "Creedence Clearwater Revival", "Chronicle, Vol. 1",
                                    "Creedence Clearwater Revival-Fortunate Son.wma")
        cls.m4a_line = os.path.join(cls.converted, "The Eagles", "Desperado", "The Eagles-Desperado.m4a")
        cls.flac_line = os.path.join(cls.converted, "Cream", "Goodbye", "Cream-Badge.flac")

        # copy input files to converted directory
        # these files will be used for tests that walk directories - converting audio files and getting metadata information
        # for the audio file conversion tests, also have to copy the folder art and include it in the converted directory
        cls.converted_file_paths = [TEST_FLAC_CREAM_BADGE, TEST_M4A_EAGLES, TEST_MP3_ABBA, TEST_WMA_CCR]
        for src_converted in cls.converted_file_paths:
            # get the audio file name w/o path
            # eg from D:\MusicProcessing\tests\Music\The Eagles\Desperado\The Eagles-Desperado.m4a -> The Eagles-Desperado.m4a
            file_name = os.path.basename(src_converted)

            # get audio file parent path parts
            # D:\MusicProcessing\tests\Music\The Eagles\Desperado > D:\, MusicProcessing, tests, Music, The Eagles, Desperado
            file_path = Path(src_converted)
            file_parent = file_path.parent
            path_parts = file_parent.parts

            # build up the artist & album path, from last 2 elements of file parent path parts
            # The Eagles, Desperado -> The Eagles\Desperado
            full_len = len(path_parts)
            artist_len = full_len - 2
            artist_album = ""
            for i in range(artist_len, full_len):
                artist_album = os.path.join(artist_album, path_parts[i])

            # create the destination directory, create the destination path for the audio file, and copy the file
            # D:\MusicProcessing\tests\ConvertedMusic\The Eagles\Desperado\
            # D:\MusicProcessing\tests\ConvertedMusic\The Eagles\Desperado\The Eagles-Desperado.m4a
            dest_dir = os.path.join(cls.converted, artist_album)
            os.makedirs(dest_dir, exist_ok=True)
            dest_path = os.path.join(dest_dir, file_name)
            shutil.copy(src_converted, dest_path)

            # create source and destination Folder.jpg paths for audio file and copy
            # eg D:\MusicProcessing\tests\Music\The Eagles\Desperado\Folder.jpg
            # eg D:\MusicProcessing\tests\ConvertedMusic\The Eagles\Desperado\Folder.jpg
            src_jpg = os.path.join(TESTS_TLD, artist_album, FOLDER_ART)
            if os.path.exists(src_jpg):
                dest_jpg = os.path.join(dest_dir, FOLDER_ART)
                shutil.copy(src_jpg, dest_jpg)

        # Create Album Sub-Directory Tests Setup
        # Creating album sub-directories would pollute the test fixture Music directory, so we use a separate directory for these tests
        # We only have to create the artist directories, the album sub-directories will be created by the tests themselves

        cls.prepped = os.path.join(TESTS_PATH, "PreppedMusic")

        # expected results for create album test assertions
        eagles_album_path = os.path.join(cls.prepped, "The Eagles", "Desperado")
        abba_album_path = os.path.join(cls.prepped, "Abba", "Waterloo")
        ccr_album_path = os.path.join(cls.prepped, "Creedence Clearwater Revival", "Chronicle, Vol. 1")
        genesis_album_path = os.path.join(cls.prepped, "Genesis", "In Too Deep - I'd Rather Be You")
        cls.prepped_results = [eagles_album_path, abba_album_path, ccr_album_path, genesis_album_path]

        # copy input files to prepped directory
        # these files will be used for tests that use album metadata to create album sub-directories
        cls.prepped_src_file_paths = [TEST_M4A_EAGLES, TEST_MP3_ABBA, TEST_MP3_GENESIS, TEST_MP3_NO_METADATA, TEST_WMA_CCR]
        for src_prepped in cls.prepped_src_file_paths:
            # get audio file name w/o path:
            # D:\MusicProcessing\tests\Music\The Eagles\Desperado\The Eagles-Desperado.m4a > The Eagles-Desperado.m4a
            file_name = os.path.basename(src_prepped)

            # get audio file parent path parts
            # D:\MusicProcessing\tests\Music\The Eagles\Desperado > D:\, MusicProcessing, tests, Music, The Eagles, Desperado
            file_path = Path(src_prepped)
            file_parent = file_path.parent
            # don't want album, tests will create those, so trim parts list:
            # D:\, MusicProcessing, tests, Music, The Eagles
            path_parts = file_parent.parts[:-1]

            # build up the artist path, from last element of file parent path parts
            # The Eagles -> The Eagles
            full_len = len(path_parts)
            artist_len = full_len - 1
            artist = ""
            for i in range(artist_len, full_len):
                artist = os.path.join(artist, path_parts[i])

            # create the destination directory, create the destination path for the audio file, and copy the file
            # D:\MusicProcessing\tests\PreppedMusic\The Eagles
            # D:\MusicProcessing\tests\PreppedMusic\The Eagles\The Eagles-Desperado.m4a
            dest_dir = os.path.join(cls.prepped, artist)
            os.makedirs(dest_dir, exist_ok=True)
            dest_path = os.path.join(dest_dir, file_name)
            shutil.copy(src_prepped, dest_path)

        # Artist Genre Update Tests Setup
        # Genre tests modify the genre metadata of the audio files, so we need a separate directory to avoid affecting the original files
        # Easier than restoring the files after each test, or analyzing test interactions for conflicts and curating the test interactions
        # Genre tests also modify the genre csv file, so we need to work on a copy of it as well

        # Directory for artist genre update tests: D:\MusicProcessing\tests\GenreMusic
        cls.genre = os.path.join(TESTS_PATH, "GenreMusic")

        # Dictionary mapping test case names to their corresponding file paths within the genre test directory
        empty_mp3_path = os.path.join(cls.genre, "38 Special", "Teachers", "38 Special-Teacher Teacher.mp3")
        missing_mp3_path = os.path.join(
            cls.genre, "Bear McCreary", "Battlestar Galactica", "Bear McCreary - BSG Gayatri Mantra Theme Song.mp3"
        )
        multi_flac_path = os.path.join(cls.genre, "Cream", "Goodbye", "Cream-Badge.flac")
        recursive_flac_path = os.path.join(cls.genre, "Cream", "Goodbye", "02. Politician.flac")
        single_m4a_path = os.path.join(cls.genre, "The Eagles", "Desperado", "The Eagles-Desperado.m4a")
        single_wma_path = os.path.join(
            cls.genre, "Creedence Clearwater Revival", "Chronicle, Vol. 1", "Creedence Clearwater Revival-Fortunate Son.wma"
        )
        unmatched_mp3_path = os.path.join(cls.genre, "Daughtry", "Leave This Town", "Daughtry-No Surprise.mp3")
        cls.genre_files = {
            "empty_mp3": empty_mp3_path,
            "missing_mp3": missing_mp3_path,
            "multi_flac": multi_flac_path,
            "recursive_flac": recursive_flac_path,
            "single_m4a": single_m4a_path,
            "single_wma": single_wma_path,
            "unmatched_mp3": unmatched_mp3_path
        }

        # copy input files to genre directory
        # these files will be used for tests that update genre metadata from a CSV file
        teachers_path = os.path.join(TESTS_TLD, "38 Special", "Teachers", "38 Special-Teacher Teacher.mp3")
        battlestar_path = os.path.join(TESTS_TLD, "Bear McCreary", "Battlestar Galactica", "Bear McCreary - BSG Gayatri Mantra Theme Song.mp3")
        daughtry_path = os.path.join(TESTS_TLD, "Daughtry", "Leave This Town", "Daughtry-No Surprise.mp3")
        cls.genre_source_file_paths = [
            teachers_path,
            battlestar_path,
            TEST_FLAC_CREAM,
            TEST_FLAC_CREAM_BADGE,
            TEST_M4A_EAGLES,
            daughtry_path,
            TEST_WMA_CCR
        ]

        # Copy each source file to the genre test directory, preserving the artist/album subdirectory structure
        for src_genre in cls.genre_source_file_paths:
            # get audio filename w/o path
            file_name = os.path.basename(src_genre)

            # get audio file parent path parts
            file_parent = Path(src_genre).parent
            path_parts = file_parent.parts

            # build up the artist & album path, from last 2 elements of file parent path parts
            full_len = len(path_parts)
            artist_len = full_len - 2
            artist_album = ""
            for i in range(artist_len, full_len):
                artist_album = os.path.join(artist_album, path_parts[i])

            # create the destination directory, create the destination path for the audio file, and copy the file
            dest_dir = os.path.join(cls.genre, artist_album)
            os.makedirs(dest_dir, exist_ok=True)
            dest_path = os.path.join(dest_dir, file_name)
            os.makedirs(os.path.dirname(dest_path), exist_ok=True)
            shutil.copy(src_genre, dest_path)

        # copy the CSV file for genre update tests
        cls.genre_csv = os.path.join(cls.genre, "artist_genre_test.csv")
        test_csv_path = os.path.join(TESTS_PATH, "artist_genre_test.csv")
        shutil.copy(test_csv_path, cls.genre_csv)


    @classmethod
    def tearDownClass(cls):
        '''
        @brief Clean up walk-test source files and directories.

        @details Removes converted, prepared, and genre-update fixture directories after the test suite completes.

        @param cls {type[TestAudioMetadata]} Test class containing shared fixture paths.
        '''

        def remove_readonly(function, path, exception):
            '''
            @brief Helper function to remove read-only files and directories.

            @details Changes the file permissions to writable before attempting to delete the file or directory.<br>
            Nested because it is only used within the context of the tearDownClass method and is not needed elsewhere.

            @param function {function} The function to call for removing the file or directory.
            @param path {str} The path to the file or directory to remove.

            @param exception {Exception} The exception raised during the removal attempt.
            '''

            os.chmod(path, stat.S_IWRITE)
            function(path)

        # Force garbage collection to clean up any lingering file handles or references before removing directories
        gc.collect()

        if os.path.exists(cls.converted):
            shutil.rmtree(cls.converted, onexc=remove_readonly)

        if os.path.exists(cls.prepped):
            shutil.rmtree(cls.prepped, onexc=remove_readonly)

        if os.path.exists(cls.genre):
            shutil.rmtree(cls.genre, onexc=remove_readonly)


    def tearDown(self):
        '''
        @brief Clean up generated audio files and directories.

        @details Removes generated normalization files after each test case.

        @param self {TestAudioMetadata} Test instance containing generated output paths.
        '''

        if os.path.exists(self.test_tld):
            shutil.rmtree(self.test_tld)


    def test_convert_file(self):
        '''
        @brief Test converting a valid audio file to mp3 format.

        @details The source audio files must have a co-located Folder.jpg file.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        for src_file in self.converted_file_paths:
            metadata.convert_file(src_file, None, show_spinner=False)

        for audio_file in self.converted_results:
            audio_exists = os.path.exists(audio_file)
            self.assertTrue(audio_exists)


    def test_covert_file_with_target(self):
        '''
        @brief Test converting a valid audio file with a specified target path.

        @details The source audio file must have a co-located Folder.jpg file.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # create temp tld and add it to post cleanup
        temp_dir = tempfile.TemporaryDirectory(prefix="musicprocessing-unittest--")
        self.addCleanup(temp_dir.cleanup)

        # create temp target directory inside the temp tld
        temp_target = os.path.join(temp_dir.name, "Converted")
        os.makedirs(temp_target, exist_ok=True)

        metadata.convert_file(TEST_MP3_ABBA, temp_target, show_spinner=False)

        # check if the converted file exists in the target directory
        convert_result = os.path.join(temp_target, "Abba", "Waterloo", "ABBA-Waterloo.mp3")
        audio_exists = os.path.exists(convert_result)
        self.assertTrue(audio_exists)


    def test_convert_file_no_jpg(self):
        '''
        @brief Test Attempt converting a an audio file that does not have a co-located Folder.jpg file.

        @details The audio file does not have a co-located Folder.jpg file, which should trigger an error.

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        input_path_parent = os.path.dirname(TEST_MP3_CRUSH)
        err_msg = f"album directory {input_path_parent} does not contain a {FOLDER_ART} file."

        with self.assertRaises(MusicProcessingError) as cm:
            metadata.convert_file(TEST_MP3_CRUSH, None, show_spinner=False)

        self.assertEqual(cm.exception.message, err_msg)


    def test_convert_walk(self):
        '''
        @brief Test converting all valid audio files in a top level directory to MP3 format.

        @details The audio files must have a co-located Folder.jpg file.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        metadata.convert_walk(self.converted, None, None, show_spinner=False)

        for audio_file in self.converted_results:
            audio_exists = os.path.exists(audio_file)
            self.assertTrue(audio_exists)


    def test_convert_walk_with_target(self):
        '''
        @brief Test converting a valid audio files with a specified target path.

        @details The source audio files must have a co-located Folder.jpg file.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # create temp directory and add it to post cleanup
        temp_dir = tempfile.TemporaryDirectory(prefix="musicprocessing-unittest--")
        self.addCleanup(temp_dir.cleanup)

        # create temp source directory inside the temp tld
        prepped_source = os.path.join(temp_dir.name, "Source")
        os.makedirs(prepped_source, exist_ok=True)

        # populate the prepped source directory with the source files and track expected files and directories paths
        expected_files = set()
        expected_dirs = set()

        for source in self.prepped_src_file_paths:
            # determine the relative path of the source file with respect to the test root directory
            relative_source_path = os.path.relpath(source, TESTS_TLD)
            # extract the artist and album from the relative path, no need for filename
            artist, album, _ = relative_source_path.split(os.sep, 2)
            # create the /artist/album directory under the prepped source path if it doesn't exist
            artist_album_dir = os.path.join(prepped_source, artist, album)
            os.makedirs(artist_album_dir, exist_ok=True)
            # copy the source audio file into the /artist/album directory
            shutil.copy2(source, os.path.join(artist_album_dir, os.path.basename(source)))

            # copy the folder art into the album directory
            source_cover = os.path.join(os.path.dirname(source), FOLDER_ART)
            shutil.copy2(source_cover, os.path.join(artist_album_dir, FOLDER_ART))

            # track the expected files
            expected_files.add(Path(relative_source_path).with_suffix(MP3_EXT))

            # track the expected directories
            expected_dirs.add(Path(artist))
            expected_dirs.add(Path(os.path.join(artist, album)))

        # create temp target directory inside the temp tld
        temp_target = os.path.join(temp_dir.name, "Converted")
        os.makedirs(temp_target, exist_ok=True)

        metadata.convert_walk(prepped_source, None, temp_target, show_spinner=False)

        # collect all files and directories under the target path after conversion
        target_path = Path(temp_target)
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


    def test_convert_walk_pattern(self):
        '''
        @brief Test converting a valid audio file matching an input pattern to MP3 format.

        @details The audio files must have a co-located Folder.jpg file.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        metadata.convert_walk(self.converted, MP3_EXT, None, show_spinner=False)

        audio_exists = os.path.exists(self.mp3_result)
        self.assertTrue(audio_exists)


    def test_convert_walk_pattern_invalid(self):
        '''
        @brief Test try converting invalid file pattern to mp3 format.

        @details The file pattern does not correspond to a valid audio file, which should trigger an error.

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        log_msg = f"Pattern {PLAYLIST_EXTS[0]} is not for a valid audio file"

        with self.assertLogs() as captured:
            metadata.convert_walk(self.converted, PLAYLIST_EXTS[0], None, show_spinner=False)

        self.assertEqual(len(captured.records), 1)
        self.assertEqual(captured.records[0].getMessage(), log_msg)


    def test_create_album_dir(self):
        '''
        @brief Tests creating an album sub-directory in an artist directory.

        @details The album sub-directory should be created for each album within the artist directory.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        progress = FakeProgress()
        top_level_entries = len(os.listdir(self.prepped))

        metadata.create_album_dirs(self.prepped, progress)

        self.assertEqual(progress.starts, [(top_level_entries, f"Processing {self.prepped} content")])
        self.assertEqual(progress.advances, [1] * top_level_entries)
        self.assertEqual(progress.finish_calls, 1)

        for dir in self.prepped_results:
            dir_exists = os.path.exists(dir)
            self.assertTrue(dir_exists)

        no_metadata = (os.path.join(self.prepped, "NoMetadata", "Here"))
        dir_not_exists = os.path.exists(no_metadata)
        self.assertFalse(dir_not_exists)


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


    def test_get_any_tags(self):
        '''
        @brief Test getting tags for any type of audio file.

        @details The function should correctly retrieve metadata tags for various audio file formats.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        for src_file in self.converted_file_paths:
            tags = metadata.get_mutagen_tags(src_file)
            tags_list = tags.values()
            if src_file == TEST_M4A_EAGLES:
                self.assertTrue(len(tags_list) == 32)
            elif src_file == TEST_MP3_ABBA:
                self.assertTrue(len(tags_list) == 9)
            elif src_file == TEST_WMA_CCR:
                self.assertTrue(len(tags_list) == 30)
            elif src_file == TEST_FLAC_CREAM_BADGE:
                self.assertTrue(len(tags_list) == 22)


    def test_get_any_tags_wo_metadata(self):
        '''
        @brief Test getting tags for any type of audio file that is without metadata.

        @details The audio file specified does not contain any metadata tags, so the function is expected to return None.

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        tags = None

        tags = metadata.get_mutagen_tags(TEST_MP3_NO_TAG)

        self.assertIsNone(tags)


    def test_get_media_info(self):
        '''
        @brief Tests returns dictionary with media info.

        @details The function should correctly retrieve media information such as codec, duration, size, and bitrate for the given audio file.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        results_dict = metadata.get_media_info(TEST_MP3_CRUSH)

        # check for required fields instead of exact dict match; this works with any ffprobe version (older or newer)
        required_fields = [
            'codec_name',
            'codec_long_name',
            'codec_type',
            'duration',
            'size',
            'bit_rate',
            'sample_rate',
            'channels',
            'format_name',
            'filename',
            'probe_score'
        ]

        # Verify that all required fields are present and not None in the results dictionary
        for field in required_fields:
            self.assertIn(field, results_dict, f"Missing required field '{field}' in media info")
            self.assertIsNotNone(results_dict[field], f"Field '{field}' is None")

        # Verify specific values for critical fields
        self.assertEqual(results_dict['codec_type'], 'video')
        self.assertIn('Crush-Live.mp3', results_dict['filename'])
        self.assertGreater(int(results_dict['size']), 0)
        self.assertGreater(float(results_dict['duration']), 0)


    @patch('src.models.audio_info.audio_metadata.SubprocessUtilities.popen_pipe')
    def test_get_media_info_regex_no_dict(self, mock_popen_pipe):
        '''
        @brief Test media-info parsing when nested dictionaries are absent.

        @details Verifies parsing retains values when mocked ffprobe output has no nested dictionaries.<br>
        Patching SubprocessUtilities.popen_pipe return value to provide simplified ffprobe output without nested dictionaries.

        @test Edge case.

        @param self {TestAudioMetadata} The instance of the test class.
        @param mock_popen_pipe {Mock} Patched ffprobe pipe returning simplified output.
        '''

        results_dict = None
        mock_popen_pipe.return_value = f"[STREAM]\nindex=0\n[/STREAM]\n[FORMAT]\nfilename={TEST_MP3_ABBA}\n[/FORMAT]\n"
        results_dict = metadata.get_media_info(TEST_MP3_ABBA)
        expected_dict = {"index": "0", "filename": f"{TEST_MP3_ABBA}"}
        self.assertDictEqual(results_dict, expected_dict)


    def test_get_media_info_walk(self):
        '''
        @brief Tests getting media info (codec, duration, size, bitrate...) for audio files in top level directory.

        @details The function should correctly retrieve media information for all audio files located in top level directory of the specified path.

        @note Ffmpeg version may affect the number of keys returned by ffprobe, so minimum key counts are used for validation.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # use the ConvertedMusic dir
        metadata.get_media_info_walk(self.converted, None)

        txt_filename = "get_media_info_walk" + RESULT_EXT
        txt_path = os.path.join(self.txt_dir, txt_filename)

        output_exists = os.path.exists(txt_path)
        self.assertTrue(output_exists)

        # check for major values in the output text file
        with open(txt_path, "r") as f:
            lines = f.readlines()

        # Check that files are processed (file paths appear in output)
        self.assertTrue(any(self.mp3_line in line for line in lines), f"File not found in output: {self.mp3_line}")
        self.assertTrue(any(self.wma_line in line for line in lines), f"File not found in output: {self.wma_line}")
        self.assertTrue(any(self.m4a_line in line for line in lines), f"File not found in output: {self.m4a_line}")
        self.assertTrue(any(self.flac_line in line for line in lines), f"File not found in output: {self.flac_line}")

        # Check for minimum acceptable key counts (allowing for ffprobe version differences)
        # Older ffprobe versions output fewer fields so we check for minimum rather than exact counts
        file_key_thresholds = [
            (self.mp3_line, 37),
            (self.wma_line, 36),
            (self.m4a_line, 54),                            # Was 56 on Windows ffprobe; 54+ on Ubuntu is acceptable
            (self.flac_line, 54)                            # Was 56 on Windows ffprobe; 54+ on Ubuntu is acceptable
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


    def test_get_media_info_walk_invalid_pattern(self):
        '''
        @brief Tests getting media info with an invalid pattern.

        @details The function should handle cases where the specified file pattern does not match any audio files.

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # use the ConvertedMusic dir
        metadata.get_media_info_walk(self.converted, PLAYLIST_EXTS[0])

        txt_filename = "get_media_info_walk" + RESULT_EXT
        txt_path = os.path.join(self.txt_dir, txt_filename)
        output_exists = os.path.exists(txt_path)
        file_size = os.path.getsize(txt_path)

        self.assertTrue(output_exists)
        self.assertEqual(file_size, 0)


    def test_get_media_info_walk_pattern(self):
        '''
        @brief Tests getting media info (codec, duration, size, bitrate...) for audio files pattern.

        @details The function should correctly retrieve media information for all audio files matching the specified pattern
        within the top level directory of the specified path.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # use the ConvertedMusic dir
        metadata.get_media_info_walk(self.converted, MP3_EXT)

        txt_filename = "get_media_info_walk" + RESULT_EXT
        txt_path = os.path.join(self.txt_dir, txt_filename)
        output_exists = os.path.exists(txt_path)

        self.assertTrue(output_exists)

        # check for major values in the output text file
        with open(txt_path, "r") as f:
            lines = f.readlines()

        # Check that files are processed (file paths appear in output)
        self.assertTrue(any(self.mp3_line in line for line in lines), f"File not found in output: {self.mp3_line}")

        # Check for minimum acceptable key counts (allowing for ffprobe version differences)
        # Older ffprobe versions output fewer fields so we check for minimum rather than exact counts
        file_key_thresholds = [(self.mp3_line, 37)]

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

        # self.assertIn(f"{self.mp3_line} has 37 keys\n", lines)


    def test_get_media_tags(self):
        '''
        @brief Tests getting media tags.

        @details The function should correctly retrieve all metadata tags from the specified audio file.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # no matter the os/environment, inner dict TAG is always same
        tag_dict = {
            'title': 'Live', 'artist': 'Crush', 'track': '1/12', 'album': 'Here', 'disc': '1/1', 'genre': 'Pop', 'TMED': 'CD', 'TORY': '2002',
            'MusicBrainz Release Track Id': '2475137d-6745-3951-a361-d4c29798f5d1', 'album_artist': 'Crush', 'TSO2': 'Crush', 'artist-sort': 'Crush',
            'composer': 'Paul Lamb', 'SCRIPT': 'Latn', 'publisher': 'Sonic Records', 'ARTISTS': 'Crush', 'ASIN': 'B000065PP6', 'originalyear': '2002',
            'BARCODE': '627915092229', 'CATALOGNUMBER': '2 50922', 'MusicBrainz Album Type': 'album', 'MusicBrainz Album Status': 'official',
            'MusicBrainz Album Release Country': 'CA', 'Acoustid Id': '4fdf7757-ba58-4a4b-a1df-1ad4d102a474',
            'MusicBrainz Album Id': '18f635aa-dc20-4fbf-a3f3-d63de3bd0fb6', 'MusicBrainz Artist Id': '6d5088d8-e756-47c4-84ae-bc675dee004f',
            'MusicBrainz Album Artist Id': '6d5088d8-e756-47c4-84ae-bc675dee004f',
            'MusicBrainz Release Group Id': 'a7927f70-2431-3a58-b7ae-48576808cec1', 'date': '2002'
        }

        media_tags = metadata.get_ffprobe_tags(TEST_MP3_CRUSH)

        self.assertDictEqual(media_tags, tag_dict)


    @patch('src.models.audio_info.audio_metadata.SubprocessUtilities.subprocess_run')
    def test_get_media_tags_json_error(self, mock_subprocess_run):
        '''
        @brief Test media-tag parsing with invalid JSON output.

        @details Verifies invalid mocked ffprobe JSON raises a JSON decode error.<br>
        Patching SubprocessUtilities.subprocess_run return value to provide invalid JSON output.

        @code{.text}
        get
        ffprobe -v quiet -of json -show_entries format_tags "D:\\MusicProcessing\\tests\\Music\\Crush\\Here\\Crush-Live.mp3"
        @endcode

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        @param mock_subprocess_run {Mock} Patched subprocess runner returning invalid JSON.

        @exception JSONDecodeError Mocked ffprobe output is not valid JSON.
        '''

        mock_subprocess_run.return_value = CompletedProcess(
            args=[
                'ffprobe', '-v', 'quiet', '-of', 'json', '-show_entries', 'format_tags',
                'D:\\MusicProcessing\\tests\\Music\\Crush\\Here\\Crush-Live.mp3'
            ],
            returncode=0,
            stdout=(
                '{\n'
                '"format": {\n'
                '"tags": {\n'
                '"title": "Live",\n'
                '"artist": "Crush",\n'
                '"track": "1/12",\n'
                '"album": "Here",\n'
                '"disc": "1/1",\n'
                '"genre": "Pop",\n'
                '"album_artist": "Crush",\n'
                '"composer": "Paul Lamb",\n'
                '"publisher": "Sonic Records",\n'
                '"originalyear": "2002",\n'
                '"date": "2002"\n'
                '}\n'
                '}\n'
                '\n'    # should be '}\n', missing close brace causes JSONDecodeError with lineno=18
            ),
            stderr=''
        )

        media_tags = None

        with self.assertRaises(JSONDecodeError) as cm:
            media_tags = metadata.get_ffprobe_tags(TEST_MP3_CRUSH)

        self.assertIsNone(media_tags)
        self.assertEqual("JSONDecodeError", cm.exception.__class__.__name__)
        self.assertEqual(18, cm.exception.lineno)


    def test_get_media_tags_wo_metadata(self):
        '''
        @brief Tests getting media tags from audio without metadata.

        @details The function should return None when the audio file has no metadata tags.

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        media_tags = None

        media_tags = metadata.get_ffprobe_tags(TEST_MP3_NO_TAG)

        self.assertIsNone(media_tags)


    def test_get_metadata_type(self):
        '''
        @brief Test getting metadata type of any audio file.

        @details The function should correctly identify the metadata type of the given audio file.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # walk through ConvertedMusic files
        for file_path in self.converted_file_paths:
            audio_file = mutagen.File(file_path)
            metadata_class = audio_file.__class__.__name__
            self.assertTrue(metadata_class in AUDIO_FILES)


    def test_get_metadata_type_fail(self):
        '''
        @brief Test try getting metadata type of invalid file.

        @details The function should return "NoneType" when attempting to get the metadata type of an invalid file.

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        audio_file = mutagen.File(TEST_M3U)
        metadata_class = audio_file.__class__.__name__
        self.assertEqual(metadata_class, "NoneType")


    def test_get_tags_walk(self):
        '''
        @brief Tests getting tags for a input pattern.

        @details The function should correctly retrieve all metadata tags for audio files matching the specified input pattern.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        txt_filename = "get_tags_walk" + RESULT_EXT
        txt_path = os.path.join(self.txt_dir, txt_filename)

        metadata.get_tags_walk(self.converted, MP3_EXT, ffprobe=True)

        with open(txt_path, "r") as f:
            lines = f.readlines()

        self.assertIn(f"{self.mp3_line} has 9 ffprobe tags\n", lines)


    def test_get_tags_walk_ffprobe(self):
        '''
        @brief Tests getting ffprobe  tags for audio files.

        @details The function should correctly retrieve all ffprobe metadata tags for audio files in the specified path.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        txt_filename = "get_tags_walk" + RESULT_EXT
        txt_path = os.path.join(self.txt_dir, txt_filename)

        metadata.get_tags_walk(self.converted, None, ffprobe=True)

        with open(txt_path, "r") as f:
            lines = f.readlines()

        self.assertIn(f"{self.mp3_line} has 9 ffprobe tags\n", lines)
        self.assertIn(f"{self.wma_line} has 23 ffprobe tags\n", lines)
        self.assertIn(f"{self.m4a_line} has 35 ffprobe tags\n", lines)
        self.assertIn(f"{self.flac_line} has 21 ffprobe tags\n", lines)


    def test_get_tags_walk_mutagen(self):
        '''
        @brief Tests getting mutagen tags for audio files.

        @details The function should correctly retrieve all mutagen metadata tags for audio files in the specified path.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        txt_filename = "get_tags_walk" + RESULT_EXT
        txt_path = os.path.join(self.txt_dir, txt_filename)

        metadata.get_tags_walk(self.converted, None)

        with open(txt_path, "r") as f:
            lines = f.readlines()

        self.assertIn(f"{self.mp3_line} has 9 MP3 tags\n", lines)
        self.assertIn(f"{self.wma_line} has 31 ASF tags\n", lines)
        self.assertIn(f"{self.m4a_line} has 32 MP4 tags\n", lines)
        self.assertIn(f"{self.flac_line} has 22 FLAC tags\n", lines)


    def test_has_art_tag_true(self):
        '''
        @brief Tests checking if an audio file has an embedded album art tag.

        @details The function should correctly identify if the specified audio file contains an embedded album art tag.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        flac_has_art = metadata.has_art_tag(TEST_FLAC_CREAM)
        mp3_has_art = metadata.has_art_tag(TEST_MP3_CRUSH)
        m4a_has_art = metadata.has_art_tag(TEST_M4A_DAVIS)
        wma_has_art = metadata.has_art_tag(TEST_WMA_JOHN)

        self.assertTrue(flac_has_art)
        self.assertTrue(mp3_has_art)
        self.assertTrue(m4a_has_art)
        self.assertTrue(wma_has_art)


    def test_has_art_tag_false(self):
        '''
        @brief Tests checking if an audio file has an embedded album art tag.

        @details The function should correctly identify if the specified audio file contains an embedded album art tag.

        @test Edge case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        has_art = metadata.has_art_tag(TEST_MP3_NO_TAG)
        self.assertFalse(has_art)


    def test_has_art_tag_invalid(self):
        '''
        @brief Tests checking if an audio file has an embedded album art tag.

        @details The function should raise a MusicProcessingError when the specified audio file has an invalid extension.

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        has_art = None

        _, file_ext = os.path.splitext(TEST_M3U)
        err_msg = f"MusicProcessingError with file: {TEST_M3U} has invalid extension: {file_ext}"

        with self.assertRaises(MusicProcessingError) as cm:
            has_art = metadata.has_art_tag(TEST_M3U)

        self.assertIsNone(has_art)
        self.assertTrue(cm.exception.args[0], err_msg)


    def test_load_any_file(self):
        '''
        @brief Tests attempt to load an audio file with mutagen.

        @details The function should correctly load valid audio files using mutagen.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        for src_file in self.converted_file_paths:
            loaded_file = metadata.load_any_file(src_file)
            audio_class_name = loaded_file.__class__.__name__
            self.assertTrue(audio_class_name in AUDIO_FILES)


    def test_load_any_file_invalid(self):
        '''
        @brief Test loading a non-audio file with mutagen.

        @details The function should raise a ValueError when attempting to load a non-audio file.

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        audio_file = None
        file_path = TEST_M3U

        with self.assertRaises(ValueError) as cm:
            audio_file = metadata.load_any_file(file_path)

        self.assertIsNone(audio_file)
        err_msg = f"ValueError loading {TEST_M3U} returned None"
        self.assertTrue(cm.exception.args[0], err_msg)


    def test_load_any_file_non_extant(self):
        '''
        @brief Tests attempt to load a nonextant audio file with mutagen File function.

        @details The function should raise a MutagenError when attempting to load a nonextant audio file.

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        audio_file = None
        file_path = TEST_WAV_NONE

        with self.assertRaises(MutagenError) as cm:
            audio_file = metadata.load_any_file(file_path)

        self.assertIsNone(audio_file)

        '''
        With a nonextant file, a mutagen load call will return a chained exception:
        MutagenError encapsulating a FileNotFoundError, so we check the exception context dunder,
        disable logging to prevent console clutter.
        '''
        self.assertIsInstance(cm.exception.__context__, FileNotFoundError)


    def test_map_m4a_tags(self):
        '''
        @brief Tests mapping native m4a tags to preferred id3 format.

        @details The function should correctly map all relevant m4a tags to their corresponding ID3 tags.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        m4a_mapped = {
            'TALB': 'Desperado',
            'TPE2': 'The Eagles',
            'TPE1': 'The Eagles',
            'TCOM': 'Don Henley/Glenn Frey',
            'TCOP': '1973 Asylum Records',
            'TPOS': '1/1',
            'TCON': 'Rock',
            'TPUB': 'Asylum Records',
            'TIT2': 'Desperado',
            'TRCK': '5/11',
            'TYER': '1973'
        }

        input_tags = metadata.get_mutagen_tags(TEST_M4A_EAGLES)
        id3_tags = metadata.map_m4a_tags(input_tags)

        self.assertDictEqual(id3_tags, m4a_mapped)


    def test_map_flac_tags(self):
        '''
        @brief Tests mapping Cream-Badge FLAC tags to preferred ID3 format.

        @details The function should correctly map all relevant FLAC tags to their corresponding ID3 tags.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        flac_mapped = {
            'TALB': 'Goodbye',
            'TPE2': 'Cream',
            'TPE1': 'Cream',
            'TCOM': 'Eric Clapton',
            'TCOP': 'PMEDIA',
            'TCON': 'Pop, Rock',
            'TPUB': 'PMEDIA',
            'TIT2': 'Badge',
            'TRCK': '4',
            'TYER': '1969',
            'TPOS': '1'
        }

        input_tags = metadata.get_mutagen_tags(TEST_FLAC_CREAM_BADGE)
        id3_tags = metadata.map_flac_tags(input_tags)

        self.assertDictEqual(id3_tags, flac_mapped)


    def test_map_flac_tags_adds_default_discnumber(self):
        '''
        @brief Tests mapping FLAC tags adds a default DISCNUMBER when it is missing.

        @details The function should add a default DISCNUMBER tag with a value of '1' if it is not present in the input FLAC tags.

        @test Edge case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        input_tags = {
            'ALBUMARTIST': [TEST_FLAC_CREAM_ALBUM_ARTIST],
            'TITLE': [TEST_FLAC_CREAM_TITLE],
        }

        id3_tags = metadata.map_flac_tags(input_tags)

        self.assertEqual(input_tags['DISCNUMBER'], ['1'])
        self.assertEqual(id3_tags['TPOS'], '1')


    def test_map_mp3_tags(self):
        '''
        @brief Tests mapping native mp3 tags to preferred id3 format.

        @details The function should correctly map all relevant MP3 tags to their corresponding ID3 tags.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        mp3_mapped = {
            "TALB": "Waterloo",
            "TPE2": "ABBA",
            "TPE1": "ABBA",
            "TCOM": "Benny Andersson/Björn Ulvaeus/Stig Anderson",
            "TCON": "Pop",
            "TPUB": "Polydor",
            "TIT2": "Waterloo",
            "TRCK": "1",
            "TYER": "1963",
            "TPOS": "1/1"
        }

        input_tags = metadata.get_mutagen_tags(TEST_MP3_ABBA)
        id3_tags = metadata.map_mp3_tags(input_tags)

        self.assertDictEqual(id3_tags, mp3_mapped)


    def test_map_wma_tags(self):
        '''
        @brief Tests mapping native wma tags to preferred id3 format.

        @details The function should correctly map all relevant WMA tags to their corresponding ID3 tags.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        wma_mapped = {
            'TALB': 'Chronicle, Vol. 1',
            'TPE2': 'Creedence Clearwater Revival',
            'TPE1': 'Creedence Clearwater Revival',
            'TCOM': 'John Fogerty',
            'TCON': 'Classic Rock',
            'TPUB': 'Fantasy',
            'TIT2': 'Fortunate Son',
            'TRCK': 9,
            'TYER': '1976',
            'TPOS': '1/1'
        }

        input_tags = metadata.get_mutagen_tags(TEST_WMA_CCR)
        id3_tags = metadata.map_wma_tags(input_tags)

        self.assertDictEqual(id3_tags, wma_mapped)


    def test_normalize_filename_walk(self):
        '''
        @brief Tests normalizing filenames during a directory walk.

        @details Verifies all supported audio files are renamed.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        test_dir = os.path.join(self.test_tld, "normalize_filename_walk")
        os.makedirs(test_dir, exist_ok=True)

        mp3_file = os.path.join(test_dir, os.path.basename(TEST_MP3_10CC))
        flac_file = os.path.join(test_dir, os.path.basename(TEST_FLAC_CREAM))
        m4a_files = [
            os.path.join(test_dir, os.path.basename(TEST_M4A_DAVIS)),
            os.path.join(test_dir, os.path.basename(TEST_M4A_EAGLES))
        ]
        wma_files = [
            os.path.join(test_dir, os.path.basename(TEST_WMA_CCR)),
            os.path.join(test_dir, os.path.basename(TEST_WMA_JOHN))
        ]

        for file_path in [mp3_file, flac_file, *m4a_files, *wma_files, os.path.join(test_dir, "notes.txt")]:
            Path(file_path).touch()

        # patch the normalize_filename function to track its calls without actually renaming files
        with patch.object(metadata, "normalize_filename") as mock_normalize_filename:
            metadata.normalize_filename_walk(test_dir)

        expected_files = [mp3_file, flac_file, *m4a_files, *wma_files]
        self.assertCountEqual(mock_normalize_filename.call_args_list, [call(file_path) for file_path in expected_files])


    def test_normalize_flac_filename(self):
        '''
        @brief Tests renaming a FLAC using its album artist and title metadata.

        @details Verifies that a FLAC file is renamed according to its album artist and title metadata.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # set up the test directory for the FLAC file
        test_dir = os.path.join(self.test_tld, TEST_FLAC_CREAM_ALBUM_ARTIST, "Goodbye")
        os.makedirs(test_dir, exist_ok=True)

        # create the source FLAC file to simulate its presence
        src_file = os.path.join(test_dir, os.path.basename(TEST_FLAC_CREAM))
        normalized_file = os.path.join(test_dir, f"{TEST_FLAC_CREAM_ALBUM_ARTIST}-{TEST_FLAC_CREAM_TITLE}{FLAC_EXT}")

        class DummyFlac:
            '''
            @brief Simulates a FLAC audio file for testing purposes.

            @details The DummyFlacFile class mimics the structure of a FLAC file, including its tags.
            '''

            def __init__(self):
                '''
                @brief Initializes the DummyFlacFile instance.

                @details Sets up the tags for the simulated FLAC file.

                @param self {DummyFlac} The instance of the class.
                '''

                self.tags = {
                    "albumartist": [TEST_FLAC_CREAM_ALBUM_ARTIST],
                    "title": [TEST_FLAC_CREAM_TITLE],
                }

        # patch the FLAC class, the load_any_file method, and os.rename to test the normalization without affecting the actual filesystem
        flac_class = "src.models.audio_info.audio_metadata.FLAC"
        rename_func = "src.models.audio_info.audio_metadata.os.rename"
        with patch(flac_class, DummyFlac), patch.object(metadata, "load_any_file", return_value=DummyFlac()), patch(rename_func) as mock_rename:
            metadata.normalize_filename(src_file)

        # verify that the os.rename function was called with the correct arguments
        mock_rename.assert_called_once_with(src_file, normalized_file)

        # verify that the CSV file was created and contains the expected row for the normalized FLAC file
        csv_path = os.path.join(GENERATED_PATH, CSV_DIR, "normalize_filename" + CSV_EXT)
        self.assertTrue(os.path.exists(csv_path))

        # read the contents of the CSV file to verify the expected row is present
        with open(csv_path, "r", encoding=UTF8) as f:
            lines = f.readlines()

        # Define the expected row for the normalized FLAC file in the CSV.
        expected_row = f"{src_file};{TEST_FLAC_CREAM_ALBUM_ARTIST};{TEST_FLAC_CREAM_TITLE};{normalized_file}\n"
        self.assertIn(expected_row, lines)


    def test_normalize_mp3_filename(self):
        '''
        @brief Tests renaming an ID3v2.3 MP3.

        @details Requires nested classes to simulate the behavior of the actual MP3 file and its tags.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        test_dir = os.path.join(self.test_tld, TEST_MP3_10CC_ALBUM_ARTIST, TEST_MP3_10CC_ALBUM_ARTIST)
        os.makedirs(test_dir, exist_ok=True)

        src_file = os.path.join(test_dir, os.path.basename(TEST_MP3_10CC))
        normalized_file = os.path.join(test_dir, f"{TEST_MP3_10CC_ALBUM_ARTIST}-{TEST_MP3_10CC_TITLE}{MP3_EXT}")

        class DummyTag:
            '''
            @brief Simulates an ID3 tag for testing purposes.

            @details The DummyTag class mimics the structure of an ID3 tag, storing the text value in a list.
            '''

            def __init__(self, text):
                '''
                @brief Initializes the DummyTag with the given text value.

                @details The text value is stored in a list to mimic the ID3 tag structure.
                '''

                self.text = [text]

        class DummyMp3:
            '''
            @brief Simulates an MP3 audio file for testing purposes.

            @details The DummyAudioFile class mimics the structure of an MP3 file, including its tags and version information.
            '''

            def __init__(self):
                '''
                @brief Initializes the DummyAudioFile instance.

                @details Sets up the tags and version information for the simulated MP3 file.

                @param self {DummyMp3} The instance of the class.
                '''

                self.tags = Mock()
                self.tags.version = (2, 3, 0)
                self.tags.get.side_effect = lambda key: {
                    "TPE2": DummyTag(TEST_MP3_10CC_ALBUM_ARTIST),
                    "TIT2": DummyTag(TEST_MP3_10CC_TITLE),
                }.get(key)

        # patch the MP3 class and the os.rename function for testing the normalization of MP3 filenames
        mp3_class = "src.models.audio_info.audio_metadata.MP3"
        rename_func = "src.models.audio_info.audio_metadata.os.rename"
        with (patch(mp3_class, DummyMp3), patch.object(metadata, "load_any_file", return_value=DummyMp3()), patch(rename_func) as mock_rename):
            metadata.normalize_filename(src_file)

        # verify that the os.rename function was called with the correct arguments
        mock_rename.assert_called_once_with(src_file, normalized_file)

        # verify that the CSV file was created and contains the expected row
        csv_path = os.path.join(GENERATED_PATH, CSV_DIR, "normalize_filename" + CSV_EXT)
        self.assertTrue(os.path.exists(csv_path))

        # read the contents of the CSV file to verify the expected row is present
        with open(csv_path, "r", encoding=UTF8) as f:
            lines = f.readlines()

        # define the expected row for the normalized MP3 file in the CSV
        expected_row = f"{src_file};{TEST_MP3_10CC_ALBUM_ARTIST};{TEST_MP3_10CC_TITLE};{normalized_file}\n"
        self.assertIn(expected_row, lines)


    def test_normalize_mp4_filename(self):
        '''
        @brief Tests renaming an M4A using its album artist and title metadata.

        @details Verifies that an M4A file is renamed according to its album artist and title metadata.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        test_dir = os.path.join(self.test_tld, TEST_M4A_DAVIS_ALBUM_ARTIST, os.path.basename(os.path.dirname(TEST_M4A_DAVIS)))
        os.makedirs(test_dir, exist_ok=True)
        src_file = os.path.join(test_dir, os.path.basename(TEST_M4A_DAVIS))
        normalized_file = os.path.join(test_dir, f"{TEST_M4A_DAVIS_ALBUM_ARTIST}-{TEST_M4A_DAVIS_TITLE}{M4A_EXT}")

        # Create a dummy MP4 file class to simulate the behavior of the actual MP4 file.
        class DummyMp4:
            def __init__(self):
                '''
                @brief Initializes the DummyMp4 class.

                @details Sets up the tags dictionary with album artist and title metadata.

                @param self {DummyMp4} The instance of the class.
                '''

                self.tags = {
                    "aART": [TEST_M4A_DAVIS_ALBUM_ARTIST],
                    "\xa9nam": [TEST_M4A_DAVIS_TITLE],
                }

        # patch the MP4 class and the os.rename function for testing the normalization of MP4 filenames
        mp4_class = "src.models.audio_info.audio_metadata.MP4"
        rename_func = "src.models.audio_info.audio_metadata.os.rename"
        with patch(mp4_class, DummyMp4), patch.object(metadata, "load_any_file", return_value=DummyMp4()), patch(rename_func) as mock_rename:
            metadata.normalize_filename(src_file)

        # verify that the os.rename function was called with the correct arguments
        mock_rename.assert_called_once_with(src_file, normalized_file)

        # verify that the CSV file was created and contains the expected row
        csv_path = os.path.join(GENERATED_PATH, CSV_DIR, "normalize_filename" + CSV_EXT)
        self.assertTrue(os.path.exists(csv_path))

        # read the contents of the CSV file to verify the expected row is present
        with open(csv_path, "r", encoding=UTF8) as f:
            lines = f.readlines()

        # define the expected row for the normalized MP3 file in the CSV
        expected_row = f"{src_file};{TEST_M4A_DAVIS_ALBUM_ARTIST};{TEST_M4A_DAVIS_TITLE};{normalized_file}\n"
        self.assertIn(expected_row, lines)


    def test_normalize_wma_filename(self):
        '''
        @brief Tests renaming a WMA file using its album artist and title metadata.

        @details Verifies that a WMA file is renamed according to its album artist and title metadata.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        test_dir = os.path.join(self.test_tld, TEST_WMA_JOHN_ALBUM_ARTIST, os.path.basename(os.path.dirname(TEST_WMA_JOHN)))
        os.makedirs(test_dir, exist_ok=True)
        src_file = os.path.join(test_dir, os.path.basename(TEST_WMA_JOHN))
        normalized_file = os.path.join(test_dir, f"{TEST_WMA_JOHN_ALBUM_ARTIST}-{TEST_WMA_JOHN_TITLE}{WMA_EXT}")

        # Create a dummy WMA file class to simulate the behavior of the actual WMA file.
        class DummyWma:
            def __init__(self):
                '''
                @brief Initializes the DummyWma class.

                @details Sets up the tags dictionary with album artist and title metadata.

                @param self {DummyWma} The instance of the class.
                '''

                self.tags = {
                    "WM/AlbumArtist": [TEST_WMA_JOHN_ALBUM_ARTIST],
                    "Title": [TEST_WMA_JOHN_TITLE],
                }

        # patch the ASF (wma) class and the os.rename function for testing the normalization of WMA filenames
        wma_class = "src.models.audio_info.audio_metadata.ASF"
        rename_func = "src.models.audio_info.audio_metadata.os.rename"
        with patch(wma_class, DummyWma), patch.object(metadata, "load_any_file", return_value=DummyWma()), patch(rename_func) as mock_rename:
            metadata.normalize_filename(src_file)

        # verify that the os.rename function was called with the correct arguments
        mock_rename.assert_called_once_with(src_file, normalized_file)

        # verify that the CSV file was created and contains the expected row
        csv_path = os.path.join(GENERATED_PATH, CSV_DIR, "normalize_filename" + CSV_EXT)
        self.assertTrue(os.path.exists(csv_path))

        # read the contents of the CSV file to verify the expected row is present
        with open(csv_path, "r", encoding=UTF8) as f:
            lines = f.readlines()

        # define the expected row for the normalized MP3 file in the CSV
        expected_row = f"{src_file};{TEST_WMA_JOHN_ALBUM_ARTIST};{TEST_WMA_JOHN_TITLE};{normalized_file}\n"
        self.assertIn(expected_row, lines)


    def test_normalize_filename_invalid_ext(self):
        '''
        @brief Tests normalize_filename raises an error for an invalid extension file.

        @details Verifies that a MusicProcessingError is raised when attempting to filename normalize a file with an invalid extension.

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

        @test Edge case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        test_dir = os.path.join(self.test_tld, "10cc", "10cc")
        os.makedirs(test_dir, exist_ok=True)

        correct_filenames = [
            "10cc-Donna.mp3",
            "10cc - Donna.mp3",
            "10cc -Donna.mp3",
            "10cc- Donna.mp3",
        ]

        for fname in correct_filenames:
            file_path = os.path.join(test_dir, fname)
            shutil.copy(TEST_MP3_10CC, file_path)
            # metadata.normalize_mp3_filename(file_path)
            metadata.normalize_filename(file_path)
            self.assertTrue(os.path.exists(file_path))


    def test_normalize_filename_sanitizes_windows_invalid_chars(self):
        '''
        @brief Tests normalize_filename sanitizes Windows invalid filename characters.

        @details The function should replace or remove characters that are invalid in Windows filenames.<br>
        Requires nested classes to simulate the behavior of the actual MP3 file and its tags.

        @test Edge case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        test_dir = os.path.join(self.test_tld, "10cc", "10cc")
        os.makedirs(test_dir, exist_ok=True)

        src_file = os.path.join(test_dir, "04 - Donna.mp3")
        shutil.copy(TEST_MP3_10CC, src_file)

        class DummyTag:
            '''
            @brief Simulates an ID3 tag for testing purposes.

            @details The DummyTag class mimics the structure of an ID3 tag, storing the text value in a list.
            '''

            def __init__(self, text):
                '''
                @brief Initializes the DummyTag instance with the given text value.

                @details The text value is stored in a list to mimic the ID3 tag structure.
                '''

                self.text = [text]

        class DummyMp3:
            '''
            @brief Simulates an MP3 audio file for testing purposes.

            @details The DummyAudioFile class mimics the structure of an MP3 file, including its tags and version information.
            '''

            def __init__(self):
                '''
                @brief Initializes the DummyAudioFile instance.

                @details Sets up the tags and version information for the simulated MP3 file.

                @param self {DummyMp3} The instance of the class.
                '''

                self.tags = Mock()
                self.tags.version = (2, 3, 0)
                self.tags.get.side_effect = lambda key: {
                    "TPE2": DummyTag("10cc"),
                    "TIT2": DummyTag("Ships Don't Disappear In The Night (Do They?)"),
                }.get(key)

        normalized_file = os.path.join(test_dir, "10cc-Ships Don't Disappear In The Night (Do They).mp3")

        # patch the MP3 class and the load_any_file function to use the DummyMp3 class for testing
        mp3_class = "src.models.audio_info.audio_metadata.MP3"
        with patch(mp3_class, DummyMp3), patch.object(metadata, "load_any_file", return_value=DummyMp3()):
            metadata.normalize_filename(src_file)

        self.assertFalse(os.path.exists(src_file))
        self.assertTrue(os.path.exists(normalized_file))


    def test_normalize_filename_wo_metadata(self):
        '''
        @brief Tests normalize_filename raises MusicProcessingError for MP3 without ID3v2.3 metadata.

        @details The function should raise a MusicProcessingError when attempting to normalize an MP3 file that lacks ID3v2.3 metadata.

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        with self.assertRaises(ValueError) as cm:
            metadata.normalize_filename(TEST_MP3_NO_METADATA)

        err_msg = f"ValueError loading metadata from {TEST_MP3_NO_METADATA}"
        self.assertEqual(str(cm.exception), err_msg)


    def test_rename_album_directories(self):
        '''
        @brief tests renaming album directory from album metadata.

        @details Copies the Genesis fixture into a temporary artist directory.

        @test Happy path, already-correct name, and name collision.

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


    def test_update_genres_from_csv(self):
        '''
        @brief Tests updating genres for supported audio files.

        @details Verifies whitespace-only, missing, single-value, and multi-value genres become one mapped value.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # Get tags from the empty MP3 file
        file_path = self.genre_files["empty_mp3"]
        tags = metadata.get_mutagen_tags(file_path)
        empty_genre = tags.get("TCON")

        # Verify that the empty genre tag is initially present but empty
        self.assertIsNotNone(empty_genre)
        self.assertFalse(empty_genre.text[0].strip())

        # Get tags from the missing MP3 file
        file_path = self.genre_files["missing_mp3"]
        tags = metadata.get_mutagen_tags(file_path)
        empty_genre = tags.get("TCON")

        # Verify that the genre tag for the missing MP3 file is initially absent
        self.assertIsNone(empty_genre)

        # Get tags from the multi FLAC file
        file_path = self.genre_files["multi_flac"]
        multi_file = metadata.load_any_file(file_path)
        multi_file.tags["genre"] = ["Pop", "Rock"]
        multi_file.save()

        # Set up a multi-value genre tag for testing
        self.assertIsNone(metadata.update_genres(self.genre, self.genre_csv))

        with open(self.genre_report, "r", encoding=UTF8) as report_file:
            report = report_file.read().splitlines()

        # Verify the report header for updated files
        self.assertEqual(report[0], "Updated files (6):")
        self.assertCountEqual(
            report[1:7],
            [
                self.genre_files["empty_mp3"],
                self.genre_files["missing_mp3"],
                self.genre_files["multi_flac"],
                self.genre_files["recursive_flac"],
                self.genre_files["single_m4a"],
                self.genre_files["single_wma"]
            ]
        )

        # Verify the report section for skipped artists
        self.assertEqual(report[7:], ["Skipped artists (1):", "Daughtry"])
        self.assertNotIn("Failures", report)
        self.assertNotIn("Unsupported files", report)

        # Verify that the genre tags have been correctly updated according to the CSV file
        self.assertEqual(metadata.get_mutagen_tags(self.genre_files["empty_mp3"])["TCON"].text, ["Southern Rock"])
        self.assertEqual(
            metadata.get_mutagen_tags(self.genre_files["missing_mp3"])["TCON"].text, ["Television/Film Score"]
        )

        # Verify that the multi-value genre tag has been correctly updated
        self.assertEqual(metadata.get_mutagen_tags(self.genre_files["multi_flac"])["genre"], ["Classic Rock"])

        # Verify that the recursive genre tag has been correctly updated
        self.assertEqual(metadata.get_mutagen_tags(self.genre_files["recursive_flac"])["genre"], ["Classic Rock"])

        # Verify that the single-value genre tag for M4A has been correctly updated
        self.assertEqual(metadata.get_mutagen_tags(self.genre_files["single_m4a"])["\xa9gen"], ["Classic Rock"])

        # Verify that the single-value genre tag for WMA has been correctly updated
        self.assertEqual(str(metadata.get_mutagen_tags(self.genre_files["single_wma"])["WM/Genre"][0]), "Swamp Rock")

        # Verify that the unmatched genre tag remains unchanged
        self.assertEqual(metadata.get_mutagen_tags(self.genre_files["unmatched_mp3"])["TCON"].text, ["Rock"])


    @patch("src.models.audio_info.audio_metadata.logger.error")
    @patch.object(AudioMetadata, "_AudioMetadata__set_genre")
    def test_update_genres_from_csv_propagates_set_genre_failure(self, mock_set_genre, mock_logger_error):
        '''
        @brief Tests propagating a genre update failure.

        @details Verifies setter errors propagate instead of being collected in the report.<br>
        Patching logger.error to capture error messages during the test.<br>
        Patch object AudioMetadata.__set_genre is for simulating a failure during genre update.

        @param self {TestAudioMetadata} The instance of the test class.
        @param mock_set_genre {Mock} Mocked private genre setter.
        @param mock_logger_error {Mock} Mocked module error logger.

        @test Error case.
        '''

        # define the file path that will simulate a failure during genre update
        failed_file_path = self.genre_files["empty_mp3"]

        # Patch the __set_genre method to simulate a failure for the specified file path
        mock_set_genre.side_effect = lambda file_path, artist_genre: (
            (_ for _ in ()).throw(OSError("test error")) if file_path == failed_file_path else None
        )

        # attempt to update genres, expecting an OSError to be raised due to the simulated failure
        with self.assertRaisesRegex(OSError, "test error"):
            metadata.update_genres(self.genre, self.genre_csv)

        # verify that the error logger was called with the expected message and exception info
        mock_logger_error.assert_called_once_with("Exception OSError updating genres from CSV", exc_info=True)


    def test_update_genres_from_csv_invalid_input(self):
        '''
        @brief Tests rejecting invalid genre-update inputs.

        @details Verifies invalid CSV content and missing paths do not modify copied audio files.

        @test Error case.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        # Prepare a valid CSV file for testing invalid input scenarios
        valid_csv_path = os.path.join(TESTS_PATH, "artist_genre_test.csv")
        self.addCleanup(shutil.copy, valid_csv_path, self.genre_csv)

        file_hashes = {}

        # Compute and store the initial hashes of the audio files to verify later that they remain unchanged
        for fixture_file in self.genre_files.values():
            with open(fixture_file, "rb") as audio_file:
                file_hashes[fixture_file] = hashlib.file_digest(audio_file, "sha256").hexdigest()

        # Define a set of invalid CSV contents to test error handling
        # blank test case: no genre specified
        # duplicate test case: same artist listed multiple times
        # header test case: incorrect CSV headers
        # unsorted test case: CSV entries not sorted by artist name
        invalid_csvs = {
            "blank": "artist name,artist genre\n38 Special,\n",
            "duplicate": "artist name,artist genre\n38 Special,Southern Rock\n38 Special,Rock\n",
            "header": "artist,genre\n38 Special,Southern Rock\n",
            "unsorted": "artist name,artist genre\nBear McCreary,Television/Film Score\n38 Special,Southern Rock\n"
        }

        # Iterate over each invalid CSV case and verify that it raises a ValueError
        for case_name, csv_contents in invalid_csvs.items():
            with self.subTest(case_name=case_name):
                with open(self.genre_csv, "w", encoding=UTF8, newline="") as csv_file:
                    csv_file.write(csv_contents)

                with self.assertRaises(ValueError):
                    metadata.update_genres(self.genre, self.genre_csv)

        # Verify that a missing music directory raises a ValueError
        with self.assertRaises(ValueError):
            metadata.update_genres(os.path.join(self.test_tld, "missing_music"), self.genre_csv)

        # Verify that a missing CSV file raises a ValueError
        with self.assertRaises(ValueError):
            metadata.update_genres(self.genre, os.path.join(self.test_tld, "missing.csv"))

        # Verify that the audio files remain unchanged by comparing their hashes
        for fixture_file, file_hash in file_hashes.items():
            with open(fixture_file, "rb") as audio_file:
                self.assertEqual(hashlib.file_digest(audio_file, "sha256").hexdigest(), file_hash)

        # Force garbage collection to ensure all file handles are released before test teardown
        gc.collect()


    def test_update_id3(self):
        '''
        @brief tests updating an id3 tags dictionary with newest year and disc value.

        @details Verifies that the ID3 tags dictionary is correctly updated with the newest year and disc value.

        @test Happy path.

        @param self {TestAudioMetadata} The instance of the test class.
        '''

        id3_input_tags = {
            "TALB": "Waterloo",
            "TPE2": "ABBA",
            "TPE1": "ABBA",
            "TCOM": "Benny Andersson/Björn Ulvaeus/Stig Anderson",
            "TCON": "Pop",
            "TPUB": "Polydor",
            "TIT2": "Waterloo",
            "TRCK": "1",
            "TYER": "1900"
        }
        id3_date_values = set(["1962", "1963"])

        # need name mangling to access private method
        id3_tags = metadata._AudioMetadata__update_id3(id3_date_values, id3_input_tags)

        # add expected date and tpos to expected output
        id3_output_tags = copy.deepcopy(id3_input_tags)
        id3_output_tags["TYER"] = '1963'
        id3_output_tags["TPOS"] = "1/1"
        self.assertDictEqual(id3_tags, id3_output_tags)

        # change tags i/o dicts tpos values to test function NOT adding default tpos value
        id3_input_tags["TPOS"] = "2/3"
        id3_output_tags["TPOS"] = "2/3"
        id3_tags = metadata._AudioMetadata__update_id3(id3_date_values, id3_input_tags)
        self.assertDictEqual(id3_tags, id3_output_tags)


if __name__ == "__main__":
    '''
    @brief Run the AudioMetadata test suite directly.

    @details Collects test methods, adds them to a suite, and executes the suite with a text runner.

    @note This test module can be run directly with `python tests/test_models_audio_metadata.py`.

    @test Execution of the test suite.
    '''

    methods = get_method_names(TestAudioMetadata)

    suite = unittest.TestSuite()
    for name in methods:
        suite.addTest(TestAudioMetadata(name))

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)
