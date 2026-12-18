import logging

import pytest
from ska_telmodel_client import TMData

from ska_ost_osd.osd.common.constant import Telescope
from ska_ost_osd.osd.osd import get_osd_data, get_osd_using_tmdata
from tests.unit.ska_ost_osd.osd.expected import (
    CYCLE_1_FILE,
    CYCLE_1_LEGACY_OBSERVATORY_POLICY,
    CYCLE_2_FILE,
)

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")


@pytest.mark.parametrize(
    "telescope, array_assembly, expected_telescopes",
    [
        (None, None, {"mid", "low", "low_itf_ci", "low_itf_em"}),
        (
            "mid",
            None,
            {"mid"},
        ),
        (
            "mid",
            "AA1",
            {"mid"},
        ),
    ],
)
def test_get_osd_data(
    telescope,
    array_assembly,
    expected_telescopes,
    tests_tmdata,
):
    """Check that get_osd_data returns the expected telescope entries.

    :param telescope: Mid or Low
    :param array_assembly: Array Assembly AA1, AA2
    :param expected_telescopes: telescope entries in the OSD response
    :param tests_tmdata: tmdata fixture
    :returns: assert equals values
    """

    result, _ = get_osd_data(
        telescope, array_assembly, tmdata=tests_tmdata, process_templates=False
    )
    assert set(result["capabilities"]) == expected_telescopes


def test_get_osd_data_without_cycle_returns_complete_catalogue(tests_tmdata):
    """A request without a cycle returns all available capability data."""
    result, error_msgs = get_osd_data(tmdata=tests_tmdata)

    assert error_msgs == []
    assert "observatory_policy" not in result
    assert set(result["capabilities"]) == {"mid", "low", "low_itf_ci", "low_itf_em"}

    for capability in ("mid", "low"):
        assert set(result["capabilities"][capability]) == {
            "basic_capabilities",
            "AA1",
            "AA2",
        }
    for capability in ("low_itf_ci", "low_itf_em"):
        assert set(result["capabilities"][capability]) == {
            "basic_capabilities",
            f"ska_{capability}",
        }


def test_invalid_get_osd_data_capability(tests_tmdata):
    """This test case checks if the output of the get_osd_data when
    capabilities is given incorrect with correct array_assembly it should
    return the appropriate error messages.

    :param tests_tmdata: tests_tmdata
    """

    _, error_msgs = get_osd_data(
        telescope="midd",
        array_assembly="AA1",
        tmdata=tests_tmdata,
        process_templates=False,
    )
    assert error_msgs == [
        "Capability midd is invalid. Valid capabilities are low, mid,"
        " observatory_policies."
    ]


def test_get_osd_data_invalid_capability_only(tests_tmdata):
    """This test case checks that the output of the get_osd_data when
    an invalid telescope is provided without an array assembly returns
    the appropriate error messages.

    :param tests_tmdata: tests_tmdata
    """
    _, error_msgs = get_osd_data(
        telescope="invalid",
        array_assembly=None,
        tmdata=tests_tmdata,
        process_templates=False,
    )
    assert error_msgs == [
        "Capability invalid is invalid. Valid capabilities are low, mid,"
        " observatory_policies."
    ]


def test_invalid_get_osd_data_array_assembly(tests_tmdata):
    """This test case checks if the output of the get_osd_data when
    array_assembly is given incorrect with correct capabilities it should
    return the appropriate error messages.

    :param tests_tmdata: tests_tmdata
    """
    aa_value = "AA100000"

    _, error_msgs = get_osd_data(
        telescope="mid",
        array_assembly=aa_value,
        tmdata=tests_tmdata,
        process_templates=False,
    )

    assert len(error_msgs) == 1
    assert (
        error_msgs[0]
        == f"Array assembly {aa_value} is invalid. Valid array assemblies are AA1, AA2."
    )


@pytest.mark.parametrize(
    "invalid_array_assembly", ["constraints", "basic_capabilities"]
)
def test_get_osd_data_array_assembly_rejects_non_array_assembly_keys(
    invalid_array_assembly, tests_tmdata
):
    """ "constraints" and "basic_capabilities" are keys of the capabilities
    document, not named array assemblies, so requesting either as one
    should be rejected rather than returned as if it were valid
    capabilities.

    :param invalid_array_assembly: the non-array-assembly key under test
    :param tests_tmdata: tests_tmdata
    """
    osd_data, error_msgs = get_osd_data(
        telescope="mid",
        array_assembly=invalid_array_assembly,
        tmdata=tests_tmdata,
        process_templates=False,
    )

    assert osd_data is None
    assert error_msgs == [
        f"Array assembly {invalid_array_assembly} is invalid. Valid array assemblies are"
        " AA1, AA2."
    ]


