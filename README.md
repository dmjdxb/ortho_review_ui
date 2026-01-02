# Ortho Evidence Review UI

Human-in-the-loop review interface for clinical claim candidates.

---

## Governance

```
┌─────────────────────────────────────────────────────────────────┐
│                     GLOBAL SYSTEM RULE                          │
│  "This UI is a GLASS WINDOW, not an evaluator"                 │
│                                                                 │
│  NO inference. NO scoring. NO auto-approval. NO AI decisions.  │
│  Display verbatim text. Collect explicit human decisions.      │
└─────────────────────────────────────────────────────────────────┘
```

### Absolutely Forbidden

- Semantic inference or NLP classification
- Scoring, ranking, or confidence values
- Auto-approval of any claim
- Text modification or summarization
- AI-based suggestions or recommendations

### Required

- All approvals require explicit human input
- All rejections require human-provided reason (min 10 chars)
- Text is displayed verbatim (no modification)

---

## Installation

```bash
cd ortho_review_ui
pip install -r requirements.txt
```

---

## Configuration

Set environment variables (optional):

```bash
# Ingestion service URL (default shown)
export REVIEW_UI_INGESTION_SERVICE_URL="https://orthoevidenceingestion-production.up.railway.app"

# Default reviewer ID for demo
export REVIEW_UI_DEFAULT_REVIEWER="demo_reviewer"
```

---

## Usage

```bash
streamlit run app.py
```

Open http://localhost:8501 in your browser.

---

## Features

### Dashboard
- Pending candidate count
- Session statistics (approved/rejected)
- Service connection status
- Reviewer ID configuration

### Review Screen
- One candidate at a time (focused review)
- Progress indicator ("Candidate 3 of 18")
- Verbatim claim text display
- Approve / Reject / Skip actions

### Approval Form
- Condition ID (singular, validated)
- Claim type selection (enum)
- Optional reason field

### Rejection Form
- Mandatory reason (min 10 characters)
- Character count feedback

---

## Claim Types

Valid claim types for approval:

- `intervention_effect`
- `diagnostic_accuracy`
- `prognostic_factor`
- `risk_factor`
- `epidemiology`

---

## API Endpoints Used

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `GET /health` | Health check | Service status |
| `GET /v1/candidates/queue` | Get pending | Queue of candidates |
| `GET /v1/candidates/{id}` | Get candidate | Full candidate details |
| `GET /v1/sources/{id}` | Get source | Paper metadata |
| `POST /v1/review/{id}/approve` | Approve | Submit approval |
| `POST /v1/review/{id}/reject` | Reject | Submit rejection |

---

## System Architecture

```
research_ingest_agent (CLI)
       ↓
ortho_evidence_ingestion (API + DB) ← canonical source of truth
       ↓
ortho_review_ui (Streamlit) ← THIS PROJECT
       ↓
Human reviewer → approve/reject decisions
       ↓
ortho_evidence_ingestion (stores decisions)
```

---

## License

MIT
