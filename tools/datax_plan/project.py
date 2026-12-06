# SPDX-License-Identifier: MIT
"""Mirror plan.yaml onto the "DataX SDR" GitHub project (board, roadmap, table).

The plan stays the source of truth; the project is a view of it. Each run
makes the board match the plan and changes nothing when they already agree:

- every issue the plan names (milestones and sprint items, in any repo) is on
  the board, with Objective and Deliverable set from the plan;
- sprint issues also get Cycle (the sprint id), Start/Target (the sprint's
  dates) and Status (todo -> Todo, doing -> In Progress, done -> Done);
- each plan milestone, and each sprint item without an issue, is a draft
  item titled "[ID] title" carrying the same fields, so milestones show on
  the roadmap and issue-less work shows on the sprint board;
- plan fields on issues the plan no longer names are cleared, and drafts for
  plan ids that are gone are archived. Status of issues outside the sprint,
  and every other field on the board, is left alone.

The five plan fields are text and date fields, so a new milestone or sprint
never needs a field's option list changed. Views are created once, if a view
of that name is missing; edit them freely in the UI after that.

Needs `gh` with a classic token that has the `project` and `repo` scopes
(user-owned project views cannot be created with a fine-grained token).
"""

from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass, field

from .plan import DEFAULT_REPO, parse_issue

OWNER = "tfcollins"
OWNER_ID = 854904
NUMBER = 4
MARK = "datax-plan:"
TEXT_FIELDS = ("Objective", "Deliverable", "Cycle")
DATE_FIELDS = ("Start", "Target")
PLAN_FIELDS = TEXT_FIELDS + DATE_FIELDS
STATUS_BY_ITEM = {"todo": "Todo", "doing": "In Progress", "done": "Done", "carried": "Todo"}
STATUS_BY_MILESTONE = {"done": "Done", "in_progress": "In Progress", "blocked": "Blocked"}
ACTIVITY = {"doing": 3, "todo": 2, "carried": 2, "done": 1, "dropped": 0}
DRAFT_TITLE = re.compile(r"^\[(?P<id>[\w.-]+)\] ")

VIEWS = [
    # name, layout, filter, group-by field name (None = default)
    ("Sprint board", "board", "has:cycle", None),
    ("Roadmap", "roadmap", "has:target", "Objective"),
    ("Plan by deliverable", "table", "has:deliverable", "Deliverable"),
]


@dataclass
class Want:
    key: str
    fields: dict[str, str | None]
    url: str | None = None
    title: str | None = None
    body: str | None = None


def _d(v) -> str | None:
    if v is None:
        return None
    return v.isoformat() if isinstance(v, dt.date) else str(v)


def _label(entry: dict) -> str:
    return f"{entry['id']} {entry['title']}"


