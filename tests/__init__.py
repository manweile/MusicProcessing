'''
@package tests
@file tests/__init__.py
@author Gerald Manweiler

@brief Package for MusicProcessing test fixtures.

@details Exposes shared fixture paths and metadata constants for project test modules.

@note The audio file path constants are coupled to the exact folder & file names of the test fixtures.<br>
Changes to the fixtures require updates to the path constants to maintain test integrity.<br>
Song constants format:<br>
<TEST_<EXT>_<ARTIST>[_<SONG>]<br>
<EXT> is the audio file extension.<br>
<ARTIST> is the artist name, use single unique name.<br>
<SONG> is optional, used when there are multiple songs in final folder, use single unique name.

@version 1.0.0
@date 2024-06-05

@copyright @showdate "%Y" GWN Software. All rights reserved.
'''

# Standard Modules
import os                                                   # for operating-system path operations

# Local Module Methods
# @todo is this even needed here?
from src.core.logging_config import bootstrap_logging       # for test logging startup

# Local Module Constants
from src.core.constants import MUSIC_TLD                    # for the test music top level directory

# @todo is this even needed here?
bootstrap_logging()                                         # Configure package logging before test modules import application modules

## @var TESTS_PATH
# @brief Test-fixture directory path.
# @details Provides a shared path without hard-coded test directory values elsewhere in the codebase.
TESTS_PATH = os.path.dirname(os.path.abspath(__file__))

## @var TEST_CLI_HELP_BASELINE
# @brief CLI help baseline file path.
# @details Provides the shared expected CLI help output for test modules.
TEST_CLI_HELP_BASELINE = os.path.join(TESTS_PATH, "cli help baseline.txt")

## @var TESTS_TLD
# @brief Test music top level directory path.
# @details Provides the root directory for audio test fixtures.
TESTS_TLD = os.path.join(TESTS_PATH, MUSIC_TLD)

## @var TEST_M3U
# @brief Test M3U playlist path.
# @details Provides an input playlist fixture for audio playlist tests.
TEST_M3U = os.path.join(TESTS_TLD, "test.m3u")

## @var TEST_TEMP_ROOT
# @brief Temporary root directory for tests.
# @details Provides a shared temporary directory for test modules to use.
TEST_TEMP_ROOT = "MusicProcessing--"

## @var TEST_TEMP_PREPPED
# @brief Temporary prepped directory for tests.
# @details Provides a shared temporary directory for prepped source files in test modules.
TEST_TEMP_PREPPED = "Prepped"

# @todo mvc-refactoring will eventually remove generated_files
## @var TEST_TEMP_GENERATED
# @brief Temporary generated directory for tests.
# @details Provides a shared temporary directory for generated output files in test modules.
TEST_TEMP_GENERATED = "generated_files"

## @var TEST_TEMP_CONVERTED
# @brief Temporary converted directory for tests.
# @details Provides a shared temporary directory for converted output files in test modules.
TEST_TEMP_CONVERTED = "Converted"

## @var TEST_TEMP_LEVELED
# @brief Temporary leveled directory for tests.
# @details Provides a shared temporary directory for leveled output files in test modules.
TEST_TEMP_LEVELED = "Leveled"

## @var TEST_FLAC_MYLES
# @brief Path to Alannah Myles FLAC file for tests.
# @details Use this when needing a FLAC file with embedded album art for audio art tests.
TEST_FLAC_MYLES = os.path.join(TESTS_TLD, "Alannah Myles", "A-Lan-Nah", "Alannah Myles-Do You Really Wanna Know Me.flac")

## @var TEST_FLAC_CREAM_POLITICIAN
# @brief Path to Cream Politician FLAC file for tests.
# @details Use this when needing a FLAC file with embedded album art for audio art tests.
TEST_FLAC_CREAM_POLITICIAN = os.path.join(TESTS_TLD, "Cream", "Goodbye", "02. Politician.flac")

## @var TEST_FLAC_CREAM_BADGE
# @brief Path to Cream Badge FLAC file for audio metadata tests.
# @details This FLAC has a co-located Folder.jpg file.
TEST_FLAC_CREAM_BADGE = os.path.join(TESTS_TLD, "Cream", "Goodbye", "Cream-Badge.flac")

# @todo check if actually used, rewrite code so not needed and remove
## @var TEST_FLAC_CREAM_ALBUM_ARTIST
# @brief Album artist metadata in the Cream FLAC fixture.
# @details Provides the expected album artist for metadata assertions.
TEST_FLAC_CREAM_ALBUM_ARTIST = "Cream"

# @todo check if actually used, rewrite code so not needed and remove
## @var TEST_FLAC_CREAM_TITLE
# @brief Title metadata in the Cream FLAC fixture.
# @details Provides the expected title for metadata assertions.
TEST_FLAC_CREAM_TITLE = "Politician (Live)"

