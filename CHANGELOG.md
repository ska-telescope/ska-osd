##########
Change Log
##########

All notable changes to this project will be documented in this file.
This project adheres to `Semantic Versioning <http://semver.org/>`_.

Unreleased
**********
* ``tmdata-publish`` only runs in pipelines for the ``main`` branch, only publishes
  if the tmdata differs from what the CAR serves, and fails if the CAR doesn't serve
  the tmdata afterwards.
* ``tmdata-validate`` is run using a release of ska-ost-osd, set by
  ``OSD_VALIDATOR_VERSION`` in the ``Makefile``.
* Removed the legacy tmdata files, except ``tmdata/version_mapping``
  for forward compatibility.
* Added the SKA Low ITF CI and EM telescopes, ``Telescope.SKA_LOW_ITF_CI`` and
  ``Telescope.SKA_LOW_ITF_EM``: Low with the ITF's CI stations 51 and 52, and EM
  stations 31, 32, 41 and 42. Their files and capabilities have Low's models, and the
  legacy API names them ``low_itf_ci`` and ``low_itf_em``. The ``LowTelescope`` type
  and ``LOW_TELESCOPES`` name the telescopes that have Low's models.
  ``osd-validate-tmdata`` validates an ITF telescope's files only if its directory is
  in the tmdata, so tmdata without the ITF telescopes is still valid.

8.0.0
*****
* [DEPRECATED] The legacy API, ``ska_ost_osd.osd.osd``: ``get_osd_using_tmdata``,
  ``get_osd_data``, ``get_available_cycles`` and ``get_osd_latest_version`` raise a
  ``DeprecationWarning``. It will be removed in a future release; read the OSD
  through an ``OSDRepository`` and the views in ``ska_ost_osd.osd.views``
* Added the ``osd-validate-tmdata`` command, which validates the current (not
  legacy) files of a tmdata directory against the storage models, by default
  ``tmdata`` in the directory it is run in, and the ``tmdata-validate`` make target
  and pipeline job that run it. ``tmdata-publish`` can only be run once it passes
* [BREAKING] Removed the REST API: the FastAPI app, its Helm charts and OCI image, and
  the ``/osd``, ``/cycle``, ``/osd_release`` and ``/semantic_validation`` endpoints.
  The OSD is now a Python library only
* [BREAKING] Removed semantic validation, ``ska_ost_osd.telvalidation``
* [BREAKING] Removed the code behind the ``PUT /osd`` and ``/osd_release`` endpoints:
  ``update_osd_file`` and ``add_new_data_storage`` in ``ska_ost_osd.osd.osd``,
  ``ska_ost_osd.osd.version_mapping``, ``ska_ost_osd.osd.common.gitlab_helper``,
  ``ska_ost_osd.osd.common.utils``, ``ska_ost_osd.osd.models.models`` and
  ``CapabilityError``
* [BREAKING] Removed ``ska_ost_osd.common``, including the FastAPI
  ``generic_exception_handler``
* Removed the ``fastapi``, ``astropy`` and ``simpleeval`` dependencies
* [BREAKING] ``get_osd_using_tmdata`` takes a ``telescope`` instead of the
  ``capabilities`` string: a ``Telescope``, ``SKA_MID`` or ``SKA_LOW``, with the
  values ``ska_mid`` and ``ska_low`` of the PDM's ``TelescopeType``. ``"mid"`` and
  ``"low"`` are still accepted
* [BREAKING] Renamed the subarray templates to start with ``SKA_MID_`` and
  ``SKA_LOW_``
* [BREAKING] Define multiple cycles through a single TelModel backend in
  ``tmdata/cycles``: one file per cycle, with a ``cycle_id``, ``name``,
  ``description``, optional ``cycle_number``, ``proposal_window``,
  ``proposal_policy`` and ``telescopes``: for each telescope, an ``array_assembly``
  and the policy offered for each policy type
