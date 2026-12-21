'''
@package tests.support
@file tests/support.py
@author Gerald Manweiler

@brief Defines shared test support functions.

@details Provides utilities used by multiple test modules.

@version 1.0.0
@date 2026-10-21

@copyright @showdate "%Y" GWN Software. All rights reserved.
'''

# Standard Modules
import inspect                                              # for test method discovery
import os                                                   # for file and directory operations
import shutil                                               # for high-level file operations
from pathlib import Path                                    # for filesystem path manipulations

# Third-Party Modules
import wx                                                   # for wxPython GUI components

# Local Module Constants
from src.core.constants import FOLDER_ART                   # directory containing folder art images

from tests import TESTS_TLD                                 # for test music fixture paths

# Local Module Classes
from src.core.progress import ProgressReporter              # progress reporting interface


class FakeProgress(ProgressReporter):
    '''
    @brief Records progress calls for tests.

    @details Captures operation starts, advances, and finishes without displaying progress.
    '''


    def __init__(self, elapsed_time: float = 0.0):
        '''
        @brief Initializes the fake progress reporter.

        @details Initializes empty call records and the elapsed time returned by finish().

        @param self {FakeProgress} The progress reporter.
        @param elapsed_time {float} The elapsed time finish() returns.
        '''

        # Initialize call records for advances, starts, and finish calls.
        self.advances: list[int] = []
        self.elapsed_time = elapsed_time
        self.finish_calls = 0
        self.starts: list[tuple[int | None, str]] = []


    def advance(self, step: int):
        '''
        @brief Records a progress advance.

        @details Appends the completed step count to the call record.

        @param self {FakeProgress} The progress reporter.
        @param step {int} The number of completed steps.
        '''

        self.advances.append(step)


    def finish(self) -> float:
        '''
        @brief Records completion and returns the configured elapsed time.

        @details Increments the finish-call count.

        @param self {FakeProgress} The progress reporter.

        @retval {float} The configured elapsed time in seconds.
        '''

        # Record the finish call and return the configured elapsed time.
        self.finish_calls += 1
        return self.elapsed_time


    def start(self, total: int | None, description: str):
        '''
        @brief Records the start of a progress operation.

        @details Appends the total and description to the call record.

        @param self {FakeProgress} The progress reporter.
        @param total {int | None} The total number of progress steps, or None for indeterminate progress.
        @param description {str} A description of the operation.
        '''

        # Record the start call with the total and description.
        self.starts.append((total, description))


## @name Test Suite Execution Helpers
# @{
def copy_all_fixtures(fixtures: list[str], target: str):
    '''
    @brief Copies a test fixture and its co-located folder art to the specified temporary directory.

    @details Ensures that the fixture is available in the isolated test environment.<br>
    Folder structure creation is level agnostic, replicating the relative path from the test root directory.

    @note The fixture root is assumed to be TESTS_TLD; therefore all fixture paths must reside under this directory.<br>
    Function is coupled to temporary folder structures established in setUp method of the test class that calls function.<br>
    Fixtures must have co-located folder art; which assumed to have the standard folder art filename defined by FOLDER_ART.

    @param fixtures {[str]} Path to the fixture files residing under test top-level directory.
    @param target {str} Path to the target directory where fixtures should be copied.
    '''

    for fixture in fixtures:
        # determine the relative path of the audio file with respect to the test root directory
        relative_file_path = os.path.relpath(fixture, TESTS_TLD)

        # don't need the filename, just the all the folder parts
        parts = relative_file_path.split(os.sep)[:-1]

        # create the target folders structure from the parts and copy audio with all metadata to it
        target_path = os.path.join(target, *parts)
        os.makedirs(target_path, exist_ok=True)
        target_file = os.path.join(target_path, os.path.basename(fixture))
        shutil.copy2(fixture, target_file)

        # copy the folder art into the target directory
        audio_cover = os.path.join(os.path.dirname(fixture), FOLDER_ART)
        shutil.copy2(audio_cover, os.path.join(target_path, FOLDER_ART))


def copy_fixtures(fixtures: list[str], target: str):
    '''
    @brief Copies a test fixture to the specified temporary directory.

    @details Ensures that the fixtures are available in the isolated test environment.<br>
    Folder structure creation is level agnostic, replicating the relative path from the test root directory.

    @note The fixture root is assumed to be TESTS_TLD; therefore all fixture paths must reside under this directory.<br>
    Function is coupled to temporary folder structures established in setUp method of the test class that calls function.

    @param fixtures {[str]} Path to the fixture files residing under test top-level directory.
    @param target {str} Path to the target directory where fixtures should be copied.
    '''

    for fixture in fixtures:
        # determine the relative path of the audio file with respect to the test root directory
        relative_file_path = os.path.relpath(fixture, TESTS_TLD)

        # don't need the filename, just the all the folder parts
        parts = relative_file_path.split(os.sep)[:-1]

        # create the target folders structure from the parts and copy audio with all metadata to it
        target_path = os.path.join(target, *parts)
        os.makedirs(target_path, exist_ok=True)
        target_file = os.path.join(target_path, os.path.basename(fixture))
        shutil.copy2(fixture, target_file)


