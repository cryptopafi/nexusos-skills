# llm-council Portable Skill

Imported from the recovered Ole Lehmann `llm-council` skill and generated through FORGEBUILD portable-skill.

## Verify

Read-only verification, suitable for audits and mounted source trees:

```bash
scripts/verify.sh --no-write
```

Rebuild and verify generated artifacts:

```bash
scripts/verify.sh --rebuild
```

## Install

Install a generated runtime artifact with an explicit allowlist:

```bash
FORGEBUILD_INSTALL_ROOTS="$HOME/.codex/skills" \
  python3 scripts/forgebuild-portable-skill.py install . \
  --runtime codex \
  --dest "$HOME/.codex/skills/llm-council/SKILL.md"
```

```bash
FORGEBUILD_INSTALL_ROOTS="$HOME/.claude/skills" \
  python3 scripts/forgebuild-portable-skill.py install . \
  --runtime claude-code \
  --dest "$HOME/.claude/skills/llm-council/SKILL.md"
```

Runtime scanner scripts resolve relative to the installed `SKILL.md` directory, for example `scripts/check-html-report.sh` and `scripts/check-transcript-safety.sh` beside the skill file.

Optional environment overrides:

- `FORGEBUILD_HELPER`: optional path to `forgebuild-portable-skill.py`. The source tree bundles `scripts/forgebuild-portable-skill.py`; set this only to override the bundled helper.
- `CODEX_SKILL_VALIDATOR`: optional path to Codex `quick_validate.py`.
- `FORGEBUILD_CATALOG`: optional path to a runtime model catalog. The source tree bundles `scripts/runtime-catalog.yaml`.
- `FORGEBUILD_INSTALL_ROOTS`: required for helper `install` operations. Provide a colon-separated allowlist of runtime skill install roots.

The verifier intentionally does not assume Pafi-local tool paths. Set explicit environment variables only for machine-specific overrides.

Runtime dependencies: Bash, Python 3, `jq`, `shasum`, `awk`, `grep`, `sed`, and `mktemp`.
