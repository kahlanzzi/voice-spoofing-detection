# AI usage log

**Snapshot:** 2026-12-18 · **Period:** October – 18 Dec 2026 · **Companion:** the
[AI ethics and usage reflection](../ai-usage-reflection.md) (why and how; risks; licensing) · **Source:**
the "AI assistance" line of every entry in the [project log](../project_log.md), which records the tool and
what it did for that piece of work.

## Summary

Of the 361 project-log entries (October to 18 Dec 2026), **306 carry an "AI assistance" line** naming the
tool and what it did; the other 55 have no such line. Counts below are entries that mention each tool (an entry can name more than one), counted by
script from `docs/project_log.md`.

| Month | Entries | With an AI line | Codex | Claude Code | Claude (chat) |
|---|---:|---:|---:|---:|---:|
| October | 113 | 71 | 38 | 27 | 30 |
| November | 128 | 118 | 44 | 65 | 19 |
| December (to 18th) | 120 | 117 | 61 | 8 | 46 |

ChatGPT was used once: it drafted the phrasing of five Stage 13 D32 answers, which Khalil confirmed
(Entry 339). Gemini/Antigravity could read the shared `AGENTS.md`, but no entry names it as the author of
an accepted artifact.

## Tools and their roles

Each member drove their own tool (Execution Plan §5.2); the log names the tool per entry, not the person
using it.

| Tool | What it did | What it never did |
|---|---|---|
| **Codex** (OpenAI) | Repository audits, implementation, tests, stage records (Stages 13, 15, 16), report sections, UML drafts | Approve, push or merge; run a governed research run |
| **Claude Code** (Anthropic) | Implementation and tests in the editor and terminal: research code, API, web app, deployment files | The same |
| **Claude (chat)** (Anthropic) | Line-by-line diff reviews, team messages, documentation patches delivered with a SHA-256 and an expected Git tree, planning drafts, this final folder | The same |
| **ChatGPT** (OpenAI) | Wording of five D32 answers (Entry 339) | The same |

## Standing instructions (the prompts every tool received)

The repository does not keep individual prompts. Every tool worked under the same standing instructions,
which are the closest record of how the tools were prompted:

1. **[`AGENTS.md`](../../AGENTS.md)** (D22, ADR 0003): the project brief and the hard rules, read by every
   tool at the start of a session: never open, score or plot the external dataset outside the guarded run;
   never commit audio, data or secrets; use synthetic data in tests; label evidence; no silent changes; AI
   never approves or merges.
2. **The working rules for Claude (chat)**, restated at the top of each new conversation in the hand-over
   notes Donia kept: ground truth over self-report (check the repository and raw outputs); step-by-step commands
   with the expected output and what to do if it differs; stop at the first error; deliver changes as
   patches with a hash and an expected tree; never push or merge; post-merge cleanup commands; the log is
   append-only; never record a result that has not happened.
3. **The task prompt** for each piece of work, written by its owner (for example, "draft the Stage 16 brief
   from the committed evidence; do not run any new analysis").

The one prompt recorded verbatim in this folder is the instruction used to compile the final backlog
([backlog.md](backlog.md), "How the requirements were elicited and validated").

## How AI outputs are flagged

- **In the project log:** every entry's "AI assistance" line says which tool produced which part (for
  example, "Codex drafted the brief; Claude (chat) checked the figures against the committed report").
- **In pull requests:** the description states the AI assistance and the reviewer checks the diff.
- **In the documents:** evidence labels separate what was checked against real output (`[verified]`) from
  what was stated by a person (`[stated by …]`), taken from a document (`[doc]`), or inferred
  (`[inference]`, `[hypothesis]`).
- **Direct outputs kept as AI wording** are named as such: for example, the five Stage 13 answers
  ("assistant-drafted and authorized", Entry 339), and Part E §E.0–§E.5 ("written by Donia from the
  repository", drafted with Claude, reviewed by Iheb).

## Corrections of AI output

The recorded cases where AI output was wrong, and how they were caught, are listed in the reflection:
[§3](../ai-usage-reflection.md#3-examples-where-ai-output-required-correction) (to 31 Oct) and
[§8](../ai-usage-reflection.md#8-update-for-the-final-submission-1-nov--18-dec-2026) (to 18 Dec).

## How to reproduce the counts

```bash
python - <<'PY'
import re, collections
t = open("docs/project_log.md", encoding="utf-8").read()
by = collections.defaultdict(collections.Counter)
for e in re.split(r"\n(?=### Entry )", t):
    m = re.match(r"### Entry (\d+|\?\?)\s*[—-]\s*.*?\((\d{4}-\d{2})-\d{2}", e)
    if not m:
        continue
    by[m.group(2)]["entries"] += 1
    ai = re.search(r"\*\*AI assistance[^*]*\*\*:?\s*(.*?)(?:\n- \*\*|\n\n|$)", e, re.S)
    if ai:
        low = ai.group(1).lower()
        by[m.group(2)]["ai"] += 1
        for k, p in [("codex", "codex"), ("claude code", "claude code"),
                     ("claude chat", r"claude \(chat\)|claude chat|claude\.ai")]:
            by[m.group(2)][k] += bool(re.search(p, low))
for k in sorted(by):
    print(k, dict(by[k]))
PY
```

Counts were taken on `main` at `d151a71` plus the final-submission branches; later entries change them.
