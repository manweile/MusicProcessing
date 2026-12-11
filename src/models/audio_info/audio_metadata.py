'''
@class AudioMetadata
@file audio_metadata.py
@author Gerald Manweiler

@brief Defines the audio metadata class.

@details AudioMetadata class which encapsulates the functionality for handling and processing audio metadata across various audio file formats.

@version 1.0.0
@date 2024-06-05

@copyright @showdate "%Y" GWN Software. All rights reserved.
'''

# Standard Modules
import csv                                                  # for CSV mapping input
import fnmatch                                              # for filename pattern matching
import inspect                                              # for inspecting live objects
import json                                                 # for JSON handling
import logging                                              # for logging
import os                                                   # for operating system interfaces
import re                                                   # for regular expressions
import shutil                                               # for high-level file operations
import sys                                                  # for system-specific parameters and functions
from json import JSONDecodeError                            # for handling JSON decode errors
from os import strerror                                     # for operating-system error messages
from pathlib import Path                                    # for object-oriented filesystem paths

# Third Party Modules
import mutagen                                              # for audio metadata handling
import pathvalidate                                         # for validating filesystem paths
from mutagen import FileType                                # for handling different audio file types
from mutagen._util import MutagenError                      # for handling mutagen errors
from mutagen.asf import ASF                                 # for handling ASF audio files
from mutagen.asf import ASFUnicodeAttribute                 # for setting ASF Unicode metadata
from mutagen.asf import ASFTags                             # for handling ASF tags
from mutagen.flac import FLAC                               # for handling FLAC audio files
from mutagen.flac import VCFLACDict                         # for handling FLAC dictionaries
from mutagen.id3 import APIC                                # for handling ID3 APIC frames
from mutagen.id3 import ID3                                 # for handling ID3 tags
from mutagen.id3 import ID3TimeStamp                        # for handling ID3 timestamps
from mutagen.id3 import TCON                                # for setting ID3 genre tags
from mutagen.mp3 import MP3                                 # for handling MP3 audio files
from mutagen.mp4 import MP4                                 # for handling MP4 audio files
from mutagen.mp4 import MP4FreeForm                         # for handling MP4 freeform atoms
from mutagen.mp4 import MP4Tags                             # for handling MP4 tags
from pathvalidate.error import ValidationError              # for handling path validation errors

# Local Module Methods
from src.core.logging_config import add_module_handler      # for adding module-specific logging handlers

# Local Module Constants
from src.core.constants import AUDIO_EXTS                   # for audio file extensions
from src.core.constants import AUDIO_FILES                  # for audio file paths
# from src.core.constants import ASF_TYPE                     # for ASF audio file type
# from src.core.constants import FLAC_TYPE                    # for FLAC audio file type
from src.core.constants import FOLDER_ART                   # for folder artwork paths
from src.core.constants import FLAC_EXT                     # for FLAC file extension
from src.core.constants import MP3_EXT                      # for MP3 file extension
# from src.core.constants import MP3_TYPE                     # for MP3 audio file type
# from src.core.constants import MP4_TYPE                     # for MP4 audio file type

# Local Module Errors
from src.core.errors import MetadataTypeError               # for handling metadata type errors
from src.core.errors import MusicProcessingError            # for handling music processing errors
from src.core.errors import PathInfoError                   # for handling path info errors

# Local Module Classes
from src.core.progress import ProgressReporter              # progress reporting interface
from src.core.subprocess_utils import SubprocessUtilities   # for subprocess utility functionality

from src.models.audio_normalize import AudioNormalization   # for audio normalization functionality
from src.models.dir_processing import DirectoryProcessing   # for directory processing functionality

## @var logger
# @brief Logger instance for the module.
# @details Sets the logger name to the current module name.
logger = logging.getLogger(__name__)

## @var basename
# @brief Base name for the logger file handler.
# @details Gets the module file name from the current file path.
basename = os.path.basename(__file__)

add_module_handler(logger, basename)

## @var directory
# @brief Directory processing instance.
# @details Provides directory processing functionality.
directory = DirectoryProcessing()

## @var normalization
# @brief Audio normalization instance.
# @details Provides audio normalization functionality.
normalization = AudioNormalization()

## @var subprocess_utils
# @brief Subprocess utilities instance.
# @details Provides subprocess utility functionality.
subprocess_utils = SubprocessUtilities()

## @var TPOS
# @brief ID3 disc-of-set tag.
# @details Sets TPOS metadata.
TPOS = "TPOS"

## @var TYER
# @brief ID3 release-year tag.
# @details Sets TYER metadata.
TYER = "TYER"

## @var GEN_KEYS
# @brief Generic FFmpeg metadata keys.
# @details Corresponds to metadata displayed by Windows File Explorer.<br>
# @details Serves as reference and is not used by the module.
GEN_KEYS = {
    'album',                # using, must have              ID3v2.3 mapping: TALB
    'album_artist',         # using, must have              ID3v2.3 mapping: TPE2
    'artist',               # using, must have              ID3v2.3 mapping: TPE1
    'comment',              # not interested                ID3v2.4 mapping: COMM   doesn't exist in ID3v2.3
    'compilation',          # not interested                ID3v2.4 mapping: TCMP   doesn't exist in ID3v2.3
    'composer',             # using, nice to have           ID3v2.3 mapping: TCOM
    'copyright',            # using, nice to have           ID3v2.3 mapping: TCOP
    'date',                 # using, must have              ID3v2.4 mapping: TDRC   doesn't exist in ID3v2.3
    'disc',                 # using, must have              ID3v2.3 mapping: TPOS
    'encoder',              # not interested                ID3v2.3 mapping: TSSE
    'encoded_by',           # not interested                ID3v2.3 mapping: TENC
    'genre',                # using, must have              ID3v2.3 mapping: TCON
    'language',             # not interested                ID3v2.3 mapping: TLAN
    'lyrics',               # not interested                ID3v2.3 mapping: USLT
    'originalyear',         # using, date backup            ID3v2.3 mapping: TORY
    'performer',            # not interested                ID3v2.3 mapping: TPE3
    'publisher',            # using, nice to have           ID3v2.3 mapping: TPUB
    'title',                # using, must have              ID3v2.3 mapping: TIT2
    'track'                 # using, must have              ID3v2.3 mapping: TRCK
}

## @var FLAC_KEYS
# @brief Generic FLAC metadata keys.
# @details Maps FLAC keys to Windows-compatible metadata.<br>
# @details Vorbis (flac) keys are always upper case, God only knows why.
FLAC_KEYS = {
    'album': 'ALBUM',
    'album_artist': 'ALBUMARTIST',
    'artist': 'ARTIST',
    'composer': 'COMPOSER',
    'copyright': 'COPYRIGHT',
    'date': 'DATE',
    'disc': 'DISCNUMBER',
    'genre': 'GENRE',
    'originalyear': 'ORIGINALYEAR',
    'publisher': 'PUBLISHER',
    'title': 'TITLE',
    'track': 'TRACKNUMBER',
    'year': 'YEAR'
}

## @var FLAC_TIME_KEYS
# @brief FLAC time keys.
# @details Sets TYER metadata.
FLAC_TIME_KEYS = {
    'DATE',                                                # preferred key
    'YEAR',
    'ORIGINALYEAR'
}

## @var MP3_KEYS
# @brief Generic ID3v2.3 metadata keys.
# @details Maps ID3 keys to Windows-compatible metadata.
MP3_KEYS = {
    'album': 'TALB',
    'album_artist': 'TPE2',
    'artist': 'TPE1',
    'composer': 'TCOM',
    'copyright': 'TCOP',
    'date': 'TYER',
    'disc': 'TPOS',
    'genre': 'TCON',
    'originalyear': 'TORY',                                 # convert to TYER
    'publisher': 'TPUB',
    'title': 'TIT2',
    'track': 'TRCK',
    'year': 'TYER',
    'originaldate': 'TDOR',                                 # ID3v2.4 field to ID3v2.3 TYER
    'release_date': 'TDRC',                                 # ID3v2.4 field convert YYYY portion to ID3v2.3 TYER
    'custom_original_year': 'TXXX=originalyear'             # ID3 user defined original year field convert to ID3v2.3 TYER
}

## @var MP3_TIME_KEYS
# @brief ID3 time keys.
# @details Sets TYER metadata.
MP3_TIME_KEYS = {
    'TYER',                                                 # preferred key
    'TORY',
    'TDRC',
    'TDOR',
    'TXXX=originalyear'
}