def test_get_osd_data_missing_subarray_templates_falls_back_to_empty(
    tests_tmdata,
):
    """With process_templates, an array assembly with no template library
    (Mid AA1 in the test tmdata) is served without subarray_templates rather
    than raising."""
    osd_data, error_msgs = get_osd_data(
        telescope="mid",
        array_assembly="AA1",
        tmdata=tests_tmdata,
        process_templates=True,
    )

    assert error_msgs == []
    assert "subarray_templates" not in osd_data["capabilities"]["mid"]["AA1"]


def test_get_osd_data_with_process_templates(tests_tmdata):
    """Test that process_templates parameter is properly passed through."""
    # Test with process_templates=False (default)
    result_false, _ = get_osd_data(
        telescope="mid",
        array_assembly="AA1",
        tmdata=tests_tmdata,
        process_templates=False,
    )

    # Test with process_templates=True
    result_true, _ = get_osd_data(
        telescope="mid",
        array_assembly="AA1",
        tmdata=tests_tmdata,
        process_templates=True,
    )

    # Both should return valid data structures
    assert "capabilities" in result_false
    assert "capabilities" in result_true
    assert "mid" in result_false["capabilities"]
    assert "mid" in result_true["capabilities"]


def test_get_osd_data_processes_templates(tests_tmdata):
    """With process_templates=True, the template patterns are replaced by
    each array assembly's templates."""
    result, _ = get_osd_data(
        telescope="mid",
        array_assembly="AA2",
        tmdata=tests_tmdata,
        process_templates=True,
    )

    assert "subarray_templates" in result["capabilities"]["mid"]["AA2"]
    assert (
        "SKA_MID_FULL_AA2" in result["capabilities"]["mid"]["AA2"]["subarray_templates"]
    )


def test_get_osd_using_tmdata_serves_templates_in_legacy_shape(tests_tmdata):
    """Processed templates are keyed by name, with their receptor IDs served
    as custom_stations, one comma-separated string."""
    osd_data = get_osd_using_tmdata(
        tests_tmdata,
        telescope=Telescope.SKA_LOW,
        array_assembly="AA2",
        process_templates=True,
    )

    assert osd_data["capabilities"]["low"]["AA2"]["subarray_templates"] == {
        "SKA_LOW_FULL_AA2": {
            "subarray_type": "AA2",
            "custom_stations": "",
            "description": "TEST full Low AA2 array.",
        },
        "SKA_LOW_TEST_AA2": {
            "subarray_type": "custom",
            "custom_stations": "S8-1,S8-2,S8-3,S8-4",
            "description": "TEST Low AA2 subset of stations.",
        },
    }


@pytest.fixture
def failing_tmdata(tests_tmdata_source, monkeypatch):
    """TMData fixture that fails on item access to simulate CAR backend errors."""
    tmdata = TMData(source_uris=[tests_tmdata_source])

    def raise_car_backend_error(_, __):
        raise ValueError(
            "car://gitlab.com/ska-telescope/ost/ska-ost-osd?1.0.0#tmdata "
            "not found in SKA CAR - make sure to add tmdata CI!"
        )

    monkeypatch.setattr(TMData, "__getitem__", raise_car_backend_error)
    return tmdata


def test_get_osd_using_tmdata_cycle_uses_selected_cycle_file(tests_tmdata):
    """A cycle-specific query includes its selected cycle-file policy."""
    osd_data = get_osd_using_tmdata(tests_tmdata, cycle_id=2)

    assert osd_data["observatory_policy"]["cycle_number"] == 2
    assert osd_data["observatory_policy"]["cycle_id"] == "TEST_SKAO_2027_AA2_Proposal"
    assert set(osd_data["capabilities"]) == {"mid", "low"}


def test_get_osd_using_tmdata_cycle_observatory_policy(tests_tmdata):
    """The legacy response serves the cycle as observatory_policy, with the
    telescopes keyed Mid and Low."""
    osd_data = get_osd_using_tmdata(tests_tmdata, cycle_id=1)

    assert osd_data["observatory_policy"] == CYCLE_1_LEGACY_OBSERVATORY_POLICY


def test_get_osd_using_tmdata_cycle_capability_uses_cycle_array_assembly(
    tests_tmdata,
):
    """A cycle and capability query uses the array assembly from the cycle."""
    osd_data = get_osd_using_tmdata(
        tests_tmdata, telescope=Telescope.SKA_MID, cycle_id=2
    )

    assert list(osd_data["capabilities"]) == ["mid"]
    assert set(osd_data["capabilities"]["mid"]) == {"basic_capabilities", "AA2"}


