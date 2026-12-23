'''
@class TestAudioNormalization
@file test_models_audio_normalization.py
@author Gerald Manweiler

@brief Defines the test audio normalization class.

@details Tests audio normalization levels, volume analysis, and loudnorm JSON parsing behavior.

@version 1.0.0
@date 2026-09-22

@copyright @showdate "%Y" GWN Software. All rights reserved.
'''

# Standard Modules
import math                                                 # for bitrate comparison rounding
import re                                                   # for regex error simulation
import unittest                                             # for direct test-suite execution
from json import JSONDecodeError                            # for JSON parsing error assertions
from subprocess import CompletedProcess                     # for subprocess result fixtures
from unittest import TestCase                               # for test-case assertions and lifecycle hooks
from unittest.mock import Mock                              # for mock test doubles
from unittest.mock import patch                             # for patched subprocess calls

# Local Module Methods
from tests.support import get_method_names                  # for direct test-suite construction

# Local Module Constants
from tests import TEST_MP3_ABBA                             # for dynamic normalization tests
from tests import TEST_MP3_CRUSH                            # for linear normalization tests

# Local Module Errors
from src.core.errors import JSONOutputError                 # for loudnorm output parsing errors

# Local Module Classes
from src.models.audio_normalize import AudioNormalization   # for normalization functionality under test

## @var normalization
# @brief AudioNormalization instance under test.
# @details Provides access to normalization functionality.
normalization = AudioNormalization()