* [BREAKING] Restructured the tmdata under ``telescopes/ska_low`` and
  ``telescopes/ska_mid``: ``basic_capabilities.json`` with what is fixed for the
  telescope, ``defaults.json``, and directories of ``array_assemblies``,
  ``policies`` (the rules a cycle applies to an array assembly, only the fields
  they change) and ``subarray_templates``. Their files can have any name: each
  names what it describes in its ``array_assembly`` or ``policy``. Each observing
  mode's limits are under ``observing_modes``, the stations or dishes under
  ``receptors``, the frequency slice processors and function modes under
  ``cbf``, the correlator-beamformer, and Low's coarse channels and subarray beams
  under ``sps``, its stations' signal processing. Both telescopes' zoom factors
  (``observing_modes.spectral.zoom_factors``) are the PDM's: zoom factor *z*
  narrows a window's channels by 2**z, and 0 (no zoom, i.e. continuum) is never
  listed, so ``[]`` means no zoom. Mid's channel widths are stored as its zoom
  factors and channel averaging factors
  (``observing_modes.continuum.channel_averaging_factors``), from which
  ``allowed_channel_width_values_hz`` is worked out, and its limit on correlated
  channels over all spectral windows as ``cbf.max_channels``, ``null`` where the
  OSD sets none, in place of ``allowed_channel_count_range_min`` and ``_max``; the
  minimum, always one channel per spectral window, is no longer stored.
  Low's ``AA2_SV`` is now a policy on ``AA2``. The legacy files are kept but no
  longer read
* [BUGFIX] ``get_osd_using_tmdata`` serves Mid AA2's
  ``allowed_channel_count_range_max`` as 2147483647, the largest 32-bit signed
  integer, which clients read as no limit; it was mistyped as 214748647
* Added Mid's ``cbf.frequency_slice_bandwidth_hz`` and ``cbf.fine_channel_width_hz``
  to its basic capabilities: the bandwidth of the frequency slice each FSP
  processes, and the width of the fine channels it divides a slice into
* [BREAKING] Users pass a TMData client to public API functions instead of OSD
  creating one from ``tmdata/version_mapping``
* [BREAKING] Removed ``number_beams`` from the SKA-Low array assemblies in
  ``low_capabilities.json``; use ``number_subarray_beams``
* [BREAKING] Removed the duplicate ``coarse_channel_width`` from
  ``low_capabilities.json``; use ``coarse_channel_width_hz``
* [BREAKING] Removed the sun, moon and Jupiter avoidance angles from the capabilities
  files; they are defined in ``mid_defaults.json`` and ``low_defaults.json``
* Removed the unused semantic validation constants from ``tmdata/instrument``
* ``get_osd_using_tmdata`` queries without a cycle now return the complete capability
  catalogue, including each policy a cycle offers, applied to its array assembly,
  under the policy's name
* [BREAKING] ``get_osd_using_tmdata`` selects a cycle by the ``cycle_number`` in its
  file, no longer serves Low's ``quality_attribute_metrics`` in the catalogue (it
  is in Low's ``defaults.json``, served by the ODT view), and the ITFs' template
  pattern matches no templates. Removed ``ska_ost_osd.osd.template_mapping``
* Removed ``osd-pre-release``, ``osd-tmdata-publish`` and ``release.sh``
* Added proposal cycle data to the release-cycle version mapping
* Added Pydantic storage models for the tmdata files, in
  ``ska_ost_osd.osd.adapters.tmdata.models``: ``MidBasicCapabilitiesFile``,
  ``MidArrayAssemblyFile``, ``MidPolicyFile`` and ``MidDefaultsFile``, their Low
  equivalents, ``CycleFile`` and ``SubarrayTemplateLibraryFile``
* ``Cycle`` reads its ``proposal_window`` ``opens`` and ``closes`` as
  timezone-aware datetimes; a time without a timezone is rejected
