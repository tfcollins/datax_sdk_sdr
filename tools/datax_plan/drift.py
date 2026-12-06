# SPDX-License-Identifier: MIT
"""Compare the plan with GitHub: the input to the weekly review.

Drift is a fact the plan does not reflect yet: an issue closed under a
milestone still marked open, an open issue the plan never mentions, a sprint
past its end, a review overdue. The report states facts; deciding what to
change is the review's job, with the owner.
"""

from __future__ import annotations

import datetime as dt
import json
import subprocess
from collections.abc import Callable

from .plan import DEFAULT_REPO, iter_issue_refs, parse_issue

Fetch = Callable[[str], list[dict]]


def gh_fetch(path: str) -> list[dict]:
    out: list[dict] = []
    page = 1
    while True:
        sep = "&" if "?" in path else "?"
        r = subprocess.run(
            ["gh", "api", f"{path}{sep}per_page=100&page={page}"],
            capture_output=True, text=True, check=True,
        )
        batch = json.loads(r.stdout)
        out.extend(batch)
        if len(batch) < 100:
            return out
        page += 1


def _date(v) -> dt.date:
    return v if isinstance(v, dt.date) else dt.date.fromisoformat(str(v))


def drift(data: dict, fetch: Fetch = gh_fetch, today: dt.date | None = None,
          repo: str = DEFAULT_REPO, stale_days: int = 10) -> dict:
    today = today or dt.date.today()
    issues = [i for i in fetch(f"repos/{repo}/issues?state=all") if "pull_request" not in i]
    state = {(repo, i["number"]): i for i in issues}
    report: dict[str, list] = {
        "closed_under_open_milestone": [],
        "done_item_issue_still_open": [],
        "untracked_open_issues": [],
        "recently_closed": [],
        "schedule": [],
    }

    referenced = set()
    for ref, where in iter_issue_refs(data):
        referenced.add(parse_issue(ref, repo))

    for m in data.get("milestones") or []:
        if m.get("status") in ("done", "dropped"):
            continue
        for ref in m.get("issues") or []:
            key = parse_issue(ref, repo)
            i = state.get(key)
            if i and i["state"] == "closed":
                report["closed_under_open_milestone"].append(
                    {"milestone": m["id"], "issue": ref, "title": i["title"],
                     "closed_at": i.get("closed_at", "")[:10]})
    for it in (data.get("sprint") or {}).get("items") or []:
        if it.get("status") != "done":
            continue
        for ref in it.get("issues") or []:
            i = state.get(parse_issue(ref, repo))
            if i and i["state"] == "open":
                report["done_item_issue_still_open"].append({"item": it["id"], "issue": ref})

    last = _date((data.get("meta") or {}).get("last_reviewed"))
    for i in issues:
        key = (repo, i["number"])
        labels = {lbl["name"] for lbl in i.get("labels") or []}
        auto = "support matrix: drift/red" in i["title"] or "automated" in labels
        if i["state"] == "open" and key not in referenced and not auto:
            report["untracked_open_issues"].append({"issue": f"#{i['number']}", "title": i["title"]})
        if i["state"] == "closed" and i.get("closed_at") and not auto:
            if _date(i["closed_at"][:10]) >= last:
                report["recently_closed"].append(
                    {"issue": f"#{i['number']}", "title": i["title"], "closed_at": i["closed_at"][:10]})

    sprint = data.get("sprint") or {}
    if sprint.get("end") and _date(sprint["end"]) < today:
        report["schedule"].append(f"sprint {sprint.get('id')} ended {sprint['end']}; plan the next one")
    for m in data.get("milestones") or []:
        if m.get("target") and m.get("status") not in ("done", "dropped") and _date(m["target"]) < today:
            report["schedule"].append(f"milestone {m['id']} missed its target {m['target']}")
    if (today - last).days > stale_days:
        report["schedule"].append(f"plan last reviewed {last} ({(today - last).days} days ago)")
    return report


def render(report: dict) -> str:
    titles = {
        "closed_under_open_milestone": "Issues closed under a milestone still open",
        "done_item_issue_still_open": "Sprint items marked done whose issue is still open",
        "untracked_open_issues": "Open issues the plan does not mention",
        "recently_closed": "Closed since the last review",
        "schedule": "Schedule",
    }
    lines = ["# Plan drift", ""]
    empty = True
    for key, title in titles.items():
        rows = report.get(key) or []
        if not rows:
            continue
        empty = False
        lines += [f"## {title}", ""]
        for r in rows:
            if isinstance(r, str):
                lines.append(f"- {r}")
            else:
                lines.append("- " + " · ".join(str(v) for v in r.values()))
        lines.append("")
    if empty:
        lines.append("No drift: the plan matches the tracker.")
    return "\n".join(lines).rstrip() + "\n"
