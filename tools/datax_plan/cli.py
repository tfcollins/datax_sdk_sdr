# SPDX-License-Identifier: MIT
"""datax-plan: check | summary | drift | project."""

from __future__ import annotations

import argparse
import json
import sys

from .drift import drift, render
from .plan import check, load
from .summary import summary


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="datax-plan")
    p.add_argument("--plan", default="plan/plan.yaml")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="validate the plan offline")
    sub.add_parser("summary", help="print a one-page markdown summary")
    d = sub.add_parser("drift", help="compare the plan with GitHub (needs gh)")
    d.add_argument("--json", action="store_true")
    pj = sub.add_parser("project", help="mirror the plan onto the GitHub project (needs gh, project scope)")
    pj.add_argument("--dry-run", action="store_true", help="print the changes, make none")
    pj.add_argument("--owner", default=None)
    pj.add_argument("--number", type=int, default=None)
    args = p.parse_args(argv)

    data = load(args.plan)
    errs = check(data)
    if args.cmd == "check" or errs:
        for e in errs:
            print(f"error: {e}", file=sys.stderr)
        if not errs:
            print("plan ok")
        return 1 if errs else 0
    if args.cmd == "summary":
        sys.stdout.write(summary(data))
        return 0
    if args.cmd == "project":
        from .project import NUMBER, OWNER, Sync, project_url

        owner, number = args.owner or OWNER, args.number or NUMBER
        s = Sync(owner=owner, number=number, dry_run=args.dry_run)
        try:
            stats = s.sync(data)
        except RuntimeError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        finally:
            for line in s.log:
                print(("would run: gh " if args.dry_run and not line.startswith("#") else
                       "" if line.startswith("#") else "gh ") + line)
        print(project_url(owner, number))
        print(" ".join(f"{k}={v}" for k, v in stats.items()))
        return 0
    report = drift(data)
    sys.stdout.write(json.dumps(report, indent=2) + "\n" if args.json else render(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