* Added ``OSDRepository`` (``ska_ost_osd.osd.repository``), the interface for
  reading cycles, capabilities, basic capabilities, constraints, defaults and
  subarray templates as Pydantic models, and ``TMDataRepository``
  (``ska_ost_osd.osd.adapters.tmdata``), which implements it over a TMData client.
  ``get_capabilities(telescope, array_assembly, policy_id=None)`` returns a
  telescope's basic capabilities and array assembly with a policy's changes applied,
  and ``get_cycle_capabilities(cycle_id)`` what a cycle offers. A key with no data
  raises an ``OSDQueryError``, such as ``CycleNotFoundError`` or
  ``PolicyNotFoundError``
* Added ``ska_ost_osd.osd.views``: functions that build, from an ``OSDRepository``,
  the parts ska-oso-services' responses to its UIs are made of, in the models those
  responses use. ``views.odt`` supplies ``GET /configuration``:
  ``get_frequency_band``, ``get_constraints``, ``get_spfrx_defaults``,
  ``get_quality_attribute_metrics`` and ``get_subarray``. ``views.pht`` supplies
  ``GET /prsls/osd/{cycle}`` and ``GET /prsls/osd/cycles``:
  ``get_observatory_policy``, ``get_basic_capabilities`` and ``get_capabilities``.
  ska-oso-services chooses which array assemblies and policies to serve, and
  assembles its responses

7.0.0
*****
* [BREAKING] Change Mid's SPFRx sync_pps default from false to unset
* Migrated build and developer tooling from Poetry to uv, and from
  black/isort/flake8/pylint to ruff.
* Minimum supported Python version is now 3.11, testing on Python 3.14.
* Upgraded astropy to 8.x, which ships stable-ABI wheels for Python 3.11 to 3.14.
* Use FastAPI dependency injection to handle TMData clients
* [BUGFIX] Fix number_zoom_windows for AA2_SV to be 1 instead of 16

6.0.9
*****
* Update version_mapping (missing from 6.0.8)

6.0.8
*****
* Updated OSDModel validator for case where cycle_id=0 and array_assembly
* Removed upper bound version constraint on FastAPI and ska-ser-logging to unblock upgrades for downstream projects.

6.0.7
*****
* Fix client to accept 0 as a valid cycle number/ID
* Change LOW SV cycle number to 1 to be forwards compatible

6.0.6
*****
* Use ISO 8601 format for cycle proposal_open and proposal_close timestamps
* Update LOW SV cycle 0 policy data for PHT testing; drop unused cycle 1

6.0.5
*****
* Updated MID and LOW capabilities TMData for better integration with other OSO applications
* Migrated secret management from Secrets Store CSI Driver to Vault Secrets Operator (VaultStaticSecret) for improved reliability and consistency with other OSO services.

6.0.4
*****
* Fixed RTD Docs issue.

6.0.3
*****
* Made `tmdata-publish` and `osd-tmdata-publish` jobs manual for now.

6.0.2
*****
* Mock autodoc import for ska-telmodel-client

6.0.1
*****
* Fixed release

6.0.0
*****
* Added constraints to both MID and LOW capabilities
* Updated the available dishes for MID AA0.5 and AA1
* Updated dependencies to use ska-telmodel-client
* Removed redundant semantic validation test
* Added SonarQube for static analysis of code quality

5.2.1
*****
* Fixed Get cycle list API.
* Fixed get_cycle_list() method to use it from when we installed OSD as library.

5.2.0
*****
* Added capabilities for LOW Science Verification AA2_SV
* Updated basic capabilities for LOW telescope

5.1.0
*****
* Created a new cycle policy for Low telescope for science verification.

