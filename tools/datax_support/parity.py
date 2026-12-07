"""Platform parity against the reference board, and how to reproduce each validated row.

Both pages are rendered from the pinned manifests plus two data files shipped with the
package (``data/parity.json``, ``data/reproduce.json``). Gaps never raise: a cell that is
neither claimed nor explained renders as ``UNEXPLAINED``, an exception that a validated
claim has overtaken as ``STALE-EXCEPTION``, and a validated row with no reproduce entry as
``NO-REPRODUCE``. ``tools/tests/test_parity.py`` fails while any of these markers sits in
the committed ``docs/_generated/`` fragments, and the "generated support fragments are
current" CI job keeps those fragments equal to what the pinned manifests render.
"""

from __future__ import annotations

from .vocab import STATUS_RANK

UNEXPLAINED = "UNEXPLAINED"
STALE = "STALE-EXCEPTION"
NO_REPRODUCE = "NO-REPRODUCE"
MARKERS = (UNEXPLAINED, STALE, NO_REPRODUCE)

KINDS = {
    "not-applicable": "n/a",
    "equivalent": "equivalent",
    "deferred": "deferred",
    "in-progress": "in progress",
    "not-a-parity-target": "not a parity target",
}


def _esc(text: str) -> str:
    return text.replace("|", "\\|")


def capability_status(manifests: dict[str, dict], platform: str, features: list[str]) -> str | None:
    """The best status any manifest claims on `platform` for any of `features`."""
    best: str | None = None
    for manifest in manifests.values():
        pdata = manifest["platforms"].get(platform)
        if not pdata:
            continue
        for feature in features:
            row = pdata["features"].get(feature)
            if row and (best is None or STATUS_RANK[row["status"]] > STATUS_RANK[best]):
                best = row["status"]
    return best


def reference_capabilities(manifests: dict[str, dict], voc: dict, reference: str) -> list[str]:
    """Capabilities validated on the reference board, in vocabulary order."""
    return [
        cap
        for cap, cdata in voc["capabilities"].items()
        if capability_status(manifests, reference, cdata["features"]) == "validated"
    ]


def parity_cell(
    manifests: dict[str, dict], voc: dict, parity: dict, platform: str, cap: str
) -> tuple[str, dict | None]:
    """(cell text, exception used) for one platform and one reference capability."""
    pex = parity["platforms"].get(platform, {})
    specific = pex.get(cap)
    exc = specific or pex.get("*")
    status = capability_status(manifests, platform, voc["capabilities"][cap]["features"])
    if status == "validated":
        if specific and specific["kind"] != "equivalent":
            return STALE, specific
        return "validated", None
    if exc is None:
        return UNEXPLAINED, None
    if exc["kind"] == "equivalent":
        by = exc["by"]
        if capability_status(manifests, platform, voc["capabilities"][by]["features"]) == "validated":
            return f"validated as `{by}`", exc
        return UNEXPLAINED, exc
    return KINDS[exc["kind"]], exc


def _is_parity_target(parity: dict, platform: str) -> bool:
    exc = parity["platforms"].get(platform, {}).get("*")
    return not (exc and exc["kind"] == "not-a-parity-target")


def render_parity(manifests: dict[str, dict], voc: dict, parity: dict) -> str:
    """Reference capabilities down, parity boards across; development targets listed below."""
    reference = parity["reference"]
    caps = reference_capabilities(manifests, voc, reference)
    names = voc["platforms"]
    boards = [p for p in names if p != reference and _is_parity_target(parity, p)]
    others = [p for p in names if p != reference and not _is_parity_target(parity, p)]
    lines = [
        "| Capability | " + " | ".join(names[p]["name"] for p in [reference, *boards]) + " |",
        "|---|" + "---|" * (len(boards) + 1),
    ]
    notes: list[str] = []
    for cap in caps:
        cells = ["reference"]
        for platform in boards:
            text, exc = parity_cell(manifests, voc, parity, platform, cap)
            if exc is not None and text not in (UNEXPLAINED, STALE):
                note = f"{names[platform]['name']}, `{cap}`: {exc['reason']}"
                if exc.get("tracking"):
                    note += f" (<{exc['tracking']}>)"
                notes.append(note)
                text = f"{text} [{len(notes)}]"
            cells.append(text)
        lines.append(f"| `{cap}` | " + " | ".join(cells) + " |")
    out = "\n".join(lines) + "\n"
    if notes:
        out += "\n" + "\n".join(f"{i}. {_esc(n)}" for i, n in enumerate(notes, 1)) + "\n"
    if others:
        out += "\nNot parity targets (their validated capabilities still appear in the matrix):\n\n"
        for platform in others:
            exc = parity["platforms"][platform]["*"]
            have = [
                f"`{cap}`"
                for cap, cdata in voc["capabilities"].items()
                if capability_status(manifests, platform, cdata["features"]) == "validated"
            ]
            tail = f" Validated: {', '.join(have)}." if have else ""
            out += f"- **{names[platform]['name']}**: {_esc(exc['reason'])}.{tail}\n"
    return out


def reproduce_command(
    reproduce: dict, project: str, workflow: str | None, platform: str, feature: str | None = None
) -> dict | None:
    """The command that re-runs one validated row: 'per_feature' (a workflow input that selects
    a build variant) wins over 'per_platform', which wins over 'command'. A 'per_feature' key
    '<platform>/<feature>' applies to that board only and wins over a bare '<feature>' key."""
    entry = reproduce["workflows"].get(f"{project}/{workflow}")
    if entry is None:
        return None
    per_feature = entry.get("per_feature", {})
    command = None
    if feature:
        command = per_feature.get(f"{platform}/{feature}", per_feature.get(feature))
    if command is None:
        command = entry.get("per_platform", {}).get(platform, entry.get("command"))
    if command is None:
        return None
    return {**entry, "command": command}


def render_reproduce(
    manifests: dict[str, dict], voc: dict, reproduce: dict, private_repositories: set[str] | None = None
) -> str:
    """One row per validated (platform, feature, project): the command that re-runs it."""
    private_repositories = private_repositories or set()
    rank = {slug: i for i, slug in enumerate(voc["platforms"])}
    rows: list[tuple[int, str, str, str]] = []
    for project in sorted(manifests):
        manifest = manifests[project]
        for platform, pdata in manifest["platforms"].items():
            for feature, row in pdata["features"].items():
                if row["status"] != "validated":
                    continue
                wf = row.get("workflow")
                hit = reproduce_command(reproduce, project, wf, platform, feature)
                if hit is None:
                    how = NO_REPRODUCE
                else:
                    how = f"`{hit['command']}`"
                    extra = [hit["needs"]] if hit.get("needs") else []
                    if hit.get("repository") in private_repositories:
                        extra.append("collaborators only")
                    if extra:
                        how += " (" + "; ".join(extra) + ")"
                pname = voc["platforms"].get(platform, {}).get("name", platform)
                fname = voc["features"].get(feature, {}).get("name", feature)
                wf_cell = f"`{wf}`" if wf else "—"
                line = f"| {pname} | {fname} | {project} | {wf_cell} | {_esc(how)} |"
                rows.append((rank.get(platform, len(rank)), feature, project, line))
    rows.sort(key=lambda r: (r[0], r[1], r[2]))
    header = [
        "| Platform | Feature | Project | Workflow | Reproduce |",
        "|---|---|---|---|---|",
    ]
    return "\n".join(header + [r[3] for r in rows]) + "\n"
