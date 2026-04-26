# vault-auditor

A 321-line Python script that grades your Obsidian vault A through F. Standard library only. Zero dependencies. Zero network calls. Runs anywhere Python 3.10+ exists.

## What it does

Point it at any Obsidian vault (or any folder of markdown files) and it checks 10 dimensions of vault health:

| Check | What it catches |
|---|---|
| Folder structure | Missing required folders |
| Heartbeat staleness | Your "active context" file hasn't been touched in 3+ days |
| Orphan notes | Markdown files with zero inbound or outbound wikilinks |
| Broken wikilinks | `[[links]]` that point to files that don't exist |
| Frontmatter compliance | Missing `title`, `created`, or `type` in YAML frontmatter |
| Inbox bloat | More than 20 items sitting in your inbox folder |
| CLAUDE.md presence | Whether your vault has a root configuration file |
| Skill directory | How many Claude Code skills are registered |
| Memory hygiene | Whether your applied-lessons file has been updated recently |
| Folder counts | File count per top-level folder |

Outputs a markdown report with a letter grade (A/B/C/D/F), per-check pass/warn/fail, and a prioritized list of what to fix.

## Usage

```bash
# Basic audit — writes report to 00-Inbox/vault-audit-YYYY-MM-DD.md
python audit.py --vault-path /path/to/your/vault

# JSON output to stdout
python audit.py --vault-path . --json

# Specify custom output path
python audit.py --vault-path . --output /tmp/my-report.md
```

## Example output

```
$ python audit.py --vault-path ~/my-vault
Wrote /Users/you/my-vault/00-Inbox/vault-audit-2026-04-25.md — Grade B (80/95)
```

The report looks like this:

```markdown
# Vault Audit — 2026-04-25

**Score:** 80/95 (84%) — **Grade: B**

| Check | Weight | Status |
|---|---|---|
| Folder structure | 15 | PASS |
| Heartbeat staleness | 10 | WARN |
| Orphan notes | 10 | PASS |
| Broken wikilinks | 15 | PASS |
| ...
```

[Full sample report](sample-report.md) | [JSON output](sample-output.json)

## Works on any vault

This isn't locked to a specific vault template. It works on:
- Any Obsidian vault
- Any folder of markdown files with wikilinks
- Logseq, Dendron, or plain markdown directories
- Vaults with 10 files or 10,000 files

The folder-structure check looks for a standard operator layout (00-Inbox, 02-Areas, etc.) but scores as a warning, not a failure, if your structure is different.

## No dependencies

```
python audit.py --help
```

That's it. No `pip install`, no `npm`, no Docker. If you have Python 3.10+, you have everything you need.

## Exit codes

- `0` — all checks passed (Grade A)
- `1` — warnings found (Grade B-C)
- `2` — failures found (Grade D-F)

Use in CI/CD: `python audit.py --vault-path . --json && echo "vault is healthy"`.

## Why I built this

I run my entire work system out of an Obsidian vault with Claude Code. The biggest problem was silent drift — notes become orphans, wikilinks break, the heartbeat goes stale, the inbox bloats. None of that shows up until you go looking for something and can't find it.

This script is the "go looking" step, automated. I run it weekly and it catches everything I'd miss.

## Related

I also built a full vault template with 6 Claude Code skills, templates, and this auditor pre-installed. If you want the complete operator setup: [The Operator's Vault ($29)](https://buy.stripe.com/14AfZie0vgNQ4OreNZdwc02)

If you're a small business owner trying to figure out AI without hiring a consultant: [Don't Hire an AI Consultant ($79)](https://buy.stripe.com/6oU3cw2hN414ft58pBdwc01)

## License

MIT. Use it however you want. Star if it's useful.
