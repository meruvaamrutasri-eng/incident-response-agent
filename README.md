# Incident Response Agent

An AI-assisted software incident investigation application for the Engineering & DevOps category. It combines Hindsight long-term memory, Groq language-model inference, and a Streamlit interface.

## Features

- Submit an incident title, severity, affected service, and symptoms.
- Retrieve relevant historical incidents from Hindsight before analysis.
- Ask Groq to produce an evidence-based investigation report.
- Save the investigation to Hindsight for future recall.
- Search the incident memory bank.
- Explore included sample incidents.

## Architecture

1. Streamlit collects incident details.
2. Hindsight recalls potentially relevant historical incident knowledge.
3. Groq analyzes the current incident together with retrieved memories.
4. The user reviews the report and explicitly saves it to Hindsight.
5. Future investigations can retrieve that saved knowledge.

## Requirements

- Windows 10/11 or another OS capable of running Python and Docker
- Python 3.10+
- Docker Desktop with Docker Compose
- A Groq API key

## Setup (Windows / PowerShell)

1. Extract the ZIP into a folder.
2. Open that folder in VS Code.
3. Copy `.env.example` and name the copy `.env`.
4. Open `.env` and set `GROQ_API_KEY` to your own newly generated key. Do not share it or commit `.env` to GitHub.
5. Open Docker Desktop and wait until it is running.
6. In the project folder, open PowerShell and run:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
docker compose config --quiet
docker compose up -d
streamlit run app.py
```

Open the local Streamlit address shown in the terminal (usually http://localhost:8501).

Alternatively, after creating `.env`, double-click `start_app.bat`.

## Test workflow

1. Open **Investigate incident**.
2. Enter an incident title, severity, service, and symptoms.
3. Select **Investigate with memory**.
4. Review the Hindsight memory results and Groq investigation report.
5. Select **Save incident to Hindsight memory**.
6. Open **Incident memory** and search for terms from the saved incident.

A successful investigation alone does not prove memory persistence. Confirm the save message and then confirm the incident can be recalled using the memory search.

## Environment variables

| Variable | Purpose |
|---|---|
| `HINDSIGHT_BASE_URL` | Hindsight API URL (default `http://localhost:8888`) |
| `HINDSIGHT_BANK_ID` | Memory bank identifier |
| `GROQ_API_KEY` | Your private Groq API key |
| `GROQ_MODEL` | Groq model identifier |

The Docker service uses the Groq key from `.env` for Hindsight's extraction model and configures the Groq service tier as `on_demand`.

## Security

- Never put API keys in Python source code, screenshots, chat messages, or Git commits.
- `.env` is excluded by `.gitignore`; `.env.example` contains only a placeholder.
- If a key has been exposed, revoke it and create a replacement.
- Do not upload logs that contain credentials.

## Troubleshooting

**Groq API key missing**
- Confirm `.env` is in the same folder as `app.py`.
- Confirm the variable is named exactly `GROQ_API_KEY`.
- Restart Streamlit after editing `.env`.
- `app.py` loads `.env` from its own directory.

**Hindsight unavailable**
- Confirm Docker Desktop is running.
- Run `docker compose ps`.
- Check service logs with `docker compose logs --tail=100 hindsight`.

**Docker configuration error**
- Run `docker compose config --quiet` to validate YAML.

## Project limitations

The generated report is decision support, not an automated remediation system. Root causes are hypotheses and must be verified using real telemetry and operational context. The sample incidents are demonstration data, not production incident records.
