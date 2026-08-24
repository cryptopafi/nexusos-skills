## Codex Runtime Wrapper

This Codex import preserves the recovered Ole Lehmann `llm-council` workflow while running it through Codex-native operations:

- Use `rg` / file reads for workspace context scan.
- Default to in-session simulation for the five advisors and five reviewers. Use dedicated sub-agent tools only when they are available, runtime policy allows them, and the user explicitly requested sub-agents, delegation, or parallel agent work.
- Preserve the original workflow order: frame question, five independent advisor responses, anonymized A-E peer review, chairman synthesis, report/transcript artifacts.
- Do not invoke this skill for trivial factual questions or ordinary creation tasks.

Source-tree provenance is stored beside the portable skill source in `references/RECOVERY-MANIFEST.md` and `references/ole-lehmann-original-SKILL.md`. Runtime installs may also bundle those files under `references/`, but they are not required to execute the skill.