def desired(data: dict, default_repo: str = DEFAULT_REPO) -> list[Want]:
    """What the board should hold for this plan. Pure: no GitHub calls."""
    objectives = {o["id"]: o for o in data.get("objectives") or []}
    milestones = {m["id"]: m for m in data.get("milestones") or []}
    sprint = data.get("sprint") or {}
    s_start, s_end = _d(sprint.get("start")), _d(sprint.get("end"))

    def plan_fields(mid: str) -> dict[str, str | None]:
        m = milestones[mid]
        o = objectives.get(m.get("objective"))
        return {"Objective": _label(o) if o else None, "Deliverable": _label(m),
                "Cycle": None, "Start": None, "Target": None}

    wants: dict[str, Want] = {}
    order: list[str] = []

    def put(w: Want) -> None:
        if w.key not in wants:
            order.append(w.key)
        wants[w.key] = w

    for m in milestones.values():
        for ref in m.get("issues") or []:
            repo, num = parse_issue(ref, default_repo)
            key = f"{repo}#{num}"
            if key not in wants:
                put(Want(key, plan_fields(m["id"]), url=f"https://github.com/{repo}/issues/{num}"))

    in_sprint: dict[str, str] = {}
    for it in sprint.get("items") or []:
        if it.get("status") == "dropped":
            continue
        fields = plan_fields(it["milestone"]) | {"Cycle": sprint["id"], "Start": s_start, "Target": s_end}
        refs = it.get("issues") or []
        for ref in refs:
            repo, num = parse_issue(ref, default_repo)
            key = f"{repo}#{num}"
            prev = in_sprint.get(key)
            if prev and ACTIVITY.get(prev, 0) >= ACTIVITY.get(it["status"], 0):
                continue
            in_sprint[key] = it["status"]
            put(Want(key, fields | {"Status": STATUS_BY_ITEM.get(it["status"], "Todo")},
                     url=f"https://github.com/{repo}/issues/{num}"))
        if not refs:
            put(Want(f"draft:{it['id']}", fields | {"Status": STATUS_BY_ITEM.get(it["status"], "Todo")},
                     title=f"[{it['id']}] {it['title']}",
                     body=_draft_body(it["id"], [f"Sprint {sprint['id']} item under milestone {it['milestone']}.",
                                                 f"Plan status: {it['status']}."])))

    sprint_milestones = {it["milestone"] for it in sprint.get("items") or [] if it.get("status") != "dropped"}
    for m in milestones.values():
        if m.get("status") == "dropped":
            continue
        target = _d(m.get("target") or m.get("done"))
        start = s_start if m["id"] in sprint_milestones and m.get("status") != "done" else None
        if start and target and target < start:
            start = None
        if start and not target:
            target = s_end
        lines = [f"Objective: {plan_fields(m['id'])['Objective'] or m.get('objective')}.",
                 f"Plan status: {m['status']}."]
        if m.get("blocked_on"):
            lines.append(f"Blocked on: {m['blocked_on']}.")
        if m.get("exit"):
            lines.append(f"Exit: {m['exit']}.")
        if m.get("depends_on"):
            lines.append(f"Depends on: {', '.join(m['depends_on'])}.")
        if m.get("issues"):
            lines.append(f"Issues: {', '.join(m['issues'])}.")
        if m.get("remaining"):
            lines += ["", "Remaining:"] + [f"- {r}" for r in m["remaining"]]
        put(Want(f"draft:{m['id']}",
                 plan_fields(m["id"]) | {"Start": start, "Target": target,
                                         "Status": STATUS_BY_MILESTONE.get(m["status"], "Todo")},
                 title=f"[{m['id']}] {m['title']}", body=_draft_body(m["id"], lines)))
    return [wants[k] for k in order]


def _draft_body(pid: str, lines: list[str]) -> str:
    return "\n".join([*lines, "", f"<!-- {MARK}{pid} -- generated from plan/plan.yaml; edit the plan, not this item -->"])


# ---------------------------------------------------------------------------
# GitHub side

STATUS_ALIASES = {
    "Todo": ("todo", "to do", "backlog", "not started"),
    "In Progress": ("in progress", "doing", "in-progress", "active", "implementing"),
    "Blocked": ("blocked", "todo"),  # boards without a Blocked option fall back to Todo
    "Done": ("done", "complete", "completed", "closed"),
}


def status_option(f: dict, value: str) -> dict | None:
    """The Status option meaning `value`, matched loosely ("In progress", "Doing", ...)."""
    options = {_norm(o["name"]): o for o in f.get("options") or []}
    for n in (value, *STATUS_ALIASES.get(value, ())):  # in order of preference
        if _norm(n) in options:
            return options[_norm(n)]
    return None

Run = Callable[[list[str]], str]


def gh_run(args: list[str]) -> str:
    stdin = None
    if "--json-body" in args:  # internal: pass a JSON request body on stdin (`--input -`)
        i = args.index("--json-body")
        stdin, args = args[i + 1], args[:i] + args[i + 2:]
    r = subprocess.run(["gh", *args], capture_output=True, text=True, input=stdin)
    if r.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:3])} failed: {r.stderr.strip() or r.stdout.strip()}")
    return r.stdout


def _norm(name: str) -> str:
    return re.sub(r"[\s_-]", "", name).lower()


