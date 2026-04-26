# Vault Audit — 2026-04-13

**Vault:** `/Users/operator/my-vault`  
**Score:** 84/95 (88%) — **Grade: B**

## Summary

| Check | Weight | Status |
|---|---|---|
| Folder structure | 15 | PASS |
| Heartbeat staleness | 10 | WARN |
| Orphan notes | 10 | WARN |
| Broken wikilinks | 15 | FAIL |
| Frontmatter compliance | 15 | PASS |
| Inbox bloat | 5 | WARN |
| CLAUDE.md present | 10 | PASS |
| Skill directory | 5 | PASS |
| Memory hygiene | 10 | PASS |

## Folder counts

| Folder | Markdown files |
|---|---|
| 00-Inbox | 24 |
| 01-Doctrine | 6 |
| 02-Areas | 31 |
| 03-Experiments | 4 |
| 04-Context | 3 |
| 05-People | 12 |
| 06-References | 48 |
| 07-Archive | 67 |
| 08-Claude | 14 |

## Details

### Folder structure — PASS

All required and optional folders present.

### Heartbeat staleness — WARN

active-context.md is 5 days stale (>3 day threshold).

### Orphan notes — WARN

3 orphan notes found.

- 06-References/old-article-stub.md
- 02-Areas/hobbies/half-written-note.md
- 06-References/dump-from-chat.md

### Broken wikilinks — FAIL

7 broken wikilinks (threshold 5).

- 02-Areas/work/weekly-review.md -> [[Q1-okrs]]
- 02-Areas/work/weekly-review.md -> [[team-roster-2025]]
- 01-Doctrine/decision-log.md -> [[vendor-shortlist]]
- 06-References/tools.md -> [[obsidian-plugin-list]]
- 06-References/tools.md -> [[nvim-setup]]
- 03-Experiments/ai-workflow.md -> [[claude-prompt-archive]]
- 03-Experiments/ai-workflow.md -> [[ollama-benchmarks]]

### Frontmatter compliance — PASS

All project/experiment/reference notes compliant.

### Inbox bloat — WARN

Inbox has 24 items (threshold 20). Process or archive.

### CLAUDE.md present — PASS

Root CLAUDE.md present.

### Skill directory — PASS

6 skill(s) registered.

### Memory hygiene — PASS

applied-lessons.md updated 11 days ago.

## Recommended actions

- Fix **Heartbeat staleness**: active-context.md is 5 days stale (>3 day threshold).
- Fix **Orphan notes**: 3 orphan notes found.
- Fix **Broken wikilinks**: 7 broken wikilinks (threshold 5).
- Fix **Inbox bloat**: Inbox has 24 items (threshold 20). Process or archive.
