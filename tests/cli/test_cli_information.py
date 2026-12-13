    # @todo fix errors
    # @todo rewrite test to preferred setUp pattern;
    # def test_get_media_info_walk(self):
    #     '''
    #     @brief Tests getting media info (codec, duration, size, bitrate...) for audio files in top level directory.

    #     @details The function should correctly retrieve media information for all audio files located in top level directory of the specified path.

    #     @note ipsum lorem
    #     Ffmpeg version may affect the number of keys returned by ffprobe, so minimum key counts are used for validation.

    #     @test Happy path.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     # use the ConvertedMusic dir
    #     metadata.get_media_info_walk(self.converted, None)

    #     txt_filename = "get_media_info_walk" + RESULT_EXT
    #     txt_path = os.path.join(self.txt_dir, txt_filename)

    #     output_exists = os.path.exists(txt_path)
    #     self.assertTrue(output_exists)

    #     # check for major values in the output text file
    #     with open(txt_path, "r") as f:
    #         lines = f.readlines()

    #     # Check that files are processed (file paths appear in output)
    #     self.assertTrue(any(self.mp3_line in line for line in lines), f"File not found in output: {self.mp3_line}")
    #     self.assertTrue(any(self.wma_line in line for line in lines), f"File not found in output: {self.wma_line}")
    #     self.assertTrue(any(self.m4a_line in line for line in lines), f"File not found in output: {self.m4a_line}")
    #     self.assertTrue(any(self.flac_line in line for line in lines), f"File not found in output: {self.flac_line}")

    #     # Check for minimum acceptable key counts (allowing for ffprobe version differences)
    #     # Older ffprobe versions output fewer fields so we check for minimum rather than exact counts
    #     file_key_thresholds = [
    #         (self.mp3_line, 37),
    #         (self.wma_line, 36),
    #         (self.m4a_line, 54),                            # Was 56 on Windows ffprobe; 54+ on Ubuntu is acceptable
    #         (self.flac_line, 54)                            # Was 56 on Windows ffprobe; 54+ on Ubuntu is acceptable
    #     ]

    #     # Check each expected file's key count against the minimum threshold
    #     for expected_file_path, minimum_key_count in file_key_thresholds:
    #         matching_output_line = None

    #         # Find the line in the output that corresponds to the expected file path
    #         for output_line in lines:
    #             if expected_file_path in output_line:
    #                 matching_output_line = output_line
    #                 break

    #         self.assertIsNotNone(matching_output_line, f"File not found in output: {expected_file_path}")

    #         # Extract key count from line like "path/to/file.ext has 37 keys"
    #         key_count_match = re.search(r'has (\d+) keys', matching_output_line)
    #         self.assertIsNotNone(key_count_match, f"Could not parse key count from: {matching_output_line}")

    #         key_count = int(key_count_match.group(1))
    #         result_text = f"File has {key_count} keys, expected at least {minimum_key_count}: {expected_file_path}"
    #         self.assertGreaterEqual(key_count, minimum_key_count, result_text)


    # @todo move to cli information
    # @todo rewrite test to preferred setUp pattern;
    # def test_get_media_info_walk_pattern(self):
    #     '''
    #     @brief Tests getting media info (codec, duration, size, bitrate...) for audio files pattern.

    #     @details The function should correctly retrieve media information for all audio files matching the specified pattern
    #     within the top level directory of the specified path.

    #     @note ipsum lorem

    #     @test Happy path.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     # use the ConvertedMusic dir
    #     metadata.get_media_info_walk(self.converted, MP3_EXT)

    #     txt_filename = "get_media_info_walk" + RESULT_EXT
    #     txt_path = os.path.join(self.txt_dir, txt_filename)
    #     output_exists = os.path.exists(txt_path)

    #     self.assertTrue(output_exists)

    #     # check for major values in the output text file
    #     with open(txt_path, "r") as f:
    #         lines = f.readlines()

    #     # Check that files are processed (file paths appear in output)
    #     self.assertTrue(any(self.mp3_line in line for line in lines), f"File not found in output: {self.mp3_line}")

    #     # Check for minimum acceptable key counts (allowing for ffprobe version differences)
    #     # Older ffprobe versions output fewer fields so we check for minimum rather than exact counts
    #     file_key_thresholds = [(self.mp3_line, 37)]

    #     # Check each expected file's key count against the minimum threshold
    #     for expected_file_path, minimum_key_count in file_key_thresholds:
    #         matching_output_line = None

    #         # Find the line in the output that corresponds to the expected file path
    #         for output_line in lines:
    #             if expected_file_path in output_line:
    #                 matching_output_line = output_line
    #                 break

    #         self.assertIsNotNone(matching_output_line, f"File not found in output: {expected_file_path}")

    #         # Extract key count from line like "path/to/file.ext has 37 keys"
    #         key_count_match = re.search(r'has (\d+) keys', matching_output_line)
    #         self.assertIsNotNone(key_count_match, f"Could not parse key count from: {matching_output_line}")

    #         key_count = int(key_count_match.group(1))
    #         result_text = f"File has {key_count} keys, expected at least {minimum_key_count}: {expected_file_path}"
    #         self.assertGreaterEqual(key_count, minimum_key_count, result_text)


    # @todo fix errors
    # @todo rewrite test to preferred setUp pattern;
    # def test_get_media_info_walk_invalid_pattern(self):
    #     '''
    #     @brief Tests getting media info with an invalid pattern.

    #     @details The function should handle cases where the specified file pattern does not match any audio files.

    #     @note ipsum lorem
    #     Extant result files must be overwritten to empty for the assertions to work correctly.<br>

    #     @test Error case.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     # use the ConvertedMusic dir
    #     metadata.get_media_info_walk(self.converted, M3U_EXT)

    #     txt_filename = "get_media_info_walk" + RESULT_EXT
    #     # @todo got a problem here; extant result files MUST be overwritten for the assertions to work correctly
    #     # would actually be better to do temp output location mocking like some of the GUI tests do
    #     # which will ensure only 1 result file is created per test run
    #     txt_path = os.path.join(self.txt_dir, txt_filename)
    #     output_exists = os.path.exists(txt_path)
    #     file_size = os.path.getsize(txt_path)

    #     self.assertTrue(output_exists)
    #     self.assertEqual(file_size, 0)


    # @todo fix errors
    # @todo rewrite test to preferred setUp pattern;
    # def test_get_tags_walk(self):
    #     '''
    #     @brief Tests getting tags for audio files.

    #     @details The function should correctly retrieve all mutagen metadata tags for audio files in the specified path.

    #     @note ipsum lorem
    #     @test Happy path.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     txt_filename = "get_tags_walk" + RESULT_EXT
    #     txt_path = os.path.join(self.txt_dir, txt_filename)

    #     metadata.get_tags_walk(self.converted, None)

    #     with open(txt_path, "r") as f:
    #         lines = f.readlines()

    #     self.assertIn(f"{self.mp3_line} has 9 MP3 tags\n", lines)
    #     self.assertIn(f"{self.wma_line} has 31 ASF tags\n", lines)
    #     self.assertIn(f"{self.m4a_line} has 32 MP4 tags\n", lines)
    #     self.assertIn(f"{self.flac_line} has 22 FLAC tags\n", lines)


    # @todo rewrite test to preferred setUp pattern;
    # def test_get_tags_walk_pattern(self):
    #     '''
    #     @brief Tests getting tags for audio files with input pattern.

    #     @details The function should correctly retrieve all metadata tags for audio files in the specified path.

    #     @note ipsum lorem

    #     @test Happy path.

    #     @param self {TestAudioMetadata} The instance of the test class.
    #     '''

    #     txt_filename = "get_tags_walk" + RESULT_EXT
    #     txt_path = os.path.join(self.txt_dir, txt_filename)

    #     metadata.get_tags_walk(self.converted, MP3_EXT)

    #     with open(txt_path, "r") as f:
    #         lines = f.readlines()

    #     self.assertIn(f"{self.mp3_line} has 9 MP3 tags\n", lines)

