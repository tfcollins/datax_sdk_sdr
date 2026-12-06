# SPDX-License-Identifier: MIT
"""Load and validate plan/plan.yaml."""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

import yaml

DEFAULT_REPO = "tfcollins/datax_sdk_sdr"
ISSUE_RE = re.compile(r"^(?:(?P<repo>[\w.-]+/[\w.-]+|[\w.-]+))?#(?P<num>\d+)$")

OBJECTIVE_STATUS = {"active", "blocked", "later", "done", "dropped"}
MILESTONE_STATUS = {"not_started", "in_progress", "blocked", "done", "later", "dropped"}
ITEM_STATUS = {"todo", "doing", "done", "dropped", "carried"}
LEVELS = {"low", "medium", "high"}
SECTIONS = ("objectives", "milestones", "gaps", "risks", "ideas", "decisions")


def load(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: top level must be a mapping")
    return data


def parse_issue(ref: str, default_repo: str = DEFAULT_REPO) -> tuple[str, int]:
    m = ISSUE_RE.match(ref.strip())
    if not m:
        raise ValueError(f"bad issue ref {ref!r}; use '#N' or 'owner/repo#N'")
    repo = m.group("repo") or default_repo
    if "/" not in repo:
        repo = f"{default_repo.split('/')[0]}/{repo}"
    return repo, int(m.group("num"))


def _is_date(v) -> bool:
    if isinstance(v, dt.date):
        return True
    try:
        dt.date.fromisoformat(str(v))
        return True
    except ValueError:
        return False


def check(data: dict) -> list[str]:
    """Return a list of problems; empty means the plan is valid."""
    errs: list[str] = []
    meta = data.get("meta") or {}
    if not _is_date(meta.get("last_reviewed")):
        errs.append("meta.last_reviewed must be a date (YYYY-MM-DD)")

    ids: dict[str, str] = {}

    def reg(section: str, entry: dict, idx: int) -> None:
        eid = entry.get("id")
        if not eid:
            errs.append(f"{section}[{idx}] has no id")
            return
        if eid in ids:
            errs.append(f"duplicate id {eid!r} in {section} (already in {ids[eid]})")
        ids[eid] = section
        if not entry.get("title"):
            errs.append(f"{section}.{eid} has no title")

    for section in SECTIONS:
        entries = data.get(section) or []
        if not isinstance(entries, list):
            errs.append(f"{section} must be a list")
            continue
        for i, e in enumerate(entries):
            reg(section, e, i)
    sprint = data.get("sprint") or {}
    for i, e in enumerate(sprint.get("items") or []):
        reg("sprint.items", e, i)

    objectives = {e["id"] for e in data.get("objectives") or [] if "id" in e}
    milestones = {e["id"] for e in data.get("milestones") or [] if "id" in e}

    for e in data.get("objectives") or []:
        if e.get("status") not in OBJECTIVE_STATUS:
            errs.append(f"objectives.{e.get('id')}: status must be one of {sorted(OBJECTIVE_STATUS)}")
    for e in data.get("milestones") or []:
        mid = e.get("id")
        if e.get("objective") not in objectives:
            errs.append(f"milestones.{mid}: objective {e.get('objective')!r} does not exist")
        if e.get("status") not in MILESTONE_STATUS:
            errs.append(f"milestones.{mid}: status must be one of {sorted(MILESTONE_STATUS)}")
        if e.get("status") == "done" and not _is_date(e.get("done")):
            errs.append(f"milestones.{mid}: a done milestone needs a 'done' date")
        if e.get("status") == "blocked" and not e.get("blocked_on"):
            errs.append(f"milestones.{mid}: a blocked milestone needs 'blocked_on'")
        for dep in e.get("depends_on") or []:
            if dep not in milestones:
                errs.append(f"milestones.{mid}: depends_on {dep!r} does not exist")
        for key in ("target", "done"):
            if key in e and not _is_date(e[key]):
                errs.append(f"milestones.{mid}: {key} must be a date")

    if sprint:
        for key in ("start", "end"):
            if not _is_date(sprint.get(key)):
                errs.append(f"sprint.{key} must be a date")
        for e in sprint.get("items") or []:
            if e.get("milestone") not in milestones:
                errs.append(f"sprint.items.{e.get('id')}: milestone {e.get('milestone')!r} does not exist")
            if e.get("status") not in ITEM_STATUS:
                errs.append(f"sprint.items.{e.get('id')}: status must be one of {sorted(ITEM_STATUS)}")

    linkable = set(ids)
    for section in ("gaps", "risks"):
        for e in data.get(section) or []:
            for link in e.get("links") or []:
                if link not in linkable:
                    errs.append(f"{section}.{e.get('id')}: link {link!r} does not exist")
            for key in ("impact", "likelihood"):
                if key in e and e[key] not in LEVELS:
                    errs.append(f"{section}.{e.get('id')}: {key} must be one of {sorted(LEVELS)}")
    for e in data.get("decisions") or []:
        if not _is_date(e.get("date")):
            errs.append(f"decisions.{e.get('id')}: date must be a date")

    for ref, where in iter_issue_refs(data):
        try:
            parse_issue(ref)
        except ValueError as exc:
            errs.append(f"{where}: {exc}")
    return errs


def iter_issue_refs(data: dict):
    """Yield (ref, location) for every issue ref in milestones and sprint items."""
    for e in data.get("milestones") or []:
        for ref in e.get("issues") or []:
            yield ref, f"milestones.{e.get('id')}"
    for e in (data.get("sprint") or {}).get("items") or []:
        for ref in e.get("issues") or []:
            yield ref, f"sprint.items.{e.get('id')}"