def test_get_osd_using_tmdata_capability_only_returns_complete_catalogue(
    tests_tmdata,
):
    """A capability-only query returns all of that capability's assemblies."""
    osd_data = get_osd_using_tmdata(tests_tmdata, telescope=Telescope.SKA_MID)

    assert "observatory_policy" not in osd_data
    assert set(osd_data["capabilities"]) == {"mid"}
    assert set(osd_data["capabilities"]["mid"]) == {"basic_capabilities", "AA1", "AA2"}


@pytest.mark.parametrize(
    "telescope, key, array_assembly",
    [
        (Telescope.SKA_MID, "mid", "AA1"),
        (Telescope.SKA_MID, "mid", "AA2"),
        (Telescope.SKA_LOW, "low", "AA1"),
        (Telescope.SKA_LOW, "low", "AA2"),
        ("mid", "mid", "AA1"),
        ("low", "low", "AA1"),
    ],
)
def test_get_osd_using_tmdata_catalogue_filter(
    telescope, key, array_assembly, tests_tmdata
):
    """A non-cycle filter selects catalogue data without a cycle policy."""
    osd_data = get_osd_using_tmdata(
        tests_tmdata, telescope=telescope, array_assembly=array_assembly
    )

    assert "observatory_policy" not in osd_data
    assert list(osd_data["capabilities"]) == [key]
    assert array_assembly in osd_data["capabilities"][key]


def test_get_osd_using_tmdata_serves_low_modes_flat(tests_tmdata):
    """Low's observing modes, stations and subarray beams are served under their
    legacy names."""
    osd_data = get_osd_using_tmdata(tests_tmdata, telescope=Telescope.SKA_LOW)

    served = osd_data["capabilities"]["low"]["AA2"]
    assert "observing_modes" not in served
    assert served["number_zoom_windows"] == 0
    assert served["number_zoom_channels"] == 0
    assert served["allowed_zoom_factors"] == [1, 2, 4, 8]
    assert osd_data["capabilities"]["low"]["AA1"]["allowed_zoom_factors"] == [0]
    assert served["number_pss_beams"] == 0
    assert served["ps_beam_bandwidth_hz"] == 75_000_000.0
    assert served["number_pst_beams"] == 1
    assert served["number_vlbi_beams"] == 0
    assert "sps" not in served
    assert served["number_subarray_beams"] == 8
    assert served["number_substations"] == 512
    assert served["number_stations"] == 8
    assert served["max_baseline_km"] == 6.0
    assert served["number_station_ids"] == [
        345,
        346,
        347,
        348,
        349,
        350,
        351,
        352,
    ]


def test_get_osd_using_tmdata_serves_mid_modes_flat(tests_tmdata):
    """Mid's observing modes are served under their legacy names, and its capability
    sets with templates processed have no constraints."""
    osd_data = get_osd_using_tmdata(
        tests_tmdata, telescope=Telescope.SKA_MID, process_templates=True
    )

    assert "constraints" not in osd_data["capabilities"]["mid"]
    served = osd_data["capabilities"]["mid"]["AA2"]
    assert "observing_modes" not in served
    assert served["allowed_channel_width_values_hz"] == [3360, 6720, 13440, 26880]
    assert "allowed_zoom_factors" not in served
    assert served["allowed_channel_count_range_min"] == [1]
    assert served["allowed_channel_count_range_max"] == [2147483647]
    assert osd_data["capabilities"]["mid"]["AA1"][
        "allowed_channel_count_range_max"
    ] == [58982]
    assert served["number_pss_beams"] == 0
    assert served["ps_beam_bandwidth_hz"] == 400_000_000
    assert served["number_pst_beams"] == 1
    assert "receivers" not in served
    assert served["available_receivers"] == [
        "Band_1",
        "Band_2",
        "Band_5a",
        "Band_5b",
    ]
    assert served["number_ska_dishes"] == 8
    assert served["number_meerkat_dishes"] == 0
    assert served["max_baseline_km"] == 1.5
    assert served["number_dish_ids"][0] == "SKA001"
    assert served["number_zoom_windows"] == 0
    assert served["number_zoom_channels"] == 0
    assert "allowed_zoom_factors" not in served


def test_get_osd_using_tmdata_band_5b_has_sub_bands(tests_tmdata):
    """Band 5b of the Mid basic capabilities is split into sub-bands."""
    osd_data = get_osd_using_tmdata(
        tests_tmdata, telescope=Telescope.SKA_MID, array_assembly="AA1"
    )
    band_5b = osd_data["capabilities"]["mid"]["basic_capabilities"][
        "receiver_information"
    ][5]

    assert len(band_5b["sub_bands"]) == 3


