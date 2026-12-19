import json
import os
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from groq import Groq
from hindsight_client import Hindsight

# Load .env from the same folder as this file (not the terminal's working folder).
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=True)

HINDSIGHT_URL = os.getenv("HINDSIGHT_BASE_URL", "http://localhost:8888").strip()
BANK_ID = os.getenv("HINDSIGHT_BANK_ID", "incident-response-agent").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip()

st.set_page_config(page_title="Incident Response Agent", page_icon="🚨", layout="wide")
st.title("🚨 Incident Response Agent")
st.caption("AI-assisted software incident investigation using Hindsight long-term memory and Groq.")

@st.cache_resource
def get_hindsight_client():
    return Hindsight(base_url=HINDSIGHT_URL, timeout=60.0)

@st.cache_resource
def get_groq_client(api_key: str, model: str):
    if not api_key:
        return None
    return Groq(api_key=api_key)

def ensure_memory_bank(client):
    try:
        client.create_bank(
            bank_id=BANK_ID,
            name="Incident Response Agent",
            background=(
                "Stores historical software incidents, symptoms, investigation "
                "findings, likely causes, and resolutions to support future investigations."
            ),
        )
        return True, "Memory bank created."
    except Exception as exc:
        message = str(exc).lower()
        if "already exists" in message or "409" in message or "conflict" in message:
            return True, "Existing memory bank connected."
        return False, str(exc)

def retrieve_memories(client, query: str):
    result = client.recall(
        bank_id=BANK_ID,
        query=query,
        max_tokens=2500,
        budget="mid",
    )
    return [item.text for item in getattr(result, "results", []) if getattr(item, "text", None)]

def analyze_incident(groq_client, incident, memories):
    if groq_client is None:
        raise RuntimeError("Groq API key is missing. Add GROQ_API_KEY to your .env file and restart Streamlit.")

    memory_context = "\n\n".join(memories) if memories else "No relevant previous incidents were retrieved."
    prompt = f"""
You are a careful software reliability and incident-response assistant.
Analyze this incident. Treat causes as hypotheses, not confirmed facts.
Do not invent logs, metrics, or events. Do not recommend destructive actions.
Clearly distinguish historical memory from current incident evidence.

INCIDENT
Title: {incident['title']}
Severity: {incident['severity']}
Affected service: {incident['service']}
Symptoms: {incident['symptoms']}

RETRIEVED HINDSIGHT MEMORIES
{memory_context}

Return these sections:
1. Incident summary
2. Possible root causes (ranked as hypotheses)
3. Evidence and reasoning
4. Safe investigation steps
5. Preventive measures
6. What additional evidence would confirm or reject each hypothesis
"""
    response = groq_client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": "You are an experienced site reliability engineering assistant. Be evidence-based and cautious."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.3,
    )
    return response.choices[0].message.content or "The model returned an empty response."

def save_incident(client, incident, analysis):
    memory = f"""
Incident title: {incident['title']}
Severity: {incident['severity']}
Affected service: {incident['service']}
Symptoms: {incident['symptoms']}
Investigation analysis:
{analysis}
Recorded at: {datetime.now(timezone.utc).isoformat()}
"""
    return client.retain(
        bank_id=BANK_ID,
        content=memory,
        context="Historical software incident investigation and resolution knowledge",
        metadata={
            "incident_title": incident["title"],
            "severity": incident["severity"],
            "service": incident["service"],
        },
        retain_async=False,
    )

def load_samples():
    path = BASE_DIR / "sample_incidents.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []

with st.sidebar:
    st.header("System status")
    st.write("Hindsight URL")
    st.code(HINDSIGHT_URL)
    st.write("Memory bank")
    st.code(BANK_ID)
    st.success("Groq key configured") if GROQ_API_KEY else st.error("Groq key missing")
    st.info("Start Docker Desktop and the Hindsight container before investigating.")

investigate_tab, memory_tab, about_tab = st.tabs(
    ["🔍 Investigate incident", "🧠 Incident memory", "ℹ️ About"]
)

