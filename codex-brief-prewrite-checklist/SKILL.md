---
name: codex-brief-prewrite-checklist
description: "[DEPRECATED] Codex brief pre-write checklist — Codex nu mai primeste coding tasks (2026-03-17). Coding briefs → TECH via /nexusos; technical audits → /audit-codex."
status: DEPRECATED
deprecated_at: "2026-03-17"
replaced_by: "TECH via /nexusos (coding briefs) | /audit-codex (cross-model audit)"
---

> **ABORT: This skill is DEPRECATED (2026-03-17).**
>
> Do NOT execute any steps below. There are no more Codex briefs to pre-check —
> `~/.codex/genie-to-codex.md` is retired.
> - **Coding task** → dispatch to **TECH** via `/nexusos`
> - **Cross-model audit** → invoke `/audit-codex <target>`

## Historical Reference

This procedure (v1.0, rules CODEX-H-001 / DEV-H-013) enforced a LOAD-VERIFY-WRITE checklist before writing any Codex brief to `~/.codex/genie-to-codex.md`: load codex-brief-template.md v2.1, verify Goal/Context/Steps/Output/Success Criteria/Constraints/Safety sections, keep briefs under 100 lines with zero inline code. Origin lesson (2026-02-27): briefs m4-153/m4-154 were written with ~300 lines of inline code and had to be rewritten. The underlying dispatch flow was retired 2026-03-17. The transferable lesson — read the source-of-truth template before writing, never from memory — survives in general practice.