5.0.0
*****
* Added AA1 and AA2 rule support.
* Created new Mid_ITF and Low_ITF from MID AA0.5 and LOW AA1.
* Modified GET PUT /OSD API to fetch and modify the newly added Mid_ITF and Low_ITF values.
* Fixed sideband for 5b subband 3 from 'high' to 'low'
* Removed unused SKUID python dependency
* [BREAKING] Added subarray template support for MID / LOW capabilities.

4.2.2
*****
* NAK-1352 Refactor handling of TelModel data sources including default
* Added band 5b to the available receivers for Mid AA0.5

4.2.1
*****
* Fix issue due to now running `make osd-pre-release`

4.2.0
*****
* Added support for `array_assembly` in `semantic_validation` API
* Updated doc strings to sphinx style format
* Refactoring of test cases
* Added support to update `openapi.json` file using make
* Add support for sub_bands in band 5b and adjusted 5b frequency range.
* Modified rules to ensure band 5b setups are specified in the B1 frequency range.

4.1.0
*****
* NAK-1300 Migrate tmdata files to schmea-mapped directories
* NAK-1300 Update to ska-telmodel 1.23.2 for key aliasing

4.0.0
*****
* Migrated APIs from Flask to FastAPI
* [BREAKING] Refactored folder structure
* [BREAKING] Separated OSD and TelValidation modules
* [BREAKING] Introduced a generalized response format

3.1.1
*****
* Fixed version mapping file path issue while checking cycle_id present or not.

3.1.0
*****
* Decoupled Release process of TMData from `ska-ost-osd` source code.
* Now OSD User can publish TMData automatically from OSD UI Editor.
* Introduced new APIs to automate TMData release process.
* Updated OSD User guide.

3.0.0
*****
* [BREAKING] Added `number_dish_ids` in Mid Capabilities.
* [BREAKING] Removed `number_channel` key.
* [BREAKING] Converted `allowed_channel_count_range_min` and `allowed_channel_count_range_max` string type to list.
* [BREAKING] Added `allowed_channel_width_values` key.
* Updated Docs for Mid and Low Capabilities.
* Refactored Test cases and restructured Test folder.

2.3.1
*****
* Updated to deepdiff version 7.0.0.
* Updated to pydantic version 2.10.3

2.3.0
*****
* Upgraded astropy version to 6.1 from 5.1.

2.2.1
*****
* Fixed Semantic Validation error message bug.
* Fixed OSD document issue.
  - Changelog was not reflecting earlier so fixed that.
  - RTD build was failing on pipeline.

2.2.0
*****
* Added VALIDATION_STRICTNESS environment variable to enable the functionality of semantic validation to turn on/off.

2.1.0
*****
* Verify OSD version mapping behaviour along with remove hard coded error messages checks from OSD code.
* Combined osd and semantic API input validations.
* Updated the telmodel tag to 0.19.4
  - TMC-Mid Configure v4.1: Added pointing.groups to bring OSO/TMC-Mid pointing interface up to date with ADR-63 (sky coordinates), ADR-106 (tracking and mapping), and ADR-94 (holography).
  - TMC-Mid Configure v4.1: Deprecated pointing.target
  - SKB-462 resolved

2.0.1
*****
* Added CHANGELOG.rst into doc folder.
* Reverted ArgumentType of "TMData" in function "semantic_validate" and ReturnType of semantic_validate function
  which had been changed during refactoring and causing linting issue in CDM.

2.0.0
*****
* Removed complex code and increase readability
* Fixed independance semantic validation call issue.
* Modified test cases added parameterized test cases.
* Added semantic validation for LOW SB.
* MID and Low capabilities enhancement to support validation.

1.0.3
*****
* Improve API level validation for OSD API's

1.0.2
*****
* Removed requirement.txt file from docs folder.

1.0.1
*****
* Fixed pipeline issue after release tag for 1.0.0 version.
* Fixed RTD documentation issue.
* Fixed minor variable names.

1.0.0
*****
* Decoupled and added of Semantic Validation and OSD functionalities from ska-telmodel
* The functionalities have been exposed as a service
