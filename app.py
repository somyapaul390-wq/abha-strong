import json
import sqlite3
import uuid
from datetime import datetime, timezone

import pandas as pd
import streamlit as st

DB_PATH = "abha_strong.db"

SEVERITY_LABELS = {1: "Routine", 2: "Severe", 3: "Critical"}

# Hardcoded mock HTR (handwritten text recognition) responses.
# The ML model is bypassed; one record is picked per upload so demos look varied.
MOCK_HTR_RESPONSES = [
    {
        "patient_name": "Aarav Sharma",
        "age": 6,
        "severity": 3,
        "severity_label": "Critical",
        "prescribed_drug": "Amoxicillin 250mg Syrup, 5ml every 8 hours",
        "source": "mock-edge-htr-v0",
    },
    {
        "patient_name": "Sunita Devi",
        "age": 71,
        "severity": 2,
        "severity_label": "Severe",
        "prescribed_drug": "Metformin 500mg, twice daily after meals",
        "source": "mock-edge-htr-v0",
    },
    {
        "patient_name": "Rahul Verma",
        "age": 34,
        "severity": 1,
        "severity_label": "Routine",
        "prescribed_drug": "Paracetamol 500mg, thrice daily for 3 days",
        "source": "mock-edge-htr-v0",
    },
]


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------
def get_connection() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_name TEXT NOT NULL,
                age INTEGER NOT NULL,
                severity INTEGER NOT NULL CHECK (severity BETWEEN 1 AND 3),
                triage_score INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'approved'))
            )
            """
        )
        conn.commit()


def calculate_triage_score(severity: int, age: int) -> int:
    age_modifier = 100 if (age < 12 or age > 65) else 0
    return (severity * 100) + age_modifier


def insert_approved_record(patient_name: str, age: int, severity: int) -> tuple[int, int]:
    score = calculate_triage_score(severity, age)
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO queue (patient_name, age, severity, triage_score, status)
            VALUES (?, ?, ?, ?, 'approved')
            """,
            (patient_name, age, severity, score),
        )
        conn.commit()
        return cursor.lastrowid, score


def fetch_live_queue() -> pd.DataFrame:
    with get_connection() as conn:
        return pd.read_sql_query(
            "SELECT * FROM queue WHERE status='approved' "
            "ORDER BY triage_score DESC, id ASC",
            conn,
        )


def build_fhir_payload(record_id: int, name: str, age: int, severity: int,
                       score: int, drug: str) -> dict:
    """Mock FHIR R4 Bundle that mimics an ABDM sync payload."""
    return {
        "resourceType": "Bundle",
        "type": "transaction",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "entry": [
            {
                "resource": {
                    "resourceType": "Patient",
                    "id": f"abha-{record_id}",
                    "name": [{"text": name}],
                    "extension": [{"url": "age", "valueInteger": age}],
                }
            },
            {
                "resource": {
                    "resourceType": "MedicationRequest",
                    "status": "active",
                    "intent": "order",
                    "medicationCodeableConcept": {"text": drug},
                    "subject": {"reference": f"Patient/abha-{record_id}"},
                    "priority": SEVERITY_LABELS.get(severity, "Routine").lower(),
                    "note": [{"text": f"triage_score={score}"}],
                }
            },
        ],
    }


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def page_scanner() -> None:
    st.header("📄 Mock HTR Scanner")
    st.caption(
        "Edge-AI handwritten prescription scanner (ML bypassed for the prototype: "
        "returns a hardcoded JSON response)."
    )

    uploaded = st.file_uploader(
        "Upload a scan of a handwritten prescription",
        type=["png", "jpg", "jpeg", "pdf"],
    )

    if uploaded is not None:
        file_bytes = uploaded.getvalue()
        file_key = f"{uploaded.name}-{len(file_bytes)}"

        # Only create a new scan when a different file is uploaded.
        if st.session_state.get("last_file_key") != file_key:
            mock = MOCK_HTR_RESPONSES[len(file_bytes) % len(MOCK_HTR_RESPONSES)]
            st.session_state["parsed"] = dict(mock)
            st.session_state["scan_id"] = uuid.uuid4().hex
            st.session_state["last_file_key"] = file_key
            st.session_state.pop("last_sync", None)

        st.success("Scan processed in simulated edge mode.")
        if uploaded.type and uploaded.type.startswith("image/"):
            st.image(file_bytes, caption=uploaded.name, width=300)
        st.subheader("Parsed JSON output")
        st.json(st.session_state["parsed"])
        st.info("Open **PA Dashboard** in the sidebar to verify and approve this record.")
    else:
        st.info("Upload a prescription image or PDF to simulate the scan.")