# @todo check if actually used, rewrite code so not needed and remove
## @var TEST_FLAC_CREAM_INVALID_TITLE
# @brief Title metadata containing a Windows-invalid filename character.
# @details Provides an invalid filename value for directory-name sanitization tests.
TEST_FLAC_CREAM_INVALID_TITLE = "Politician (Live?)"

## @var TEST_M4A_ADELE
# @brief Path to Adele M4A audio file for tests.
# @details Use this when needing a m4a audio file for audio art tests.
# @details This m4a has a MP4 covr album art tag.
TEST_M4A_ADELE = os.path.join(TESTS_TLD, "Adele", "Skyfall", "01.m4a")

## @var TEST_M4A_DAVIS
# @brief Path to Joshua Davis M4A audio file for tests.
# @details Use this when needing a m4a audio file for audio art tests.
# @details Use this when needing a valid audio file for directory processing tests.
# @details This m4a has a MP4 covr album art tag.
TEST_M4A_DAVIS = os.path.join(TESTS_TLD, "Joshua Davis", "The Voice Performance", "Joshua Davis-The Workingman's Hymn.m4a")

# @todo check if actually used, rewrite code so not needed and remove
## @var TEST_M4A_DAVIS_ALBUM_ARTIST
# @brief Album artist metadata in the Joshua Davis M4A fixture.
# @details Provides the expected album artist for metadata assertions.
TEST_M4A_DAVIS_ALBUM_ARTIST = "Joshua Davis"

# @todo check if actually used, rewrite code so not needed and remove
## @var TEST_M4A_DAVIS_TITLE
# @brief Title metadata in the Joshua Davis M4A fixture.
# @details Provides the expected title for metadata assertions.
TEST_M4A_DAVIS_TITLE = "The Workingman’s Hymn"

## @var TEST_M4A_EAGLES
# @brief Path to The Eagles M4A audio file for tests.
# @details Use this when needing a m4a audio file for audio metadata tests.
# @details This mp3 has a co-located Folder.jpg file.
TEST_M4A_EAGLES = os.path.join(TESTS_TLD, "The Eagles", "Desperado", "The Eagles-Desperado.m4a")

# @todo check if actually used, rewrite code so not needed and remove
## @var TEST_M4A_EAGLES_ALBUM_ARTIST
# @brief Album artist metadata in the Eagles M4A fixture.
# @details Provides the expected album artist for metadata assertions.
TEST_M4A_EAGLES_ALBUM_ARTIST = "The Eagles"

# @todo check if actually used, rewrite code so not needed and remove
## @var TEST_M4A_EAGLES_TITLE
# @brief Title metadata in the Eagles M4A fixture.
# @details Provides the expected title for metadata assertions.
TEST_M4A_EAGLES_TITLE = "Desperado"

## @var TEST_MP3_10CC
# @brief Path to 10cc MP3 audio file for tests.
# @details Use this when needing a mp3 audio file for audio metadata tests.
TEST_MP3_10CC = os.path.join(TESTS_TLD, "10cc", "10cc", "04 - Donna.mp3")

# @todo check if actually used, rewrite code so not needed and remove
## @var TEST_MP3_10CC_ALBUM_ARTIST
# @brief Album artist metadata in the 10cc MP3 fixture.
# @details Provides the expected album artist for metadata assertions.
TEST_MP3_10CC_ALBUM_ARTIST = "10cc"

# @todo check if actually used, rewrite code so not needed and remove
## @var TEST_MP3_10CC_TITLE
# @brief Title metadata in the 10cc MP3 fixture.
# @details Provides the expected title for metadata assertions.
TEST_MP3_10CC_TITLE = "Donna"

## @var TEST_MP3_ABBA
# @brief Path to Abba MP3 audio file for tests.
# @details Use this when needing a mp3 audio file for audio art tests.
# @details Use this when needing a mp3 audio file for audio metadata tests.
# @details Use this when needing a mp3 audio file for audio normalization tests.
# @details This mp3 has a co-located Folder.jpg file.
TEST_MP3_ABBA = os.path.join(TESTS_TLD, "Abba", "Waterloo", "ABBA-Waterloo.mp3")

## @var TEST_MP3_BSG
# @brief Path to BSG Gayatri Mantra Theme Song MP3 audio file for tests.
# @details Use this when needing a mp3 audio file for audio art tests.
TEST_MP3_BSG = os.path.join(TESTS_TLD, "Bear McCreary", "Battlestar Galactica", "Bear McCreary - BSG Gayatri Mantra Theme Song.mp3")