def test_get_osd_using_tmdata_matching_array_assembly_is_redundant(
    tests_tmdata, caplog
):
    """A matching explicit assembly does not override the cycle policy."""
    with caplog.at_level(logging.WARNING):
        osd_data = get_osd_using_tmdata(
            tests_tmdata, telescope=Telescope.SKA_MID, array_assembly="AA2", cycle_id=2
        )

    assert list(osd_data["capabilities"]) == ["mid"]
    assert "AA2" in osd_data["capabilities"]["mid"]
    assert (
        "Ignoring redundant array assembly AA2 for capability mid in cycle 2"
        in caplog.messages
    )


@pytest.mark.parametrize(
    "query, expected_errors",
    [
        (
            {"array_assembly": "AA1"},
            ["Array assembly requires a capability."],
        ),
        (
            {"cycle_id": 2, "array_assembly": "AA1"},
            ["Cycle_id and Array_assembly cannot be used together."],
        ),
        (
            {"telescope": Telescope.SKA_MID, "cycle_id": 2, "array_assembly": "AA1"},
            [
                "Array assembly AA1 does not match capability mid in cycle 2."
                " Expected AA2."
            ],
        ),
        (
            {"telescope": Telescope.SKA_MID, "cycle_id": 1},
            ["Capability mid is invalid for cycle 1. Valid capabilities are low."],
        ),
    ],
)
def test_get_osd_using_tmdata_invalid_query(query, expected_errors, tests_tmdata):
    """An invalid combination of query filters raises a ValueError listing the
    errors."""
    with pytest.raises(ValueError) as error:
        get_osd_using_tmdata(tests_tmdata, **query)

    assert error.value.args[0] == expected_errors


def test_get_osd_using_tmdata_invalid_cycle_id(tests_tmdata):
    """A cycle with no cycle file raises a ValueError naming the cycle."""
    with pytest.raises(ValueError) as error:
        get_osd_using_tmdata(tests_tmdata, telescope=Telescope.SKA_MID, cycle_id=3)

    assert "Cycle 3 is invalid" in error.value.args[0][0]


def test_get_osd_using_tmdata_surfaces_tmdata_read_errors(failing_tmdata):
    """An error reading the TMData source is raised to the caller."""
    with pytest.raises(ValueError, match="not found in SKA CAR"):
        get_osd_using_tmdata(failing_tmdata, cycle_id=1)


@pytest.mark.parametrize(
    "nulls",
    [{"observing_modes": None}, {"observing_modes": {"pst": {"max_beams": None}}}],
    ids=["group", "field"],
)
def test_get_osd_using_tmdata_treats_a_null_in_a_policy_as_left_out(
    tests_tmdata, tmdata_with, nulls
):
    """Cycle 2 offers Low AA2 with the AA2 policy; nulls in it change nothing."""
    with_nulls = tmdata_with(
        {"telescopes/ska_low/policies/AA2.json": {"policy": "AA2", **nulls}}
    )

    assert get_osd_using_tmdata(with_nulls, cycle_id=2) == get_osd_using_tmdata(
        tests_tmdata, cycle_id=2
    )


def test_get_osd_using_tmdata_raises_when_two_cycle_files_share_a_number(tmdata_with):
    """The legacy API looks cycles up by number, so each must be unique."""
    tmdata = tmdata_with(
        {
            "cycles/another_cycle_1.json": {
                **CYCLE_1_FILE.model_dump(mode="json", by_alias=True),
                "cycle_id": "ANOTHER_CYCLE",
            }
        }
    )

    with pytest.raises(ValueError, match="cycle_number 1 is in both"):
        get_osd_using_tmdata(tmdata, cycle_id=1)


def test_get_osd_using_tmdata_raises_when_cycles_apply_a_policy_to_different_array_assemblies(
    tmdata_with,
):
    """The legacy catalogue keys policies by name alone, so it can't serve a
    policy that two cycles apply to different array assemblies."""
    tmdata = tmdata_with(
        {
            "cycles/another_cycle.json": {
                **CYCLE_2_FILE.model_dump(mode="json", by_alias=True),
                "cycle_id": "ANOTHER_CYCLE",
                "cycle_number": 3,
                "telescopes": {
                    "ska_low": {
                        "array_assembly": "AA1",
                        "policies": {"standard_operations": "AA2"},
                    }
                },
            }
        }
    )

    with pytest.raises(ValueError, match="policy AA2 is applied to array assembly"):
        get_osd_using_tmdata(tmdata, telescope=Telescope.SKA_LOW)
