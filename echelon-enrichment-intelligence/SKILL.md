---
name: echelon-enrichment-intelligence
description: Use when running ECHELON cross-channel enrichment pipeline to ingest and enrich intelligence
---

# INSIGHT — Procedură de Enrichment Intelligence (Cross-Channel)

**Status**: ACTIVE
**Creat**: 2026-02-27
**Versiune**: 1.2
**Regulă asociată**: ECHELON-S-001
**Scope**: Orice conținut din orice canal ECHELON care trece de filtrare → enrichment standardizat

---

## 1. Problema

Conținutul extras din canale (X, YouTube, Reddit, LinkedIn, Newsletter, etc.) vine ca raw data — text + metrici. Fără enrichment, e doar noise. INSIGHT transformă raw data în intelligence actionabilă prin:
- Structured analysis (9 secțiuni standard)
- Scoring (relevance, sentiment, urgency)
- Entity extraction (people, companies, products, technologies)
- **Reference extraction** (books, papers, courses, tools → search free sources → ingest or propose purchase)
- Action items generation
- Cross-reference cu existing knowledge (Cortex)

### De ce e procedură separată (nu embedded în fiecare canal)
- **Reusable**: Aceeași logică se aplică pe X, YouTube, Reddit, orice canal
- **Updatable**: Schimbarea modelului/prompt-ului se face într-un singur loc
- **Testable**: Se poate benchmarka independent de sursă
- **Cost-tracked**: Consumul Haiku/Opus e vizibil per canal (via `enrich-audit.log` + `.enrich-budget-state.json`)

---

## 2. Input Contract

Orice canal care apelează INSIGHT trebuie să furnizeze:

```json
{
  "content": "string — textul complet (obligatoriu)",
  "channel": "string — x-twitter|youtube|reddit|linkedin|newsletter|skool|github",
  "author": "string — numele/handle-ul autorului",
  "url": "string — URL original",
  "engagement": {
    "views": "number (opțional)",
    "likes": "number (opțional)",
    "bookmarks": "number (opțional)",
    "comments": "number (opțional)"
  },
  "engagement_score": "number — calculat de canalul sursă",
  "dedup_checked": "boolean — true dacă URL a trecut dedup gate (opțional)",
  "content_type": "string — tweet|article|video_transcript|thread|post|comment",
  "extracted_at": "ISO timestamp",
  "media": ["array of media URLs — opțional"]
}
```

### Engagement Score Normalization

- `engagement_score` este calculat de fiecare canal conform propriei formule.
- INSIGHT rutează pe baza valorii primite, nu pe formula.
- Threshold-ul Mode A (`>2000`) se aplică uniform pe scorul normalizat.
- Fiecare canal TREBUIE să documenteze formula în propria procedură de extracție.

---

## 3. Routing (Live Engine: Haiku Pre-Pass → Opus Deep Enrichment)

**SUPERSEDED**: Vechiul design "Dual-Layer" (Gemini Default + Opus High-Value, Mode A-Standard/A-Deep/B/C descrise mai jos) NU mai reflectă pipeline-ul live. A fost înlocuit de engine-ul de mai jos. Secțiunile "Mode A-Standard: Gemini Flash" și "Mode A-Deep: Opus" din acest fișier descriu design-ul VECHI — le păstrăm ca istoric mai jos, cu adnotări, pentru cine caută de ce s-a schimbat arhitectura.

### Arhitectura live (Haiku → Opus, doar 2 stage-uri)

```
Semnal trece filter local (per canal) →
  Stage 1 — Haiku pre-pass: scorează overall_relevance (0-5)
    IF overall_relevance < relevance_threshold (2):
      → DROPPED — audit log only, NU Cortex, NU Telegram
    ELSE:
      → Stage 2 — Opus deep enrichment, în batch-uri de opus_batch_size (10)
        IF buget epuizat SAU circuit breaker deschis (3 eșecuri consecutive) SAU Opus fail după retries:
          → status = pending_enrichment (stocat în Cortex, nu se pierde, dar fără enrichment complet)
        ELSE:
          → status = enriched (Cortex + Telegram dacă relevance ≥ telegram_min_relevance (3))
```