## @var TEST_MP3_COLLINS
# @brief Path to Collins MP3 audio file for tests.
# @details Use this when needing a mp3 audio file for audio art tests.
TEST_MP3_COLLINS = os.path.join(TESTS_TLD, "Albert Collins", "Best Of The Blues, Vol. 1", "Albert Collins - Trash Talkin'.mp3")

## @var TEST_MP3_CREAM
# @brief Path to Cream MP3 audio file for tests.
# @details Use this when needing a mp3 audio file for audio art tests.
TEST_MP3_CREAM = os.path.join(TESTS_TLD, "Cream", "Goodbye", "Cream-I'm So Glad.mp3")

## @var TEST_MP3_CRUSH
# @brief Path to Crush MP3 audio file for tests.
# @details Use this when needing a mp3 audio file for audio art tests.
# @details Use this when needing a mp3 audio file for audio metadata tests.
# @details Use this when needing a mp3 audio file for audio normalization tests.
# @details This mp3 has a video stream and an ID3 APIC album art tag.
TEST_MP3_CRUSH = os.path.join(TESTS_TLD, "Crush", "Here", "Crush-Live.mp3")

## @var TEST_MP3_DAUGHTRY
# @brief Path to Daughtry MP3 file for tests.
# @details Use this when needing an MP3 for audio art tests.
TEST_MP3_DAUGHTRY = os.path.join(TESTS_TLD, "Daughtry", "Leave This Town", "Daughtry-No Surprise.mp3")

## @var TEST_MP3_DIAMOND_RIO
# @brief Path to Diamond Rio MP3 file for audio utility tests.
# @details Use this when needing an MP3 with no headroom for clip-check tests.
TEST_MP3_DIAMOND_RIO = os.path.join(TESTS_TLD, "Diamond Rio", "Diamond Rio-Lyin' Eyes.mp3")

## @var TEST_MP3_LENNOX
# @brief Path to Annie Lennox MP3 file for audio utility tests.
# @details Use this when needing an MP3 already at target peak for clip-check tests.
TEST_MP3_LENNOX = os.path.join(TESTS_TLD, "The Lord of the Rings", "The Return of the King", "Annie Lennox - Into the West.mp3")

# @todo change the apostrophe and verify check will work
## @var TEST_MP3_GENESIS
# @brief Path to mp3 audio file for tests.
# @details Use this when needing a mp3 audio file for audio metadata tests.
TEST_MP3_GENESIS = os.path.join(TESTS_TLD, "Genesis", "In Too Deep - I'd Rather Be You", "Genesis-In Too Deep.mp3")

## @var TEST_MP3_NO_ART
# @brief Path to mp3 audio file for tests.
# @details Use this when needing a mp3 audio file with no metadata co-located art for audio art tests.
# @details Use this when needing a mp3 audio file with no metadata for audio metadata tests.
TEST_MP3_NO_ART = os.path.join(TESTS_TLD, "Crush", "Here", "No_art_Crush-Live.mp3")

## @var TEST_MP3_NO_AUDIO
# @brief Path to mp3 audio file with no audio content for tests.
# @details Use this when needing a mp3 audio file with invalid content for audio metadata tests.
TEST_MP3_NO_AUDIO = os.path.join(TESTS_TLD, "NoAudio", "Here", "No_audio_Crush-Live.mp3")

## @var TEST_MP3_NO_METADATA
# @brief Path to mp3 audio file for tests.
# @details Use this when needing a mp3 audio file with no metadata for audio metadata tests.
TEST_MP3_NO_METADATA = os.path.join(TESTS_TLD, "NoMetadata", "Here", "No_tag_Crush-Live.mp3")

## @var TEST_MP3_SHORE
# @brief Path to mp3 audio file for tests.
# @details Use this when needing a mp3 audio file for audio normalization tests.
TEST_MP3_SHORE = os.path.join(TESTS_TLD, "The Lord of the Rings", "The Two Towers", "Howard Shore-The Taming Of Smeagol.mp3")

## @var TEST_MP3_X
# @brief Path to mp3 audio file for tests.
# @details Use this when needing a mp3 audio file for audio normalization tests.
TEST_MP3_X = os.path.join(TESTS_TLD, "X Ambassadors", "VHS", "X Ambassadors-Renegades.mp3")

## @var TEST_WAV_BOSTON
# @brief Path to wav audio file for tests.
# @details Use this when needing a wav audio file for audio metadata tests.
TEST_WAV_BOSTON = os.path.join(TESTS_TLD, "Boston", "Third Stage", "Boston-A New World.wav")

## @var TEST_WAV_NONE
# @brief Path to non-extant audio file for tests.
# @details Use this when needing a nonextant audio file for audio metadata tests.
# @details Use this when needing a nonextant audio file for subprocess utilities tests.
TEST_WAV_NONE = os.path.join(TESTS_TLD, "No Artist", "No Album", "No Artist-No file.wav")