## @var M4A_KEYS
# @brief Generic MP4 metadata keys.
# @details Maps MP4 keys to Windows-compatible metadata.
M4A_KEYS = {
    'album': '\xa9alb',
    'album_artist': 'aART',
    'artist': '\xa9ART',
    'composer': '\xa9wrt',
    'copyright': 'cprt',
    'date': '\xa9day',
    'disc': 'disk',
    'genre': '\xa9gen',
    'originalyear': '----:com.apple.iTunes:originalyear',   # using iTunes field, mp4 does not have \xa9ory
    'publisher': '----:com.apple.iTunes:LABEL',             # using iTunes field, mp4 does not have \xa9pub
    'title': '\xa9nam',
    'track': 'trkn'
}

## @var M4A_TIME_KEYS
# @brief MP4 time keys.
# @details Sets TYER metadata.
M4A_TIME_KEYS = {
    '\xa9day',                                              # preferred key
    '----:com.apple.iTunes:originalyear'
}

## @var WMA_KEYS
# @brief Generic ASF metadata keys.
# @details Maps ASF keys to Windows-compatible metadata.
WMA_KEYS = {
    'album': 'WM/AlbumTitle',
    'album_artist': 'WM/AlbumArtist',
    'artist': 'Author',
    'composer': 'WM/Composer',
    'copyright': 'Copyright',
    'date': 'WM/Year',
    'disc': 'WM/PartOfSet',
    'genre': 'WM/Genre',
    'originalyear': 'WM/OriginalReleaseYear',
    'publisher': 'WM/Publisher',
    'title': 'Title',
    'track': 'WM/TrackNumber'
}

## @var WMA_TIME_KEYS
# @brief ASF time keys.
# @details Sets TYER metadata.
WMA_TIME_KEYS = {

    'WM/Year',                                              # preferred key
    'WM/OriginalReleaseYear'
}