def _value(item: dict, name: str) -> str | None:
    want = _norm(name)
    for k, v in item.items():
        if _norm(k) == want and k not in ("id", "title", "content"):
            if v in (None, ""):
                return None
            return str(v)[:10] if name in DATE_FIELDS else str(v)
    return None


def _item_key(item: dict) -> str | None:
    c = item.get("content") or {}
    if c.get("type") == "Issue" or c.get("type") == "PullRequest":
        repo = c.get("repository") or ""
        if not repo and c.get("url"):
            m = re.match(r"https://github.com/([^/]+/[^/]+)/", c["url"])
            repo = m.group(1) if m else ""
        return f"{repo}#{c.get('number')}"
    if c.get("type") == "DraftIssue":
        m = re.search(re.escape(MARK) + r"([\w.-]+)", c.get("body") or "")
        if m:
            return f"draft:{m.group(1)}"
        t = DRAFT_TITLE.match(c.get("title") or item.get("title") or "")
        if t:
            return f"draft-title:{t.group('id')}"
    return None


@dataclass
class Sync:
    run: Run = gh_run
    owner: str = OWNER
    number: int = NUMBER
    dry_run: bool = False
    log: list[str] = field(default_factory=list)

    def gh(self, *args: str, write: bool = True) -> str:
        if write:
            self.log.append(" ".join(args))
            if self.dry_run:
                return "{}"
        return self.run(list(args))

    def gh_json(self, *args: str, write: bool = False) -> dict:
        out = self.gh(*args, "--format", "json", write=write)
        return json.loads(out or "{}")

    # -- fields --------------------------------------------------------
    def ensure_fields(self) -> dict[str, dict]:
        proj = ("--owner", self.owner)
        fields = {f["name"]: f for f in self.gh_json("project", "field-list", str(self.number), *proj,
                                                        "--limit", "100").get("fields", [])}
        for name in PLAN_FIELDS:
            dtype = "DATE" if name in DATE_FIELDS else "TEXT"
            if name in fields:
                f = fields[name]
                if f.get("type") == "ProjectV2SingleSelectField" or f.get("options"):
                    raise RuntimeError(f"project field {name!r} exists but is not {dtype}; rename it and re-run")
                continue
            created = self.gh_json("project", "field-create", str(self.number), *proj, "--name", name,
                                   "--data-type", dtype, write=True)
            fields[name] = created or {"id": f"<new {name}>", "name": name}
        if "Status" not in fields:
            raise RuntimeError("project has no Status field")
        return fields

    # -- items ---------------------------------------------------------
    def items(self) -> list[dict]:
        return self.gh_json("project", "item-list", str(self.number), "--owner", self.owner,
                            "--limit", "1000").get("items", [])

    def project_id(self) -> str:
        return self.gh_json("project", "view", str(self.number), "--owner", self.owner)["id"]

    def set_field(self, pid: str, item_id: str, f: dict, value: str | None) -> bool:
        base = ["project", "item-edit", "--project-id", pid, "--id", item_id, "--field-id", f["id"]]
        if value is None:
            self.gh(*base, "--clear")
        elif f["name"] in DATE_FIELDS:
            self.gh(*base, "--date", value)
        elif f["name"] == "Status":
            option = status_option(f, value)
            if option is None:
                self.log.append(f"# warning: Status has no option like {value!r}; left as is")
                return False
            self.gh(*base, "--single-select-option-id", option["id"])
        else:
            self.gh(*base, "--text", value)
        return True

    def sync(self, data: dict) -> dict:
        fields = self.ensure_fields()
        pid = self.project_id()
        board = self.items()
        by_key: dict[str, dict] = {}
        stats = {"added": 0, "drafts_created": 0, "fields_set": 0, "cleared": 0, "archived": 0}
        for it in board:
            k = _item_key(it)
            if not k:
                continue
            if k not in by_key:
                by_key[k] = it
            elif k.startswith("draft:"):
                # a second copy of one of our drafts (e.g. two syncs at once): keep the first
                self.gh("project", "item-archive", str(self.number), "--owner", self.owner, "--id", it["id"])
                stats["archived"] += 1
        wants = desired(data)
        wanted = {w.key for w in wants}

        for w in wants:
            it = by_key.get(w.key) or by_key.get(w.key.replace("draft:", "draft-title:"))
            current: dict[str, str | None] = {}
            if it is None:
                if w.url:
                    res = self.gh_json("project", "item-add", str(self.number), "--owner", self.owner,
                                       "--url", w.url, write=True)
                    stats["added"] += 1
                else:
                    res = self.gh_json("project", "item-create", str(self.number), "--owner", self.owner,
                                       "--title", w.title, "--body", w.body, write=True)
                    stats["drafts_created"] += 1
                item_id = res.get("id") or f"<new {w.key}>"
            else:
                item_id = it["id"]
                current = {n: _value(it, n) for n in (*PLAN_FIELDS, "Status")}
                c = it.get("content") or {}
                if w.title and (c.get("title") != w.title or (c.get("body") or "").strip() != w.body.strip()):
                    if c.get("id"):
                        self.gh("project", "item-edit", "--id", c["id"], "--title", w.title, "--body", w.body)
            for name, value in w.fields.items():
                if name == "Status" and value is not None:
                    opt = status_option(fields["Status"], value)
                    value = opt["name"] if opt else value
                if current.get(name) != value and not (it is None and value is None):
                    if self.set_field(pid, item_id, fields[name], value):
                        stats["fields_set"] += 1

        for k, it in by_key.items():
            if k in wanted:
                continue
            if k.startswith("draft:"):
                self.gh("project", "item-archive", str(self.number), "--owner", self.owner, "--id", it["id"])
                stats["archived"] += 1
                continue
            if k.startswith("draft-title:"):
                continue  # a hand-made draft that happens to look like ours; leave it
            for name in PLAN_FIELDS:
                if _value(it, name) is not None:
                    self.set_field(pid, it["id"], fields[name], None)
                    stats["cleared"] += 1
        stats["views_created"] = self.ensure_views()
        return stats

    # -- views ---------------------------------------------------------
    def ensure_views(self) -> int:
        query = ("query($login:String!,$n:Int!){user(login:$login){projectV2(number:$n)"
                 "{views(first:50){nodes{name}}}}}")
        try:
            out = self.gh("api", "graphql", "-f", f"query={query}", "-f", f"login={self.owner}",
                          "-F", f"n={self.number}", write=False)
            names = {v["name"] for v in json.loads(out)["data"]["user"]["projectV2"]["views"]["nodes"]}
        except (RuntimeError, KeyError, TypeError, json.JSONDecodeError) as exc:
            self.log.append(f"# warning: could not list views ({exc}); create them by hand")
            return 0
        missing = [v for v in VIEWS if v[0] not in names]
        if not missing:
            return 0
        ids: dict[str, int] = {}
        try:
            rest = json.loads(self.gh("api", f"users/{self.owner}/projectsV2/{self.number}/fields?per_page=100",
                                      write=False))
            ids = {f["name"]: f["id"] for f in rest}
        except (RuntimeError, KeyError, TypeError, json.JSONDecodeError) as exc:
            self.log.append(f"# warning: could not read field ids ({exc}); views will not be grouped")
        made = 0
        for name, layout, flt, group in missing:
            body: dict = {"name": name, "layout": layout, "filter": flt}
            if group and group in ids:
                body["group_by"] = [ids[group]]
            if layout == "board" and "Status" in ids:
                body["vertical_group_by"] = [ids["Status"]]
            errors = []
            for who in (str(OWNER_ID) if self.owner == OWNER else None, self.owner):
                if who is None:
                    continue
                try:
                    self.gh("api", "-X", "POST", f"users/{who}/projectsV2/{self.number}/views",
                            "--input", "-", "--json-body", json.dumps(body))
                    made += 1
                    break
                except RuntimeError as exc:
                    errors.append(str(exc))
            else:
                self.log.append(f"# warning: view {name!r} not created: {' | '.join(errors)}")
        return made


def project_url(owner: str = OWNER, number: int = NUMBER) -> str:
    return f"https://github.com/users/{owner}/projects/{number}"
