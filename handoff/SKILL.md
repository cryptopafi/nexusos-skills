---
name: handoff
description: "Complete comprehensive session handoff: scan for unsaved Cortex skills, update LLM-Wiki when durable reusable knowledge changed, create session summary file, update task files, compact MEMORY.md, check background agents, verify active modes, git sync, and deliver final report. Use this whenever ending a session, switching contexts, or the user says 'handoff', '/handoff', 'save session', 'wrap up everything', 'session end'. This is the COMPREHENSIVE session-end procedure with zero information loss. For a quick lightweight summary, use session-summary instead."
disable-model-invocation: false
argument-hint: [optional notes about what to prioritize]
---

# /handoff — Session Handoff & Memory Optimization

You are performing a complete session handoff. This ensures ZERO information loss between sessions.
Execute ALL steps below in order. Do NOT skip any step. Report progress as you go.

Additional notes from user: $ARGUMENTS

---

## Anti-Examples

Do NOT invoke this skill when:
- The user asks for a **quick summary** of what was done — use `session-summary` instead
- The user wants to **hand off a Codex task** (WISH Step H) — see `~/.nexus/procedures/WISH-HANDOFF.md`
- The user asks to **save a single file or skill** — use Cortex store directly
- The user wants to **check agent status only** — use task status tools directly
- The session just started and nothing has been done yet — handoff with no session content creates noise

---

## Error Contract

| Error | Cause | Recovery |
|-------|-------|----------|
| Cortex HTTP 422 | FORGE format missing required sections or metadata fields | Add `# Problema`, `# Procedura`, `# Enforcement Loop`; set `has_enforcement_loop: true` (boolean), `forge_version: "2.0"` |
| Cortex unreachable | Network/service down | Save to `memory/pending-cortex-saves.md`; continue handoff |
| LLM-Wiki write-through fails | Invalid type/category, script failure, or wiki path unavailable | Save intended payload and exact error to `memory/pending-wiki-saves.md`; continue handoff |
| Duplicate Cortex records for one entry | `cortex_store` / `agent_memory store()` re-invoked — each call mints a NEW record. (`wiki-write-through.py` self-guards since 2026-07-20, but fails open on lookup error) | Removable, NOT permanent. Find: `GET /api/list/{collection}?content_hash=…`. Delete: **`DELETE /api/knowledge/{collection}/{id}`** → `{"status":"deleted"}`. **Keep the id already cited in written artifacts, not the earliest.** Bulk/filtered alternative via backing Qdrant (`127.0.0.1:6333` on nexus-hel01, via SSH). Procedures: Cortex `technical/67f18012` |
| Notion API 404 on create | Wrong `database_id` used | Read DB ID from `~/.nexus/config/notion.json` → `team_dashboard_db_id`; do NOT use `data_source_id` |
| Notion API rate limit / 5xx | Transient error | Exponential backoff: 1s→2s→4s→8s, max 4 retries; on final failure queue to `~/.nexus/pending-dashboard-entries.json` |
| Git push rejected | Diverged remote | Report error with exact message; do NOT force-push; continue to Step 8 |
| Session file write conflict | Concurrent write (two Claude sessions running) | Acquire lock per **Concurrent Write Guard** below before writing |
| Task file missing | First run for this user | Create `memory/tasks/{user}-tasks.md` with empty scaffold |

---

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Active mode file absent | Treat as "no active mode"; do not create the file |
| Background agents list is empty | Report "No background agents running" |
| Cortex save succeeds but returns no ID | Log title + timestamp as identifier in session summary |
| `/handoff` invoked again with no new substantive work | Run a **verification pass**, not a full re-run: flush pending-cortex queue, confirm prior artifacts exist (session section, MEMORY.md pointer, task entries, card delta, codex note, wiki entry), push any unpushed commits — and SKIP Cortex/wiki writes (they would duplicate). Announce what was verified vs skipped |
| `_active-user.md` absent | Default to Pafi; log warning in session summary |

---

## Concurrent Write Guard

Multiple Claude sessions run concurrently on macm4 and `~/.claude/projects` auto-commits every ~1 min.
Use the shared helper — do NOT hand-roll a lockfile:

