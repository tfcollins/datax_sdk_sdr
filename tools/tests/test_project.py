# SPDX-License-Identifier: MIT
"""datax-plan project: the board mirrors the plan, and a second run changes nothing."""

import copy
import json
from pathlib import Path

import pytest

from datax_plan.plan import load
from datax_plan.project import MARK, Sync, desired

PLAN = Path(__file__).resolve().parents[2] / "plan" / "plan.yaml"


@pytest.fixture
def plan():
    return load(PLAN)


class FakeGh:
    """Just enough of `gh project` to hold a board in memory."""

    def __init__(self, extra_items=None):
        self.fields = [
            {"id": "F_status", "name": "Status", "type": "ProjectV2SingleSelectField",
             "options": [{"id": "o1", "name": "Todo"}, {"id": "o2", "name": "In Progress"},
                         {"id": "o3", "name": "Done"}]},
            {"id": "F_title", "name": "Title", "type": "ProjectV2Field"},
        ]
        self.items = list(extra_items or [])
        self.writes = []
        self.views = ["Board"]
        self.n = 0

    def _new(self, prefix):
        self.n += 1
        return f"{prefix}{self.n}"

    def _field(self, fid):
        return next(f for f in self.fields if f["id"] == fid)

    def _item(self, iid):
        return next(i for i in self.items if i["id"] == iid)

    def __call__(self, args):
        a = list(args)
        if a[:2] == ["project", "field-list"]:
            return json.dumps({"fields": self.fields})
        if a[:2] == ["project", "item-list"]:
            return json.dumps({"items": self.items})
        if a[:2] == ["project", "view"]:
            return json.dumps({"id": "PVT_1"})
        if a[:2] == ["api", "graphql"]:
            return json.dumps({"data": {"user": {"projectV2": {"views": {"nodes": [{"name": v} for v in self.views]}}}}})
        if a[0] == "api" and "fields" in a[1]:
            return json.dumps([{"id": i, "name": f["name"]} for i, f in enumerate(self.fields)])
        self.writes.append(a)
        if a[0] == "api":
            self.views.append(json.loads(a[a.index("--json-body") + 1])["name"])
            return "{}"
        opt = dict(zip(a[::1], a[1::1]))
        if a[1] == "field-create":
            f = {"id": self._new("F_"), "name": opt["--name"], "type": "ProjectV2Field"}
            self.fields.append(f)
            return json.dumps(f)
        if a[1] == "item-add":
            url = opt["--url"]
            repo = "/".join(url.split("/")[3:5])
            it = {"id": self._new("PVTI_"), "title": "t",
                  "content": {"type": "Issue", "number": int(url.rsplit("/", 1)[1]), "repository": repo,
                              "url": url, "title": "t"}}
            self.items.append(it)
            return json.dumps({"id": it["id"]})
        if a[1] == "item-create":
            it = {"id": self._new("PVTI_"), "title": opt["--title"],
                  "content": {"type": "DraftIssue", "id": self._new("DI_"), "title": opt["--title"],
                              "body": opt["--body"]}}
            self.items.append(it)
            return json.dumps({"id": it["id"]})
        if a[1] == "item-archive":
            self.items = [i for i in self.items if i["id"] != opt["--id"]]
            return "{}"
        if a[1] == "item-edit" and "--field-id" in opt:
            it, f = self._item(opt["--id"]), self._field(opt["--field-id"])
            key = f["name"].lower()
            if "--clear" in a:
                it.pop(key, None)
            elif "--single-select-option-id" in opt:
                it[key] = next(o["name"] for o in f["options"] if o["id"] == opt["--single-select-option-id"])
            else:
                it[key] = opt.get("--text") or opt.get("--date")
            return "{}"
        if a[1] == "item-edit":
            it = next(i for i in self.items if (i.get("content") or {}).get("id") == opt["--id"])
            it["content"]["title"], it["content"]["body"] = opt["--title"], opt["--body"]
            return "{}"
        raise AssertionError(f"unexpected gh call {a}")


def test_desired_covers_every_plan_issue_and_milestone(plan):
    wants = {w.key: w for w in desired(plan)}
    assert "tfcollinsinc/libdatax#33" in wants
    assert wants["tfcollins/datax_sdk_sdr#61"].fields["Cycle"] == plan["sprint"]["id"]
    # #39 is in S1 (doing): In Progress; #61's sprint items are all done
    assert wants["tfcollins/datax_sdk_sdr#39"].fields["Status"] == "In Progress"
    assert wants["tfcollins/datax_sdk_sdr#61"].fields["Status"] == "Done"
    # milestone-only issues keep their Status (the plan does not own it)
    assert "Status" not in wants["tfcollins/datax_sdk_sdr#17"].fields
    assert wants["tfcollins/datax_sdk_sdr#17"].fields["Cycle"] is None
    for m in plan["milestones"]:
        w = wants[f"draft:{m['id']}"]
        assert w.title.startswith(f"[{m['id']}] ") and f"{MARK}{m['id']}" in w.body
    assert wants["draft:V0.1"].fields["Target"] == "2027-01-31"
    assert wants["draft:P3"].fields["Status"] == "Done"
    assert wants["draft:S4"].fields["Cycle"] == plan["sprint"]["id"]   # sprint item with no issue
    assert wants["draft:P4"].fields["Objective"].startswith("O2 ")


