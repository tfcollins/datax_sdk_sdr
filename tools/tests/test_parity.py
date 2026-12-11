"""Platform parity and reproduce pages: data shape, render logic, and the committed fragments.

The committed docs/_generated/ fragments are what the pinned manifests render (the
"generated support fragments are current" CI job checks that), so asserting here that they
carry no marker is the parity regression: a claim dropped upstream, a new reference
capability, or a validated row with no reproduce command fails this file.
"""

import copy
import json
from pathlib import Path

import pytest

from datax_support import vocab
from datax_support.parity import (
    KINDS,
    MARKERS,
    NO_REPRODUCE,
    STALE,
    UNEXPLAINED,
    parity_cell,
    render_parity,
    render_reproduce,
)

ROOT = Path(__file__).resolve().parents[2]
GENERATED = ROOT / "docs" / "_generated"


def _manifest(project, platform, feature, status="validated", workflow="hw.yml"):
    row = {"status": status, "tier": 2, "evidence": "https://example.org/e"}
    if status == "validated":
        row["workflow"] = workflow
    return {"schema": 1, "project": project, "platforms": {platform: {"features": {feature: row}}}}


def _merge(*manifests):
    out = {}
    for m in manifests:
        dst = out.setdefault(m["project"], {"schema": 1, "project": m["project"], "platforms": {}})
        for p, pdata in m["platforms"].items():
            dst["platforms"].setdefault(p, {"features": {}})["features"].update(pdata["features"])
    return out


PARITY = {
    "schema": 1,
    "reference": "adrv9009-zu11eg",
    "platforms": {
        "adrv9361-z7035": {
            "FHM_HOP": {"kind": "equivalent", "by": "FASTLOCK_HOP", "reason": "pin select"},
            "MCS": {"kind": "not-applicable", "reason": "one chip"},
        },
        "pluto": {"*": {"kind": "not-a-parity-target", "reason": "bring-up"}},
    },
}


def test_shipped_parity_data_names_known_platforms_capabilities_and_kinds():
    voc, parity = vocab.load(), vocab.parity()
    assert parity["reference"] in voc["platforms"]
    for platform, cells in parity["platforms"].items():
        assert platform in voc["platforms"] and platform != parity["reference"]
        for cap, exc in cells.items():
            assert cap == "*" or cap in voc["capabilities"], (platform, cap)
            assert exc["kind"] in KINDS, (platform, cap)
            assert exc["reason"].strip(), (platform, cap)
            assert (cap == "*") == (exc["kind"] == "not-a-parity-target"), (platform, cap)
            if exc["kind"] == "equivalent":
                assert exc["by"] in voc["capabilities"] and exc["by"] != cap
            if exc.get("tracking"):
                assert exc["tracking"].startswith("https://"), (platform, cap)


def test_shipped_reproduce_data_has_a_command_per_entry_and_no_lab_addresses():
    for key, entry in vocab.reproduce()["workflows"].items():
        project, _, workflow = key.partition("/")
        assert project and workflow.endswith((".yml", ".yaml")), key
        commands = [entry["command"]] if "command" in entry else list(entry["per_platform"].values())
        commands += list(entry.get("per_feature", {}).values())
        assert commands and all(c.strip() for c in commands), key
        text = json.dumps(entry)
        for forbidden in ("10.0.", "192.168.", "172.16.", "token", "password"):
            assert forbidden not in text, (key, forbidden)


def test_validated_on_both_boards_is_validated():
    m = _merge(_manifest("a", "adrv9009-zu11eg", "mcs"), _manifest("a", "adrv9361-z7035", "mcs"))
    parity = copy.deepcopy(PARITY)
    del parity["platforms"]["adrv9361-z7035"]["MCS"]
    assert parity_cell(m, vocab.load(), parity, "adrv9361-z7035", "MCS")[0] == "validated"


def test_gap_without_an_exception_is_unexplained():
    m = _merge(_manifest("a", "adrv9009-zu11eg", "timestamps"))
    text = render_parity(m, vocab.load(), PARITY)
    assert UNEXPLAINED in text


def test_exception_overtaken_by_a_validated_claim_is_stale():
    m = _merge(_manifest("a", "adrv9009-zu11eg", "mcs"), _manifest("a", "adrv9361-z7035", "mcs"))
    assert parity_cell(m, vocab.load(), PARITY, "adrv9361-z7035", "MCS")[0] == STALE


def test_equivalent_needs_the_other_capability_validated():
    voc = vocab.load()
    ref = _manifest("a", "adrv9009-zu11eg", "fhm-hop")
    without = _merge(ref)
    assert parity_cell(without, voc, PARITY, "adrv9361-z7035", "FHM_HOP")[0] == UNEXPLAINED
    with_fastlock = _merge(ref, _manifest("b", "adrv9361-z7035", "fastlock-hop"))
    assert parity_cell(with_fastlock, voc, PARITY, "adrv9361-z7035", "FHM_HOP")[0].startswith("validated")


