# Grounded — AI answer grounding checker

Grounded checks answer claims against a source document. The verification engine is independent of FastAPI, uses evidence retrieval plus explicit consistency rules, and can optionally add a locally running Natural Language Inference (NLI) model. It makes no external LLM API calls.

## Local setup

### Backend (Python 3.10+)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API runs at `http://localhost:8000`; docs are at `/docs`. Check `GET /health`, or call `POST /api/verify` with `{"reference":"...","answer":"..."}`. The response includes atomic claim results, retrieved passages, rule findings, optional NLI output, and summary counts.

### Frontend (Node.js 18+)

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

Open the Vite URL (usually `http://localhost:5173`). Set `VITE_API_URL` if the API is hosted elsewhere.

## Verification and evaluation

From `backend`, run `pytest -q` for the tests and `python -m app.evaluate` for an expected-versus-actual report. Evaluation cases cover a supported semantic paraphrase, similar claims with subtle contradictions, a compound mixed answer, omitted conditions, negation, numeric and unit mismatches, time reference points, and morphological negation. Expected results live in `backend/scenarios.py`; the engine has no example-name or input-specific verdict branches.

The evaluation currently matches all 16 authored verdicts. During development, it first misread “no later than” as negation and let a condition from an unrelated retrieved sentence affect another claim. Those false positives led to explicit phrase handling and rule checks against the best evidence passage. This small authored set does not establish broad accuracy.

## Optional local NLI

The default setup is lightweight and does not load a model. To enable local inference:

```powershell
cd backend
pip install -r nli-requirements.txt
$env:NLI_ENABLED = "true"
$env:NLI_MODEL = "cross-encoder/nli-deberta-v3-small"
uvicorn app.main:app --reload
```

The model weights are downloaded and cached by Transformers on first use unless already present locally. For fully offline startup, preload the weights into the runtime cache or point `NLI_MODEL` at a local model directory. If optional dependencies or weights are missing, deterministic verification still runs and the claim reports NLI as unavailable. NLI is a fallible signal; it does not override rule-detected contradictions or omitted conditions.

## How decisions are made

Answer sentences and clear coordinated clauses become claims. A lightweight concept ranker retrieves up to three reference sentences. Rules inspect quantities and units, negation, before/after and reference events, mandatory/optional language, scope expansion, and conditions or exceptions. The optional NLI model predicts entailment, contradiction, or neutral for the best evidence. Similarity is used only to retrieve evidence; it does not itself prove support.

Verdicts are `SUPPORTED`, `PARTIALLY_SUPPORTED`, `CONTRADICTED`, `UNSUPPORTED_ASSUMPTION`, and `NOT_ENOUGH_EVIDENCE`. Every result includes its claim, evidence, NLI prediction when enabled, rule findings, and explanation.

## Limits

The clause splitter is heuristic and can mishandle nested clauses, lists, pronouns, or unusual coordination. Retrieval may miss paraphrased evidence that shares few concepts. The deterministic rules cover common patterns, not every date format, unit, linguistic negation, or policy exception. NLI models can also fail on scope, quantities, and long or conditional passages; scores are not calibrated guarantees. Review the cited evidence before relying on a verdict. A next step would be a broader human-reviewed evaluation set and targeted condition extraction, then measuring false support and false contradiction rates before changing thresholds.

## Deployment

- **Render:** Web Service root `backend`; build command `pip install -r requirements.txt`; start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Configure `CORS_ORIGINS` with the Vercel origin.
- **Vercel:** project root `frontend`; build command `npm run build`; output `dist`. Set `VITE_API_URL` to the Render service URL and redeploy.

The services deploy independently. Environment variable examples are in the backend and frontend `.env.example` files. Optional NLI increases memory, startup time, and deployment size; leave it disabled on constrained hosts.
