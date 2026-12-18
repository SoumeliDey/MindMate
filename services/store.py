"""Persistence + authentication.
Uses Firestore when st.secrets["firebase"] is configured; otherwise saves to local_store.json."""
import hashlib, hmac, json, os, secrets, time, uuid
from pathlib import Path
import streamlit as st

_LOCAL_FILE = Path(__file__).resolve().parent.parent / "local_store.json"

@st.cache_resource
def _db():
    try:
        if "firebase" not in st.secrets:
            return None
        import firebase_admin
        from firebase_admin import credentials, firestore
        if not firebase_admin._apps:
            firebase_admin.initialize_app(credentials.Certificate(dict(st.secrets["firebase"])))
        return firestore.client()
    except Exception as e:
        st.session_state["_fb_error"] = str(e)[:200]
        return None

def live() -> bool:
    return _db() is not None

def _read_local():
    if not _LOCAL_FILE.exists():
        return {"accounts": {}, "sessions": {}, "data": {}}
    try:
        return json.loads(_LOCAL_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"accounts": {}, "sessions": {}, "data": {}}

def _write_local(db):
    tmp = _LOCAL_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, _LOCAL_FILE)

def _col(uid, c):
    return _db().collection("users").document(uid).collection(c)

# ---- data (always scoped to users/{uid}/...) ----
def add(uid, c, data, created_at=None):
    ts = int(created_at if created_at is not None else time.time() * 1000)
    payload = {**data, "createdAt": ts}
    if live():
        ref = _col(uid, c).document()
        ref.set(payload)
        return {"id": ref.id, **payload}
    db = _read_local()
    i = uuid.uuid4().hex
    db.setdefault("data", {}).setdefault(uid, {}).setdefault(c, {})[i] = payload
    _write_local(db)
    return {"id": i, **payload}

def items(uid, c):
    if live():
        out = [{"id": d.id, **d.to_dict()} for d in _col(uid, c).stream()]
    else:
        bucket = _read_local().get("data", {}).get(uid, {}).get(c, {})
        out = [{"id": k, **v} for k, v in bucket.items()]
    return sorted(out, key=lambda x: x["createdAt"], reverse=True)

def remove(uid, c, i):
    if live():
        _col(uid, c).document(i).delete()
    else:
        db = _read_local()
        db.get("data", {}).get(uid, {}).get(c, {}).pop(i, None)
        _write_local(db)

def clear(uid, c):
    if live():
        for it in items(uid, c):
            remove(uid, c, it["id"])
    else:
        db = _read_local()
        db.get("data", {}).get(uid, {}).pop(c, None)
        _write_local(db)

# ---- authentication: email + PBKDF2-hashed password ----
def _hash(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 200_000).hex()

def _uid(email):
    return hashlib.sha256(email.strip().lower().encode()).hexdigest()[:28]

def register(email, pw, name=""):
    clean_email = email.strip().lower()
    uid = _uid(clean_email)
    salt = os.urandom(16)
    acc = {
        "email": clean_email,
        "name": name.strip(),
        "salt": salt.hex(),
        "hash": _hash(pw, salt),
        "createdAt": int(time.time() * 1000),
    }
    if live():
        ref = _db().collection("accounts").document(uid)
        if ref.get().exists:
            raise ValueError("An account with this email already exists.")
        ref.set(acc)
        return uid
    db = _read_local()
    accts = db.setdefault("accounts", {})
    if uid in accts:
        raise ValueError("An account with this email already exists.")
    accts[uid] = acc
    _write_local(db)
    return uid

def login(email, pw):
    uid = _uid(email)
    if live():
        d = _db().collection("accounts").document(uid).get()
        acc = d.to_dict() if d.exists else None
    else:
        acc = _read_local().get("accounts", {}).get(uid)
    if not acc or not hmac.compare_digest(acc["hash"], _hash(pw, bytes.fromhex(acc["salt"]))):
        raise ValueError("Incorrect email or password.")
    return uid

def get_name(uid):
    if live():
        d = _db().collection("accounts").document(uid).get()
        return ((d.to_dict() or {}).get("name", "") if d.exists else "")
    return _read_local().get("accounts", {}).get(uid, {}).get("name", "")

def set_name(uid, name):
    clean = name.strip()
    if live():
        _db().collection("accounts").document(uid).set({"name": clean}, merge=True)
    else:
        db = _read_local()
        if uid in db.get("accounts", {}):
            db["accounts"][uid]["name"] = clean
            _write_local(db)

# ---- persistent login sessions ----
def create_session(uid, email):
    tok = secrets.token_urlsafe(24)
    s = {"uid": uid, "email": email.strip().lower(), "createdAt": int(time.time() * 1000)}
    if live():
        _db().collection("sessions").document(tok).set(s)
    else:
        db = _read_local()
        db.setdefault("sessions", {})[tok] = s
        _write_local(db)
    return tok

def get_session(tok):
    if not tok:
        return None
    if live():
        d = _db().collection("sessions").document(tok).get()
        s = d.to_dict() if d.exists else None
    else:
        s = _read_local().get("sessions", {}).get(tok)
    if not s:
        return None
    return {**s, "name": get_name(s["uid"])}

def delete_session(tok):
    if not tok:
        return
    if live():
        _db().collection("sessions").document(tok).delete()
    else:
        db = _read_local()
        db.get("sessions", {}).pop(tok, None)
        _write_local(db)

def delete_account(uid):
    for c in ("moods", "chats", "gratitude"):
        clear(uid, c)
    if live():
        _db().collection("accounts").document(uid).delete()
        try:
            for d in _db().collection("sessions").where("uid", "==", uid).stream():
                d.reference.delete()
        except Exception:
            pass
    else:
        db = _read_local()
        db.get("accounts", {}).pop(uid, None)
        db.get("data", {}).pop(uid, None)
        db["sessions"] = {k: v for k, v in db.get("sessions", {}).items() if v.get("uid") != uid}
        _write_local(db)