'''
@class TestAudioArt
@file test_models_audio_art.py
@author Gerald Manweiler

@brief Defines the test audio art class.

@details Tests AudioArt album-art extraction and writing behavior.

@version 1.0.0
@date 2026-09-22

@copyright @showdate "%Y" GWN Software. All rights reserved.
'''

# Standard Modules
import errno                                                # for operating-system error numbers
import os                                                   # for file-system path operations
import shutil                                               # for test-fixture copying and removal
import struct                                               # for binary ASF image fixture construction
import tempfile                                             # for isolated generated-file fixtures
import unittest                                             # for direct test-suite execution
from pathlib import Path                                    # for test-fixture path manipulation
from unittest import TestCase                               # for test-case assertions and lifecycle hooks
from unittest.mock import patch                             # for write-operation error simulation

# Local Module Methods
from tests.support import get_method_names                  # for direct test-suite construction

# Local Module Constants
from src.core.constants import ALBUM_ART                    # for album art directory
from src.core.constants import FOLDER_ART                   # for album-art fixture filenames
from src.core.constants import M3U_EXT                      # for M3U file-pattern extraction tests
from src.core.constants import MP3_EXT                      # for MP3 file-pattern extraction tests
from src.core.constants import MUSIC_TLD                    # top level directory for music files
from src.core.constants import RESULT_DIR                   # directory for storing test results
from src.core.constants import RESULT_EXT                   # file extension for result files

from src.core.paths import RESOURCES_PATH                   # path to static resource files

from tests import TEST_FLAC_MYLES                           # for FLAC album-art extraction tests
from tests import TEST_M3U                                  # for invalid audio input tests
from tests import TEST_M4A_DAVIS                            # for M4A album-art extraction tests
from tests import TEST_MP3_ABBA                             # for existing album-art file tests
from tests import TEST_MP3_COLLINS                          # for MP3 album-art extraction tests
from tests import TEST_MP3_CRUSH                            # for MP3 album-art extraction tests
from tests import TEST_MP3_NO_TAG                           # for absent album-art tests
from tests import TEST_WMA_JOHN                             # for WMA stream album-art tests
from tests import TEST_TEMP_ROOT                            # temporary root directory for tests
from tests import TEST_TEMP_PREPPED                         # temporary prepped directory for tests
from tests import TEST_TEMP_GENERATED                       # temporary generated directory for tests
from tests import TEST_TEMP_CONVERTED                       # temporary converted directory for tests
from tests import TESTS_TLD                                 # top level directory for tests

# Local Module Classes
from src.models.audio_info import AudioArt                  # for album-art functionality under test

## @var art
# @brief AudioArt instance under test.
# @details Provides access to album-art functionality.
art = AudioArt()


