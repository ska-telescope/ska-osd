"""Created file to maintain OSD Model constants."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal, get_args

# Legacy files, kept for older releases and for consumers that read them
# directly; the current code does not read them
MID_CONSTANT_JSON_FILE_PATH = "ska1_mid/mid_capabilities.json"
LOW_CONSTANT_JSON_FILE_PATH = "ska1_low/low_capabilities.json"
POLICIES_CONSTANT_JSON_FILE_PATH = "observatory_policies.json"

# Each telescope's files are in its own directory under telescopes
TELESCOPES_TMDATA_DIR = "telescopes"
SUBARRAY_TEMPLATES_DIRNAME = "subarray_templates"

OBSERVING_CYCLES_TMDATA_DIR = "cycles"
RELEASE_FILE_PATH_LATEST = "version_mapping/latest_release.txt"

osd_file_mapping = {
    "low": LOW_CONSTANT_JSON_FILE_PATH,
    "mid": MID_CONSTANT_JSON_FILE_PATH,
    "observatory_policies": POLICIES_CONSTANT_JSON_FILE_PATH,
}


class Telescope(StrEnum):
    """Supported telescopes. Mid and Low have the values of the PDM's
    ``TelescopeType``; the ITF CI and EM telescopes are Low telescopes with
    their own receptors."""

    SKA_LOW = "ska_low"
    SKA_LOW_ITF_CI = "ska_low_itf_ci"
    SKA_LOW_ITF_EM = "ska_low_itf_em"
    SKA_MID = "ska_mid"


# The telescopes whose files and capabilities have Low's models
LowTelescope = Literal[
    Telescope.SKA_LOW, Telescope.SKA_LOW_ITF_CI, Telescope.SKA_LOW_ITF_EM
]
LOW_TELESCOPES: frozenset[Telescope] = frozenset(get_args(LowTelescope))


@dataclass(frozen=True)
class TelescopeFiles:
    """Paths of one telescope's tmdata files, relative to the tmdata root.

    Every telescope's files have the same names; only the directory differs.
    """

    directory: str

    @property
    def basic_capabilities(self) -> str:
        return f"{self.directory}/basic_capabilities.json"

    @property
    def defaults(self) -> str:
        return f"{self.directory}/defaults.json"

    @property
    def array_assemblies(self) -> str:
        return f"{self.directory}/array_assemblies"

    @property
    def policies(self) -> str:
        return f"{self.directory}/policies"

    @property
    def subarray_templates(self) -> str:
        return f"{self.directory}/{SUBARRAY_TEMPLATES_DIRNAME}"


# Each telescope's directory is named by its Telescope value, so a new
# telescope needs only a new Telescope member
TELESCOPE_FILES = {
    telescope: TelescopeFiles(f"{TELESCOPES_TMDATA_DIR}/{telescope}")
    for telescope in Telescope
}
