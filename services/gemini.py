"""Gemini service (adapted from the Flask version). Key comes only from st.secrets."""
import json
import time
import streamlit as st
from google import genai
from google.genai import types

LANGS = {"en": "English", "hi": "Hindi", "bn": "Bengali"}
SYSTEM = """You are MindMate, a warm, non-judgmental mental wellness companion for students.
Reply ONLY in {lang}. Keep replies short (2-5 sentences), plain language, and end with one gentle question or small next step.
Listen first; reflect the feeling; offer practical coping ideas (breathing, grounding, study breaks, sleep, talking to someone).
Never diagnose, never mention medication, never claim to be a therapist, never encourage dependence on you; encourage real-world support.
If the user seems in danger, urge them to contact a trusted person, 112, or Tele-MANAS 14416."""

class GeminiError(Exception): pass

def _sec(key, default=""):
    try: return st.secrets.get(key, default)  # missing secrets.toml must not crash the app
    except Exception: return default

def configured() -> bool:
    k = _sec("GEMINI_API_KEY")
    return bool(k) and not str(k).startswith("YOUR_")

def _run(**kw):
    if not configured():
        raise GeminiError("Gemini isn't configured. Add GEMINI_API_KEY to Streamlit Secrets.")
    client = genai.Client(api_key=_sec("GEMINI_API_KEY"))
    model_name = _sec("GEMINI_MODEL") or "gemini-3.5-flash-lite"
    last_err = ""
    for attempt in range(3):
        try:
            return client.models.generate_content(model=model_name, **kw)
        except Exception as e:
            m = str(e)
            last_err = m
            if "503" in m or "UNAVAILABLE" in m:
                if attempt < 2:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                raise GeminiError("The AI service is temporarily busy due to high demand. Please wait a few seconds and try again.")
            if "429" in m or "RESOURCE_EXHAUSTED" in m:
                raise GeminiError("Rate limit reached. Please wait a moment and try again.")
            if "API key" in m or "403" in m or ("400" in m and "key" in m.lower()):
                raise GeminiError("Gemini rejected the API key. Check GEMINI_API_KEY in Secrets.")
            raise GeminiError(f"AI service error: {m}")
    raise GeminiError(f"AI service error: {last_err}")

def chat(message, history, lang):
    contents = [types.Content(role="user" if m["role"] == "user" else "model", parts=[types.Part(text=m["text"])]) for m in history[-12:]]
    contents.append(types.Content(role="user", parts=[types.Part(text=message)]))
    cfg = types.GenerateContentConfig(system_instruction=SYSTEM.format(lang=LANGS.get(lang, "English")), temperature=0.7)
    return _run(contents=contents, config=cfg).text

def analyze(text, lang):
    prompt = f"""Analyze the emotional signals in this text written by a student. This is an approximate interpretation, NOT a diagnosis.
Do not name medical conditions or give severity scores. Write all string values in {LANGS.get(lang,'English')}.
Return JSON: {{"signals":[string],"tone":string,"explanation":string,"activities":[string],"recommendations":[string]}}
Text: \"\"\"{text}\"\"\""""
    r = _run(contents=prompt, config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.4))
    try: return json.loads(r.text)
    except Exception: raise GeminiError("The AI returned an unreadable result. Please try again.")