def copy_fixtures_to_artists(fixtures: list[str], target: str):
    '''
    @brief Copies test fixtures to artist directories in the target location.

    @details Ensures that the fixture is available in the isolated test environment.<br>
    Folder structure is limited to the artist (fld) level; album subdirectories are not considered.

    @note Test fixtures must have an artist (fld) folder level.<br>
    The fixture root is assumed to be TESTS_TLD; therefore all fixture paths must reside under this directory.<br>
    Function is coupled to temporary folder structures established in setUp method of the test class that calls function.

    @param fixtures {[str]} Path to the fixture files residing under test top-level directory.
    @param target {str} Path to the target directory where artist folders should be created.
    '''

    for fixture in fixtures:
        # determine the relative path of the audio file with respect to the test root directory
        relative_file_path = os.path.relpath(fixture, TESTS_TLD)

        # split out folder levels
        path_parts = relative_file_path.split(os.sep)

        # only want the artist (fld) level for the target directory
        artist = path_parts[0]
        target_path = os.path.join(target, artist)

        # now make the target directory if it doesn't exist and copy files
        os.makedirs(target_path, exist_ok=True)
        target_file = os.path.join(target_path, os.path.basename(fixture))
        shutil.copy2(fixture, target_file)


def copy_fixtures_with_sets(fixtures: list[str], target: str) -> tuple[set[Path], set[Path]]:
    '''
    @brief Copies test fixtures to the target directory while tracking expected files and directories.

    @details Ensures that the fixture is available in the isolated test environment.<br>
    Folder structure is limited to the artist (fld) level; album subdirectories are optional.

    @note Test fixtures must have an artist (fld) folder level.<br>
    The fixture root is assumed to be TESTS_TLD; therefore all fixture paths must reside under this directory.<br>
    Function is coupled to temporary folder structures established in setUp method of the test class that calls function.

    @param fixtures {[str]} Path to the fixture files residing under test top-level directory.
    @param target {str} Path to the target directory where artist folders should be created.

    @retval tuple[set[Path], set[Path]] Expected files and directories relative to the target directory.
    '''

    # populate the converted source directory with the source files and track expected files and directories paths
    expected_files = set()
    expected_dirs = set()

    for fixture in fixtures:
        # determine the relative path of the source file with respect to the test root directory
        relative_file_path = os.path.relpath(fixture, TESTS_TLD)
        # track the expected files
        expected_files.add(Path(relative_file_path))

        # split out folder levels
        path_parts = relative_file_path.split(os.sep)

        # only one audio test fixture without an artist (fld) level, and it's not relevant here
        # so will ALWAYS have artist (fld) level; no point to have guard on parts length
        artist = path_parts[0]
        expected_dirs.add(Path(artist))

        # album (sld) is optional; still need proper target directory structure
        if len(path_parts) == 3:
            album = path_parts[1]
            expected_dirs.add(Path(os.path.join(artist, album)))
            target_dir = os.path.join(target, artist, album)
        elif len(path_parts) == 2:
            target_dir = os.path.join(target, artist)

        # now make the target directory if it doesn't exist
        os.makedirs(target_dir, exist_ok=True)
        shutil.copy2(fixture, os.path.join(target_dir, os.path.basename(fixture)))

    return expected_files, expected_dirs


def get_method_names(cls) -> list[str]:
    '''
    @brief Get names of test methods defined by a class.

    @details Filters class methods to names that begin with the test prefix.

    @param cls {type} Class containing test methods.

    @retval method_names {list[str]} Names of test methods defined by the class.
    '''

    method_names = []

    # Iterate over all members of the class and collect test method names.
    for name, obj in inspect.getmembers(cls):
        if inspect.isfunction(obj) or inspect.ismethod(obj):
            if name.startswith('test_'):
                method_names.append(name)

    return method_names


def get_wx_app():
    '''
    @brief Retrieves the shared wx.App instance.

    @details Returns the existing wx.App instance if available, otherwise creates a new one.<br>
    Ensures that only one wx.App instance exists throughout the tests, preventing segmentation faults in CI runs.

    @retval {wx.App} The shared wx.App instance.
    '''

    app = wx.App.Get()

    if app is None:
        app = wx.App(False)

    return app
## @}