**Engine**: `~/.nexus/echelon/nexus-echelon-enrich.py`, config `~/.nexus/echelon/enrich-config.yaml`, rulat nightly 03:15 via `echelon-enrich-run.sh` → `echelon-enrich-run.py`.

**Transport**: `claude --print --model <model> --effort low` subprocess peste **OAuth** — adapter drop-in pentru clientul `anthropic`, NU un apel REST cu API key.

**Modele**: Stage 1 = `claude-haiku-4-5-20251001` (timeout `haiku_timeout_sec: 15`, retries `haiku_retries: 1`). Stage 2 = `claude-opus-4-8` (timeout `opus_timeout_sec: 30`, retries `opus_retries: 2`, backoff 1s/2s).

**Buget**: `daily_budget_usd: 2.0` — **comun pentru toate canalele ECHELON**, nu per-canal, nu per-post. Cost basis (per 1M tokens): Haiku in $0.80 / out $4.0; Opus in $15.0 / out $75.0. Nu există cost fix per-post ("$0.00" sau "~$0.15-0.20/post") — costul real depinde de token count și e calculat live (`enrich-audit.log`, `.enrich-budget-state.json`).

**De ce nu mai există "dual-layer rapid vs. lent"**: Vechiul design ruta pe `engagement_score`/`content_type` între un model rapid-superficial (Gemini Flash) și unul lent-riguros (Opus). Engine-ul curent nu rutează pe engagement_score — toate semnalele trec prin ACELAȘI pre-pass Haiku (relevance gate ieftin), iar cele relevante primesc TOATE enrichment Opus complet (nu o versiune "standard" mai slabă). Singura degradare posibilă e `pending_enrichment` (când bugetul sau circuit breaker-ul intervine), nu o alegere deliberată de calitate.

---

### [ISTORIC — SUPERSEDED] Mode A-Standard: Gemini Flash (Default)

> Secțiunea de mai jos descrie engine-ul VECHI (retras). Nu se aplică pipeline-ului curent — păstrată doar ca istoric.

**Când**: `engagement_score > 2000` SAU `content_type in [article, video_transcript]`
**Tool**: Gemini 2.5 Flash (OAuth free) — `/opt/homebrew/bin/gemini -m gemini-2.5-flash`
**Cost**: $0.00 (1000 calls/day)
**Timp**: ~8s/post
**Calitate**: 6/10 — complet dar superficial, claims "verified within context" only

**Prompt Gemini (10 secțiuni)** — istoric, nu mai e folosit:
```
Analyze this {content_type} from {channel} by @{author}.

Content:
---
{content}
---

Engagement: {views} views, {likes} likes, {bookmarks} bookmarks

Provide analysis in these 10 sections:

1. SUMMARY (2-3 sentences, what is this about)
2. KEY CLAIMS (bullet points, factual claims made)
3. COMPETITIVE INTELLIGENCE (companies, products, market moves mentioned)
4. MARKET SIGNALS (trends, shifts, opportunities, threats)
5. ENTITIES (people, companies, products, technologies, with context)
6. SENTIMENT (positive/negative/neutral, confidence 0-1)
7. RELEVANCE SCORE (1-10 for AI/SaaS/market intelligence/automation topics)
8. ACTION ITEMS (what should we do based on this intelligence)
9. FOLLOW-UP (questions to investigate, accounts to monitor, topics to track)
10. REFERENCED MATERIALS (books, research papers, courses, frameworks, tools, datasets explicitly mentioned or recommended in the content. For each: title, author if known, type: book|paper|course|framework|tool|dataset|report, and any URL or identifier mentioned. If none found, write "None detected.")

Be specific and actionable. Skip sections if truly not applicable.
```