class TestAudioArt(TestCase):
    '''
    @brief Tests suite for AudioArt class.

    @details Verifies AudioArt model helper functions behavior.<br>
    CLI and GUI interactions are tested separately in their respective test suites.
    '''

    def _copy_fixtures(self, fixtures: list[str], target: str):
        '''
        @brief Copies a test fixture to the prepped temporary directory.

        @details Ensures that the fixture is available in the isolated test environment.<br>
        Folder structure creation is level agnostic, replicating the relative path from the test root directory.

        @note Function is coupled to temporary folder structures established in setUp method of the test class.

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


    @classmethod
    def setUpClass(cls):
        '''
        @brief Initialize data for test suite.

        @details Creates & cleanup a temporary root directory for test fixtures.<br>
        The temporary root only needs to be created once for the entire test suite.

        @param cls {TestAudioArt} Test class receiving shared fixtures.
        '''

        # only need to create temp source folder once and add it to post cleanup
        cls.temp_dir = tempfile.TemporaryDirectory(prefix=TEST_TEMP_ROOT)
        cls.addClassCleanup(cls.temp_dir.cleanup)


    def setUp(self):
        '''
        @brief Sets up the test environment for each test method.

        @details Create & cleanup a temporary top level directory for test fixtures.<br>
        Individual test cases will create and use subdirectories within this temporary tld to isolate their artifacts.

        @note Not all test cases actually need the prepped, converted, & outputs directories.<br>
        It's just easier to do it for all test cases, the execution hit for test cases not requiring is minimal.

        @param self {TestAudioMetadata} Test instance receiving the setup environment.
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
        self.music_dir = os.path.join(self.generated_files, MUSIC_TLD)
        os.makedirs(self.music_dir, exist_ok=True)

        # create default output result location where reports will be stored
        self.result_files_dir = os.path.join(self.generated_files, RESULT_DIR)
        os.makedirs(self.result_files_dir, exist_ok=True)

        # create optional target folder for converted files and ensure cleanup after the test cases
        self.target = os.path.join(self.temp_dir.name, TEST_TEMP_CONVERTED)
        os.makedirs(self.target, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.target, ignore_errors=True)

        # @todo mvc-refactoring will eventually change GENERATED_PATH

        # patch the GENERATED_PATH constant to point to the temporary generated directory
        # mock requires imported names must be patched where used, not where defined
        generated_path_patcher = patch("src.models.dir_processing.directory_processing.GENERATED_PATH", self.generated_files)
        generated_path_patcher.start()
        self.addCleanup(generated_path_patcher.stop)


    # def test_extract_album_art(self):
    #     '''
    #     @brief Test album art extraction from an audio file.

    #     @details Verifies extraction creates the expected album art file co-located with the audio file.

    #     @note Test fixture must have valid art metadata tag and data for the audio file type.<br>
    #     Does create a co-located art file, fixture must be copied to temporary directory.

    #     @test Happy path.

    #     @param self {TestAudioArt} The instance of the test class.
    #     '''

    #     test_fixtures = [TEST_WMA_JOHN]
    #     self._copy_fixtures(test_fixtures, self.prepped)

    #     # extract album art for all temporary source files in the prepped directory
    #     for audio_file in test_fixtures:
    #         prepped_audio_file = os.path.join(self.prepped, os.path.relpath(audio_file, TESTS_TLD))
    #         art.extract_album_art(prepped_audio_file)

    #     # verify that the expected album art files exist for all prepared source files
    #     for audio_file in test_fixtures:
    #         album_dir = os.path.join(self.prepped, os.path.relpath(os.path.dirname(audio_file), TESTS_TLD))
    #         expected_art = os.path.join(album_dir, FOLDER_ART)
    #         self.assertTrue(os.path.isfile(expected_art), expected_art)


    # def test_extract_album_art_exists(self):
    #     '''
    #     @brief Test album art extraction when album art already exists.

    #     @details Verifies extraction logs that the co-located Folder.jpg already exists.

    #     @note Test fixture must have a co-located art file, and preferably not have embedded art metadata.<br>
    #     Does not create or modify any album art files, does not need to copy test fixture.<br>
    #     Test is coupled to extraction function log output for verification.

    #     @test Edge case.

    #     @param self {TestAudioArt} The instance of the test class.
    #     '''

    #     input_audio = TEST_MP3_ABBA
    #     album_path = Path(input_audio).parent
    #     log_msg = f"{album_path} has a {FOLDER_ART}"

    #     with self.assertLogs(level="INFO") as captured:
    #         art.extract_album_art(input_audio)

    #     self.assertEqual(len(captured.records), 1)
    #     self.assertEqual(captured.records[0].getMessage(), log_msg)


    def test_extract_album_art_invalid_audio(self):
        '''
        @brief Test album art extraction from an invalid file.

        @details Verifies extraction logs a message for a non-audio playlist file.

        @note Test fixture must be one of either a non-audio file or an unsupported audio file type.<br>
        Does not create or modify any album art files, does not need to copy test fixture.<br>
        Test is coupled to extraction function log output for verification.

        @test Error case.

        @param self {TestAudioArt} The instance of the test class.
        '''

        input_audio = TEST_M3U
        input_path = Path(input_audio)
        log_msg = f"{input_path.name} is not an audio file"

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

        @param self {TestAudioArt} The instance of the test class.
        '''

        input_audio = TEST_MP3_NO_TAG

        log_msg = f"No album art present in {input_audio}"

        with self.assertLogs(level="INFO") as captured:
            art.extract_album_art(input_audio)

        self.assertEqual(len(captured.records), 1)
        self.assertEqual(captured.records[0].getMessage(), log_msg)


    def test_extract_asf_art(self):
        '''
        @brief Test ASF album-art extraction from a WMA file.

        @details Verifies the ASF extraction method creates the expected album art file.

        @note Test fixture must have a valid ASF metadata WM/Picture tag and data for the art.<br>
        Does create a co-located art file, fixture must be copied to temporary directory.

        @test Happy path.

        @param self {TestAudioArt} The instance of the test class.
        '''

        test_fixtures = [TEST_WMA_JOHN]
        self._copy_fixtures(test_fixtures, self.prepped)

        # extract album art for all temporary source files in the prepped directory
        for audio_file in test_fixtures:
            prepped_audio_file = os.path.join(self.prepped, os.path.relpath(audio_file, TESTS_TLD))
            art.extract_asf_art(prepped_audio_file)

        # verify that the expected album art files exist for all prepared source files
        for audio_file in test_fixtures:
            album_dir = os.path.join(self.prepped, os.path.relpath(os.path.dirname(audio_file), TESTS_TLD))
            expected_art = os.path.join(album_dir, FOLDER_ART)
            self.assertTrue(os.path.isfile(expected_art), expected_art)


    def test_extract_flac_art(self):
        '''
        @brief Test FLAC album-art extraction.

        @details Verifies the FLAC extraction creates the expected album art file.

        @note Test fixture must have a valid Vorbis pictures metadata attribute and data for the art.<br>
        Does create a co-located art file, fixture must be copied to temporary directory.

        @test Happy path.

        @param self {TestAudioArt} The instance of the test class.
        '''

        test_fixtures = [TEST_FLAC_MYLES]
        self._copy_fixtures(test_fixtures, self.prepped)

        # extract album art for all temporary source files in the prepped directory
        for audio_file in test_fixtures:
            prepped_audio_file = os.path.join(self.prepped, os.path.relpath(audio_file, TESTS_TLD))
            art.extract_flac_art(prepped_audio_file)

        # verify that the expected album art files exist for all prepared source files
        for audio_file in test_fixtures:
            album_dir = os.path.join(self.prepped, os.path.relpath(os.path.dirname(audio_file), TESTS_TLD))
            expected_art = os.path.join(album_dir, FOLDER_ART)
            self.assertTrue(os.path.isfile(expected_art), expected_art)


    def test_extract_m4a_art(self):
        '''
        @brief Test M4A album-art extraction.

        @details Verifies the M4A extraction method creates the expected album art file.

        @note Test fixture must have a valid MP4 metadata covr tag and data for the art.<br>
        Does create a co-located art file, fixture must be copied to temporary directory.

        @test Happy path.

        @param self {TestAudioArt} The instance of the test class.
        '''

        test_fixtures = [TEST_M4A_DAVIS]
        self._copy_fixtures(test_fixtures, self.prepped)

        # extract album art for all temporary source files in the prepped directory
        for audio_file in test_fixtures:
            prepped_audio_file = os.path.join(self.prepped, os.path.relpath(audio_file, TESTS_TLD))
            art.extract_m4a_art(prepped_audio_file)

        # verify that the expected album art files exist for all prepared source files
        for audio_file in test_fixtures:
            album_dir = os.path.join(self.prepped, os.path.relpath(os.path.dirname(audio_file), TESTS_TLD))
            expected_art = os.path.join(album_dir, FOLDER_ART)
            self.assertTrue(os.path.isfile(expected_art), expected_art)


    def test_extract_mp3_art(self):
        '''
        @brief Test MP3 album-art extraction.

        @details Verifies the MP3 extraction method creates the expected album art file.

        @note Test fixture must have a valid ID3v2.3 metadata APIC tag and data for the art.<br>
        Does create a co-located art file, fixture must be copied to temporary directory.

        @test Happy path.

        @param self {TestAudioArt} The instance of the test class.
        '''

        test_fixtures = [TEST_MP3_CRUSH]
        self._copy_fixtures(test_fixtures, self.prepped)

        # extract album art for all temporary source files in the prepped directory
        for audio_file in test_fixtures:
            prepped_audio_file = os.path.join(self.prepped, os.path.relpath(audio_file, TESTS_TLD))
            art.extract_mp3_art(prepped_audio_file)

        # verify that the expected album art files exist for all prepared source files
        for audio_file in test_fixtures:
            album_dir = os.path.join(self.prepped, os.path.relpath(os.path.dirname(audio_file), TESTS_TLD))
            expected_art = os.path.join(album_dir, FOLDER_ART)
            self.assertTrue(os.path.isfile(expected_art), expected_art)


    def test_extract_walk(self):
        '''
        @brief Test album art extraction from all valid audio files.

        @details Verifies walk extraction creates artwork for prepared files without a pattern.

        @note Test fixtures must be one of each supported audio file type, with valid art metadata tag and data for the audio file type.<br>
        Does create a co-located art files, fixtures must be copied to temporary directory structures.

        @test Happy path.

        @param self {TestAudioArt} The instance of the test class.
        '''

        test_fixtures = [TEST_FLAC_MYLES, TEST_M4A_DAVIS, TEST_MP3_CRUSH, TEST_WMA_JOHN]
        self._copy_fixtures(test_fixtures, self.prepped)

        art.extract_walk(self.prepped, None)

        # verify that the expected album-art files exist for all prepared source files
        for audio_file in test_fixtures:
            album_dir = os.path.join(self.prepped, os.path.relpath(os.path.dirname(audio_file), TESTS_TLD))
            expected_art = os.path.join(album_dir, FOLDER_ART)
            self.assertTrue(os.path.isfile(expected_art), expected_art)


    def test_extract_walk_pattern(self):
        '''
        @brief Test album-art extraction with an MP3 file pattern.

        @details Verifies walk extraction creates artwork only for matching prepared MP3 files.

        @note Test fixtures must be one of each supported audio file type, with valid art metadata tag and data for the audio file type.<br>
        Does create a co-located art files, fixtures must be copied to temporary directory structures.

        @test Happy path.

        @param self {TestAudioArt} The instance of the test class.
        '''

        test_fixtures = [TEST_FLAC_MYLES, TEST_M4A_DAVIS, TEST_MP3_CRUSH, TEST_WMA_JOHN]

        self._copy_fixtures(test_fixtures, self.prepped)

        art.extract_walk(self.prepped, MP3_EXT)

        # verify that the expected album-art file exists for the MP3 album
        mp3_album_dir = os.path.join(self.prepped, os.path.relpath(os.path.dirname(TEST_MP3_CRUSH), TESTS_TLD))
        self.assertTrue(os.path.isfile(os.path.join(mp3_album_dir, FOLDER_ART)))

        # verify that no album-art files exist for non-MP3 albums
        for source in (TEST_FLAC_MYLES, TEST_M4A_DAVIS, TEST_WMA_JOHN):
            album_dir = os.path.join(self.prepped, os.path.relpath(os.path.dirname(source), TESTS_TLD))
            self.assertFalse(os.path.exists(os.path.join(album_dir, FOLDER_ART)))


    def test_extract_walk_pattern_invalid(self):
        '''
        @brief Test album-art extraction with an invalid file pattern.

        @details Verifies walk extraction logs an error for a playlist file extension.

        @note Does not create or modify any album art files, does not need to copy test fixture.<br>
        Test is coupled to extraction function log output for verification.<br>

        @test Error case.

        @param self {TestAudioArt} The instance of the test class.
        '''

        log_msg = f"Pattern {M3U_EXT} is not for a valid audio file"

        with self.assertLogs() as captured:
            art.extract_walk(TESTS_TLD, M3U_EXT)

        self.assertEqual(len(captured.records), 1)
        self.assertEqual(captured.records[0].getMessage(), log_msg)

    # @todo rewrite test to preferred setUp pattern;
    def test_set_album_art(self):
        '''
        @brief Test setting album-art files in an audio directory.

        @details Verifies existing artwork is retained and matching artwork is copied from an isolated fixture.

        @note Audio test fixture must not have a valid art tag for the audio file type or have a co-located art file.<br>
        The art test fixture file name must correspond to the audio text fixture album name.<br>
        Does create a co-located art file, fixture must be copied to temporary directory.<br>
        Patch the GENERATED_PATH constant to point to the temporary generated directory.

        @test Happy path.

        @param self: (TestAudioArt) The instance of the test class.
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

        # patch the GENERATED_PATH constant to point to the temporary generated directory and cleanup after the test
        # mock requires imported names must be patched where used, not where defined
        generated_path_patcher = patch("src.models.audio_info.audio_art.GENERATED_PATH", generated_files)
        generated_path_patcher.start()
        self.addCleanup(generated_path_patcher.stop)

        art.set_album_art(self.prepped)

        # verify that the expected album art files exist for all prepared source files
        for audio_file in test_fixtures:
            album_dir = os.path.join(self.prepped, os.path.relpath(os.path.dirname(audio_file), TESTS_TLD))
            expected_art = os.path.join(album_dir, FOLDER_ART)
            self.assertTrue(os.path.isfile(expected_art), expected_art)


    def test_unpack_asf_image_malformed_data(self):
        '''
        @brief Test ASF image parsing with malformed tag data.

        @details Verifies all malformed ASF image data raises Value errors.

        @note Does not create or modify any album art files, does not need to copy test fixture files.<br>
        Test is coupled to asf image unpacking function raised ValueErrors.

        @test Error case.

        @param self {TestAudioArt} The instance of the test class.

        @exception ValueError ASF image data is malformed.
        '''

        negative_size = struct.pack('<bi', 3, -1)
        mime_missing_term = struct.pack('<bi', 3, 0) + b'i\x00'
        desc_missing_term = struct.pack('<bi', 3, 0) + "image/jpeg".encode("utf-16-le") + b'\x00\x00' + "Front cover".encode("utf-16-le")
        trunc_payload = struct.pack('<bi', 3, 2) + "image/jpeg".encode("utf-16-le") + b'\x00\x00\x00\x00\xff'
        trail_bytes = struct.pack('<bi', 3, 2) + "image/jpeg".encode("utf-16-le") + b'\x00\x00' + "".encode("utf-16-le") + b'\x00\x00\xff\xd8\xaa\xbb'
        invalid_utf = struct.pack('<bi', 3, 0) + b'\x00\xdc\x00\x00\x00\x00'

        cases = (
            (bytearray(b'\xff'), "missing its header"),
            (bytearray(negative_size), "image size cannot be negative"),
            (bytearray(mime_missing_term), "MIME type is missing its terminator"),
            (bytearray(desc_missing_term), "description is missing its terminator"),
            (bytearray(trunc_payload), "image payload is truncated"),
            (bytearray(trail_bytes), "unexpected trailing bytes"),
            (bytearray(invalid_utf), "not valid UTF-16-LE")
        )

        for data, error_message in cases:
            with self.subTest(error_message=error_message):
                with self.assertRaisesRegex(ValueError, error_message):
                    art._AudioArt__unpack_asf_image(data)


    def test_unpack_asf_image_valid_data(self):
        '''
        @brief Test ASF image parsing with valid tag data.

        @details Verifies the parser returns MIME type, image data, picture type, and description.

        @note Does not create or modify any album art files, does not need to copy test fixture files.<br>
        Uses a valid ersatz ASF image to remove need for a test fixture.

        @test Happy path.

        @param self {TestAudioArt} The instance of the test class.
        '''

        # JPEG image format: little-endian, first a signed byte, then a 4-byte integer
        img_format = '<bi'
        # minimal valid JPEG header for testing with length
        img_data = b'\xff\xd8'
        img_len = len(img_data)
        # UTF-16-LE terminator for strings
        term = b'\x00\x00'

        # Prepare valid ASF image data with MIME type, description, and image payload
        data = bytearray(
            b''.join(
                (
                    struct.pack(img_format, 3, img_len),    # image format, image type (front cover = 3), image data length
                    "image/jpeg".encode("utf-16-le"),       # MIME type encoded in UTF-16-LE
                    term,                                   # MIME type terminator
                    "Front cover".encode("utf-16-le"),      # description encoded in UTF-16-LE
                    term,                                   # description terminator
                    img_data                                # image payload
                )
            )
        )

        expected_image = ("image/jpeg", bytearray(img_data), 3, "Front cover")
        self.assertEqual(expected_image, art._AudioArt__unpack_asf_image(data))


    @patch("builtins.open", side_effect=BlockingIOError(errno.EWOULDBLOCK, "Operation blocked"))
    def test_write_data_blocking_error(self, mock_open):
        '''
        @brief Test write-data handling of a blocking I/O error.

        @details Verifies the mocked writer preserves the blocking error number and message.<br>

        @note Patch the builtins.open function to simulate the OSError EWOULDBLOCK operation blocked.<br>
        Does not create or modify any album art files, does not need to copy test fixture files.<br>
        Test fixture can be any type.

        @test Error case.

        @param self {TestAudioArt} The instance of the test class.
        @param mock_open {Mock} Patched file-opening function that raises a blocking error.

        @exception BlockingIOError Mocked write operation is blocked.
        '''

        data_bytes = (b"'\x03\x140\x00\x00i\x00m\x00a\x00g\x00e\x00/\x00j\x00p\x00e\x00g"
                      b"\x00\x00\x00\x00\x00\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x01\x00`\x00")
        data_byte_array = bytearray(data_bytes)

        with self.assertRaises(BlockingIOError) as cm:
            art._AudioArt__write_data(TEST_MP3_CRUSH, data_byte_array)

        self.assertEqual(cm.exception.errno, errno.EWOULDBLOCK)
        self.assertEqual(cm.exception.strerror, "Operation blocked")
        mock_open.assert_called_once()


    @patch("builtins.open", side_effect=OSError(errno.EACCES, "Permission denied"))
    def test_write_data_os_error(self, mock_open):
        '''
        @brief Test write-data handling of an operating-system error.

        @details Verifies the mocked writer preserves the operating-system error number and message.<br>

        @note Patch the builtins.open function to simulate the OSError EACCES permission denied.<br>
        Does not create or modify any album art files, does not need to copy test fixture files.<br>
        Test fixture can be any type.

        @test Error case.

        @param self {TestAudioArt} The instance of the test class.
        @param mock_open {Mock} Patched file-opening function that raises an operating-system error.

        @exception OSError Mocked write operation is denied.
        '''

        data_bytes = (
            b"'\x03\x140\x00\x00i\x00m\x00a\x00g\x00e\x00/\x00j\x00p\x00e\x00g"
            b"\x00\x00\x00\x00\x00\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x01\x00`\x00"
        )
        data_byte_array = bytearray(data_bytes)

        with self.assertRaises(OSError) as cm:
            art._AudioArt__write_data(TEST_MP3_CRUSH, data_byte_array)

        self.assertEqual(cm.exception.errno, errno.EACCES)
        self.assertEqual(cm.exception.strerror, "Permission denied")
        mock_open.assert_called_once()


if __name__ == "__main__":
    '''
    @brief Entry point for running the test suite.

    @details Collects all test methods from the TestAudioArt class and executes them using a unittest test runner.

    @note This test module can be run directly with `python tests/test_models_audio_art.py`.

    @test Execution of the test suite.
    '''

    methods = get_method_names(TestAudioArt)

    suite = unittest.TestSuite()
    for name in methods:
        suite.addTest(TestAudioArt(name))

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)