def page_dashboard() -> None:
    st.header("🩺 Physician Assistant Dashboard")

    parsed = st.session_state.get("parsed")

    if parsed is None:
        last_sync = st.session_state.get("last_sync")
        if last_sync:
            st.success(
                f"✅ Synced to ABDM (mock). Record #{last_sync['record_id']} approved "
                f"with triage score {last_sync['score']}."
            )
            st.subheader("FHIR payload (mock)")
            st.json(last_sync["payload"])
            st.info("Check the **Live Triage Queue** to see the updated priority order.")
        else:
            st.warning("No pending scan. Upload a prescription in **Mock HTR Scanner** first.")
        return

    st.caption("Verify the AI-extracted fields. Edit anything that looks wrong, then approve.")
    sid = st.session_state["scan_id"]

    name = st.text_input("Patient Name", value=str(parsed["patient_name"]), key=f"name_{sid}")
    age_text = st.text_input("Age", value=str(parsed["age"]), key=f"age_{sid}")
    severity_text = st.text_input(
        "Severity (1 = Routine, 2 = Severe, 3 = Critical)",
        value=str(parsed["severity"]),
        key=f"sev_{sid}",
    )
    drug = st.text_input("Prescribed Drug", value=str(parsed["prescribed_drug"]), key=f"drug_{sid}")

    if st.button("Approve & Sync to ABDM", type="primary"):
        errors = []
        if not name.strip():
            errors.append("Patient name cannot be empty.")
        if not drug.strip():
            errors.append("Prescribed drug cannot be empty.")

        age = None
        try:
            age = int(age_text.strip())
            if not 0 <= age <= 120:
                errors.append("Age must be between 0 and 120.")
        except ValueError:
            errors.append("Age must be a whole number.")

        severity = None
        try:
            severity = int(severity_text.strip())
            if severity not in (1, 2, 3):
                errors.append("Severity must be 1, 2, or 3.")
        except ValueError:
            errors.append("Severity must be 1, 2, or 3.")

        if errors:
            for err in errors:
                st.error(err)
            return

        record_id, score = insert_approved_record(name.strip(), age, severity)
        payload = build_fhir_payload(record_id, name.strip(), age, severity, score, drug.strip())

        st.session_state["last_sync"] = {
            "record_id": record_id,
            "score": score,
            "payload": payload,
        }
        st.session_state["parsed"] = None
        st.rerun()


def page_queue() -> None:
    st.header("🚨 Live Triage Queue")
    st.caption("Sorted by triage_score (highest first), then arrival order (id ascending).")

    df = fetch_live_queue()

    col1, col2 = st.columns(2)
    col1.metric("Patients waiting", len(df))
    col2.metric("Top triage score", int(df["triage_score"].max()) if not df.empty else 0)

    if df.empty:
        st.info("The queue is empty. Approve a prescription in the PA Dashboard.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)

    st.button("🔄 Refresh queue")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    st.set_page_config(page_title="ABHA Strong", page_icon="🏥", layout="wide")
    init_db()

    st.sidebar.title("🏥 ABHA Strong")
    st.sidebar.caption("Handwritten prescription to ABDM, in seconds.")
    page = st.sidebar.radio(
        "Navigation",
        ["Mock HTR Scanner", "PA Dashboard", "Live Triage Queue"],
    )

    if page == "Mock HTR Scanner":
        page_scanner()
    elif page == "PA Dashboard":
        page_dashboard()
    else:
        page_queue()


if __name__ == "__main__":
    main()