def test_sync_converges_and_second_run_is_a_noop(plan):
    fake = FakeGh()
    stats = Sync(run=fake).sync(plan)
    assert stats["added"] == len({w.key for w in desired(plan) if w.url})
    assert stats["views_created"] == 3
    fake.writes.clear()
    again = Sync(run=fake).sync(plan)
    assert fake.writes == [], fake.writes
    assert again["fields_set"] == again["added"] == again["drafts_created"] == 0


def test_plan_change_moves_the_board(plan):
    fake = FakeGh()
    Sync(run=fake).sync(plan)
    changed = copy.deepcopy(plan)
    changed["sprint"]["items"] = [i for i in changed["sprint"]["items"] if i["id"] not in ("S3", "S4")]
    changed["milestones"] = [m for m in changed["milestones"] if m["id"] != "P6"]
    for m in changed["milestones"]:
        if m["id"] == "P4":
            m["status"] = "done"
            m["done"] = "2026-12-18"
    fake.writes.clear()
    stats = Sync(run=fake).sync(changed)
    keyed = {(i["content"].get("repository"), i["content"].get("number")): i
             for i in fake.items if i["content"]["type"] == "Issue"}
    pps = keyed[("tfcollins/datax_sdk_sdr", 14)]   # was S3, still under P4
    assert "cycle" not in pps and pps["deliverable"].startswith("P4 ")
    gone = keyed[("tfcollins/datax_sdk_sdr", 18)]  # P6 dropped from the plan
    assert not any(k in gone for k in ("objective", "deliverable"))
    titles = {i["title"] for i in fake.items}
    assert not any(t.startswith("[S4]") or t.startswith("[P6]") for t in titles)
    p4 = next(i for i in fake.items if i["title"].startswith("[P4]"))
    assert p4["status"] == "Done" and p4["target"] == "2026-12-18"
    assert stats["archived"] == 2


def test_foreign_items_and_fields_are_left_alone(plan):
    other = {"id": "PVTI_x", "title": "Seeded backlog item", "codebase": "tick",
             "content": {"type": "Issue", "number": 1, "repository": "tfcollinsinc/tick", "url": "u"}}
    hand = {"id": "PVTI_y", "title": "[X1] my own note",
            "content": {"type": "DraftIssue", "id": "DI_y", "title": "[X1] my own note", "body": "mine"}}
    fake = FakeGh([other, hand])
    Sync(run=fake).sync(plan)
    assert other in fake.items and hand in fake.items
    assert all("PVTI_x" not in w and "PVTI_y" not in w for w in fake.writes)


def test_status_options_match_loosely_and_converge(plan):
    fake = FakeGh()
    fake.fields[0]["options"] = [{"id": "a", "name": "Backlog"}, {"id": "b", "name": "In progress"},
                                 {"id": "c", "name": "Done"}]
    Sync(run=fake).sync(plan)
    p4 = next(i for i in fake.items if i["title"].startswith("[P4]"))
    assert p4["status"] == "In progress"
    fake.writes.clear()
    stats = Sync(run=fake).sync(plan)
    assert fake.writes == [] and stats["fields_set"] == 0


def test_board_with_custom_status_workflow(plan):
    fake = FakeGh()
    fake.fields[0]["options"] = [{"id": n, "name": n} for n in (
        "Todo", "Implementing", "Building", "Running tests", "Waiting for review", "Fixing", "Merged", "Done",
        "Blocked")]
    Sync(run=fake).sync(plan)
    status = {i["title"].split("]")[0] + "]": i.get("status") for i in fake.items if i["title"].startswith("[")}
    assert status["[P4]"] == "Implementing" and status["[RF-BENCH]"] == "Blocked" and status["[P3]"] == "Done"


def test_duplicate_drafts_from_concurrent_runs_are_archived(plan):
    fake = FakeGh()
    Sync(run=fake).sync(plan)
    first = [i for i in fake.items if i["title"].startswith("[P4]")]
    fake.items.append(copy.deepcopy(first[0]) | {"id": "PVTI_dup"})
    stats = Sync(run=fake).sync(plan)
    assert stats["archived"] == 1
    assert [i["id"] for i in fake.items if i["title"].startswith("[P4]")] == [first[0]["id"]]


def test_dry_run_writes_nothing(plan):
    fake = FakeGh()
    s = Sync(run=fake, dry_run=True)
    s.sync(plan)
    assert fake.writes == [] and s.log