with investigate_tab:
    st.subheader("Submit a software incident")
    with st.form("incident_form"):
        title = st.text_input("Incident title", placeholder="Database Connection Failure")
        severity = st.selectbox("Severity", ["Low", "Medium", "High", "Critical"], index=2)
        service = st.text_input("Affected service", placeholder="user-auth-service")
        symptoms = st.text_area(
            "Incident symptoms",
            placeholder="Describe errors, user impact, and recent changes...",
            height=160,
        )
        submitted = st.form_submit_button("Investigate with memory", type="primary")

    if submitted:
        if not title.strip() or not service.strip() or not symptoms.strip():
            st.warning("Please complete the title, affected service, and symptoms.")
        elif not GROQ_API_KEY:
            st.error("Groq API key is missing. Add GROQ_API_KEY to your .env file and restart Streamlit.")
        else:
            incident = {
                "title": title.strip(),
                "severity": severity,
                "service": service.strip(),
                "symptoms": symptoms.strip(),
            }
            try:
                hindsight = get_hindsight_client()
                with st.spinner("Connecting to Hindsight and retrieving related memories..."):
                    ok, message = ensure_memory_bank(hindsight)
                    if not ok:
                        raise RuntimeError(f"Hindsight memory bank error: {message}")
                    memories = retrieve_memories(
                        hindsight,
                        f"{incident['title']}. {incident['service']}. {incident['symptoms']}",
                    )
                st.subheader("Hindsight memory results")
                if memories:
                    st.success(f"Retrieved {len(memories)} relevant memory result(s).")
                    for i, memory in enumerate(memories, 1):
                        with st.expander(f"Historical memory {i}"):
                            st.write(memory)
                else:
                    st.info("No relevant historical incidents were retrieved. This may be a new incident.")

                groq_client = get_groq_client(GROQ_API_KEY, GROQ_MODEL)
                with st.spinner("Groq is preparing the investigation report..."):
                    analysis = analyze_incident(groq_client, incident, memories)

                st.session_state["current_incident"] = incident
                st.session_state["current_analysis"] = analysis
                st.session_state["incident_saved"] = False
                st.subheader("🤖 Investigation report")
                st.markdown(analysis)
            except Exception as exc:
                st.error(f"Investigation failed: {exc}")

    if "current_incident" in st.session_state and "current_analysis" in st.session_state:
        if not st.session_state.get("incident_saved", False):
            if st.button("💾 Save incident to Hindsight memory"):
                try:
                    with st.spinner("Saving incident to Hindsight..."):
                        save_incident(
                            get_hindsight_client(),
                            st.session_state["current_incident"],
                            st.session_state["current_analysis"],
                        )
                    st.session_state["incident_saved"] = True
                    st.success("Incident successfully submitted to Hindsight.")
                except Exception as exc:
                    st.error(f"Memory storage failed: {exc}")
        else:
            st.success("This incident has been saved to Hindsight.")

with memory_tab:
    st.subheader("Search historical incidents")
    query = st.text_input("Search incident memory", placeholder="database timeout errors")
    if st.button("Search Hindsight memory"):
        if not query.strip():
            st.warning("Enter a search query.")
        else:
            try:
                with st.spinner("Searching Hindsight memories..."):
                    results = retrieve_memories(get_hindsight_client(), query.strip())
                if results:
                    st.success(f"Found {len(results)} relevant memory result(s).")
                    for i, item in enumerate(results, 1):
                        st.markdown(f"**Memory {i}**")
                        st.write(item)
                        st.divider()
                else:
                    st.info("No matching memories found.")
            except Exception as exc:
                st.error(f"Memory search failed: {exc}")

    st.divider()
    st.subheader("Sample incidents")
    for sample in load_samples():
        with st.expander(sample["title"]):
            st.write("Severity:", sample["severity"])
            st.write("Service:", sample["service"])
            st.write("Symptoms:", sample["symptoms"])
            st.write("Status:", sample["status"])

with about_tab:
    st.subheader("About this project")
    st.markdown(
        """
**Incident Response Agent** is an AI-assisted tool for investigating software incidents.

- **Hindsight** stores historical incident knowledge and retrieves relevant memories.
- **Groq** generates evidence-based investigation suggestions.
- **Streamlit** provides the user interface.

The system provides hypotheses and investigation guidance, not confirmed root-cause diagnoses.
Validate recommendations against your actual logs, metrics, traces, and operational procedures.
"""
    )
    st.caption("HackwithHyderabad 4.0 | Engineering & DevOps")
