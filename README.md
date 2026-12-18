# MindMate AI

**Your Mind Matters. We're Here to Listen.**

A multilingual (English, Hindi, Bengali) AI mental wellness companion for students built with **Streamlit**, **Plotly**, and **Google Gemini**.

- **Live App:** https://mindmate-bdzsuyjmklkbdepuhfdr5e.streamlit.app/
- **Repository:** https://github.com/SoumeliDey/MindMate

> **Important:** MindMate AI is a wellness tool, *not a medical service*. It never diagnoses and cannot replace professional care.  
> **Emergency (India):** `112` · **Tele-MANAS (free 24/7 counselling):** `14416`

---

## Features

- **Landing & Authentication:** Email/password login and account creation with an optional **Display name / Nickname** (never leaks your email prefix as a greeting) and clickable feature cards that route directly to each tool.
- **Mood Dashboard:** Daily affirmation, today's mood, total entry count, quick Companion access, interactive **Plotly** weekly mood trend chart and mood distribution donut chart, most-logged mood insight, recent entries, and a one-click sample demo data loader (in local save mode).
- **Gemini Companion Chat:** Warm, concise, supportive replies powered by `google-genai`, starter prompts, optional chat history saving, clear-chat control, and automatic retries on temporary `503` traffic spikes.
- **Built-in Crisis Guardrails:** Deterministic phrase-based crisis check (`services/safety.py`) runs **before** Gemini and immediately displays emergency contacts (`112` and Tele-MANAS `14416`) plus a shortcut to the Emergency page.
- **Mood Tracker:** Log 7 moods (`Very Happy`, `Happy`, `Neutral`, `Sad`, `Anxious`, `Stressed`, `Angry`) with optional notes, view recent entries, and delete entries.
- **Emotion Signal Analysis:** Structured 4-card breakdown from your own words (*Emotional signals*, *Tone*, *Explanation*, *Suggested activities*, and *Supportive recommendations*) — clearly framed as an approximate AI interpretation, not a diagnosis.
- **Wellness Toolkit:** Guided 4-4-6 breathing timer with cycle slider and animated visual cue, 5-4-3-2-1 grounding checklist, gratitude journal (add/delete), daily affirmations, sleep tips, and stress management tips.
- **Emergency Support Page:** Dedicated `112` and `Tele-MANAS 14416` cards with immediate grounding and help-seeking steps.
- **Settings & Privacy Controls:** Update display name, toggle chat history saving, delete chat or mood history, and permanently delete your account and data.
- **Full EN / HI / BN Localization:** Navigation, page headings, buttons, feature cards, tabs, mood labels, starter prompts, wellness exercises, analysis card headings, emergency copy, settings, and sidebar status labels switch between **English**, **हिन्दी (Hindi)**, and **বাংলা (Bengali)**.

---

## Project Structure

```text
streamlit_app.py       # Entry point: all 8 pages, EN/HI/BN UI dictionary, navigation, custom CSS
strings.json           # Base EN / HI / BN interface strings
services/
  __init__.py          # Package marker
  gemini.py            # google-genai chat + JSON emotion analysis (with 503 auto-retry)
  safety.py            # Deterministic crisis detection (runs BEFORE Gemini)
  store.py             # Firestore persistence + local_store.json fallback, auth & sessions
requirements.txt       # Python dependencies
secrets.example.toml   # Template for Streamlit secrets (placeholders only)
.gitignore             # Excludes secrets.toml, local_store.json, cache files, and venv
```

---

## Run Locally

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\activate
pip install -r requirements.txt
mkdir -p .streamlit
cp secrets.example.toml .streamlit/secrets.toml   # then add your API key
python -m streamlit run streamlit_app.py
```

*(Optionally create `.streamlit/config.toml` locally for extra Streamlit theme settings; dark theme styling is already embedded in `streamlit_app.py`.)*

---

## Secrets Configuration

- **Local:** `.streamlit/secrets.toml` (git-ignored — never commit real keys).
- **Cloud:** *Streamlit Community Cloud → App → Settings → Secrets* (or *Advanced settings* during deployment).

```toml
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
GEMINI_MODEL = "gemini-3.5-flash-lite"   # optional; defaults to gemini-3.5-flash-lite

