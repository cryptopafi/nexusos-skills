---
name: codex-queue-model-fix
description: "[DEPRECATED] Codex queue model fix — Codex coding queue retired 2026-03-17, nu mai exista taskuri de reparat. Coding briefs → TECH via /nexusos; technical audits → /audit-codex."
status: DEPRECATED
deprecated_at: "2026-03-17"
replaced_by: "TECH via /nexusos (coding briefs) | /audit-codex (cross-model audit)"
---

> **ABORT: This skill is DEPRECATED (2026-03-17).**
>
> Do NOT execute any steps below. The Codex coding queue no longer exists.
> - **Coding task** → dispatch to **TECH** via `/nexusos`
> - **Cross-model audit** → invoke `/audit-codex <target>`

## Historical Reference

This fix applied when queued Codex tasks appeared DONE instantly (duration=1s, JSON error in logs) because the `**Model**:` field named a nonexistent model (e.g. gpt-4.1): replace with a valid gpt-5.x-codex model and re-mark Status PENDING. The queue and its model list (gpt-5.6-sol era) were retired with the coding-dispatch flow on 2026-03-17.
