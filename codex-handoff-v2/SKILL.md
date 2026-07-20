---
name: codex-handoff-v2
description: "[DEPRECATED] Codex handoff briefs — Codex nu mai primeste coding tasks (2026-03-17). Coding briefs → TECH via /nexusos; technical audits → /audit-codex."
status: DEPRECATED
deprecated_at: "2026-03-17"
replaced_by: "TECH via /nexusos (coding briefs) | /audit-codex (cross-model audit)"
---

> **ABORT: This skill is DEPRECATED (2026-03-17).**
>
> Do NOT execute any steps below. Do NOT write to `~/.codex/genie-to-codex.md`.
> - **Coding brief** → dispatch to **TECH** via `/nexusos`
> - **Cross-model audit** → invoke `/audit-codex <target>`

## Historical Reference

This skill previously generated self-contained Codex briefs written to `~/.codex/genie-to-codex.md`, with model routing by task size (gpt-5.x-codex tiers) and delivery metadata in `~/.codex/handoff-status.json`. The Codex coding-dispatch daemon was retired 2026-03-17; the TECH dev team replaced it.
