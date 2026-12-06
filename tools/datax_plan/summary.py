# SPDX-License-Identifier: MIT
"""One-page markdown summary of the plan, for a status update or a slide outline."""

from __future__ import annotations


def summary(data: dict) -> str:
    out = [f"# DataX SDR SDK plan (reviewed {data['meta']['last_reviewed']})", "", "## Objectives", ""]
    ms = data.get("milestones") or []
    for o in data.get("objectives") or []:
        mine = [m for m in ms if m.get("objective") == o["id"]]
        done = sum(m.get("status") == "done" for m in mine)
        out.append(f"- **{o['id']} {o['title']}** ({o['status']}, {done}/{len(mine)} milestones done)")
    out += ["", "## Milestones", ""]
    for m in ms:
        extra = f", target {m['target']}" if m.get("target") else ""
        extra += f", blocked on {m['blocked_on']}" if m.get("blocked_on") else ""
        out.append(f"- {m['id']}: {m['title']} ({m['status']}{extra})")
    sp = data.get("sprint") or {}
    if sp:
        out += ["", f"## Sprint {sp['id']} ({sp['start']} to {sp['end']})", "", sp.get("goal", ""), ""]
        for it in sp.get("items") or []:
            refs = f" {' '.join(it['issues'])}" if it.get("issues") else ""
            out.append(f"- [{'x' if it['status'] == 'done' else ' '}] {it['title']}{refs}")
    for section, heading in (("gaps", "Gaps"), ("risks", "Risks")):
        rows = data.get(section) or []
        if rows:
            out += ["", f"## {heading}", ""]
            out += [f"- {r['id']} {r['title']} (impact {r.get('impact', '?')})" for r in rows]
    return "\n".join(out) + "\n"