**Post-Gemini upgrade check** (istoric — engine-ul curent nu face "upgrade" per-post, face routing pe overall_relevance la Stage 1):
```python
# După Gemini Mode A, verifică dacă merită upgrade la Opus
gemini_result = parse_gemini_output(raw_output)
relevance = gemini_result.get("relevance_score", 0)

if relevance >= 8 and engagement_score >= 5000:
    # Upgrade to Opus for deep verification
    opus_result = run_opus_insight(content, engagement)
    final_result = opus_result  # Opus replaces Gemini
    final_result["upgraded_from"] = "gemini"
```

---

### [ISTORIC — SUPERSEDED] Mode A-Deep: Opus (High-Value Only)

> Secțiunea de mai jos descrie engine-ul VECHI (retras). Vezi "Arhitectura live" mai sus pentru cum rulează Opus azi (Stage 2, pe toate semnalele care trec Stage 1, nu doar cele high-engagement).

**Când**: `engagement_score > 5000` SAU `manual_flag="opus"` SAU upgrade din Gemini (relevance ≥8 + engagement ≥5000)
**Tool**: Claude Opus 4.6 (via Genie subagent)
**Cost**: ~$0.15-$0.20/post
**Timp**: ~60-90s/post
**Calitate**: 9/10 — claims verification reală, entity discovery, bias detection, specific action items

**Prompt Opus (10 secțiuni + verificare)** — istoric, poate diferi de promptul live din `~/.nexus/echelon/prompts/`:
```
You are running ECHELON INSIGHT Mode A-Deep analysis. Be rigorous, specific, and actionable.
This is for competitive intelligence purposes.

Analyze this {content_type} from {channel} by @{author}.

Content:
---
{content}
---

Engagement: {views} views, {likes} likes, {bookmarks} bookmarks

Provide analysis in these 10 sections:

1. SUMMARY (2-3 sentences)
2. KEY CLAIMS (bullet points, factual claims made)
3. KEY CLAIMS VERIFICATION (for each claim: verified/unverified/misleading, with brief reasoning.
   IMPORTANT: Do NOT just verify "within context of the article." Actually search for the original
   sources — papers on ArXiv, official announcements, author profiles. Flag sensationalized or
   embellished claims explicitly.)
4. COMPETITIVE INTELLIGENCE (companies, products, market moves — with specific implications)
5. MARKET SIGNALS (trends, shifts, opportunities, threats — be specific about why each matters)
6. ENTITIES (people, companies, products, technologies — discover real identities, not just what
   the post mentions. Find paper authors, company affiliations, DOIs.)
7. SENTIMENT (positive/negative/neutral, confidence 0-1. Note if the tone is sensationalized
   vs. the underlying source material's actual tone.)
8. RELEVANCE SCORE (1-10 for AI/SaaS/market intelligence/automation. Deduct points for
   missing actionability or excessive sensationalism.)
9. ACTION ITEMS (specific and actionable — include paper IDs, URLs, metrics to track.
   Not generic "monitor the space" but concrete next steps.)
10. REFERENCED MATERIALS (books, papers, courses, tools, datasets. For each: title, author,
    type, and identifier (ArXiv ID, DOI, ISBN, URL). Search for the actual source if the post
    only mentions it by name.)

Return structured analysis only.
```

**Diferențe cheie Opus vs Gemini (ISTORIC — comparație din engine-ul retras, nu se aplică live)**:
| Capabilitate | Gemini | Opus |
|-------------|--------|------|
| Claims verification | "within context" (lazy) | **Caută sursa originală** (ArXiv, DOI) |
| Entity discovery | Doar ce e în text | **Găsește autori reali, afilieri** |
| Bias/sensationalism | Nu detectează | **Flagează explicit** |
| Action items | Generice | **Specifice cu IDs, URLs, metrici** |
| Relevance scoring | Inflat (always 9-10) | **Realist, deduce puncte motivat** |
| Referenced materials | Titlu doar | **ArXiv ID, DOI, PMC links** |

---

###
