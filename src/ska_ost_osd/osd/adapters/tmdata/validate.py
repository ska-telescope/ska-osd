"""Validate the tmdata files against the OSD storage models.

Each file in the tmdata directory is read into its storage model, then
serialised and read back, which must give the same model. Every problem is
reported, and the command exits with status 1 if there are any. Mid's and
Low's files must be present; another telescope's, such as an ITF's, are
validated only if its directory is.

Usage: ``osd-validate-tmdata [TMDATA_DIR]``, where ``TMDATA_DIR`` defaults to
the ``tmdata`` directory where the command is run.
"""

import argparse
import json
import sys
from pathlib import Path

from pydantic import BaseModel, ValidationError

from ska_ost_osd.osd.adapters.tmdata.models import (
    CycleFile,
    LowArrayAssemblyFile,
    LowBasicCapabilitiesFile,
    LowDefaultsFile,
    LowPolicyFile,
    MidArrayAssemblyFile,
    MidBasicCapabilitiesFile,
    MidDefaultsFile,
    MidPolicyFile,
    SubarrayTemplateLibraryFile,
)
from ska_ost_osd.osd.common.constant import (
    LOW_TELESCOPES,
    OBSERVING_CYCLES_TMDATA_DIR,
    TELESCOPE_FILES,
    Telescope,
)

TMDATA_DIR = Path("tmdata")
# The telescopes the tmdata must have. Tmdata without another telescope, such
# as an ITF, is valid, so the data can add it after the release that supports it
COMPULSORY_TELESCOPES = (Telescope.SKA_MID, Telescope.SKA_LOW)


def telescopes_to_validate(tmdata_dir: Path) -> list[Telescope]:
    """The telescopes to validate: Mid and Low, and each other telescope whose
    directory is in the tmdata.

    :param tmdata_dir: the tmdata directory.
    :return: the telescopes to validate.
    """
    return [
        telescope
        for telescope in Telescope
        if telescope in COMPULSORY_TELESCOPES
        or (tmdata_dir / TELESCOPE_FILES[telescope].directory).is_dir()
    ]


def get_file_models(tmdata_dir: Path) -> dict[str, type[BaseModel]]:
    """Map each file to validate to its storage model: the current files, not
    the legacy ones kept for older releases.

    :param tmdata_dir: the tmdata directory.
    :return: the storage model of each file, keyed by its path relative to
        ``tmdata_dir``.
    """
    telescopes = telescopes_to_validate(tmdata_dir)
    directory_models = {
        directory: model
        for telescope in telescopes
        for directory, model in _directory_models(telescope).items()
    } | {OBSERVING_CYCLES_TMDATA_DIR: CycleFile}
    return {
        path: model
        for telescope in telescopes
        for path, model in _file_models(telescope).items()
    } | {
        path.relative_to(tmdata_dir).as_posix(): model
        for directory, model in directory_models.items()
        for path in sorted((tmdata_dir / directory).glob("*.json"))
    }


def required_directories(tmdata_dir: Path) -> list[str]:
    """The directories that must hold at least one file: without them, every
    query of the telescope or cycles fails.

    :param tmdata_dir: the tmdata directory.
    :return: each validated telescope's array assemblies directory, and the
        cycles directory.
    """
    return [
        TELESCOPE_FILES[telescope].array_assemblies
        for telescope in telescopes_to_validate(tmdata_dir)
    ] + [OBSERVING_CYCLES_TMDATA_DIR]


def _file_models(telescope: Telescope) -> dict[str, type[BaseModel]]:
    """The storage model of each of a telescope's files."""
    files = TELESCOPE_FILES[telescope]
    if telescope in LOW_TELESCOPES:
        return {
            files.basic_capabilities: LowBasicCapabilitiesFile,
            files.defaults: LowDefaultsFile,
        }
    return {
        files.basic_capabilities: MidBasicCapabilitiesFile,
        files.defaults: MidDefaultsFile,
    }


def _directory_models(telescope: Telescope) -> dict[str, type[BaseModel]]:
    """The storage model of every file in each of a telescope's directories."""
    files = TELESCOPE_FILES[telescope]
    if telescope in LOW_TELESCOPES:
        return {
            files.array_assemblies: LowArrayAssemblyFile,
            files.policies: LowPolicyFile,
            files.subarray_templates: SubarrayTemplateLibraryFile,
        }
    return {
        files.array_assemblies: MidArrayAssemblyFile,
        files.policies: MidPolicyFile,
        files.subarray_templates: SubarrayTemplateLibraryFile,
    }


def validate_file(path: Path, model: type[BaseModel]) -> list[str]:
    """Validate one file, and that it reads back the same once serialised.

    :param path: the file to validate.
    :param model: the storage model of the file.
    :return: the problems found, empty if the file is valid.
    """
    try:
        with open(path, encoding="utf-8") as json_file:
            data = json.load(json_file)
    except FileNotFoundError:
        return ["file not found"]
    except json.JSONDecodeError as error:
        return [f"invalid JSON: {error}"]

    try:
        instance = model.model_validate(data)
    except ValidationError as error:
        return describe(error)
    except Exception as error:
        return [f"could not be validated: {type(error).__name__}: {error}"]

    try:
        read_back = model.model_validate_json(instance.model_dump_json(by_alias=True))
    except ValidationError as error:
        return [f"once serialised, {problem}" for problem in describe(error)]
    if read_back != instance:
        return ["once serialised, it reads back as a different model"]
    return []


def validate_tmdata(tmdata_dir: Path) -> list[str]:
    """Validate every tmdata file that has a storage model.

    :param tmdata_dir: the tmdata directory.
    :return: the problems found, each prefixed by its file, empty if the
        tmdata is valid.
    """
    file_models = get_file_models(tmdata_dir)
    problems = [
        f"{directory}: no files found"
        for directory in required_directories(tmdata_dir)
        if not any(name.startswith(f"{directory}/") for name in file_models)
    ]
    for name, model in file_models.items():
        problems.extend(
            f"{name}: {problem}" for problem in validate_file(tmdata_dir / name, model)
        )
    return problems


def describe(error: ValidationError) -> list[str]:
    """Describe each error of a validation, prefixed by its location.

    :param error: the validation error.
    :return: one description per error.
    """
    descriptions = []
    for detail in error.errors():
        location = ".".join(str(part) for part in detail["loc"])
        descriptions.append(
            f"{location}: {detail['msg']}" if location else detail["msg"]
        )
    return descriptions


def main(argv: list[str] | None = None) -> int:
    """Validate the tmdata directory given on the command line.

    :param argv: the command's arguments, or ``None`` for those it was run
        with.
    :return: the exit status, 1 if any problem was found.
    """
    parser = argparse.ArgumentParser(
        prog="osd-validate-tmdata",
        description="Validate the tmdata files against the OSD storage models.",
    )
    parser.add_argument(
        "tmdata_dir",
        nargs="?",
        type=Path,
        default=TMDATA_DIR,
        help="the tmdata directory (default: tmdata)",
    )
    tmdata_dir = parser.parse_args(argv).tmdata_dir
    if not tmdata_dir.is_dir():
        print(f"no tmdata directory at {tmdata_dir.resolve()}", file=sys.stderr)
        return 1

    problems = validate_tmdata(tmdata_dir)
    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        print(f"{len(problems)} problem(s) in the tmdata", file=sys.stderr)
        return 1

    print(f"{len(get_file_models(tmdata_dir))} tmdata files are valid")
    return 0
