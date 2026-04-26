#!/usr/bin/env python3
"""
Vault Auditor — local health check for Operator's Vault layouts.

Standard library only. Python 3.10+. No network, no uploads, no telemetry.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from pathlib import Path

REQUIRED_FOLDERS = ["00-Inbox", "02-Areas", "04-Context", "06-References", "08-Claude"]
OPTIONAL_FOLDERS = ["01-Doctrine", "03-Experiments"]
FRONTMATTER_FOLDERS = ["01-Projects", "03-Experiments", "06-References"]
REQUIRED_FM_KEYS = ["title", "created", "type"]
WIKILINK_RE = re.compile(r"\[\[([^\]\|#]+)(?:[#\|][^\]]*)?\]\]")
FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---", re.DOTALL)

STATUS_PASS = "pass"
STATUS_WARN = "warn"
STATUS_FAIL = "fail"


@dataclass
class Check:
    name: str
    weight: int
    status: str = STATUS_PASS
    detail: str = ""
    items: list[str] = field(default_factory=list)

    @property
    def earned(self) -> int:
        return {STATUS_PASS: self.weight, STATUS_WARN: self.weight // 2, STATUS_FAIL: 0}[self.status]


def list_markdown_files(vault: Path) -> list[Path]:
    return [
        p for p in vault.rglob("*.md")
        if ".obsidian" not in p.parts
        and "07-Archive" not in p.parts
        and not p.name.startswith("vault-audit-")  # auditor's own output
    ]


def parse_frontmatter(text: str) -> dict | None:
    m = FRONTMATTER_RE.search(text)
    if not m:
        return None
    fm: dict = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, _, v = line.partition(":")
            fm[k.strip()] = v.strip()
    return fm


def extract_wikilinks(text: str) -> list[str]:
    # Strip fenced and inline code so `[[wikilinks]]` in docs/rules doesn't count
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    text = re.sub(r"`[^`\n]*`", "", text)
    return [m.strip() for m in WIKILINK_RE.findall(text)]


def check_folders(vault: Path) -> Check:
    c = Check("Folder structure", 15)
    missing_req = [f for f in REQUIRED_FOLDERS if not (vault / f).is_dir()]
    missing_opt = [f for f in OPTIONAL_FOLDERS if not (vault / f).is_dir()]
    if missing_req:
        c.status, c.items = STATUS_FAIL, missing_req
        c.detail = f"Missing required folders: {', '.join(missing_req)}"
    elif missing_opt:
        c.status, c.items = STATUS_WARN, missing_opt
        c.detail = f"Missing optional folders: {', '.join(missing_opt)}"
    else:
        c.detail = "All required and optional folders present."
    return c


def check_heartbeat(vault: Path) -> Check:
    c = Check("Heartbeat staleness", 10)
    hb = vault / "04-Context" / "active-context.md"
    if not hb.exists():
        c.status, c.detail = STATUS_FAIL, "04-Context/active-context.md not found."
        return c
    age = datetime.now() - datetime.fromtimestamp(hb.stat().st_mtime)
    if age > timedelta(days=3):
        c.status = STATUS_WARN
        c.detail = f"active-context.md is {age.days} days stale (>3 day threshold)."
    else:
        c.detail = f"Heartbeat fresh ({age.days} days old)."
    return c


def check_links(vault: Path, files: list[Path]) -> tuple[Check, Check]:
    stems = {f.stem.lower(): f for f in files}
    paths_rel = {str(f.relative_to(vault)).lower().removesuffix(".md"): f for f in files}
    outbound: dict[Path, set[str]] = {}
    inbound: dict[Path, set[Path]] = {f: set() for f in files}
    broken: list[tuple[Path, str]] = []

    # Skip docs/scaffolding files that don't need to be wiki-linked
    skip_names = {"readme.md", "claude.md", "index.md", "license.md", "install.md",
                  "changelog.md", "skill.md", "applied-lessons.md", "active-context.md",
                  "about-you.md", "working-style.md", "task-board.md"}
    def is_scaffolding(f: Path) -> bool:
        if f.name.lower() in skip_names:
            return True
        if f.name.startswith("_"):  # _index, _starter, _decisions-log, etc.
            return True
        if "templates" in f.parts or "agents" in f.parts or "skills" in f.parts:
            return True
        return False

    for f in files:
        # Templates / examples / skill files contain placeholder wikilinks by design
        if is_scaffolding(f):
            continue
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        links = extract_wikilinks(text)
        outbound[f] = set(links)
        for link in links:
            key = link.lower().removesuffix(".md")
            tgt = stems.get(link.lower()) or paths_rel.get(key)
            if tgt is None:
                broken.append((f, link))
            else:
                inbound[tgt].add(f)
    orphans = [f for f in files if not outbound.get(f) and not inbound.get(f)
               and f.parent.name != "05-People" and not is_scaffolding(f)]
    oc = Check("Orphan notes", 10)
    oc.status = STATUS_FAIL if len(orphans) > 10 else (STATUS_WARN if orphans else STATUS_PASS)
    oc.detail = f"{len(orphans)} orphan notes found." if orphans else "No orphan notes."
    oc.items = [str(f.relative_to(vault)) for f in orphans[:20]]
    bc = Check("Broken wikilinks", 15)
    bc.status = STATUS_FAIL if len(broken) > 5 else (STATUS_WARN if broken else STATUS_PASS)
    bc.detail = f"{len(broken)} broken wikilinks." if broken else "All wikilinks resolve."
    bc.items = [f"{s.relative_to(vault)} -> [[{t}]]" for s, t in broken[:20]]
    return oc, bc


def check_frontmatter(vault: Path, files: list[Path]) -> Check:
    c = Check("Frontmatter compliance", 15)
    bad: list[str] = []
    for f in files:
        rel = f.relative_to(vault)
        if not any(str(rel).startswith(fld) for fld in FRONTMATTER_FOLDERS):
            continue
        if f.name.lower() in ("readme.md", "index.md"):
            continue
        if f.name.startswith("_"):  # _index, _starter, _decisions-log are scaffolding
            continue
        if "templates" in f.parts:  # templates ARE the frontmatter shape, exempt
            continue
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        fm = parse_frontmatter(text)
        if fm is None:
            bad.append(f"{rel} (no frontmatter)")
            continue
        missing = [k for k in REQUIRED_FM_KEYS if k not in fm]
        if missing:
            bad.append(f"{rel} (missing: {', '.join(missing)})")
    c.status = STATUS_FAIL if len(bad) > 5 else (STATUS_WARN if bad else STATUS_PASS)
    c.detail = f"{len(bad)} files with frontmatter issues." if bad else "All project/experiment/reference notes compliant."
    c.items = bad[:20]
    return c


def check_inbox(vault: Path) -> Check:
    c = Check("Inbox bloat", 5)
    inbox = vault / "00-Inbox"
    if not inbox.is_dir():
        c.status, c.detail = STATUS_FAIL, "00-Inbox missing."
        return c
    n = sum(1 for p in inbox.iterdir() if not p.name.startswith("."))
    if n > 20:
        c.status = STATUS_WARN
        c.detail = f"Inbox has {n} items (threshold 20). Process or archive."
    else:
        c.detail = f"Inbox holding {n} items."
    return c


def check_claude_md(vault: Path) -> Check:
    c = Check("CLAUDE.md present", 10)
    if (vault / "CLAUDE.md").exists():
        c.detail = "Root CLAUDE.md present."
    else:
        c.status = STATUS_FAIL
        c.detail = "Root CLAUDE.md missing — Claude Code will have no vault conventions to follow."
    return c


def check_skills(vault: Path) -> Check:
    c = Check("Skill directory", 5)
    d = vault / "08-Claude" / "skills"
    if not d.is_dir():
        c.status, c.detail = STATUS_WARN, "08-Claude/skills/ not found."
        return c
    n = sum(1 for p in d.iterdir() if p.is_dir() or p.suffix == ".md")
    c.detail = f"{n} skill(s) registered."
    return c


def check_memory(vault: Path) -> Check:
    c = Check("Memory hygiene", 10)
    lessons = vault / "08-Claude" / "memory" / "applied-lessons.md"
    if not lessons.exists():
        c.status, c.detail = STATUS_WARN, "08-Claude/memory/applied-lessons.md not found."
        return c
    age = datetime.now() - datetime.fromtimestamp(lessons.stat().st_mtime)
    if age > timedelta(days=30):
        c.status = STATUS_WARN
        c.detail = f"applied-lessons.md {age.days} days stale (>30)."
    else:
        c.detail = f"applied-lessons.md updated {age.days} days ago."
    return c


def folder_counts(vault: Path) -> dict[str, int]:
    counts: dict[str, int] = {}
    for child in sorted(vault.iterdir()):
        if child.is_dir() and not child.name.startswith(".") and child.name != "node_modules":
            counts[child.name] = sum(1 for _ in child.rglob("*.md"))
    return counts


def letter_grade(pct: float) -> str:
    for threshold, grade in [(93, "A"), (85, "B"), (75, "C"), (65, "D")]:
        if pct >= threshold:
            return grade
    return "F"


def render_markdown(checks: list[Check], counts: dict[str, int], score: int, total: int, grade: str, vault: Path) -> str:
    date = datetime.now().strftime("%Y-%m-%d")
    out: list[str] = [
        f"# Vault Audit — {date}", "",
        f"**Vault:** `{vault}`  ",
        f"**Score:** {score}/{total} ({score * 100 // total}%) — **Grade: {grade}**", "",
        "## Summary", "", "| Check | Weight | Status |", "|---|---|---|",
    ]
    out += [f"| {c.name} | {c.weight} | {c.status.upper()} |" for c in checks]
    out += ["", "## Folder counts", "", "| Folder | Markdown files |", "|---|---|"]
    out += [f"| {k} | {v} |" for k, v in counts.items()]
    out += ["", "## Details", ""]
    for c in checks:
        out += [f"### {c.name} — {c.status.upper()}", "", c.detail]
        if c.items:
            out.append("")
            out += [f"- {i}" for i in c.items]
        out.append("")
    out += ["## Recommended actions", ""]
    recs = [f"- Fix **{c.name}**: {c.detail}" for c in checks if c.status != STATUS_PASS]
    out += recs or ["- None. Vault is clean."]
    return "\n".join(out) + "\n"


def run(vault: Path) -> tuple[list[Check], dict[str, int]]:
    files = list_markdown_files(vault)
    checks = [check_folders(vault), check_heartbeat(vault)]
    orphan, broken = check_links(vault, files)
    checks += [orphan, broken, check_frontmatter(vault, files), check_inbox(vault),
               check_claude_md(vault), check_skills(vault), check_memory(vault)]
    return checks, folder_counts(vault)


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit an Operator's Vault.")
    ap.add_argument("--vault-path", default=".", help="Path to vault root (default: current dir).")
    ap.add_argument("--output", default=None, help="Report output path (default: 00-Inbox/vault-audit-{date}.md).")
    ap.add_argument("--json", action="store_true", help="Emit JSON to stdout instead of writing markdown.")
    args = ap.parse_args()

    vault = Path(args.vault_path).resolve()
    if not vault.is_dir():
        print(f"error: {vault} is not a directory", file=sys.stderr)
        return 2

    checks, counts = run(vault)
    total = sum(c.weight for c in checks)
    score = sum(c.earned for c in checks)
    grade = letter_grade(score * 100 / total)

    if args.json:
        payload = {
            "vault": str(vault),
            "date": datetime.now().strftime("%Y-%m-%d"),
            "score": score, "total": total, "grade": grade,
            "checks": [asdict(c) for c in checks],
            "folder_counts": counts,
        }
        print(json.dumps(payload, indent=2))
    else:
        md = render_markdown(checks, counts, score, total, grade, vault)
        out = Path(args.output) if args.output else vault / "00-Inbox" / f"vault-audit-{datetime.now().strftime('%Y-%m-%d')}.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(md, encoding="utf-8")
        print(f"Wrote {out} — Grade {grade} ({score}/{total})")

    if any(c.status == STATUS_FAIL for c in checks):
        return 2
    if any(c.status == STATUS_WARN for c in checks):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
