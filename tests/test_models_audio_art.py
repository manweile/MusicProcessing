'''
@class TestAudioArt
@file test_models_audio_art.py
@author Gerald Manweiler

@brief Defines the model tests for the audio art class.

@details Verifies the behavior of the AudioArt model helper functions.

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
from unittest import TestCase                               # for test-case assertions and lifecycle hooks
from unittest.mock import patch                             # for write-operation error simulation

# Local Module Methods
from tests.support import get_method_names                  # for direct test-suite construction

# Local Module Constants
from src.core.constants import FOLDER_ART                   # for album-art fixture filenames

from tests import TEST_FLAC_MYLES                           # for FLAC album-art extraction tests
from tests import TEST_M4A_DAVIS                            # for M4A album-art extraction tests
from tests import TEST_MP3_CRUSH                            # for MP3 album-art extraction tests
from tests import TEST_WMA_JOHN                             # for WMA stream album-art tests
from tests import TEST_TEMP_ROOT                            # temporary root directory for tests
from tests import TEST_TEMP_PREPPED                         # temporary prepped directory for tests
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

    @details Verifies AudioArt underlying helper functions behavior.<br>
    User facing CLI and GUI interactions are tested separately in their respective test suites.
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
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)
            prepped_audio_file = os.path.join(self.prepped, relative_file_path)
            art.extract_asf_art(prepped_audio_file)

        # verify that the expected album art files exist for all prepared source files
        for audio_file in test_fixtures:
            dir_name = os.path.dirname(audio_file)
            relative_file_path = os.path.relpath(dir_name, TESTS_TLD)
            album_dir = os.path.join(self.prepped, relative_file_path)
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
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)
            prepped_audio_file = os.path.join(self.prepped, relative_file_path)
            art.extract_flac_art(prepped_audio_file)

        # verify that the expected album art files exist for all prepared source files
        for audio_file in test_fixtures:
            dir_name = os.path.dirname(audio_file)
            relative_file_path = os.path.relpath(dir_name, TESTS_TLD)
            album_dir = os.path.join(self.prepped, relative_file_path)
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
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)
            prepped_audio_file = os.path.join(self.prepped, relative_file_path)
            art.extract_m4a_art(prepped_audio_file)

        # verify that the expected album art files exist for all prepared source files
        for audio_file in test_fixtures:
            dir_name = os.path.dirname(audio_file)
            relative_file_path = os.path.relpath(dir_name, TESTS_TLD)
            album_dir = os.path.join(self.prepped, relative_file_path)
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
            relative_file_path = os.path.relpath(audio_file, TESTS_TLD)
            prepped_audio_file = os.path.join(self.prepped, relative_file_path)
            art.extract_mp3_art(prepped_audio_file)

        # verify that the expected album art files exist for all prepared source files
        for audio_file in test_fixtures:
            dir_name = os.path.dirname(audio_file)
            relative_file_path = os.path.relpath(dir_name, TESTS_TLD)
            album_dir = os.path.join(self.prepped, relative_file_path)
            expected_art = os.path.join(album_dir, FOLDER_ART)
            self.assertTrue(os.path.isfile(expected_art), expected_art)


    def test_unpack_asf_image_malformed_data(self):
        '''
        @brief Test ASF image parsing with malformed tag data.

        @details Verifies all malformed ASF image data raises Value errors.

        @note Does not create or modify any album art files, does not need to copy test fixture files.<br>
        Test is coupled to asf image unpacking function raised ValueErrors.<br>
        Uses subcases to test malformed ASF image data scenarios.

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
