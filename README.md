# MindMate AI (Streamlit)
Your Mind Matters. We're Here to Listen. A wellness companion, **not a medical service**: it never diagnoses and cannot replace professional care. Emergency: **112** · Tele-MANAS: **14416**.

## Structure
```
streamlit_app.py        # entry point: all pages + navigation + theme CSS
strings.json            # EN / HI / BN interface text (add a language here)
services/gemini.py      # google-genai chat + emotion analysis (original prompts kept)
services/safety.py      # crisis detection, runs BEFORE Gemini (reused unchanged)
services/store.py       # Firestore persistence + password auth (demo fallback)
.streamlit/config.toml  # dark theme
requirements.txt
```

## Run locally
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
mkdir -p .streamlit && cp secrets.example.toml .streamlit/secrets.toml   # then edit it
streamlit run streamlit_app.py
```

## Secrets (placeholders only)
Local: `.streamlit/secrets.toml` (git-ignored). Cloud: **Streamlit Community Cloud → your app → Settings → Secrets** (or *Advanced settings* when deploying), paste:
```toml
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
GEMINI_MODEL = "gemini-2.5-flash"   # optional

[firebase]   # copy every field from your Firebase service-account JSON
type = "service_account"
project_id = "YOUR_PROJECT_ID"
private_key_id = "YOUR_PRIVATE_KEY_ID"
private_key = "-----BEGIN PRIVATE KEY-----\nYOUR_KEY\n-----END PRIVATE KEY-----\n"
client_email = "firebase-adminsdk-xxxx@YOUR_PROJECT_ID.iam.gserviceaccount.com"
client_id = "YOUR_CLIENT_ID"
token_uri = "https://oauth2.googleapis.com/token"
```
Firebase: create a project, enable **Firestore**, then Project settings → Service accounts → *Generate new private key* and copy its fields above. Never commit the JSON or secrets.

## Deploy
Push to GitHub → share.streamlit.io → *New app* → pick the repo → main file `streamlit_app.py` → paste Secrets → Deploy.

## Authentication (important limitation)
Firebase **Authentication** client sign-in is a browser SDK and can't run inside Streamlit. Instead, accounts are email + password: passwords are salted and PBKDF2-SHA256 hashed (200k iterations) in Firestore `accounts`; all user data lives under `users/{uid}/…` and every query is scoped to the logged-in uid. The Admin SDK bypasses Firestore rules, so isolation is enforced in app code (keep client access to Firestore disabled via rules `allow read, write: if false;`). There is no password reset or email verification.

## Demo mode
With no `[firebase]` secret the app shows an orange "Demo mode" badge: any email/password is accepted and data lives only in the current session. Without `GEMINI_API_KEY`, chat and analysis show an error; no fake AI output is ever shown.

## Working features
Landing/auth, dashboard (Plotly weekly trend + distribution), Gemini chat (EN/HI/BN, history, starters, clear), crisis escalation, mood tracker (add/delete), emotion analysis, wellness (breathing with timer/stop, grounding, gratitude journal, affirmations, tips), emergency page, settings (language, chat saving, delete chat/mood/account).

## Limitations
- Mood entries can't be edited (delete and re-add).
- Long page text (tips, analysis labels, emergency copy) is English only; navigation, buttons and main labels are translated.
- Timestamps use the server's timezone (UTC on Community Cloud).
- Breathing runs as a server-side loop; the circle animation is a fixed 14 s CSS cycle that starts with the timer.
- Crisis detection is phrase-based (EN/HI/BN) and can miss unusual wording.
- Verified with Streamlit's AppTest in demo mode (all pages, mood save, crisis path, missing-key error). Live Gemini and Firestore calls were not tested because no credentials were available.
