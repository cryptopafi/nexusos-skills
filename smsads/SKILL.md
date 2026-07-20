---
name: smsads
description: Run the SMSads unified pipeline chain (P1-P4) for market/vertical analysis
user_invocable: true
---

# /smsads — SMSads Pipeline Chain

Run the full SMSads pipeline chain (P0 Market Discovery -> P1 Vertical Scanner -> P2 Offer Finder -> P3 Competitor Spy -> P4 Network Scout) and present the unified launch brief.

## Usage

```
/smsads <market> [vertical] [--depth <level>] [--offer-url URL] [--skip p0,p3]
```

Examples:
- `/smsads bolivia` — discover everything automatically (P0 auto-selects best vertical); uses the free default depth `gpt-5.6-sol`
- `/smsads bolivia trading_forex` — force a specific vertical
- `/smsads ecuador --depth pro` — paid Sonar research (~$0.01/query)
- `/smsads romania betting --offer-url https://marathonbet.com`

## Input Validation

Before executing, validate:

| Field | Rule | Reject if |
|-------|------|-----------|
| market | Non-empty string, alphanumeric + underscores | Missing or contains spaces/special chars |
| vertical | Alphanumeric + underscores only | Contains spaces or special chars |
| --depth | One of: `standard`, `pro`, `gemini`, `gemini-cli`, `gemini3`, `gemini3.1`, `gpt-5.6-sol` (default) | Any other value |
| --offer-url | Must start with `https://` | Malformed URL or `http://` |
| --skip | Comma-separated subset of `p0,p1,p2,p3,p4` | Unknown pipeline IDs |

If validation fails: stop, tell the user exactly which parameter is invalid, and show the correct format.

> **Depth note (migrated 2026-07-19):** The default is now `gpt-5.6-sol` (free/included, routed through `codex exec --model gpt-5.6-sol` via `shared.nexus_utils.call_flash_gemini_cli`). `gemini-cli` and `gemini3` are **retired** — they remain valid argparse choices but raise `EnvironmentError` if explicitly requested, because the Gemini OAuth CLI is dead. `smsads-chain.py` accepts the full set above; `market_discovery.py` (P0) accepts a narrower set: `standard`, `pro`, `gemini`, `gemini-cli`, `gpt-5.6-sol` (no `gemini3`/`gemini3.1`).

## Instructions

1. Parse the user's request to extract market, optional vertical, and flags.
2. Run the pipeline chain:

```bash
cd ~/.nexus/projects/smsads/pipelines && python3 smsads-chain.py --market {market} [--vertical {vertical}] [--depth {depth}] {extra_flags}
```

3. Read the generated launch brief markdown file from the JSON output's `brief` field.
4. Present the launch brief content directly in the conversation.
5. Highlight the **Launch Recommendation** section as the key takeaway.
6. If P0 ran, mention how many verticals/networks were discovered vs the static default of 5.

## Parameters

| Parameter | Required | Description |
|-----------|----------|-------------|
| market | Yes | Target market (bolivia, romania, ecuador, burkina_faso, etc.) |
| vertical | No | Primary vertical — if omitted, P0 auto-discovers the best one |
| --depth | No | Research model: `gpt-5.6-sol` (free/included via `codex exec`, **default**), `gemini3.1` (Gemini 3.1 Pro Preview, OpenRouter), `gemini` (~$0.03/q OpenRouter), `pro` (Perplexity **Sonar Pro** via OpenRouter, ~$0.01/q), `standard` (Perplexity **Sonar** via OpenRouter, ~$0). Perplexity access is Sonar / Sonar Pro via OpenRouter **only** — deep research (`sonar-deep-research`) is never used. **Retired:** `gemini-cli`, `gemini3` (Gemini OAuth CLI dead — still accepted by argparse but raise `EnvironmentError` if explicitly requested). |
| --offer-url | No | Specific offer URL for P3 competitor analysis |
| --skip | No | Comma-separated pipelines to skip (p0, p1, p2, p3, p4) |
| --delphi-output-path | No | Path to pre-run Delphi D2 output for market enrichment (Genie pre-dispatch). Sets `delphi_enriched: true` in P0 output. If path does not exist, gracefully falls back to standard P0. |
| --adapter | No | Data adapter override (auto, static, csv, perplexity, ahrefs, similarweb) |

## Output

The chain generates:
- P0 discovery report (verticals, networks, offers found) in `~/.nexus/projects/smsads/pipeline-runs/`
- Individual P1-P4 outputs (CSV + MD)
- A unified launch brief: `launch_brief_{market}_{vertical}_{date}.md`
- Cortex storage in `business_clickwin` collection

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| P0 finds zero verticals | Abort with message: "P0 returned no verticals for {market}. Try `--adapter perplexity` or specify vertical manually." |
| `brief` field missing from chain JSON output | Read the most recent `launch_brief_*.md` in the pipeline-runs directory as fallback |
| `--skip p0` with no vertical provided | Abort: "P0 skipped but no vertical specified. Add `vertical` argument or remove `--skip p0`." |
| chain script not found at expected path | Abort: "smsads-chain.py not found. Run `/nexusos` to check system health." |
| market name contains space (e.g., `burkina faso`) | Reject at input validation. Instruct to use underscore: `burkina_faso`. |

## Error Contract

| Error | Source | Response |
|-------|--------|----------|
| `ModuleNotFoundError` | Python dependency missing | "Missing dependency. Install the module named in the error: `pip3 install <module>`" |
| `PerplexityAPIError` / rate limit | Perplexity API | Retry once after 5s. If still failing, fall back to `--depth standard` and notify user. |
| `FileNotFoundError` on brief path | Pipeline output missing | Report which pipeline failed (from JSON `status` field) and show partial outputs available. |
| Non-zero exit code from chain script | Pipeline crash | Show last 20 lines of chain stderr. Do not present partial brief as complete. |
| Cortex store fails | MCP unavailable | Log warning, continue — Cortex save is non-blocking for this skill. |

## Anti-Examples

**Do NOT do these:**

- `/smsads` with no market — always requires at least a market name.
- Running individual pipeline skills (`/smsads-vertical-scanner`, `/smsads-offer-finder`) when the user says `/smsads` — this skill runs the unified chain, not individual steps.
- Presenting a partial brief (only P1 output) as a full launch brief when P2-P4 also ran — always present the final unified `launch_brief_*.md`.
- Re-running a paid depth (`pro`, `gemini`, `gemini3.1`) for a market already run this session — reuse the existing brief unless explicitly requested.
- Skipping the Launch Recommendation highlight step — it is the primary takeaway and must always be surfaced.