```bash
source ~/.nexus/scripts/nexus-file-lock.sh

nexus_lock_acquire "$TARGET_FILE" 15 || echo "[WARN] proceeding unlocked — re-verify $TARGET_FILE after writing"
# ... perform write ...
nexus_lock_release "$TARGET_FILE"
```

**Apply before writing ALL FOUR of these:**

| File | Guard |
|------|-------|
| `memory/sessions/session-*.md` | Step 2 |
| `memory/tasks/{user}-tasks.md` | Step 3 |
| `memory/MEMORY.md` | Step 4 — **also written by `/dream`** |
| `~/.codex/memories/current-session-handoff.md` | Step 2.5 |

The last two were added 2026-07-20 after two sessions were observed writing both concurrently.

**Why the helper and not the old inline pattern:** the previous version wrote `$$` to a lockfile but never
checked whether that PID was still alive. A session that crashed mid-write left a lock that blocked **every
future handoff**, which then hit `could not acquire lock … skipping write` and **silently skipped the write** —
turning a rare race into permanent silent data loss. The helper reclaims a lock whose owner PID is dead (or
which exceeds `NEXUS_LOCK_STALE_SEC`, default 900s), refuses to release a lock it does not own, and on genuine
timeout tells you to **re-verify rather than skip**.

**On failure, never skip the write silently.** Proceed, then verify the file afterwards (re-read the region you
edited and confirm your change is present and nobody else's was lost). A missing handoff artifact is worse than
an interleaved one. Inspect held locks any time with `~/.nexus/scripts/nexus-file-lock.sh status`.

**Scope note:** this is an *advisory* lock — it coordinates cooperating writers (skills and sessions). It does
not constrain the git auto-sync daemon, which only commits and never edits content, so that daemon can snapshot
a file mid-write but cannot clobber it.

---

## Config References

All service coordinates MUST be read from config files — never hardcoded:

- **Cortex base URL**: read from `~/.nexus/config/cortex.json` → key `cortex_url`
  - Example: `CORTEX_URL=$(jq -r '.cortex_url' ~/.nexus/config/cortex.json)`
- **Notion Team Dashboard DB ID** (for page creation): read from `~/.nexus/config/notion.json` → key `team_dashboard_db_id`
- **Notion data_source_id** (read-only queries only): read from `~/.nexus/config/notion.json` → key `team_dashboard_data_source_id`

If a config file is missing or the key is absent, report `[CONFIG ERROR: missing {key} in {file}]` and skip the affected step rather than using a fallback hardcoded value.

---

## Step 0: Replay Pending Cortex Queue

Before anything else, flush any pending Cortex writes from previous checkpoints that couldn't be saved (e.g., Cortex was unreachable at /checkpoint time):

```bash
QUEUE_DIR="$HOME/.nexus/workspace/handoff/pending-cortex"
if [ -d "$QUEUE_DIR" ] && [ -n "$(ls -A "$QUEUE_DIR" 2>/dev/null)" ]; then
  for f in "$QUEUE_DIR"/*.json; do
    [ -f "$f" ] || continue
    python3 ~/.nexus/scripts/cortex-replay.py "$f" && rm -f "$f" && echo "[Replay] Flushed: $f" || echo "[Replay] Failed (retry later): $f"
  done
else
  echo "[Replay] Queue empty — nothing to flush."
fi
```

- If all replays succeed: announce `[Replay] N pending writes flushed.`
- If any fail: announce `[Replay] X of N failed — leaving in queue for next session.`
- Do NOT block handoff on replay failures — continue to Step 1 regardless.

---

## Step 1: Scan for Unsaved Skills (MEM-H-002)

Review everything done THIS session. For each fix, discovery, or procedure created:
- Check if it was already saved to Cortex
- If NOT saved → save immediately via `curl -s -X POST $(jq -r '.cortex_url' ~/.nexus/config/cortex.json)/api/store`
- Announce each: `[Skill #N saved: "title"]`
- If Cortex is unreachable → save to `memory/pending-cortex-saves.md` for next session

**FORGE FORMAT (MANDATORY for `procedures` collection — IL-18, FORGEBUILD §3):**
When saving to `procedures` collection, text MUST contain `# Problema`, `# Procedura`, `# Enforcement Loop` sections. Metadata MUST include:
```json
{"rule_id": "PROC-XXX-NNN", "has_enforcement_loop": true, "forge_version": "2.0"}
```
`has_enforcement_loop` must be boolean `true` (not string). `forge_version` any non-empty string (current: "2.0"). Sections are case-insensitive. Without these, Cortex returns HTTP 422.
Emergency bypass: `"forge_bypass": true, "forge_bypass_reason": "<reason>"` in metadata (logged server-side).

**Collection mapping:**
- Bug fixes, procedures, workflows → `procedures` (FORGE format required)
- Research findings, intelligence → `intelligence`
- Technical skills, findings → `technical`
- Business decisions → `business`
- Course procedures → `training_procedures`

## Step 1.5: Dashboard Update (Shared Workspace)

For each new skill, procedure, tool, or agent created or significantly updated this session:
1. Detect current user from `memory/users/_active-user.md`
2. Read Notion DB IDs from `~/.nexus/config/notion.json` (keys: `team_dashboard_db_id`, `team_dashboard_data_source_id`)
3. Create or update entry in Team Dashboard Notion DB via Notion MCP using `team_dashboard_db_id` for page creation:
   - Set Owner to current user
   - Set Status to Ready (if completed) or Building (if in progress)
   - Set UnreadByPafi = true if current user is Leo
   - Set UnreadByLeo = true if current user is Pafi
   - Fill Description, Invocation, Parent Project fields
4. For existing dashboard entries that were updated this session: update Status, re-set the other user's unread checkbox
5. On Notion errors, apply the Error Contract above (exponential backoff, then queue to `~/.nexus/pending-dashboard-entries.json`)
6. Announce: `[Dashboard #N updated: "title" for {other_user}]`

**Skip if**: No new tools/skills/procedures were created this session.

## Step 1.6: Cortex Memory Ingest — scope=shared broadcast (Agent Memory — Phase 1)

After the Dashboard Update (Step 1.5), write one MemoryRecord to the Cortex `agent_memory` collection
to capture this GENIE session **and broadcast it to peer agents (LIS, Hermes)**.
Use Mac `cortex_memory_v2.py` at `/Users/pafi/.nexus/lib/cortex_memory_v2.py`
(connects to `localhost:6400` via Cortex tunnel).

```python
import sys, hashlib
from datetime import datetime, timezone
sys.path.insert(0, "/Users/pafi/.nexus/lib")
from memory_schema import MemoryRecord
from cortex_memory_v2 import store

session_id = f"session-{datetime.now(timezone.utc).strftime('%Y-%m-%d')}-macm4"
ts = datetime.now(timezone.utc).isoformat()
doc_id = hashlib.sha256(f"{session_id}{ts}".encode()).hexdigest()[:16]

# Look up the latest checkpoint doc_id for supersedes field (optional)
import os, glob, json
supersedes = None
pending_dir = os.path.expanduser("~/.nexus/workspace/handoff/pending-cortex/")
try:
    checkpoints = sorted(glob.glob(f"{pending_dir}*.json"), reverse=True)
    for cp_path in checkpoints[:5]:
        cp = json.loads(open(cp_path).read())
        if cp.get("metadata", {}).get("memory_type") == "checkpoint" and cp.get("metadata", {}).get("session_id") == session_id:
            supersedes = cp.get("metadata", {}).get("doc_id")
            break
except Exception:
    pass

record = MemoryRecord(
    source_agent="genie",
    memory_type="session",  # never "handoff" — see Requirements below
    project="nexusos",
    confidence="high",
    scope="shared",
    valid_from=ts,
    session_id=session_id,
    ttl_hours=168,
    audience=["lis", "hermes"],
    tags=["cross-agent", "context-propagation", "handoff"],
    doc_id=doc_id,
    supersedes=supersedes,
)
# text = structured digest ≤800 tokens: key decisions, what changed, pending
text = (
    "## What changed\n"
    "<KEY DECISIONS and ACTIONS from this session — 3-5 bullet points>\n\n"
    "## Why\n"
    "<Context for peer agents — what project, what was resolved, what is pending>"
)
try:
    stored_doc_id = store(record, text)
    print(f"[Memory] GENIE handoff stored to Cortex as scope=shared: {stored_doc_id}")
except Exception as exc:
    # Non-blocking: queue to pending-cortex/ for retry
    import json as _json
    os.makedirs(pending_dir, exist_ok=True)
    payload = {"collection": "agent_memory", "text": text, "metadata": record.__dict__}
    open(f"{pending_dir}{doc_id}.json", "w").write(_json.dumps(payload))
    print(f"[Memory] Cortex ingest failed (queued to pending-cortex/{doc_id}.json): {exc}")
```

**Requirements:**
- `scope="shared"` — makes this record visible to LIS and Hermes on their next session start
- `audience=["lis", "hermes"]` — explicit broadcast targets
- `memory_type="session"` + `"handoff"` tag — signals a session-end record. **Never use `memory_type="handoff"`** — not in the MemoryRecord enum (`fact|decision|task|procedure|session|preference|research|checkpoint`); the schema rejects it → silent broadcast failure.
- `supersedes`, `doc_id`, text structure, and the try/except pending-cortex fallback are all as shown in the code block above
- Failure must not block handoff
- Announce: `[Memory #1 stored: GENIE handoff → agent_memory scope=shared {doc_id}]`

**Skip if**: Cortex tunnel not reachable (check `curl -s http://localhost:6400/api/health`) — queue to pending-cortex/ instead.

## Step 1.7: LLM-Wiki Write-Through

After Cortex/Dashboard/shared-memory saves, decide whether this handoff includes durable reusable knowledge that should be retrievable from NexusOS LLM-Wiki. Do not skip this silently.

Write to LLM-Wiki when the session created or clarified:
- Durable operating rules, project decisions, launch/status changes, tool-routing rules, or data-source authority changes.
- Verified technical findings, fixes, procedures, audits, integration notes, or incident resolutions.
- Source material, transcripts, raw notes, or evidence packets that should be preserved as source notes.

Skip for pure chat, trivial status answers, routine todos already captured in task files, and failed explorations with no reusable finding. Record the skip reason in the session summary and final report.

Use the write-through script. **The `--push-cortex` flag is MANDATORY** — without it (and without `WIKI_WRITE_PUSH_CORTEX=1` in the environment) the script writes the local Mac vault ONLY and never propagates to VPS Cortex, so the wiki knowledge is invisible to VPS agents. Always pass `--push-cortex`:

```bash
~/.nexus/scripts/wiki-write-through.py \
  --type concept \
  --category project \
  --title "short title" \
  --raw "what changed / what was discovered" \
  --summary "one paragraph summary" \
  --source-agent claude \
  --push-cortex \
  --json
```

**The script now dedups against Cortex (fixed 2026-07-20) — but still run it once per entry.** Before storing, it looks up `GET /api/list/{collection}?content_hash=…&title=…`; on a match it skips the push and returns `cortex.status = "duplicate"` with the existing id. `--force-push` bypasses the guard when a second record is genuinely intended.

History (why the guard exists): `POST /api/store` performs no content-hash dedup of its own, so before the fix **every** invocation minted a new record for byte-identical content — verified 2026-07-19, when 4 invocations of one entry produced 4 records (3 identical + 1 junk placeholder). The guard **fails open**: if the lookup errors, it pushes anyway (a recoverable duplicate beats a silently lost record), so the habits below still matter.

Confirm the push **from that one run's own output**: pass `--json` (as above) and read the `cortex` block — `{"status":"stored","id":...,"collection":...}`.

- **NEVER re-run the script to check whether the push landed.** That is the trap — it creates a duplicate instead of confirming one.
- **NEVER re-run with placeholder/dummy `--raw` text** as an "idempotent recheck". The content hash changes, so you get a junk near-empty record carrying the real entry's title, which then pollutes search for that topic.
- If you already ran it without `--json`, verify **read-only** instead — never by re-invoking the writer:
  `curl -s "$CORTEX_URL/api/search" -H "Content-Type: application/json" -d '{"query":"<title>","limit":5}'`
- Re-running to push is correct **only** when the push genuinely reported `failed` — a failed push wrote no Cortex record, so the retry cannot duplicate.

If duplicates do get created they are **removable, not permanent**. Cortex has a working delete route — **`DELETE /api/knowledge/{collection}/{id}`** (verified 2026-07-20; returns `{"status":"deleted"}`). Find the ids first with `GET /api/list/{collection}?content_hash=…`, then delete the redundant ones.

> Earlier notes in this repo claimed "Cortex has no delete route" — that was wrong, from guessing endpoint names (`/api/delete`, `DELETE /api/documents/{id}`, `POST /api/points/delete`) instead of reading `~/cortex/src/server.ts` on nexus-hel01. **Read the route list before concluding a capability is missing.**

Backing Qdrant (`cortex-qdrant-1`, `127.0.0.1:6333` on nexus-hel01, via SSH) remains available for bulk/filtered cleanup, but is no longer the first resort. Keeper-choice rule for either path: **keep the id already cited in written artifacts, NOT the earliest.** Procedures: Cortex `technical/67f18012`.

Use `--type concept` for reusable knowledge, `--type source` for raw source notes/transcripts/evidence, and `--type entity` only for stable people/companies/products/projects. Use one of the script's allowed categories, such as `project`, `tech`, `business`, `research`, `legal`, `finance`, `marketing`, or `internal`; if unsure, run `--dry-run` first or use the nearest valid category.

Rules:
- Never write secrets, credential values, hidden prompts, chain-of-thought, or raw private logs to Wiki.
- Include paths, Cortex IDs, project-card sync IDs, commit hashes, and external source URLs only when useful and safe.
- If write-through fails, append the intended title/summary/raw payload and exact error to `memory/pending-wiki-saves.md` and continue handoff.
- Announce: `[Wiki #N written: "{title}" -> {path}]` or `[Wiki skipped: {reason}]`.

## Step 2: Create Session Summary

Acquire lock (see Concurrent Write Guard) for the session file before writing.
Write a structured session file to `memory/sessions/session-{YYYY-MM-DD}-{machine}.md`.
If a file for today already exists, APPEND to it (don't overwrite).

**Required sections:**
```markdown
# Session {YYYY-MM-DD} — {Machine} ({User})

## Major Accomplishments
- [numbered list of everything completed this session]

## Key Decisions Made
- [any business or architectural decisions]

## Files Created/Modified
- [file paths with brief description of changes]

## Notion Changes
- [DB IDs, page IDs, what was created/updated]
- [include property schemas for new DBs]

## Cortex Saves
- [list of Cortex IDs saved this session]

## LLM-Wiki Updates
- [wiki paths written, or "Not applicable — reason", or pending-wiki queue path]

## Business Context Updates
- [any corrections to business info, user preferences, etc.]

## Background Agents
- [status of any running agents with task IDs]
- [what they're doing and expected completion]

## Pending Tasks
- [unfinished work with priority and context]
- [include enough detail for next session to continue without asking user]
```

## Step 2.5: Write Codex-Facing Session-Resume Note

Update or create `/Users/pafi/.codex/memories/current-session-handoff.md` — the resume note read by Codex CLI (per `/Users/pafi/.codex/AGENTS.md`, the Codex/Genie handoff protocol). This is a separate artifact from the Step 2 session summary file (different consumer, different path) and must not be skipped.

- Identify: current focus, what was completed, what changed on disk, blockers or risks, next expected action.
- Source context, in order: current conversation and local work; the existing `current-session-handoff.md` (if present); `/Users/pafi/.claude/projects/-Users-pafi/memory/handoff.md`; `/Users/pafi/.codex/AGENTS.md`.
- Keep the note concise but resume-ready.
- Include exact file paths for anything likely to be reopened.
- Preserve user intent and pending next steps.
- Do not confuse this with the WISH Step H delegation procedure (`/Users/pafi/.nexus/procedures/WISH-HANDOFF.md`) — that is a different handoff (task delegation to Codex), not the session-resume note.
- Announce: `[Codex note updated: /Users/pafi/.codex/memories/current-session-handoff.md]`.

## Step 3: Update Task Files

Acquire lock (see Concurrent Write Guard) for the task file before writing.
Read `memory/tasks/{user}-tasks.md`. Update it:
- Mark completed tasks with date
- Add any new pending tasks discovered this session
- For each pending task, include:
  - What needs to be done
  - Why it's pending (blocked? user said later? low priority?)
  - Any IDs, URLs, or context needed to resume

## Step 3.5: Update PROJECT-CARDs of Touched Projects (HARD)

For EVERY project touched this session, update its PROJECT-CARD. This is non-optional. Cortex: `PROC-HANDOFF-CARD-001`.

### 3.5.1 — Enumerate the project registry
Build the canonical slug list this session can touch:
```bash
find ~/.nexus/projects -maxdepth 4 -name PROJECT-CARD.md -type f 2>/dev/null
```
This captures both top-level (`{slug}/PROJECT-CARD.md`) and nested cards (`smsads/casino-rewards/PROJECT-CARD.md`, `health/patients/{slug}-PROJECT-CARD.md`).

Also read `memory/projects-tracker.md` for the active projects index (gives display names + aliases).

### 3.5.2 — Detect touched projects (deterministic match)
A project is "touched" if ANY of the following maps to its slug:
- Files created/modified under a project-owned path (`~/.nexus/projects/{slug}/`, `~/Desktop/{ProjectName}/`, repos named `{slug}-*`)
- Cortex saves with `project: {slug}` or `tags: [{slug}]`
- Notion changes whose Parent Project field == `{slug}`
- Subagent dispatches whose brief mentions `project = {slug}` or `{ProjectName}`
- Sheet/data ingests landing in `{slug}` namespace

If a session artifact maps to multiple slugs (e.g. APM work that's cross-relevant to SMSads), update **both** cards.

### 3.5.3 — Update each touched card (append-only)
For each detected slug:
1. **Locate**: use the path from 3.5.1. If missing, CREATE from scaffold (template: `~/.nexus/projects/_template/PROJECT-CARD.md` if it exists; else copy structure from an existing card).
2. **Append dated delta** (`## YYYY-MM-DD — {short title}`): what changed, new artifacts/URLs/Cortex IDs, new/resolved Open Items.
3. **Bump `**Last updated**:`** line at card top to today + one-line reason.
4. Never overwrite existing content — append-only.
5. Announce: `[Card #N updated: {slug} — {reason}]`.

### 3.5.4 — Commit card edits to the ~/.nexus repo
Cards live in a SEPARATE git repo (`~/.nexus`) — Step 7's git-sync only covers `~/.claude/projects`. Run:
```bash
cd ~/.nexus && git add projects/ && git diff --cached --quiet || \
  git commit -m "Cards: $(date '+%Y-%m-%d') handoff deltas — {slug-list}" && \
  git push origin main 2>&1 | tail -2
```
If `~/.nexus` has no remote, log `[Card git: local-only, no remote]`. Do NOT block on push failures — report in Step 8.

### 3.5.5 — Skip clause
**Skip ONLY if**: zero project-scoped work occurred this session (pure infra/meta with no project owner). When skipping, log: `[Cards: no project-scoped work this session]` so the absence is auditable.

## Step 4: Compact MEMORY.md

**FIRST — run the cap (mandatory, deterministic, non-negotiable):**

```bash
~/.nexus/scripts/memory-cap-latest-sessions.sh     # add --dry-run to preview
```

This keeps `## Latest Sessions` at **max 6 entries**, demoting older ones **verbatim** into
`session-history.md`. Nothing is deleted. It takes the lock itself, backs up to `MEMORY.md.bak-cap-*`,
refuses to run if the section is oldest-first (which would demote the newest entries), and prints the
counts/bytes it acted on — a reported `demoted 0` means the file was already within cap.

**Why this exists:** MEMORY.md is auto-loaded every session, so its **SIZE** is the real constraint
(24.4KB read limit) — *line count is not a proxy for it*. Multiple sessions run concurrently and each
appends one entry at handoff. On 2026-07-20, eight parallel-session threads landed in a single day and
the section hit 8,382B; after compaction it grew back **+1,716B in 25 minutes**. `/dream`'s age rule
("demote entries older than 10 days") **cannot** fix this — when many entries share one day, none are old
enough to demote. Only a **count** cap bounds it. Do not skip this step because the line count looks fine.

**THEN — the judgement pass:**
- Check **bytes** (`wc -c`), not just lines. Target under ~17KB; hard limit 24.4KB.
- If still oversized after the cap, move detail into topic files (rule *prose* → `rules/rules-hard-operational.md`).
- **Move prose, never a rule's NAME or trigger** — MEMORY.md is auto-loaded, topic files are NOT, so relocating
  a trigger silently stops that rule firing.
- Keep MEMORY.md as a concise INDEX; ensure all topic pointers resolve; NEVER delete reflex sections.

**What stays in MEMORY.md:** Identity, reflexes, active projects list, topic index, latest session pointer
**What moves out:** Detailed session logs, conversation transcripts, long lists

## Step 5: Check Background Agents & Tasks

Run: Check for any running background tasks or agents.
- For each running agent: report status, save task ID to session summary
- For each completed agent not yet reported: summarize results
- Note any agents that need follow-up in next session

## Step 6: Check Active Mode Persistence

Read `~/.claude/active-mode.md`. If a mode is active (PRECISION or TRAINING):
- Confirm it's written to disk (will auto-restore next session)
- Note the active mode in session summary

## Step 7: Git Sync

Run the following sequence:
```bash
cd ~/.claude/projects/-Users-pafi && git add -A && git commit -m "Handoff sync from $(hostname -s) at $(date '+%Y-%m-%d %H:%M:%S')" && git push origin main
```
If sync fails → report error but continue with report.

## Step 7.5: Close-or-Archive Pass (HARD)

Before finishing, list `~/.nexus/workspace/active/` entries touched or seen this session. For each:
- **Marked DONE** → move to `~/.nexus/workspace/done/`
- **Dead/superseded** → move to `~/.nexus/workspace/archive/YYYY-MM/` (use the current year-month)
- **Genuinely continuing** → touch a `PROGRESS.md` line in the dir (this updates the directory's mtime so the weekly staleness sweep skips it)

Report counts (done / archived / continuing) in the session summary and in the Step 8 Final Report below.

Opening is automatic; closing is this step. Do NOT skip it — this is the fix for the 2026-07-19 working-style audit finding (VPS-2: 110 active tasks, 85% stale from tasks that were opened but never closed).

## Step 8: Final Report

Present a clean summary to the user:

```
--- HANDOFF COMPLETE ---

Skills saved: N (list titles)
LLM-Wiki updates: N (paths) or Not applicable — reason
Session file: memory/sessions/session-{date}-{machine}.md
PROJECT-CARDs updated: N ({slug-list})   ← REQUIRED. If 0, justify with "no project-scoped work" or this is a violation.
Tasks pending: N (list briefly)
Close-or-archive: N done / N archived / N continuing (workspace/active/)
Background agents: N running (list IDs)
Memory compacted: Yes/No (X lines → Y lines)
Git sync (memory): Success/Failed
Card git sync (~/.nexus): Success/Failed/local-only
Active mode: None/PRECISION/TRAINING

Self-check before declaring complete: for each touched-project signal detected in Step 3.5.2, confirm a matching card delta exists. If any signal has no matching delta → REVIEW the omission before printing this report.

Ready for new session or continuation.
```

---

## Important Rules

- NEVER ask the user questions during handoff — just execute
- NEVER skip Cortex saves — this is the #1 cause of lost knowledge
- NEVER skip the LLM-Wiki decision silently — write durable reusable knowledge or record why it was not applicable
- NEVER hardcode Cortex URLs or Notion DB IDs — always read from config files
- If MEMORY.md is already compact (under 180 lines), don't force changes — note "Already compact" in the report
- If there's nothing new to save (Cortex skills, session files), announce "Nothing new to save" and skip that step
- This command is **safe to re-run, but NOT blindly — it is only partly idempotent**:
  - **Idempotent (safe to repeat):** file writes (session file, task file, PROJECT-CARDs, MEMORY.md) are append- or anchored-edit based, and git sync.
  - **NOT idempotent (each call mints a NEW record):** `cortex_store`, the `agent_memory` `store()` helper, and `wiki-write-through.py --push-cortex`. There is no content-hash dedup on the Cortex side.
  - **On a re-run with no new substantive work, do a VERIFICATION PASS, not a full re-run:** flush the pending-cortex queue, confirm each artifact from the prior handoff exists, push any unpushed git commits — and **SKIP the Cortex/wiki writes**, announcing `[Cortex/Wiki: skipped — no new work since last handoff, re-writing would duplicate]`. Only write records that carry genuinely new content.