class TestAudioNormalization(TestCase):
    '''
    @brief Test suite for AudioNormalization class.

    @details Verifies AudioNormalization underlying helper functions behavior.<br>
    User facing CLI and GUI interactions are tested separately in their respective test suites.
    '''

    ## @name Private Methods
    # @{
    def test_loudnorm_json_parse(self):
        '''
        @brief Test parsing loudnorm JSON from ffmpeg stderr.

        @details Verifies loudnorm JSON is parsed after metadata containing braces.

        @note Simulated json input/output based on actual ffprobe key/values.

        @test Happy path.

        @param self {TestAudioNormalization} The instance of the test class.
        '''

        # inject unrelated json before the loudnorm JSON; first occurrence of "input_i" key locates the loudnorm JSON block
        json_input = (
            'metadata with braces {in tag}\n'
            '{\n'
            '\t"input_i" : "-16.52",\n'
            '\t"input_tp" : "-3.42",\n'
            '\t"input_lra" : "2.20",\n'
            '\t"input_thresh" : "-26.93",\n'
            '\t"output_i" : "-15.83",\n'
            '\t"output_tp" : "-2.00",\n'
            '\t"output_lra" : "1.40",\n'
            '\t"output_thresh" : "-26.03",\n'
            '\t"normalization_type" : "dynamic",\n'
            '\t"target_offset" : "-0.17"\n'
            '}\n'
        )

        # create a CompletedProcess instance simulating ffmpeg output with the loudnorm JSON in stderr
        test_process = CompletedProcess(args=[], returncode=0, stderr=json_input)

        output_data = normalization._AudioNormalization__loudnorm_json_parse(test_process)

        # output data should NOT have the unrelated metadata before the loudnorm JSON
        expected_data = {
            "input_i": "-16.52",
            "input_tp": "-3.42",
            "input_lra": "2.20",
            "input_thresh": "-26.93",
            "output_i": "-15.83",
            "output_tp": "-2.00",
            "output_lra": "1.40",
            "output_thresh": "-26.03",
            "normalization_type": "dynamic",
            "target_offset": "-0.17"
        }

        self.assertDictEqual(output_data, expected_data)


    def test_loudnorm_json_parse_decode_error(self):
        '''
        @brief Test loudnorm JSON parsing with malformed JSON.

        @details Verifies malformed loudnorm stderr JSON raises a JSON decode error and logs the input.

        @note Test is coupled to function raised error and logged message.

        @test Error case.

        @param self {TestAudioNormalization} The instance of the test class.

        @exception JSONDecodeError Loudnorm stderr contains malformed JSON.
        '''

        # malformed JSON input with unrelated text before and after the JSON block
        json_input = 'ffmpeg output\n{"input_i": }\nend'
        # create a CompletedProcess instance simulating ffmpeg output from bad input
        test_process = CompletedProcess(args=[], returncode=0, stderr=json_input)
        output_data = None

        with self.assertLogs('src.models.audio_normalize.audio_normalization', level='ERROR') as logs:
            with self.assertRaises(JSONDecodeError):
                output_data = normalization._AudioNormalization__loudnorm_json_parse(test_process)

        err_msg = f"JSONDecodeError parsing \n{json_input}"
        self.assertIsNone(output_data)
        self.assertEqual([err_msg], [record.getMessage() for record in logs.records])


    def test_loudnorm_json_parse_missing_start(self):
        '''
        @brief Test loudnorm JSON parsing without a matching start.

        @details Verifies missing loudnorm JSON start raises a JSON output error and logs the input.

        @note Test is coupled to function raised error and logged message.

        @test Error case.

        @param self {TestAudioNormalization} The instance of the test class.

        @exception JSONOutputError Loudnorm stderr has no matching JSON start.
        '''

        # malformed JSON input without a matching start
        json_input = 'ffmpeg output without loudnorm JSON'
        test_process = CompletedProcess(args=[], returncode=0, stderr=json_input)

        with self.assertLogs() as logs:
            with self.assertRaises(JSONOutputError) as cm:
                normalization._AudioNormalization__loudnorm_json_parse(test_process)

        err_msg = f"JSONOutputError could not find JSON output in subprocess stderr\n{json_input}"
        self.assertEqual(err_msg, cm.exception.message)
        self.assertEqual([err_msg], [record.getMessage() for record in logs.records])


    def test_loudnorm_json_parse_missing_end(self):
        '''
        @brief Test loudnorm JSON parsing without a closing brace after the start.

        @details Verifies missing loudnorm JSON end raises a JSON output error and logs the input.

        @note Test is coupled to function raised error and logged message.

        @test Error case.

        @param self {TestAudioNormalization} The instance of the test class.

        @exception JSONOutputError Loudnorm stderr has no closing brace after the JSON start.
        '''

        # malformed JSON input without a closing brace after the start
        json_input = '} metadata\n{"input_i": "-16.52"'
        test_process = CompletedProcess(args=[], returncode=0, stderr=json_input)

        with self.assertLogs('src.models.audio_normalize.audio_normalization', level='ERROR') as logs:
            with self.assertRaises(JSONOutputError) as cm:
                normalization._AudioNormalization__loudnorm_json_parse(test_process)

        err_msg = f"JSONOutputError could not find JSON output in subprocess stderr\n{json_input}"
        self.assertEqual(err_msg, cm.exception.message)
        self.assertEqual([err_msg], [record.getMessage() for record in logs.records])
    # @}

    ## @name Public Helper Methods
    # @{
    def test_get_bit_rate(self):
        '''
        @brief Test audio bitrate retrieval.

        @details Verifies the retrieved bitrate matches the expected fixture bitrate.

        @note Test is coupled to test fixture exact bit rate.

        @test Happy path.

        @param self {TestAudioNormalization} The instance of the test class.
        '''

        # expected exact bitrate for the test audio file
        expected_bitrate = 129156

        result_bitrate = normalization.get_bit_rate(TEST_MP3_CRUSH)

        result_kbitrate = math.floor(result_bitrate / 1000)
        expected_kbitrate = math.floor(expected_bitrate / 1000)

        self.assertEqual(result_kbitrate, expected_kbitrate)


    @patch('src.models.audio_normalize.audio_normalization.SubprocessUtilities.subprocess_run')
    def test_get_bit_rate_decode_error(self, mock_subprocess_run):
        '''
        @brief Test bitrate retrieval with invalid JSON output.

        @details Verifies that an invalid JSON output from bit rate function triggers a JSONDecodeError and logs the appropriate error message.

        @note Test is coupled to expected error and exception message.<br>
        Patch AudioNormalization calling SubprocessUtilities.subprocess_run to simulate invalid JSON output.

        @test Error case.

        @param self {TestAudioNormalization} The instance of the test class.
        @param mock_subprocess_run {Mock} Patched subprocess runner returning invalid JSON.

        @exception JSONDecodeError Mocked ffprobe output is not valid JSON.
        '''

        bit_rate = None

        # empty stdout is invalid JSON, causing JSONDecodeError
        mock_subprocess_run.return_value = Mock(stdout='')

        with self.assertLogs('src.models.audio_normalize.audio_normalization', level='ERROR') as logs:
            with self.assertRaises(JSONDecodeError):
                bit_rate = normalization.get_bit_rate(TEST_MP3_CRUSH)

        err_msg = f"JSONDecodeError decoding JSON output from ffprobe on audio file: {TEST_MP3_CRUSH}"
        self.assertIsNone(bit_rate)
        self.assertEqual([err_msg], [record.getMessage() for record in logs.records])

        # reset the mock to clear previous call history and side effects
        mock_subprocess_run.reset_mock(return_value=True, side_effect=True)


    @patch('src.models.audio_normalize.audio_normalization.SubprocessUtilities.subprocess_run')
    def test_get_bit_rate_index_error(self, mock_subprocess_run):
        '''
        @brief Test bitrate retrieval with an index error.

        @details Verifies an index error from from bit rate function triggers a IndexError and logs the appropriate error message.

        @note Test is coupled to expected error and exception message.<br>
        Patch AudioNormalization calling SubprocessUtilities.subprocess_run to simulate an index error.

        @test Error case.

        @param self {TestAudioNormalization} The instance of the test class.
        @param mock_subprocess_run {Mock} Patched subprocess runner raising an index error.

        @exception IndexError Mocked subprocess runner raises an index error.
        '''

        index_error = IndexError()
        mock_subprocess_run.side_effect = index_error

        with self.assertLogs('src.models.audio_normalize.audio_normalization', level='ERROR') as logs:
            with self.assertRaises(IndexError) as cm:
                normalization.get_bit_rate(TEST_MP3_CRUSH)

        err_msg = f"IndexError no format found or bit rate information missing for audio file: {TEST_MP3_CRUSH}"
        self.assertIs(cm.exception, index_error)
        self.assertEqual([err_msg], [record.getMessage() for record in logs.records])


    def test_get_ebu_loudness_info(self):
        '''
        @brief Test EBU loudness statistics retrieval.

        @details Verifies the input loudness statistics are present and finite for a valid audio file.

        @note Test fixture is valid audio file with acceptable loudness characteristics.

        @test Happy path.

        @param self {TestAudioNormalization} The instance of the class.
        '''

        stats, _, _ = normalization.get_ebu_loudness_info(TEST_MP3_CRUSH, show_spinner=False)

        for key in ('input_i', 'input_tp', 'input_lra', 'input_thresh', 'target_offset'):
            self.assertIn(key, stats)
            self.assertTrue(math.isfinite(float(stats[key])))


    @patch.object(AudioNormalization, '_AudioNormalization__loudnorm_json_parse')
    def test_get_ebu_loudness_info_missing_value(self, mock_parse):
        '''
        @brief Test EBU loudness statistics with a missing required value.

        @details Verifies that a missing required EBU loudness value triggers a ValueError.

        @note Test is coupled to function raised error and logged message.<br>
        Patching __loudnorm_json_parse to simulate missing required EBU loudness information.
        @test Error case.

        @param self {TestAudioNormalization} The instance of the test class.
        @param mock_parse {Mock} Patched loudnorm statistics parser.
        @param mock_subprocess_run {Mock} Patched subprocess runner.

        @exception ValueError Parsed statistics are missing a required value.
        '''

        # input_i is missing to simulate the error case
        mock_parse.return_value = {
            'input_tp': '-6.66',
            'input_lra': '8.10',
            'input_thresh': '-26.99',
            'target_offset': '-0.64'
        }
        err_msg = f"Missing required EBU loudness information in the {TEST_MP3_CRUSH} analysis"

        with self.assertLogs() as logs:
            with self.assertRaises(ValueError) as cm:
                normalization.get_ebu_loudness_info(TEST_MP3_CRUSH, show_spinner=False)

        self.assertEqual(err_msg, str(cm.exception))
        self.assertEqual([err_msg], [record.getMessage() for record in logs.records])


    @patch.object(AudioNormalization, '_AudioNormalization__loudnorm_json_parse')
    def test_get_ebu_loudness_info_invalid_value(self, mock_parse):
        '''
        @brief Test EBU loudness statistics with an invalid required value.

        @details Verifies that a non-finite integrated loudness value triggers a ValueError.

        @note Test is coupled to the function's raised error and logged message.<br>
        Patching __loudnorm_json_parse to simulate invalid EBU loudness information.

        @test Error case.

        @param self {TestAudioNormalization} The instance of the test class.
        @param mock_parse {Mock} Patched loudnorm statistics parser.

        @exception ValueError Parsed statistics contain an invalid required value.
        '''

        mock_parse.return_value = {
            'input_i': '-inf',
            'input_tp': '-6.66',
            'input_lra': '8.10',
            'input_thresh': '-26.99',
            'target_offset': '-0.64'
        }
        err_msg = f"Invalid EBU loudness information in the {TEST_MP3_CRUSH} analysis"

        with self.assertLogs() as logs:
            with self.assertRaises(ValueError) as cm:
                normalization.get_ebu_loudness_info(TEST_MP3_CRUSH, show_spinner=False)

        self.assertEqual(err_msg, str(cm.exception))
        self.assertEqual([err_msg], [record.getMessage() for record in logs.records])


    def test_get_sample_rate(self):
        '''
        @brief Test audio sample-rate retrieval.

        @details Verifies the retrieved sample rate matches the expected fixture value.

        @note Test is coupled to test fixture expected value for sample rate.

        @test Happy path.

        @param self {TestAudioNormalization} The instance of the test class.
        '''

        expected_sample_rate = 44100
        result_sample_rate = normalization.get_sample_rate(TEST_MP3_ABBA)

        self.assertEqual(expected_sample_rate, result_sample_rate)


    @patch('src.models.audio_normalize.audio_normalization.SubprocessUtilities.subprocess_run')
    def test_get_sample_rate_decode_error(self, mock_subprocess_run):
        '''
        @brief Test sample-rate retrieval with invalid JSON output.

        @details Verifies that an invalid JSON output from bit rate function triggers a JSONDecodeError and logs the appropriate error message.

        @note Test is coupled to expected error and exception message.<br>
        Patch AudioNormalization calling SubprocessUtilities.subprocess_run to simulate invalid JSON output.

        @test Error case.

        @param self {TestAudioNormalization} The instance of the test class.
        @param mock_subprocess_run {Mock} Patched subprocess runner returning invalid JSON.
        '''

        sample_rate = None

        # empty stdout is invalid JSON, causing JSONDecodeError
        mock_subprocess_run.return_value = Mock(stdout='')

        with self.assertLogs('src.models.audio_normalize.audio_normalization', level='ERROR') as logs:
            with self.assertRaises(JSONDecodeError):
                sample_rate = normalization.get_sample_rate(TEST_MP3_ABBA)

        err_msg = f"JSONDecodeError decoding JSON output from ffprobe on audio file: {TEST_MP3_ABBA}"
        self.assertIsNone(sample_rate)
        self.assertEqual([err_msg], [record.getMessage() for record in logs.records])

        # reset the mock to clear previous call history and side effects
        mock_subprocess_run.reset_mock(return_value=True, side_effect=True)


    @patch('src.models.audio_normalize.audio_normalization.SubprocessUtilities.subprocess_run')
    def test_get_sample_rate_index_error(self, mock_subprocess_run):
        '''
        @brief Test sample-rate retrieval with an index error.

        @details Verifies an index error from from sample rate function triggers a IndexError and logs the appropriate error message.

        @note Test is coupled to expected error and exception message.<br>
        Patch AudioNormalization calling SubprocessUtilities.subprocess_run to simulate an index error.

        @test Error case.

        @param self {TestAudioNormalization} The instance of the test class.

        @exception IndexError Mocked sample-rate retrieval has no indexed result.
        '''

        index_error = IndexError()
        mock_subprocess_run.side_effect = index_error

        with self.assertLogs('src.models.audio_normalize.audio_normalization', level='ERROR') as logs:
            with self.assertRaises(IndexError) as cm:
                normalization.get_sample_rate(TEST_MP3_ABBA)

        err_msg = f"IndexError no audio stream found or sample rate information missing for audio file: {TEST_MP3_ABBA}"
        self.assertIs(cm.exception, index_error)
        self.assertEqual([err_msg], [record.getMessage() for record in logs.records])


    def test_get_volume_info(self):
        '''
        @brief Test audio volume information retrieval.

        @details Verifies the mean and maximum volume values match the expected fixture data.

        @note Expected values are derived from the fixture audio file's known volume characteristics.

        @test Happy path.

        @param self {TestAudioNormalization} The instance of the test class.
        '''

        vol_info_src = TEST_MP3_CRUSH
        vol_info_res = {'mean_volume': -19.9, 'max_volume': -6.7}

        volumes = normalization.get_volume_info(vol_info_src)
        self.maxDiff = None
        self.assertDictEqual(volumes, vol_info_res)


    @patch('src.models.audio_normalize.audio_normalization.SubprocessUtilities.subprocess_run')
    @patch('src.models.audio_normalize.audio_normalization.re.search')
    def test_get_volume_info_re_error(self, mock_search, mock_subprocess_run):
        '''
        @brief Test volume info retrieval with a regex error.

        @details Mocks ffmpeg stderr and regex errors in both volume searches, then verifies each exception is raised and logged.

        @note Test is coupled to ffmpeg volumedetect filter output format, expected error, and exception message.<br>
        Patch the subprocess runner and regex search to simulate output and a parsing error.

        @test Error case.

        @param self {TestAudioNormalization} The instance of the test class.
        @param mock_search {Mock} Patched regex search raising a parsing error.
        @param mock_subprocess_run {Mock} Patched subprocess runner returning simulated stderr.

        @exception re.error Mocked regex parsing error.
        '''

        # simulate ffmpeg output and regex error for volume info retrieval
        output_str = '[Parsed_volumedetect_0] mean_volume: -19.9 dB\n[Parsed_volumedetect_0] max_volume: -6.7 dB'
        regex_error = re.error('simulated regex error')

        mock_subprocess_run.return_value = CompletedProcess(args=[], returncode=0, stderr=output_str)
        err_msg = f"Regex error processing {output_str}"

        # iterate over scenarios where regex error occurs for mean_volume and max_volume
        for prior_results, failed_volume in (([], 'mean_volume'), ([Mock()], 'max_volume')):
            mock_search.reset_mock()
            mock_search.side_effect = [*prior_results, regex_error]

            with self.assertLogs() as logs:
                with self.assertRaises(re.error) as cm:
                    normalization.get_volume_info(TEST_MP3_CRUSH)

            mock_search.assert_any_call(r'mean_volume: ([-]?\d+\.\d+) dB', output_str)
            mock_search.assert_called_with(rf'{failed_volume}: ([-]?\d+\.\d+) dB', output_str)

            self.assertEqual(mock_search.call_count, len(prior_results) + 1)
            self.assertIs(cm.exception, regex_error)
            self.assertEqual([err_msg], [record.getMessage() for record in logs.records])


    @patch('src.models.audio_normalize.audio_normalization.SubprocessUtilities.subprocess_run')
    def test_get_volume_info_missing_values(self, mock_subprocess_run):
        '''
        @brief Test volume information retrieval with missing volume values.

        @details Mocks ffmpeg stderr without volume values and verifies the error and logged message.

        @note Test is coupled to function's raised error and logged message.<br>
        Patch the subprocess runner to simulate output.


        @test Error case.

        @param self {TestAudioNormalization} The instance of the test class.
        @param mock_subprocess_run {Mock} Patched subprocess runner returning stderr without volume values.

        @exception ValueError Volume information is missing.
        '''

        mock_subprocess_run.return_value = CompletedProcess(args=[], returncode=0, stderr='ffmpeg output without volume values')
        err_msg = f"Volume information unavailable for file: {TEST_MP3_CRUSH}"

        with self.assertLogs() as logs:
            with self.assertRaises(ValueError) as cm:
                normalization.get_volume_info(TEST_MP3_CRUSH)

        self.assertEqual(err_msg, str(cm.exception))
        self.assertEqual([err_msg], [record.getMessage() for record in logs.records])
    # @}


if __name__ == "__main__":
    '''
    @brief Run the AudioNormalization test suite directly.

    @details Collects test methods, adds them to a suite, and executes the suite with a text runner.

    @note This test module can be run directly with `python tests/test_models_audio_normalization.py`.

    @test Execution of the test suite.

    '''

    methods = get_method_names(TestAudioNormalization)

    suite = unittest.TestSuite()
    for name in methods:
        suite.addTest(TestAudioNormalization(name))

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)