# Optional: add [firebase] to switch from local_store.json to Cloud Firestore
[firebase]
type = "service_account"
project_id = "YOUR_PROJECT_ID"
private_key_id = "YOUR_PRIVATE_KEY_ID"
private_key = "-----BEGIN PRIVATE KEY-----\nYOUR_KEY\n-----END PRIVATE KEY-----\n"
client_email = "firebase-adminsdk-xxxx@YOUR_PROJECT_ID.iam.gserviceaccount.com"
client_id = "YOUR_CLIENT_ID"
token_uri = "[https://oauth2.googleapis.com/token](https://oauth2.googleapis.com/token)"
```

To enable Firestore: create a Firebase project, enable **Firestore**, go to *Project settings → Service accounts → Generate new private key*, and paste the fields above into Secrets. Never commit the JSON key file.

---

## Storage & Authentication

- **Cloud mode (`🟢 Firebase connected`):** When `[firebase]` is configured in Secrets, accounts and user entries are persisted in Firestore. Passwords are salted and **PBKDF2-SHA256** hashed (200,000 iterations) in `accounts`; all user data is scoped under `users/{uid}/...`. Because the Admin SDK bypasses Firestore client rules, keep client rules locked down (`allow read, write: if false;`).
- **Local save mode (`🟡 Local save mode (local_store.json)`):** When `[firebase]` is not configured, accounts, hashed passwords, display names, mood logs, saved chats, gratitude entries, and active session tokens are stored in a git-ignored `local_store.json` file.
- **Persistent sessions:** A random `?session=` query token keeps users logged in across page refreshes and server restarts. **Log out before sharing the app URL** so you do not share an active session token.
- **Missing API key:** Without `GEMINI_API_KEY`, chat and analysis show a configuration error — no fake AI output is ever generated.

---

## Deploy on Streamlit Community Cloud

1. Push the repository to GitHub (confirm `.streamlit/secrets.toml`, `local_store.json`, and `__pycache__/` are **not** included).
2. Go to https://share.streamlit.io/ → **Create app** → select your repository, branch `main`, and main file `streamlit_app.py`.
3. Under **Advanced settings → Secrets**, paste `GEMINI_API_KEY` (and optional `GEMINI_MODEL` / `[firebase]` block).
4. Click **Deploy**.

---

## Tech Stack

- **Frontend / App Framework:** Streamlit (`>=1.50`)
- **AI / LLM:** Google Gemini via `google-genai` (`>=1.0.0`, default `gemini-3.5-flash-lite`)
- **Charts & Data:** Plotly (`>=5.22`), Pandas (`>=2.0`)
- **Optional Cloud Database:** Firebase Admin SDK / Firestore (`>=6.5.0`)
- **Auth & Hashing:** Python `hashlib` (PBKDF2-SHA256, 200k iterations), `hmac`, `secrets`

---

## Limitations & Known Notes

- **Ephemeral cloud storage without Firebase:** On Streamlit Community Cloud, `local_store.json` resets whenever the app sleeps, restarts, or redeploys. Add `[firebase]` in Secrets for permanent cloud persistence.
- **Session URL parameter:** Because Streamlit does not provide a native persistent cookie store out of the box, login persistence uses a `?session=...` URL token; always copy the clean base URL after logging out before sharing.
- **No password reset or email verification:** Firebase Authentication client sign-in is a browser SDK and cannot run natively inside Streamlit; account auth uses salted PBKDF2-SHA256 hashes instead.
- **Mood entries cannot be edited in place:** Delete an entry and re-add it if needed.
- **Timestamps:** Formatted using the server's timezone (UTC on Community Cloud).
- **Sample data & locale:** The one-click sample demo mood notes and date formatting remain in English; user-entered content is displayed as typed.
- **Breathing animation:** Runs as a server-side loop paired with a fixed 14-second CSS cycle.
- **Crisis detection:** Phrase-based across EN/HI/BN and may miss unusual phrasing; always treat emergency numbers (`112`, `14416`) as the primary safety net.
- **Verification status:** Core UI, local persistence, Bengali/Hindi switching, live Gemini chat, and live emotion analysis were verified locally; deployed on Streamlit Community Cloud in local save mode (`GEMINI_API_KEY` configured).