## @var TEST_WMA_CCR
# @brief Path to wma audio file for tests.
# @details Use this when needing a wma audio file for audio metadata tests.
# @details This wma has a co-located Folder.jpg file.
TEST_WMA_CCR = os.path.join(TESTS_TLD, "Creedence Clearwater Revival", "Chronicle, Vol. 1", "Creedence Clearwater Revival-Fortunate Son.wma")

## @var TEST_WMA_HOLIDAY
# @brief Path to wma audio file for tests.
# @details Use this when needing a wma audio file for audio art tests.
# @details This does not have a video stream and and does have a WM/Picture album art tag.
TEST_WMA_HOLIDAY = os.path.join(TESTS_TLD, "Billie Holiday", "Georgia On My Mind", "Billie Holiday-Georgia On My Mind.wma")

## @var TEST_WMA_JOHN
# @brief Path to wma audio file for tests.
# @details Use this when needing a wma audio file for audio art tests.
# @details This wma has a video stream and a WM/Picture album art tag.
TEST_WMA_JOHN = os.path.join(TESTS_TLD, "Elton John", "Goodbye Yellow Brick Road", "Elton John-Saturday Night's Alright for Fighting.wma")

# @todo check if actually used, rewrite code so not needed and remove
## @var TEST_WMA_JOHN_ALBUM_ARTIST
# @brief Album artist metadata in the Elton John WMA fixture.
# @details Provides the expected album artist for metadata assertions.
TEST_WMA_JOHN_ALBUM_ARTIST = "Elton John"

# @todo check if actually used, rewrite code so not needed and remove
## @var TEST_WMA_JOHN_TITLE
# @brief Title metadata in the Elton John WMA fixture.
# @details Provides the expected title for metadata assertions.
TEST_WMA_JOHN_TITLE = "Saturday Night’s Alright (for Fighting)"

## @var TEST_WMA_STYX
# @brief Path to wma audio file for tests.
# @details Use this when needing a wma audio file for audio art tests.
# @details This wma has a video stream and a WM/Picture album art tag.
TEST_WMA_STYX = os.path.join(TESTS_TLD, "Styx", "Greatest Hits", "Lorelei-Styx.wma")

## @var __all__
# @brief Exposes test fixtures for importing by test modules.
# @details In modules needing the constant, add `from tests import <CONSTANT_NAME>`.
__all__ = [
    "TEST_CLI_HELP_BASELINE",
    "TEST_FLAC_CREAM_ALBUM_ARTIST",
    "TEST_FLAC_CREAM_BADGE",
    "TEST_FLAC_CREAM_INVALID_TITLE",
    "TEST_FLAC_CREAM_POLITICIAN",
    "TEST_FLAC_CREAM_TITLE",
    "TEST_FLAC_MYLES",
    "TEST_M4A_ADELE",
    "TEST_M4A_DAVIS",
    "TEST_M4A_DAVIS_ALBUM_ARTIST",
    "TEST_M4A_DAVIS_TITLE",
    "TEST_M4A_EAGLES",
    "TEST_M4A_EAGLES_ALBUM_ARTIST",
    "TEST_M4A_EAGLES_TITLE",
    "TEST_MP3_10CC",
    "TEST_MP3_10CC_ALBUM_ARTIST",
    "TEST_MP3_10CC_TITLE",
    "TEST_MP3_ABBA",
    "TEST_MP3_BSG",
    "TEST_MP3_COLLINS",
    "TEST_MP3_CREAM",
    "TEST_MP3_CRUSH",
    "TEST_MP3_DAUGHTRY",
    "TEST_MP3_DIAMOND_RIO",
    "TEST_MP3_GENESIS",
    "TEST_MP3_LENNOX",
    "TEST_MP3_NO_ART",
    "TEST_MP3_NO_AUDIO",
    "TEST_MP3_NO_METADATA",
    "TEST_MP3_SHORE",
    "TEST_MP3_X",
    "TEST_WAV_BOSTON",
    "TEST_WAV_NONE",
    "TEST_WMA_CCR",
    "TEST_WMA_HOLIDAY",
    "TEST_WMA_JOHN",
    "TEST_WMA_JOHN_ALBUM_ARTIST",
    "TEST_WMA_JOHN_TITLE",
    "TEST_WMA_STYX",
    "TEST_M3U",
    "TESTS_PATH",
    "TESTS_TLD",
    "TEST_TEMP_ROOT",
    "TEST_TEMP_PREPPED",
    "TEST_TEMP_GENERATED",
    "TEST_TEMP_CONVERTED",
    "TEST_TEMP_LEVELED"
]