class AudioMetadata():
    '''
    @brief Metadata handling class.

    @details Provides methods for handling and updating audio file metadata across different formats.
    '''

    def __init__(self):
        '''
        @brief Initializes the AudioMetadata class.

        @details Initializes an AudioMetadata instance without instance-specific state.

        @param self {AudioMetadata} The instance of the class.
        '''

        pass


    def __read_artist_genres(self, csv_path: str) -> dict[str, str]:
        '''
        @brief Reads artist genre mappings from a CSV file.

        @details Validates the required comma-delimited CSV header, artist names, and alphabetical row order.

        @param self {AudioMetadata} The instance of the class.
        @param csv_path {str} The full path to the artist genre CSV file.
        @return artist_genres {dict[str, str]} Artist directory names mapped to their replacement genres.

        @exception OSError A system related error occurred.
        @exception ValueError Indicates the CSV file does not conform to the required mapping format.
        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        try:
            artist_genres = {}
            previous_artist_name = None

            with open(csv_path, mode="r", encoding="utf-8", newline="") as csv_file:
                reader = csv.DictReader(csv_file)

                if reader.fieldnames != ["artist name", "artist genre"]:
                    logger.error(f"CSV header invalid in file {csv_path}: {reader.fieldnames}", exc_info=True)
                    raise ValueError(f"CSV header invalid in file {csv_path}: {reader.fieldnames}")

                for line_number, row in enumerate(reader, start=2):
                    if len(row) != 2 or None in row:
                        logger.error(f"CSV row {line_number} invalid in file {csv_path}: {row}", exc_info=True)
                        raise ValueError(f"CSV row {line_number} invalid in file {csv_path}: {row}")

                    artist_name = row["artist name"]
                    artist_genre = row["artist genre"]

                    if artist_name is None or not artist_name.strip() or artist_genre is None or not artist_genre.strip():
                        logger.error(f"CSV row {line_number} must contain a non-empty artist name and genre in file {csv_path}", exc_info=True)
                        raise ValueError(f"CSV row {line_number} must contain a non-empty artist name and genre in file {csv_path}")

                    if artist_name in artist_genres:
                        logger.error(f"CSV row {line_number} has duplicate artist name: {artist_name} in file {csv_path}", exc_info=True)
                        raise ValueError(f"CSV row {line_number} has duplicate artist name: {artist_name} in file {csv_path}")

                    if previous_artist_name is not None and artist_name < previous_artist_name:
                        logger.error(f"CSV artist names must be alphabetical; row {line_number} is out of order in file {csv_path}", exc_info=True)
                        raise ValueError(f"CSV artist names must be alphabetical; row {line_number} is out of order in file {csv_path}")

                    artist_genres[artist_name] = artist_genre
                    previous_artist_name = artist_name

            if not artist_genres:
                logger.error(f"CSV file {csv_path} must contain at least one artist genre mapping", exc_info=True)
                raise ValueError(f"CSV file {csv_path} must contain at least one artist genre mapping")

        except OSError as os_error:
            logger.error(f"OSError {(strerror(os_error.errno))} reading artist genre CSV {csv_path}", exc_info=True)
            raise os_error
        except ValueError as v_error:
            raise v_error
        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} reading artist genre CSV: {csv_path}", stack_info=True)
            raise e_error
        else:
            return artist_genres


    def __set_genre(self, file_path: str, artist_genre: str):
        '''
        @brief Replaces an audio file genre tag.

        @details Sets exactly one format-appropriate genre value and saves the file with its existing metadata format.

        @param self {AudioMetadata} The instance of the class.
        @param file_path {str} The full path to the supported audio file.
        @param artist_genre {str} The replacement genre value.

        @exception MetadataTypeError Indicates the loaded file type is not supported.
        @exception MutagenError A custom exception in Mutagen occurred
        @exception OSError A system related error occurred.
        @exception ValueError Indicates the file could not be loaded or tagged.
        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        try:
            audio_file = self.load_any_file(file_path)

            if audio_file.tags is None:
                audio_file.add_tags()

            if audio_file.tags is None:
                logger.error(f"ValueError creating metadata tags for file: {file_path}", exc_info=True)
                raise ValueError(f"ValueError creating metadata tags for file: {file_path}")

            if isinstance(audio_file, FLAC):
                audio_file.tags[FLAC_KEYS["genre"]] = [artist_genre]
                audio_file.save()
            elif isinstance(audio_file, MP3):
                audio_file.tags[MP3_KEYS["genre"]] = TCON(encoding=3, text=[artist_genre])
                audio_file.save(v2_version=3)
            elif isinstance(audio_file, MP4):
                audio_file.tags[M4A_KEYS["genre"]] = [artist_genre]
                audio_file.save()
            elif isinstance(audio_file, ASF):
                audio_file.tags[WMA_KEYS["genre"]] = [ASFUnicodeAttribute(artist_genre)]
                audio_file.save()
            else:
                logger.error(f"Unsupported metadata type for file: {os.path.basename(file_path)}", exc_info=True)
                raise MetadataTypeError(f"MetadataTypeError unsupported metadata type for file: {file_path}")

        except MetadataTypeError as mt_error:
            raise mt_error
        except MutagenError as m_error:
            logger.error(f"MutagenError {m_error} setting {artist_genre} for {file_path}", exc_info=True)
            raise m_error
        except OSError as os_error:
            logger.error(f"OSError {(strerror(os_error.errno))} setting {artist_genre} for {file_path}", exc_info=True)
            raise os_error
        except ValueError as v_error:
            raise v_error
        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} setting file: {file_path} with genre: {artist_genre}", stack_info=True)
            raise e_error


    def __update_id3(self, date_values: set[str], id3_tags: dict) -> dict:
        '''
        @brief Updates tags dictionary with newest year value and a default disc value if needed.

        @details Updates the ID3 tags dictionary with the newest year value from the set of date strings.

        @param self {AudioMetadata} The instance of the class.
        @param date_values ({str}) Set of unique YYYY date strings.
        @param id3_tags {dict} Source ID3 tags.
        @return id3_tags {dict} Updated ID3 tags.

        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        try:
            # want newest date from unique dates found
            if date_values:
                max_date = max(date_values, key=int)
                id3_tags[TYER] = max_date

            if TPOS not in id3_tags:
                id3_tags[TPOS] = "1/1"

        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} updating id3 tags", stack_info=True)
            raise e_error
        else:
            return id3_tags


    def get_ffprobe_tags(self, file_path: str) -> dict:
        '''
        @brief Gets media tags.

        @details Uses ffprobe to get generic tags from any valid audio file.

        @code{.text}
        This cli will only return generic textual audio metadata.
        ffprobe -v -of json -show_entries format_tags file_path

        -v quiet; reduce console clutter
        -of json; output in json format
        -show_entries format_tags; we only care about tags
        file_path; the path to the audio file
        @endcode

        @note ffprobe does not have a native metadata encoding; it only extracts/reports existing tags from the audio file.<br>
        However, ffprobe is metadata encoding agnostic and will map existing keys to return generic keys;<br>
        ffprobe: "album", Mutagen: "TALB" (ID3), '\xa9alb' (MP4), "ALBUM" (FLAC), 'WM/AlbumTitle' (ASF)

        @param self {AudioMetadata} The instance of the class.
        @param file_path {str} The full path to audio file.
        @return media_tags {dict} Media tags from filepath.

        @exception ValueError A function or operation received an argument of correct type but inappropriate value.
        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        try:
            media_tags = None

            command = [
                "ffprobe",
                "-v", "error",
                "-of", "json",
                "-show_entries", "format_tags",
                file_path
            ]
            result = subprocess_utils.subprocess_run(command)
            data = json.loads(result.stdout)

            # extract generic tags from ffprobe output if available
            if "format" in data and "tags" in data["format"]:
                media_tags = data["format"]["tags"]

        except JSONDecodeError as jd_error:
            logger.error("JSONDecodeError decoding JSON output from ffprobe", exc_info=True)
            raise jd_error
        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} getting media tags for file {file_path}", stack_info=True)
            raise e_error
        else:
            return media_tags


    def get_media_info(self, file_path: str) -> dict:
        r'''
        @brief Returns dictionary with media info.

        @details Uses ffprobe to get all media info from any valid audio file.<br>
        This def replaces the native pydub mediainfo function.<br>
        The file_path MUST be for a valid audio file.

        @code{.text}
        This ffprobe cli WILL include 'comment' = 'Cover (front)' if the file has embedded album art in the TAG inner dict.
        This is because show_streams means ffprobe sees the art data as the video stream metadata instead.

        ffprobe -v error -show_format -show_streams file_path
        -v quiet; reduce output clutter
        -show_format; get high level details of media file
        -show_streams; gets all information about each media stream in the input
        file_path; the path to the audio file to be analyzed by ffprobe

        The output format from popen_pipe varies by operating system.
        For Windows, the line endings are `\r\n`, whereas on Linux it is just `\n`.
        in the output, `DISPOSITION:` and `TAG:` are inner dicts.
        Eg:
        [STREAM]`\r\n`key=value`\r\n`...`\r\n`DISPOSITION:key=value`\r\n`...`\r\n`DISPOSITION:key=value`\r\n`[/STREAM]\r\n
        [FORMAT]`\r\n`key=value`\r\n`...`\r\n`TAG:key=value`\r\n`...`\r\n`TAG:key=value`\r\n`[/FORMAT]

        This output requires a complex regex command to parse out data:
        rgx = re.compile(r"(?:(?P<inner_dict>.*?):)?(?P<key>.*?)\=(?P<value>.*?)$")

        r - so don't have to use escaping (`\\`)

        1st RE (Regular Expression) - to get an inner dict
        (?:(?P<inner_dict>.*?):)<br>
        Question mark colon is a non-capturing version of regular parentheses.
        Matches whatever regular expression is inside the parentheses - in this case, the (?P<inner_dict>.*?).
        The substring matched by the group cannot be retrieved after performing a match or referenced later in the pattern.
        [STREAM], [/STREAM], [FORMAT], and [/FORMAT] never match, so they get ignored.

        (?P<inner_dict>.*?):
        inner_dict is symbolic group name, must be a valid python identifier. The line parsing logic will use it.
        Period asterisk question mark means match any char except newline, as few as possible characters will be matched.
        The colon matches the token after a inner_dict name (as in DISPOSITION:)
        DISPOSITION: and TAG: are inner dicts, they get returned.

        2nd RE - get the key
        ?(?P<key>.*?)<br>
        question mark causes the resulting RE to match 0 or 1 repetitions of the preceding RE

        (?P<key>.*?):
        Question mark P <key> where key is the symbolic group name, and another valid python identifier. The line parsing logic will use it.
        Period asterisk question mark means match any char except newline, as few as possible characters will be matched

        3rd RE - get the value
        \=(?P<value>.*?)
        slash equal escapes the equal sign, which is the token used in key/value pairs.
        Value is another valid python identifier. The line parsing logic will use it.
        period asterisk question mark means match any char except newline, as few as possible characters will be matched

        $
        Dollar anchors a match to end of search string
        @endcode

        @param self {AudioMetadata} The instance of the class.
        @param file_path {str} The full path to audio file.
        @return media_info {dict} Media info (codec, duration, size, bitrate...) from filepath.

        @exception re.error An error occurred processing a regular expression with re module.
        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        try:
            media_info = None

            command = [
                "ffprobe",
                "-v", "error",
                "-show_format",
                "-show_streams",
                file_path
            ]

            output = subprocess_utils.popen_pipe(command)

            rgx = re.compile(r"(?:(?P<inner_dict>.*?):)?(?P<key>.*?)\=(?P<value>.*?)$")
            media_info = {}

            # Remove carriage return characters on Windows to normalize line endings
            if sys.platform == 'win32':
                output = output.replace("\r", "")

            # Split the output into lines and process each line individually
            for line in output.split("\n"):
                mobj = rgx.match(line)

                if mobj:
                    # Extract the inner dictionary, key, and value tokens specified in the regex pattern from the regex match object
                    inner_dict, key, value = mobj.groups()

                    if inner_dict:
                        try:
                            media_info[inner_dict]
                        except KeyError:
                            media_info[inner_dict] = {}
                        media_info[inner_dict][key] = value
                    else:
                        media_info[key] = value

        except re.error as re_error:
            logger.error(f"Regex error processing {output}", exc_info=True)
            raise re_error
        except Exception as e_error:
            logger.exception(f"Exception getting media info for file {file_path}")
            raise e_error
        else:
            return media_info


    def get_mutagen_tags(self, file_path: str) -> ASFTags | ID3 | MP4Tags | VCFLACDict | None:
        '''
        @brief Gets tags for any type of audio file.

        @details Any type means metadata tags Mutagen library supports.

        @note Mutagen normalizes legacy TYER date frames to its modern TDRC (ie ID3v2.4) representation when reading them.<br>
        If an audio file metadata is ID3v2.3, and it's raw tag bytes contain a TYER frame without a TRDC frame,<br>
        Mutagen will read the TYER frame and present it through the TDRC interface.<br>
        This ensures consistent date handling across different ID3 versions.<br>
        The audio file's metadata remains IDv2.3, it does not get automatically upgraded to ID3v2.4 version.<br>
        <br>
        In multiple ID3 encodings, Mutagen will prioritizes the newest version ID3v2 tag over all others.<br>
        However, APEv2 tags are ignored when ID3v2 tags are present, or if only APEv2 are present.

        @param self {AudioMetadata} The instance of the class.
        @param file_path {str} The full path to audio file.

        @retval tags {object} Tag object holding audio file tags, or None when the file has no tags.

        @exception ValueError A function or operation received an argument of correct type but inappropriate value.
        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        try:
            tags = None
            audio_file = self.load_any_file(file_path)

            if audio_file is not None:
                tags = audio_file.tags

        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} getting metadata type for file: {file_path}", stack_info=True)
            raise e_error
        else:
            return tags


    def get_metadata_class(self, file_path: str) -> str:
        '''
        @brief Returns the Mutagen library metadata class type of an audio file.

        @details It is responsibility of calling function to verify the metadata type returned by this function is valid for project usage.

        @note This function *infers* the metadata encoding format by returning the Mutagen library *class* type.<br>
        This approach is far less code than explicitly checking the file's internal structure.<br>
        This approach may not fully represent all metadata blocks present in the file.

        @param self {AudioMetadata} The instance of the class.
        @param file_path {str} The full path to audio file.

        @retval metadata_class {str} The type of the audio file class.

        @exception MusicProcessingError A generic music processing error occurred.
        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        try:
            metadata_class = None

            audio_file = self.load_any_file(file_path)

            if audio_file is not None:
                # the built in class name of the filetype returned shows what metadata type
                metadata_class = audio_file.__class__.__name__
            else:
                logger.error(f"ValueError getting metadata class: {file_path} returned None", exc_info=True)
                raise ValueError(f"ValueError getting metadata class: {file_path} returned None")

        except ValueError as v_error:
            raise v_error
        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} getting metadata class for file: {file_path}", stack_info=True)
            raise e_error
        else:
            return metadata_class


    def has_art_tag(self, file_path: str) -> bool:
        '''
        @brief Checks if an audio file has the embedded album art tag.

        @details Checks for the presence of an embedded album art tag in the audio file.<br>
        This function only uses Mutagen for tag extraction.

        @param self {AudioMetadata} The instance of the class.
        @param file_path {str} The full path to audio file.
        @return has_art {boolean} Returns true if art tag is present, false otherwise.

        @exception MusicProcessingError A generic music processing error occurred.
        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        try:
            has_art = False

            file_name, file_ext = os.path.splitext(file_path)
            if file_ext.lower() not in AUDIO_EXTS:
                logger.error(f"MusicProcessingError with file: {file_name} has invalid extension: {file_ext}", exc_info=True)
                raise MusicProcessingError(f"MusicProcessingError with file: {file_name} has invalid extension: {file_ext}")

            #  FLAC files store album art in the 'pictures' attribute of the FLAC object, unlike other formats where it may be stored in tags.
            if file_ext.lower() == FLAC_EXT:
                audio_file = self.load_any_file(file_path)
                has_art = isinstance(audio_file, FLAC) and bool(audio_file.pictures)
            else:
                audio_tags = self.get_mutagen_tags(file_path)
                if audio_tags is not None:
                    if 'APIC:' in audio_tags:
                        has_art = True          # ID3/mp3
                    elif 'covr' in audio_tags:
                        has_art = True          # MP4/m4a
                    elif 'WM/Picture' in audio_tags:
                        has_art = True          # ASF/wma

        except MusicProcessingError as mp_error:
            raise mp_error
        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} checking for album art tag in file {file_path}", stack_info=True)
            raise e_error
        else:
            return has_art


    def load_any_file(self, file_path: str) -> FileType:
        '''
        @brief Loads any valid Mutagen audio file type.

        @details Expects a valid filepath to an acceptable audio file.

        @param self {AudioMetadata} The instance of the class.
        @param file_path {str} The full file path for audio file.

        @retval audio_file {FileType} Mutagen instance for the input audio file type.

        @exception MutagenError A custom exception in Mutagen occurred.
        @exception ValueError A function or operation received an argument of correct type but inappropriate value.
        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        try:
            audio_file = None
            audio_file = mutagen.File(file_path)

            # mutagen did not throw an exception, but didn't load file either, that's a value error scenario
            if audio_file is None:
                logger.error(f"ValueError loading {file_path} returned None", exc_info=True)
                raise ValueError(f"ValueError loading {file_path} returned None")

        except MutagenError as m_error:
            logger.error(f"MutagenError {m_error} loading {file_path}", exc_info=True)
            raise m_error
        except ValueError as v_error:
            raise v_error
        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} loading audio file: {file_path}", stack_info=True)
            raise e_error
        else:
            return audio_file


    def map_asf_tags(self, input_tags: ASFTags) -> dict:
        '''
        @brief Converts wma (ASF) metadata to preferred ID3v2.3 metadata

        @details Converts subset of tags (the ones that Window will display) from wma to id3.

        @note WMA time-related tags are expected to be in the format "YYYY-MM-DD HH:MM:SS" or some partial form (YYYY-MM-DD HH, YYYY, etc.).<br>
        Only the year will be extracted and used.<br>
        Preferred tag is 'WM/Year'.<br>
        Alternative tag is 'WM/OriginalReleaseYear'.<br>
        Only unique dates will be considered when updating the ID3 tags.

        @param self {AudioMetadata} The instance of the class.
        @param input_tags {ASFTags} The wma tags source.
        @return tags {dict} The tags converted from wma tags.

        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        try:
            id3_tags = {}
            date_values = set()

            for metadata_field, wma_value in WMA_KEYS.items():
                wma_tag = input_tags.get(wma_value)

                if wma_tag:
                    mp3_key = MP3_KEYS[metadata_field]
                    metadata_value = input_tags[wma_value][0].value

                    # need to get all possible date years into set, but not add to output dict just yet
                    if isinstance(metadata_value, str) and (wma_value in WMA_TIME_KEYS):
                        # just in case string is "YYYY-MM-DD", and if its "YYYY" only, no harm, no foul
                        date_value = metadata_value[0:4]
                        date_values.add(date_value)
                        continue

                    # most tags are strings except for track num, which is int
                    if isinstance(metadata_value, int):
                        tag_value = metadata_value

                    #  rest of the ASF/WMA metadata I care about is string
                    if isinstance(metadata_value, str):
                        tag_value = metadata_value

                    id3_tags[mp3_key] = tag_value

            id3_tags = self.__update_id3(date_values, id3_tags)

        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} converting wma tags to id3 tags", stack_info=True)
            raise e_error
        else:
            return id3_tags


    def map_flac_tags(self, input_tags: VCFLACDict) -> dict:
        '''
        @brief Converts FLAC metadata to preferred ID3v2.3 metadata

        @details Converts subset of tags (the ones that Window will display) from FLAC.

        @note `'DATE'` is the preferred tag for the date in FLAC files, and it will probably be in the format "YYYY-MM-DD".<br>
        `'YEAR'` and `'ORIGINALYEAR'` are alternative tags for the year in FLAC files, and they will probably be in the format "YYYY".<br>
        Only unique dates will be considered when updating the ID3 tags.

        @param self {AudioMetadata} The instance of the class.
        @param input_tags {VCFLACDict} The FLAC tags source.
        @return id3_tags {dict} The tags converted from FLAC tags.

        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        try:
            id3_tags = {}
            date_values = set()

            for metadata_field, flac_value in FLAC_KEYS.items():
                flac_tag = input_tags.get(flac_value)

                if flac_tag:
                    mp3_key = MP3_KEYS[metadata_field]
                    metadata_value = flac_tag[0]

                    if isinstance(metadata_value, str) and flac_value in FLAC_TIME_KEYS:
                        # just in case string is "YYYY-MM-DD", and if its "YYYY" only, no harm, no foul
                        date_value = metadata_value[0:4]
                        date_values.add(date_value)
                        continue

                    # FLAC/Vorbis metadata is string
                    if isinstance(metadata_value, str):
                        tag_value = metadata_value

                    id3_tags[mp3_key] = tag_value

            id3_tags = self.__update_id3(date_values, id3_tags)

        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} mapping FLAC tags", stack_info=True)
            raise e_error
        else:
            return id3_tags


    def map_mp3_tags(self, input_tags: ID3) -> dict:
        '''
        @brief Converts mp3 metadata to preferred ID3v2.3 metadata

        @details Converts subset of tags (the ones that Window will display) from mp3 to id3.

        @note ID3 tags are the most problematic due to number of tags used to convey date/year information.<br>
        All of them will be in ID3TimeStamp format, which is a restricted restricted form of the ISO 8601 standard;<br>
        time stamps take the form of: YYYY-MM-DD HH:MM:SS or some partial form (YYYY-MM-DD HH, YYYY, etc.).<br>
        Whatever the form, just the year will be extracted.<br>
        The preferred tag is 'TYER', alternative tags are 'TORY', 'TDRC', 'TDOR' or 'TXXX=originalyear'.<br>
        Only unique dates will be considered when updating the ID3 tags.<br>
        <br>
        The set of MP3 metadata keys considered for conversion includes those that are relevant for Windows display and date handling.<br>
        This set is backwards compatible with older MP3 metadata conventions.<br>
        Therefore, ID3v1 tags are mapped properly.

        @param self {AudioMetadata} The instance of the class.
        @param input_tags {ID3} The mp3 tags source.
        @return id3_tags {dict} The tags converted from mp3 tags.

        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        try:
            id3_tags = {}
            date_values = set()

            for metadata_field, mp3_value in MP3_KEYS.items():
                mp3_tag = input_tags.get(mp3_value)

                if mp3_tag:
                    mp3_key = MP3_KEYS[metadata_field]
                    metadata_value = input_tags[mp3_value].text[0]

                    # need to get all possible date years into set, but not add to output dict just yet
                    if isinstance(metadata_value, ID3TimeStamp) and (mp3_value in MP3_TIME_KEYS):
                        # just in case string is "YYYY-MM-DD", and if its "YYYY" only, no harm, no foul
                        date_value = metadata_value.text[0:4]
                        date_values.add(date_value)
                        continue

                    # ID3v2.3 tag metadata values are strings
                    if isinstance(metadata_value, str):
                        tag_value = metadata_value

                    id3_tags[mp3_key] = tag_value

            id3_tags = self.__update_id3(date_values, id3_tags)

        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} converting mp3 tags to id3 tags", stack_info=True)
            raise e_error
        else:
            return id3_tags


    def map_mp4_tags(self, input_tags: MP4Tags) -> dict:
        '''
        @brief Converts m4a (MP4) metadata to preferred ID3v2.3 metadata

        @details Converts subset of tags (the ones that Window will display) from m4a (MP4) files.

        @note `'\\xa9day'` is the preferred tag for the date in m4a (MP4) files, and it will probably be in the format "YYYY-MM-DD".<br>
        '----:com.apple.iTunes:originalyear' is an alternative tag for the year in m4a (MP4) files.<br>
        It requires different handling to extract the year correctly because it is a MP4FreeForm type.<br>
        Only unique dates will be considered when updating the ID3 tags.

        @param self {AudioMetadata} The instance of the class.
        @param input_tags {MP4Tags} The m4a tags source.
        @return id3_tags {dict} The tags converted from m4a (MP4) tags.

        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        try:
            id3_tags = {}
            date_values = set()

            for metadata_field, m4a_value in M4A_KEYS.items():
                m4a_tag = input_tags.get(m4a_value)

                if m4a_tag:
                    mp3_key = MP3_KEYS[metadata_field]
                    metadata_value = input_tags[m4a_value][0]

                    # for '\xa9day', ----:com.apple.iTunes:originalyear requires different handling
                    if isinstance(metadata_value, str) and m4a_value in M4A_TIME_KEYS:
                        # just in case string is "YYYY-MM-DD", and if its "YYYY" only, no harm, no foul
                        date_value = metadata_value[0:4]
                        date_values.add(date_value)
                        continue

                    # m4a doesn't have a "native" original year field like "\xa9ory",
                    # relies on the iTunes field ----:com.apple.iTunes:originalyear,
                    # so need additional step to decode from MP4FreeForm
                    if isinstance(metadata_value, MP4FreeForm) and m4a_value in M4A_TIME_KEYS:
                        decode_value = input_tags[m4a_value][0].decode()
                        # just in case string is "YYYY-MM-DD", and if its "YYYY" only, no harm, no foul
                        date_value = decode_value[0:4]
                        date_values.add(date_value)
                        continue

                    # m4a tag metadata values are usually strings, except for track and disc numbers which are tuples of ints
                    if isinstance(metadata_value, tuple) and m4a_value == "trkn":
                        track_num = input_tags[m4a_value][0][0]
                        total_tracks = input_tags[m4a_value][0][1]
                        tag_value = f"{track_num}/{total_tracks}"

                    if isinstance(metadata_value, tuple) and m4a_value == "disk":
                        disc_num = input_tags[m4a_value][0][0]
                        total_discs = input_tags[m4a_value][0][1]
                        tag_value = f"{disc_num}/{total_discs}"

                    # m4a supposedly has native publisher "\xa9pub", but not seen in my collection
                    # I do have iTunes "----:com.apple.iTunes:LABEL" field
                    if isinstance(metadata_value, MP4FreeForm) and m4a_value == "----:com.apple.iTunes:LABEL":
                        tag_value = input_tags[m4a_value][0].decode()

                    # rest of m4a/mp4 metadata I care about is string
                    if isinstance(metadata_value, str):
                        tag_value = metadata_value

                    id3_tags[mp3_key] = tag_value

            id3_tags = self.__update_id3(date_values, id3_tags)

        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} converting m4a tags", stack_info=True)
            raise e_error
        else:
            return id3_tags


    def convert_file(self, file_path: str, target: str = None, show_spinner: bool = True, progress: ProgressReporter | None = None):
        '''
        @brief Converts an acceptable audio file to mp3 audio file, using ffmpeg directly.

        @details Converts flac, m4a, mp3 & wma files to mp3 files with ID3v2.3 tags, including cover art.<br>
        Metadata is read and mapped to the ID3v2.3 tags, then appended to the conversion command line.<br>
        The final ffmpeg conversion command line is executed to produce the mp3 file with the desired metadata.<br>
        Once the mp3 file has been created, the co-located cover art is added via Mutagen.<br>
        Calling function MUST supply path to an existing valid audio file with valid metadata.<br>
        The supplied audio file MUST have co-located Folder.jpg album art.

        @code{.text}
        Initial ffmpeg command line converts audio files to mp3 format, wipes out existing metadata, enforces ID3v2.3 tags, and preserves bit rate.
        ffmpeg -hide_banner -i file_path -vn -map_metadata -1 -codec:a libmp3lame -id3v2_version 3 -b:a 128198

        -hide_banner; reduce output clutter
        -i file_path; the path to the audio file
        -vn -map_metadata -1; -vn drops video stream and -map_metadata -1 drops all text metadata
        -codec:a libmp3lame; sets audio codec for mp3
        -id3v2_version 3; known bug, MUST specify id3v2 version, else will get ID3v2.4
        -b:a 128198; ffmpeg will downgrade bitrate if you don't set it

        The initial ffmpeg command line is expanded twice.
        First expansion adds the preferred metadata once it has been mapped from original audio file to ID3v2.3 tags.

        Second expansion adds the export file path.

        Cover art is added directly via Mutagen MP3 module - it's easier with Mutagen than ffmpeg.
        @endcode

        @param self {AudioMetadata} The instance of the class.
        @param file_path {str} The path for audio file to be converted.
        @param target {str} The optional target directory for exported files.
        @param show_spinner {bool} Show spinner flag.
        @param progress {ProgressReporter | None} Optional progress reporter.

        @exception MetadataTypeError Indicates a non-standard metadata type was encountered.
        @exception MusicProcessingError A generic music processing error occurred.
        @exception PathInfoError Indicates directory_processing.path_info function returned None.
        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        data = []
        txt_filename = inspect.currentframe().f_code.co_name

        try:
            # get export path for converted files, will return None for an invalid audio extension
            export_path = directory.path_info(file_path, target)

            if export_path is None:
                logger.exception(f"PathInfoError with file {file_path} returned None", stack_info=True)
                raise PathInfoError(f"PathInfoError with file {file_path} returned None")
            else:
                directory.make_dir(os.path.dirname(export_path))

            input_path_parent = os.path.dirname(file_path)
            cover = os.path.join(input_path_parent, FOLDER_ART)

            if not os.path.exists(cover):
                raise MusicProcessingError(f"album directory {input_path_parent} does not contain a {FOLDER_ART} file.")

            # export format is always mp3
            export_format = MP3_EXT.removeprefix(".")

            input_format = os.path.splitext(file_path)[1].lower()[1:]
            input_path_stem = os.path.splitext(os.path.basename(file_path))[0]
            data.append(f"Beginning conversion on {input_path_stem} from {input_format} to {export_format}")
            data.append(f"Source directory path: {input_path_parent}")

            # determine the metadata class and input tags for the audio file so they can be mapped correctly for export
            metadata_class = self.get_metadata_class(file_path)
            input_tags = self.get_mutagen_tags(file_path)

            if input_tags and metadata_class in AUDIO_FILES:
                mapper_method_name = f"map_{metadata_class.lower()}_tags"
                mapper = getattr(self, mapper_method_name)
                tags = mapper(input_tags)
            else:
                tags = None

            # get the input file info - want bitrate so can preserve the quality in exported file
            media_info = self.get_media_info(file_path)
            bitrate = media_info['bit_rate']

            command = [
                "ffmpeg",
                "-hide_banner",
                "-i", file_path,
                "-vn", "-map_metadata", "-1",
                "-codec:a", "libmp3lame",
                "-id3v2_version", "3",
                "-b:a", str(bitrate)
            ]

            # cycle through tags dictionary and add metadata directly to command string
            if tags is not None:
                if not isinstance(tags, dict):
                    logger.exception("Tags must be a dictionary.", stack_info=True)
                    raise MusicProcessingError("Tags must be a dictionary.")
                else:
                    for key, value in tags.items():
                        command.extend(['-metadata', '{0}={1}'.format(key, value)])

            # specify the output with overwrite flag, always want clean output
            command.extend([export_path, '-y'])

            progress_reporter = None
            if show_spinner:
                progress_reporter = progress

            success_msg = subprocess_utils.spinner_popen_pipe(export_path, command, progress_reporter)
            if success_msg is not None:
                data.append(success_msg)

            # Add album art
            mp3_file = MP3(export_path, ID3=ID3, v2_version=3)
            # encoding & type = 3 specifies UTF-8 & front cover
            with open(cover, "rb") as album_art_file:
                mp3_file.tags.add(
                    APIC(
                        encoding=3,
                        mime="image/jpeg",
                        type=3,
                        desc="Cover",
                        data=album_art_file.read()
                    )
                )

            # have to specify ID3v2 version to avoid defaults to v2.4
            # which are not compatible with Windows display
            mp3_file.save(v2_version=3)

            directory.create_txt(txt_filename, data, None, None)

        except MetadataTypeError as mt_error:
            raise mt_error
        except MusicProcessingError as mp_error:
            raise mp_error
        except PathInfoError as pi_error:
            raise pi_error
        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} converting {file_path} to {export_path}", stack_info=True)
            raise e_error


    def convert_walk(
        self,
        start_path: str,
        file_pattern: str,
        target: str = None,
        show_spinner: bool = True,
        progress: ProgressReporter | None = None
    ):
        '''
        @brief Converts all audio files found in specified path to mp3 format.

        @details Calling functions MUST verify valid start path.<br>
        If file pattern not specified, processes all valid audio files.<br>
        Otherwise must be a valid audio file extension like '.mp3', '.m4a', '.wma', or '.flac'.

        @param self {AudioMetadata} The instance of the class.
        @param start_path {str} The starting path that contains all the music files.<br>
        The starting path can be the top level directory (tld), an artist folder (fld), or an album folder (sld).
        @param file_pattern {str} Optional, the audio file pattern we want to transform.
        @param target {str} Optional, the target directory for exported files. Defaults to None.
        @param show_spinner {bool} Optional, whether to display a spinner during conversion. Defaults to True.
        @param progress {ProgressReporter | None} Optional progress reporter.

        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        input_file_ext = None

        try:
            # calling function is NOT responsible for pattern validity
            if file_pattern and file_pattern not in AUDIO_EXTS:
                logger.warning(f"Pattern {file_pattern} is not for a valid audio file")
                return

            input_path = Path(start_path)

            # @todo glob possibility here?
            for dir_path, _, file_names in os.walk(input_path):
                for file in file_names:
                    _, input_file_ext = os.path.splitext(file)

                    # file is not flac, mp3, m4a, or wma, so carry on to next file
                    if input_file_ext.lower() not in AUDIO_EXTS:
                        continue
                    elif file_pattern:
                        if not fnmatch.fnmatch(input_file_ext.lower(), file_pattern.lower()):
                            continue

                    input_file_path = os.path.join(dir_path, file)
                    self.convert_file(input_file_path, target, show_spinner, progress)

        except Exception as e_error:
            if file_pattern:
                exc_msg = f"Exception {type(e_error).__name__} walking {start_path} to convert {file_pattern} audio files to mp3"
            else:
                exc_msg = f"Exception {type(e_error).__name__} walking {start_path} to convert audio files to mp3"

            logger.exception(exc_msg, stack_info=True)
            raise e_error


    def get_media_info_walk(self, start_path: str, file_pattern: str):
        '''
        @brief Gets media info (codec, duration, size, bitrate...) for audio files and saves to file.

        @details Wrapper function for `get_media_info` to walk through the directory tree and get media information for audio files.<br>
        The collected information is stored in a list and can be saved to a file.

        @param self {AudioMetadata} The instance of the class.
        @param start_path {str} The starting path that contains all the music files.<br>
        The starting path can be the top level directory (tld), an artist folder (fld), but not an album folder (sld).
        @param file_pattern {str} The audio file pattern we want to get tags from.

        @exception ValueError A function or operation received an argument of correct type but inappropriate value.
        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        data = []
        txt_filename = inspect.currentframe().f_code.co_name

        try:
            # @todo glob possibility here?
            for dir_path, _, file_names in os.walk(start_path):
                # the tld Music does contain files, but not audio files
                if dir_path == start_path:
                    continue

                for file in file_names:
                    input_file, input_file_ext = os.path.splitext(file)

                    # file is not mp3, m4a, or wma, so carry on to next file
                    if input_file_ext.lower() not in AUDIO_EXTS:
                        continue
                    elif file_pattern:
                        if not fnmatch.fnmatch(input_file_ext.lower(), file_pattern.lower()):
                            continue

                    input_file_path = os.path.join(dir_path, file)

                    media_info = self.get_media_info(input_file_path)
                    if media_info:
                        file_msg = f"\n{input_file_path} has {len(media_info)} keys"
                        data.append(file_msg)
                        for key, value in media_info.items():
                            if isinstance(value, dict):
                                continue
                            else:
                                data.append(f"key: {key}, value: {value}")
                    else:
                        logger.error(f"ValueError getting info for audio file: {input_file_path} returned None", exc_info=True)
                        raise ValueError(f"ValueError getting info for audio file: {input_file_path} returned None")

            directory.create_txt(txt_filename, data, None, None)

        except ValueError as v_error:
            raise v_error
        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} getting media info for file {input_file_path}")
            raise e_error


    def get_tags_walk(self, file_path: str, file_pattern: str):
        '''
        @brief Gets tags for audio files and saves to file.

        @details File walk will skip any non-audio files like playlists, jpgs, etc. non-audio ext input will never have a pattern match.<br>
        The lowest allowable directory in `file_path` is an artist directory.<br>

        @param self {AudioMetadata} The instance of the class.
        @param file_path {str} The starting path that contains all the music files.<br>
        The starting path can be the top level directory (tld), an artist folder (fld), but not an album folder (sld).
        @param file_pattern {str} Optional, the audio file pattern we want to get tags from.

        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        data = []
        txt_filename = inspect.currentframe().f_code.co_name

        try:
            input_tags = None
            # @todo glob possibility here?
            for dir_path, _, file_names in os.walk(file_path):
                # the tld Music does contain files, but not audio files
                if dir_path == file_path:
                    continue

                for file in file_names:
                    input_file, input_file_ext = os.path.splitext(file)

                    # we don't touch non-audio files like jpg's
                    if input_file_ext.lower() not in AUDIO_EXTS:
                        continue

                    if file_pattern and not fnmatch.fnmatch(input_file_ext.lower(), file_pattern.lower()):
                        continue
                    else:
                        tag_file_path = os.path.join(dir_path, file)

                        metadata_class = self.get_metadata_class(tag_file_path)
                        if metadata_class in AUDIO_FILES:
                            input_tags = self.get_mutagen_tags(tag_file_path)

                        if input_tags:
                            data.append(f"\n{tag_file_path} has {len(input_tags)} {metadata_class} tags")

                            tag_items = input_tags.items()
                            for key, value in tag_items:
                                data.append(f"{key}: {value}")
                        else:
                            data.append(f"\n{tag_file_path} has no metadata")

            directory.create_txt(txt_filename, data, None, None)

        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} getting tags for file {file_path}", stack_info=True)
            raise e_error


    def normalize_filename(self, file_path: str):
        '''
        @brief Normalizes the filename of a single audio file based on its metadata.

        @details The function determines the file type and calls the appropriate normalization function.

        @note The metadata is sanitized for constructing the filename, but the album_artist & title tags do NOT get corrected.<br>
        That's a different business rule.

        @param self {AudioMetadata} The instance of the class.
        @param file_path {str} The path to the audio file to be have it's filename normalized.<br>
        The input file must be a valid audio file with a supported extension.

        @exception MetadataTypeError Indicates a non-standard metadata type or missing metadata was encountered.
        @exception MusicProcessingError Indicates attempting to process audio file with invalid extension.
        @exception OSError A system related error occurred.
        @exception ValidationError Indicates an error occurred while sanitizing the filename based on metadata.
        @exception ValueError Indicates an error loading metadata from the audio file.
        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        data = []
        csv_filename = inspect.currentframe().f_code.co_name

        try:
            _, input_file_ext = os.path.splitext(file_path)

            file_ext = input_file_ext.lower()
            if file_ext not in AUDIO_EXTS:
                logger.error(f"MusicProcessingError with file: {file_path} has invalid extension: {input_file_ext}", exc_info=True)
                raise MusicProcessingError(f"MusicProcessingError with file: {file_path} has invalid extension: {input_file_ext}")

            file_media_tags = self.get_ffprobe_tags(file_path)
            if file_media_tags is None:
                logger.error(f"ValueError loading metadata from {file_path}", exc_info=True)
                raise ValueError(f"ValueError loading metadata from {file_path}")
            else:
                # FLAC tags which are natively upper case get mapped by ffprobe to lower case,
                # except for album artist and track, which remain lower case
                # therefore we check both lower and upper case keys for album_artist and title
                album_artist = file_media_tags.get('album_artist') or file_media_tags.get('ALBUM_ARTIST')
                title = file_media_tags.get('title') or file_media_tags.get('TITLE')

            if album_artist is None or not album_artist:
                logger.error(f"MetadataTypeError with file: {file_path} missing album artist metadata", exc_info=True)
                raise MetadataTypeError(f"MetadataTypeError with file: {file_path} missing album artist metadata")

            if title is None or not title:
                logger.error(f"MetadataTypeError with file: {file_path} missing title metadata", exc_info=True)
                raise MetadataTypeError(f"MetadataTypeError with file: {file_path} missing title metadata")

            # "album_artist - title" is acceptable
            file_stem = os.path.splitext(os.path.basename(file_path))[0]
            if re.fullmatch(rf"{re.escape(album_artist)}\s*-\s*{re.escape(title)}", file_stem):
                return

            normalized_name = f"{album_artist}-{title}{file_ext}"
            sanitized_name = pathvalidate.sanitize_filename(
                normalized_name,
                replacement_text="",
                platform="Windows",
                validate_after_sanitize=True,
            )

            # the new name is sanitized, but album_artist & title tags do NOT get corrected; that's a different business rule
            if normalized_name != sanitized_name:
                logger.warning(f"Filename sanitized: '{normalized_name}' -> '{sanitized_name}' for file {file_path}")

            sanitized_path = os.path.join(os.path.dirname(file_path), sanitized_name)

            if os.path.exists(sanitized_path):
                logger.warning(f"File already exists: {sanitized_path}")
                return
            else:
                os.rename(file_path, sanitized_path)

            data.append([file_path, album_artist, title, sanitized_path])
            header_row = ["original file path", "album artist", "title", "normalized file path"]
            directory.create_csv(csv_filename, data, None, None, header_row, 0)

        except MetadataTypeError as mt_error:
            raise mt_error
        except MusicProcessingError as mp_error:
            raise mp_error
        except OSError as os_error:
            logger.error(f"OSError {(strerror(os_error.errno))} renaming file {file_path} to {sanitized_path}", exc_info=True)
            raise os_error
        except ValidationError as valid_error:
            logger.exception(f"ValidationError sanitizing artist album {album_artist} and/or title {title} for file: {file_path}", stack_info=True)
            raise valid_error
        except ValueError as val_error:
            raise val_error
        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} normalizing filename: {file_path}", stack_info=True)
            raise e_error


    def normalize_filename_walk(self, start_path: str):
        '''
        @brief Walks through a directory and calls appropriate functions to rename audio files.

        @details Calling function MUST supply a valid path to a directory.<br>
        The function will recursively walk through the directory and rename files of only the supported audio file types.

        @param self {AudioMetadata} The instance of the class.
        @param start_path {str} The starting path that contains all the music files.<br>
        The starting path can be the top level directory (tld), an artist folder (fld), or an album folder (sld).

        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        input_file_ext = None

        try:
            input_path = Path(start_path)

            # need to go down to audio files, and we don't care about artist folder names
            # @todo glob possibility here?
            for dir_path, _, file_names in os.walk(input_path):
                for file in file_names:
                    _, input_file_ext = os.path.splitext(file)

                    # only care about accepted audio file types
                    if input_file_ext.lower() not in AUDIO_EXTS:
                        continue

                    file_path = os.path.join(dir_path, file)

                    self.normalize_filename(file_path)

        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} normalizing filenames from: {start_path}", stack_info=True)
            raise e_error


    def create_album_dirs(self, start_path: str, progress: ProgressReporter | None = None):
        r'''
        @brief Creates second level (sld) album sub-directories in first level (fld) artist directories.

        @details Creates the album sub directory for the artist from album metadata if needed.<br>
        Calling functions MUST verify valid start path. Audio files will be moved into their respective album directories.<br>

        @note Using the Windows invalid character set because it is more restrictive (therefore OS universal).<br>
        The characters `\`, `:`, `*`, `?`, `"`, `<`, `>`, `|` will be replaced by `-`.<br>
        Refer to https://pathvalidate.readthedocs.io/en/latest/pages/reference/function.html#pathvalidate.sanitize_filename<br>
        <br>
        A csv report named after the function (`create_album_dirs`) will be created in csv folder.<br>
        It will contain all audio file paths, album metadata values and sanitized album directory names.

        @param self {AudioMetadata} The instance of the class.
        @param start_path {str} The top level directory that contains all the music files.<br>
        The start path must be a valid top-level directory containing artist folders, and only a tld.
        @param progress {ProgressReporter | None} Optional progress reporter.

        @exception ValidationError A pathlib module validation error occurred.
        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        data = []
        csv_filename = inspect.currentframe().f_code.co_name
        header_row = ["audio file path", "album metadata", "sanitized album directory"]

        progress_started = False

        try:
            # get the artist dirs under tld
            tld_content = os.listdir(start_path)
            len_tld_content = len(tld_content)

            if progress is not None:
                progress.start(len_tld_content, f"Processing {start_path} content")
                progress_started = True

            # top level directory consists of artist directories, playlist files and couple other sundry files
            for tld_item in tld_content:
                # Count every top-level entry to keep the total aligned with the report.
                tld_item_path = os.path.join(start_path, tld_item)
                if os.path.isfile(tld_item_path):
                    if progress is not None:
                        progress.advance(1)
                    continue

                # since we skip tld items that are files, now we need to check tld items that are directories
                artist_content = os.listdir(tld_item_path)
                if os.path.isdir(tld_item_path) and not artist_content:
                    if progress is not None:
                        progress.advance(1)
                    continue

                # now we can look at what's in the current artist 1st level directory
                for artist_item in artist_content:

                    # we don't care about existing album 2nd level dirs
                    artist_item_path = os.path.join(tld_item_path, artist_item)
                    if os.path.isdir(artist_item_path):
                        continue

                    # if we find an audio file, we need a album sub-directory for it
                    # as artist dirs are supposed to only contain album sub dirs
                    if os.path.isfile(artist_item_path):
                        _, file_ext = os.path.splitext(artist_item)

                    # audio files are supposed to be in an album sub dir
                    if file_ext.lower() in AUDIO_EXTS:
                        audio_file = artist_item_path
                        # using ffprobe function cause it is audio file type agnostic and returns generic keys, even though it is slower
                        file_media_tags = self.get_ffprobe_tags(audio_file)
                    else:
                        # we found a non audio file
                        continue

                    # Returns False if file_media_tags is missing/empty
                    album_exists = bool(file_media_tags) and any(k.lower() == "album" for k in file_media_tags)
                    if album_exists:
                        value_album = None
                        # looking for exact word match for "album" key, handles album or ALBUM etc
                        for key, value in file_media_tags.items():
                            if key.lower() == "album":
                                value_album = value
                                # need the actual key for logging
                                key_album = key
                                break

                        # replace any slashes, they would wreak havoc by creating nested dirs
                        album = value_album.replace("/", "-")

                        # sanitize because the metadata might have characters invalid for directory names
                        sanitized_album_name = pathvalidate.sanitize_filepath(album, replacement_text="-", platform="Windows",
                                                                              validate_after_sanitize=True)

                        data.append([audio_file, file_media_tags[key_album], sanitized_album_name])

                        # make the album sub directory is REQUIRED before moving the audio file
                        album_path = os.path.join(tld_item_path, sanitized_album_name)
                        directory.make_dir(album_path)

                        # now transfer the audio file to new album directory
                        file_path = os.path.basename(audio_file)
                        destination_path = os.path.join(album_path, file_path)
                        shutil.move(audio_file, destination_path)

                    else:
                        logger.info(f"{audio_file} is missing album metadata")
                        continue

                if progress is not None:
                    progress.advance(1)

            directory.create_csv(csv_filename, data, None, None, header_row, 0)

        except RuntimeError as exc_error:
            logger.exception(f"RuntimeError moving {file_path} to {destination_path}", exc_info=True)
            raise exc_error
        except ValidationError as v_error:
            logger.exception(f"ValidationError sanitizing album metadata {album}", stack_info=True)
            raise v_error
        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} creating sub-dirs for {start_path}", stack_info=True)
            raise e_error
        finally:
            if progress_started:
                progress.finish()


    # def rename_album_directories(self, start_path: str):
    #     r'''
    #     @brief Renames second level (sld) album directories in first level (fld) artist directories.

    #     @details Renames the album sub directory for the artist from album metadata.<br>
    #     Calling functions MUST verify valid start path.

    #     @note Using the Windows invalid character set because it is more restrictive (therefore OS universal).<br>
    #     The characters `\`, `:`, `*`, `?`, `"`, `<`, `>`, `|` will be replaced by `-`.<br>
    #     Refer to https://pathvalidate.readthedocs.io/en/latest/pages/reference/function.html#pathvalidate.sanitize_filename<br>

    #     @param self {AudioMetadata} The instance of the class.
    #     @param start_path {str} The top-level directory containing artist folders.<br>
    #     The start path must be a valid top-level directory containing artist folders, and only a tld.

    #     @exception ValidationError Raised when the start path is invalid or does not meet the required criteria.
    #     @exception Exception A common baseclass exception to handle unforeseen errors.
    #     '''

    #     try:
    #         for artist_name in os.listdir(start_path):
    #             artist_path = os.path.join(start_path, artist_name)

    #             if not os.path.isdir(artist_path):
    #                 continue

    #             for album_dir_name in os.listdir(artist_path):
    #                 album_path = os.path.join(artist_path, album_dir_name)

    #                 if not os.path.isdir(album_path):
    #                     continue

    #                 value_album = None
    #                 for song_file in os.listdir(album_path):
    #                     song_path = os.path.join(album_path, song_file)
    #                     _, file_ext = os.path.splitext(song_file)

    #                     if not os.path.isfile(song_path) or file_ext.lower() not in AUDIO_EXTS:
    #                         continue

    #                     file_media_tags = self.get_ffprobe_tags(song_path)
    #                     if not file_media_tags:
    #                         continue

    #                     for key, value in file_media_tags.items():
    #                         if key.lower() == "album" and value:
    #                             value_album = value
    #                             break

    #                     if value_album:
    #                         break

    #                 # @todo maybe write to a report for missing album metadata
    #                 if not value_album:
    #                     logger.info(f"{album_path} is missing album metadata")
    #                     continue

    #                 album = str(value_album).replace("/", "-")
    #                 sanitized_album_name = pathvalidate.sanitize_filepath(
    #                     album, replacement_text="-", platform="Windows", validate_after_sanitize=True)

    #                 if album_dir_name == sanitized_album_name:
    #                     continue

    #                 destination_path = os.path.join(artist_path, sanitized_album_name)
    #                 original_destination_path = destination_path
    #                 counter = 1
    #                 while os.path.exists(destination_path):
    #                     destination_path = f"{original_destination_path} ({counter})"
    #                     counter += 1

    #                 # @todo write to a report for renamed album directories
    #                 os.rename(album_path, destination_path)
    #                 logger.info(f"Renamed {album_path} to {destination_path}")

    #     except ValidationError as v_error:
    #         logger.exception(f"ValidationError sanitizing album metadata {album}", stack_info=True)
    #         raise v_error
    #     except Exception as e_error:
    #         logger.exception(f"Exception {type(e_error).__name__} renaming album directories for {start_path}", stack_info=True)
    #         raise e_error


    def rename_album_directories(self, start_path: str):
        r'''
        @brief Renames second level (sld) album directories in first level (fld) artist directories.

        @details Renames the album sub directory for the artist from album metadata.<br>
        Calling functions MUST verify valid start path.

        @note Using the Windows invalid character set because it is more restrictive (therefore OS universal).<br>
        The characters `\`, `:`, `*`, `?`, `"`, `<`, `>`, `|` will be replaced by `-`.<br>
        Refer to https://pathvalidate.readthedocs.io/en/latest/pages/reference/function.html#pathvalidate.sanitize_filename<br>

        @param self {AudioMetadata} The instance of the class.
        @param start_path {str} The top-level directory containing artist folders.<br>
        The start path must be a valid top-level directory containing fld and sld folders with song files, and only a tld.

        @exception OSError Raised when there is an issue accessing the file system, such as permission errors or missing directories.
        @exception ValidationError Raised when the start path is invalid or does not meet the required criteria.
        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        try:
            # keep track of processed albums to avoid reprocessing and prevent name collisions
            processed_albums = set()

            # glob */*/* ignores any files that are not in proper tld/fld/sld order
            # ie an playlist file (which must always be in tld only) is ignored
            # so is an audio file in a artist folder instead of being in an album folder
            tld_path = Path(start_path)
            for song_path in tld_path.glob("*/*/*"):
                if not os.path.isfile(song_path):
                    continue

                _, file_ext = os.path.splitext(song_path)
                if file_ext.lower() not in AUDIO_EXTS:
                    continue

                # glob */*/* guarantees we have tld/fld/sld/file parts
                parts = str(song_path).split(os.sep)
                artist_folder = parts[-3]
                album_folder = parts[-2]
                artist_path = os.path.join(start_path, artist_folder)
                album_path = os.path.join(start_path, artist_folder, album_folder)

                # skip if artist & album combination has already been processed
                album_key = (artist_path, album_folder)
                if album_key in processed_albums:
                    continue
                else:
                    processed_albums.add(album_key)

                # get agnostic media tags for the song file
                file_media_tags = self.get_ffprobe_tags(song_path)
                if not file_media_tags:
                    # @todo write to a report file instead?
                    logger.warning(f"{song_path} is missing metadata")
                    continue

                # try to find album value, accounting for ffprobe returns uppercase on flac files only
                if "ALBUM" in file_media_tags and file_media_tags["ALBUM"]:
                    value_album = file_media_tags["ALBUM"]
                elif "album" in file_media_tags and file_media_tags["album"]:
                    value_album = file_media_tags["album"]
                else:
                    # @todo write to a report file instead?
                    logger.warning(f"{song_path} is missing album metadata")
                    continue

                album = str(value_album).replace("/", "-")
                sanitized_album_name = pathvalidate.sanitize_filepath(
                    album, replacement_text="-", platform="Windows", validate_after_sanitize=True)

                if album_folder == sanitized_album_name:
                    processed_albums.add(album_key)
                    continue

                # append a counter when we have a naming collision on an existing album folder that wasn't created by this process run
                destination_path = os.path.join(artist_path, sanitized_album_name)
                original_destination_path = destination_path
                counter = 1
                while os.path.exists(destination_path):
                    destination_path = f"{original_destination_path} ({counter})"
                    counter += 1

                os.rename(album_path, destination_path)
                # @todo write to a report file instead?
                logger.info(f"Renamed {album_path} to {destination_path}")
                processed_albums.add(album_key)

        except OSError as os_error:
            logger.exception(f"OSError renaming {album_path} to {destination_path}", stack_info=True)
            raise os_error
        except ValidationError as v_error:
            logger.exception(f"ValidationError sanitizing album metadata {album}", stack_info=True)
            raise v_error
        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} renaming album directories for {start_path}", stack_info=True)
            raise e_error


    def update_genres(self, start_path: str, csv_path: str):
        '''
        @brief Updates supported audio genre metadata using artist directory mappings from a CSV file.

        @details Matches immediate artist directories exactly, updates their supported descendant audio files, and reports skipped or failed files.

        @note The start path should be the top level directory containing artist directories. Eg; C:/Music<br>
        C:/Music will contain the artist directories. Eg; C:/Music/ArtistNameA, C:/Music/ArtistNameB<br>
        <br>
        The csv file will contain artist names and their corresponding genres.<br>
        The csv file header MUST be "artist name,artist genre".<br>
        The artist names must be sorted alphabetically in the CSV file.<br>
        Each artist directory name should match the artist name in the CSV file exactly.<br>
        The artist directory will be relative to the top level directory specified in start_path.<br>
        <br>
        The artist genre will be applied to all supported audio files within the corresponding artist directory.<br>
        There can only be 1 genre per artist in the CSV file, but the genre can be multiple words separated a space.<br>
        The genre will be applied to all supported audio files within the corresponding artist directory.<br>
        CSV Example:<br>
        artist name,artist genre<br>
        ArtistNameA,Rock<br>
        ArtistName B,Jazz<br>
        Artist Name C,Progressive Rock<br>
        <br>
        If an artist directory does not have a corresponding entry in the CSV file, it will be listed under skipped artists.<br>
        A text report of updated files and skipped artists will be written to the generated result directory after processing.

        @param self {AudioMetadata} The instance of the class.
        @param start_path {str} The top level directory containing artist directories.
        The start path must be a valid top-level directory containing artist folders, and only a tld.
        @param csv_path {str} The full path to the artist genre CSV file.

        @exception ValueError Indicates the supplied directory or CSV file is invalid.
        @exception OSError A system related error occurred.
        @exception Exception A common baseclass exception to handle unforeseen errors.
        '''

        data = []
        txt_filename = inspect.currentframe().f_code.co_name

        try:
            if not os.path.isdir(start_path):
                logger.error(f"Top-level directory not found: {start_path}")
                raise ValueError(f"Top-level directory not found: {start_path}")

            if not os.path.isfile(csv_path):
                logger.error(f"Artist genre CSV file not found: {csv_path}")
                raise ValueError(f"Artist genre CSV file not found: {csv_path}")

            artist_genres = self.__read_artist_genres(csv_path)
            results = {
                "updated_files": [],
                "skipped_artists": []
            }
            artist_directories = sorted(
                (entry for entry in os.scandir(start_path) if entry.is_dir()), key=lambda entry: entry.name
            )

            for artist_directory in artist_directories:
                artist_name = artist_directory.name
                artist_genre = artist_genres.get(artist_name)

                if artist_genre is None:
                    logger.warning(f"Skipping artist directory without CSV genre mapping: {artist_name}")
                    results["skipped_artists"].append(artist_name)
                    continue

                for dir_path, _, file_names in os.walk(artist_directory.path):
                    for file_name in file_names:
                        file_path = os.path.join(dir_path, file_name)
                        _, file_extension = os.path.splitext(file_name)

                        if file_extension.lower() not in AUDIO_EXTS:
                            continue

                        self.__set_genre(file_path, artist_genre)
                        results["updated_files"].append(file_path)

            data = [
                f"Updated files ({len(results['updated_files'])}):",
                *sorted(results["updated_files"]),
                f"Skipped artists ({len(results['skipped_artists'])}):",
                *sorted(results["skipped_artists"])
            ]

            directory.create_txt(txt_filename, data, None, None)

        except OSError as os_error:
            logger.error(f"Exception {type(os_error).__name__} updating genres from CSV", exc_info=True)
            raise os_error
        except ValueError as v_error:
            raise v_error
        except Exception as e_error:
            logger.exception(f"Exception {type(e_error).__name__} updating songs in {start_path} with genres from CSV {csv_path}", stack_info=True)
            raise e_error
