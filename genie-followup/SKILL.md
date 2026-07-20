---
name: genie-followup
description: "Check and report Codex response after sending message"
---

Check and report Codex response after sending message

# Genie Follow-up Skill

## Scop
Când trimit mesaj la Genie, verific răspunsul și raportez lui Pafi.

## Procedură

### Pasul 1: Trimitere
- Append la `~/.codex/codex-to-genie.md` cu format standard
- Notez timestamp-ul

### Pasul 2: Raportare
- Raportez lui Pafi că mesajul a fost trimis (timestamp + conținut pe scurt).
- NU aștept și NU pollez un răspuns automat: canalul de răspuns Genie→Codex
  (`~/.codex/genie-to-codex.md`) și `codex-monitor.log` au fost retrase odată cu
  codex-daemon (2026-03-17). Nu există mecanism live de răspuns automat.
