# SPDX-License-Identifier: MIT
import copy
import datetime as dt
from pathlib import Path

import pytest

from datax_plan.drift import drift, render
from datax_plan.plan import check, load, parse_issue
from datax_plan.summary import summary

PLAN = Path(__file__).resolve().parents[2] / "plan" / "plan.yaml"


@pytest.fixture
def plan():
    return load(PLAN)


def test_repo_plan_is_valid(plan):
    assert check(plan) == []


def test_parse_issue():
    assert parse_issue("#5") == ("tfcollins/datax_sdk_sdr", 5)
    assert parse_issue("libdatax#3") == ("tfcollins/libdatax", 3)
    assert parse_issue("tfcollinsinc/libdatax#3") == ("tfcollinsinc/libdatax", 3)
    with pytest.raises(ValueError):
        parse_issue("issue 5")


def test_check_catches_bad_refs(plan):
    bad = copy.deepcopy(plan)
    bad["milestones"][0]["objective"] = "O99"
    bad["sprint"]["items"][0]["milestone"] = "NOPE"
    bad["gaps"][0]["links"] = ["ZZ"]
    bad["risks"].append(dict(bad["risks"][0]))
    errs = "\n".join(check(bad))
    assert "O99" in errs and "NOPE" in errs and "ZZ" in errs and "duplicate id" in errs


def test_check_blocked_needs_reason(plan):
    bad = copy.deepcopy(plan)
    for m in bad["milestones"]:
        if m["status"] == "blocked":
            del m["blocked_on"]
    assert any("blocked_on" in e for e in check(bad))


def _issue(n, state, closed_at=None, title="t"):
    return {"number": n, "state": state, "closed_at": closed_at, "title": title, "labels": []}


def test_drift(plan):
    issues = [
        _issue(39, "closed", "2026-12-10T00:00:00Z", "rx gating"),
        _issue(99, "open", title="new thing"),
        _issue(98, "open", title="support matrix: drift/red"),
    ]
    rep = drift(plan, fetch=lambda _p: issues, today=dt.date(2026, 12, 30))
    assert {r["issue"] for r in rep["closed_under_open_milestone"]} == {"#39"}
    assert [r["issue"] for r in rep["untracked_open_issues"]] == ["#99"]
    assert any("ended" in s for s in rep["schedule"])
    assert any("last reviewed" in s for s in rep["schedule"])
    assert "#39" in render(rep)


def test_no_drift_message(plan):
    rep = drift(plan, fetch=lambda _p: [], today=dt.date(2026, 12, 7))
    assert "No drift" in render(rep)


def test_summary(plan):
    s = summary(plan)
    assert "O1 Ship v0.1" in s and "Sprint" in s