def test_non_parity_targets_are_listed_not_tabled():
    m = _merge(_manifest("a", "adrv9009-zu11eg", "mcs"), _manifest("a", "pluto", "fastlock-hop", "integration-artifacts"))
    text = render_parity(m, vocab.load(), PARITY)
    header = text.splitlines()[0]
    assert "ADALM-Pluto" not in header and "**ADALM-Pluto**: bring-up." in text


def test_validated_row_without_a_reproduce_entry_is_flagged():
    m = _merge(_manifest("a", "adrv9361-z7035", "mcs", workflow="nope.yml"))
    out = render_reproduce(m, vocab.load(), {"workflows": {}})
    assert NO_REPRODUCE in out
    hit = render_reproduce(
        m,
        vocab.load(),
        {"workflows": {"a/nope.yml": {"repository": "o/a", "command": "gh workflow run nope.yml"}}},
        {"o/a"},
    )
    assert "`gh workflow run nope.yml` (collaborators only)" in hit


def test_per_feature_command_overrides_the_workflow_command():
    m = _merge(
        _manifest("a", "adrv9009-zu11eg", "vrt-udp-10g", workflow="hw.yml"),
        _manifest("a", "adrv9009-zu11eg", "daqiri-udp-pl", workflow="hw.yml"),
    )
    entry = {
        "repository": "o/a",
        "command": "gh workflow run hw.yml",
        "per_feature": {"daqiri-udp-pl": "gh workflow run hw.yml -f variant=1"},
    }
    out = render_reproduce(m, vocab.load(), {"workflows": {"a/hw.yml": entry}})
    rows = {line.split(" | ")[1]: line for line in out.splitlines()[2:]}
    assert "`gh workflow run hw.yml -f variant=1`" in rows["libiio UDP sample mode sent from PL Ethernet (daqiri receive)"]
    assert "`gh workflow run hw.yml`" in rows["VITA 49.2 over UDP, 10G"]
    assert "variant" not in rows["VITA 49.2 over UDP, 10G"]


@pytest.mark.parametrize("name", ["platform-parity.md", "reproduce.md"])
def test_committed_fragments_carry_no_parity_marker(name):
    text = (GENERATED / name).read_text(encoding="utf-8")
    found = [m for m in MARKERS if m in text]
    assert not found, f"{name}: {found} -- explain the gap in data/parity.json or add a reproduce entry"


def test_per_feature_platform_key_applies_to_that_board_only():
    m = _merge(
        _manifest("a", "adrv9009-zu11eg", "sdk-timed", workflow="hw.yml"),
        _manifest("a", "adrv9361-z7035", "sdk-timed", workflow="hw.yml"),
    )
    entry = {
        "repository": "o/a",
        "command": "gh workflow run hw.yml",
        "per_feature": {"adrv9361-z7035/sdk-timed": "gh workflow run hw.yml -f place=leg2"},
    }
    out = render_reproduce(m, vocab.load(), {"workflows": {"a/hw.yml": entry}})
    rows = [line for line in out.splitlines()[2:] if "SDK timed control" in line]
    assert len(rows) == 2
    z7035 = next(r for r in rows if "ADRV9361-Z7035" in r)
    zu11eg = next(r for r in rows if "ZU11EG" in r)
    assert "-f place=leg2" in z7035
    assert "leg2" not in zu11eg


@pytest.mark.parametrize(
    "platform,caller,dispatch",
    [
        ("adrv9009-zu11eg", "hdl-corundum-iiod-udp.yml",
         "gh workflow run hdl-corundum.yml -R tfcollins/vrt49 -f iiod-udp-enable=true"),
        ("adrv9361-z7035", "hdl-adrv9361-sfp-iiod-udp.yml",
         "gh workflow run hdl-adrv9361-sfp.yml -R tfcollins/vrt49 -f iiod-udp-enable=true"),
    ],
)
def test_vrt49_udp_caller_workflows_reproduce_through_the_base_dispatch(platform, caller, dispatch):
    """vrt49's daqiri-udp-pl rows name the caller workflow whose push runs build the UDP
    image (vrt49#130). Callers have no workflow_dispatch trigger, so re-running the row by
    hand dispatches the base workflow with iiod-udp-enable=true."""
    m = _merge(_manifest("vrt49", platform, "daqiri-udp-pl", workflow=caller))
    out = render_reproduce(m, vocab.load(), vocab.reproduce(), {"tfcollins/vrt49"})
    (row,) = [line for line in out.splitlines()[2:] if "daqiri receive" in line]
    assert f"`{caller}`" in row
    assert f"`{dispatch}`" in row
    assert NO_REPRODUCE not in row
