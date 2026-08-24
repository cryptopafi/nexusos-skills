# Claude Council Full Ingestion Recovery Manifest

Date: 2026-06-06
Video: https://youtube.com/shorts/5My8Bfi72c4?is=7q_-8t3hDsR7VdAz
Canonical video: https://www.youtube.com/watch?v=5My8Bfi72c4
Video ID: 5My8Bfi72c4

## Recovery Status

Status: RECOVERED

Recovered the full Claude Code `llm-council` skill text referenced by the video. The video itself did not expose the skill link directly in the caption/description/comments, but frame OCR revealed the source attribution and related article. Web search then found the public Google Doc and mirrored Gist containing the full `SKILL.md`.

## Primary Recovered Source

- Original public Google Doc from Ole Lehmann thread:
  `https://docs.google.com/document/d/e/2PACX-1vSvw_Mk4iq4DkeMM3YVcvHgkzY-bsmnkXBC2TaEVBUDMjU4RtwDrKdxenpc-x7Vnzw5THGA4wVJd-LX/pub`
- Extracted local text:
  `ole-lehmann-google-doc-extracted.txt`
- Raw published Google Doc HTML:
  `ole-lehmann-google-doc-published.txt`
- Mirror Gist:
  `https://gist.github.com/ciphertxt/291fd4ea0077093de17df6f9ad5e4e58`
- Local Gist raw:
  `Claude-Council-SKILL.gist.md`

Only `ole-lehmann-original-SKILL.md` and this recovery manifest are bundled with portable skill installs by default. The Google Doc HTML, extracted text, MP4, OCR frames, cloned repos, and other ingestion artifacts are external provenance preserved in the Hermes Upgrade source bundle, not required runtime dependencies.

The recovered skill includes:

- Frontmatter for `name: llm-council`
- Trigger policy: `council this`, `run the council`, `war room this`, `pressure-test this`, `stress-test this`, `debate this`
- Good/bad question routing
- Five advisors: Contrarian, First Principles Thinker, Expansionist, Outsider, Executor
- Workspace context scan and neutral framing step
- Five parallel advisor sub-agents
- Anonymous A-E peer review by five reviewers
- Chairman synthesis
- HTML report generation
- Markdown transcript generation
- Example product-decision council
- Important notes on parallelism, anonymization, chairman dissent, trivial question avoidance, and visual reporting

## Additional Public Implementations Preserved

- `repos/YonasValentin-llm-council/`
  - Git HEAD: `c906d33f862509dbf2fbf6f290ba537d8f7fb8d3`
  - Full Claude Code skill package with `SKILL.md`, advisor prompts, reviewer prompts, chairman prompts, anonymization reference, examples, and report/transcript templates.
- `repos/karpathy-llm-council/`
  - Git HEAD: `92e1fccb1bdcf1bab7221aa9ed90f9dc72529131`
  - Original multi-model LLM Council app lineage. This is not the same Claude Code skill, but it is the upstream methodology the skill adapts.

## YouTube Extraction Artifacts

- Full yt-dlp metadata + 237 comments:
  `youtube-metadata-comments.json`
- Downloaded MP4:
  `video/5My8Bfi72c4-android.mp4`
- Sampled frames:
  `frames/frame-001.png` through `frames/frame-038.png`
- OCR output:
  `ocr/frames-ocr-summary.md`

Comment scrape result:

- Total comments: 237
- Need-like comments: 208
- Link comments: 0
- Interesting non-link comments: 2

Video frame OCR result:

- Frame OCR confirmed source context not visible in transcript:
  - `Ole Lehmann`
  - `How to finally trust Claude's advice (LLM Council skill)`
  - `aisolo.beehiiv.com/subscribe`
- OCR did not find a better direct download URL than the public Google Doc/Gist route.

## Relationship to NexusOS

NexusOS already has a stronger `/council` implementation and procedure:

- Cortex: `PROC-COUNCIL-DESIGN-001`
- Existing LLM-Wiki concept: `Claude Council`
- Existing LLM-Wiki concept: `Multi-Agent Advisory`
- Existing LLM-Wiki concept: `Peer-Review Agents`

The recovered external skill is useful as source/lineage and lightweight Claude Code reference. It should not overwrite NexusOS `/council` without audit because NexusOS adds stronger gates: cross-model routing, anti-collusion checks, evidence citation, cost ledger, privacy checks, and test coverage.

## Hashes

```text
b3805d7f3fcf3f1d02005e02f90744d2664b1ef38411a86a33cb841ce818e462  Claude-Council-SKILL.gist.md
f0c07af7cb30ea257bc128df3b2c9de10034f750cf9ce3f0e66579fe9083c9f9  ole-lehmann-google-doc-extracted.txt
b10a97830ca43f9bcb218244732041e7312fc499342d3f42170aac12acd7ae05  ole-lehmann-google-doc-published.txt
dbb96a4ceb30729728076400a97f0aef1fd6638ce930ef53d2d78f3ed95fab63  ole-lehmann-x-thread-threadnavigator.html
c8330e1575cddad1a7a1e6027f152e37658dad246caaa711f6db4091fe16eaf2  skaile-council-page.html
e1fc9e8b407a3c42889c192518c1d7932f85905d14ebe4112fe257c2e7a5e6e3  youtube-metadata-comments.json
e2a84cc894b02b3d9796df81df5d400b25895dfd67c02f8d28f0a5e1be36bd9b  video/5My8Bfi72c4-android.mp4
```
