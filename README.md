# 🏥 ABHA Strong

**Cutting handwritten-prescription data entry in Indian government hospitals from days to seconds.**

Under the Ayushman Bharat Digital Mission (ABDM), every patient should have a digital health record linked to their ABHA ID. In practice, government hospitals still rely on handwritten prescriptions, and converting them into digital records can take **2–3 days** because of manual data-entry backlogs. ABHA Strong is a working prototype of an edge-to-cloud pipeline that closes this gap:

1. Scan a handwritten prescription (mock edge-AI HTR).
2. A Physician Assistant verifies and approves the extracted data in one click.
3. The approved record is synced (mock FHIR payload) and the patient is placed in a live, priority-sorted triage queue.

Built for the **Prompt Wars** hackathon by Hack2Skill and Hoollow.

## ✨ Features

- **Mock HTR Scanner:** upload a prescription scan and receive structured JSON (patient name, age, severity, prescribed drug). The ML model is bypassed with hardcoded responses for the prototype.
- **PA Approval Dashboard:** human-in-the-loop verification with editable fields and input validation, so no unverified data reaches the record.
- **Mock ABDM FHIR Sync:** on approval, a FHIR R4-style Bundle (`Patient` + `MedicationRequest`) is generated and displayed.
- **Dynamic Triage Queue:** a live SQLite-backed queue sorted by a transparent scoring formula (see [TRIAGE_LOGIC.md](TRIAGE_LOGIC.md)).

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.9+ |
| UI | Streamlit |
| Database | SQLite (local, file-based) |
| Data handling | pandas |
| API routing | FastAPI (mocked routing; represented in the architecture, not run as a server) |

## 🏗️ Architecture

```
Handwritten Rx scan → Mock HTR (edge) → Parsed JSON → PA Dashboard (human approval)
        → triage_score calculation → SQLite queue → Live Triage Queue + mock FHIR sync
```

## 🚀 Run Locally (3 steps)

1. **Clone the repo:** `git clone <your-repo-url> && cd <your-repo-folder>`
2. **Install dependencies:** `pip install -r requirements.txt`
3. **Start the app:** `streamlit run app.py`

Then open the URL shown in the terminal (usually http://localhost:8501).

## 🎬 Demo Flow

1. Open **Mock HTR Scanner** and upload any image or PDF.
2. Open **PA Dashboard**, review or edit the fields, and click **Approve & Sync to ABDM**.
3. Open **Live Triage Queue** to see the patient ranked by priority.

## ⚠️ Prototype Scope

- Handwriting recognition is mocked with hardcoded JSON; no real ML model is run.
- The ABDM/FHIR sync is simulated and makes no network calls.
- SQLite storage on Streamlit Community Cloud is ephemeral and resets when the app restarts.

## 📄 License

MIT