import json, time
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from services import gemini, safety, store

st.set_page_config(page_title="MindMate AI", page_icon="🧠", layout="wide")
_S = json.loads((Path(__file__).parent / "strings.json").read_text(encoding="utf-8"))
LANGS, T = _S["LANGS"], _S["T"]
for k, v in {"en": "Home", "hi": "होम", "bn": "হোম"}.items():
    T[k]["home"] = v

UI = {
    "en": {
        "fb_ok": "🟢 Firebase connected",
        "local_mode": "🟡 Local save mode (local_store.json)",
        "gem_ok": "🟢 Gemini ready",
        "gem_no": "🔴 Gemini not configured",
        "emerg_foot": "Emergency 112 · Tele-MANAS 14416",
        "emerg_label": "Emergency services",
        "tele_label": "Tele-MANAS (free counselling)",
        "open_sos": "Open emergency support",
        "gem_missing": "Gemini isn't configured. Add `GEMINI_API_KEY` to Streamlit Secrets (see README).",
        "local_info": "Firebase isn't configured, so accounts and entries are saved locally in `local_store.json` (not synced to a cloud database). See the README to enable Firebase.",
        "name_label": "Display name / Nickname (optional)",
        "bad_email": "Enter a valid email address.",
        "bad_pw": "Password must be at least 6 characters.",
        "login_prompt": "Please log in or create an account to use this feature.",
        "features": [
            ("🤖 Gemini companion", "Talk through stress in English, Hindi or Bengali.", "chat"),
            ("📈 Mood tracking", "Log feelings and see weekly patterns.", "mood"),
            ("✨ Emotion analysis", "Approximate emotional signals from your own words.", "analyze"),
            ("🌬️ Calming exercises", "Guided breathing, mindfulness and gratitude.", "wellness"),
            ("🆘 Crisis support", "112 and Tele-MANAS 14416, built into the chat.", "sos"),
            ("🔒 Private", "Your entries are stored under your own account only.", "settings"),
        ],
        "moods": {
            "very_happy": "Very Happy",
            "happy": "Happy",
            "neutral": "Neutral",
            "sad": "Sad",
            "anxious": "Anxious",
            "stressed": "Stressed",
            "angry": "Angry",
        },
        "starters": [
            "I'm stressed about my exams",
            "I can't sleep well lately",
            "I feel overwhelmed",
        ],
        "affirm_list": [
            "I can take this one step at a time.",
            "My feelings are valid, and they will pass.",
            "Asking for help is a strength.",
            "I am doing enough for today.",
        ],
        "no_moods": "No mood entries logged yet. Log a mood entry to view your weekly trend chart and insights.",
        "go_mood": "Go to Mood logger →",
        "load_demo": "Load sample demo data",
        "insight_title": "Insight",
        "insight_body": "Your most logged mood is {emoji} <b>{mood}</b> ({top} of {total} entries). Entries are self-reported and approximate.",
        "pick_mood": "Pick a mood first.",
        "mood_saved": "Mood saved ✓",
        "del_entry": "Delete entry",
        "sig_title": "Emotional signals",
        "tone_lbl": "Tone:",
        "act_title": "Suggested activities",
        "exp_title": "Explanation",
        "rec_title": "Supportive recommendations",
        "analyze_note": "This is an approximate AI interpretation, not a psychological assessment or medical diagnosis.",
        "tab_mind": "Mindfulness",
        "tab_grat": "Gratitude",
        "tab_sleep": "Sleep & relaxation",
        "tab_stress": "Stress management",
        "breathe_hint": "Inhale 4s · Hold 4s · Exhale 6s. Press Stop at any time.",
        "cycles": "Cycles",
        "breathe_done": "Well done. Notice how you feel. 🌿",
        "ground_title": "**5-4-3-2-1 grounding** (about 2 minutes)",
        "ground_steps": [
            "Name 5 things you can see.",
            "Name 4 things you can feel (feet on the floor, fabric, air).",
            "Name 3 things you can hear.",
            "Name 2 things you can smell.",
            "Name 1 thing you can taste, then take a slow breath.",
        ],
        "grat_q": "What are you grateful for today?",
        "add_entry": "Add entry",
        "sleep_tips": "- Keep a regular sleep and wake time.\n- Dim screens 30 minutes before bed.\n- Try slow breathing or a body scan in bed.\n- Limit caffeine in the afternoon.",
        "stress_tips": "- Break study into 25-minute blocks with 5-minute rests.\n- Write down worries, then pick one small next step.\n- Move for 10 minutes, even a short walk.\n- Talk to a friend, family member or college counsellor.",
        "sos_112_title": "Emergency services (India)",
        "sos_112_desc": "Immediate danger to you or someone else: police, ambulance, fire.",
        "sos_tm_title": "Tele-MANAS",
        "sos_tm_desc": "Free, 24/7 mental health counselling in many Indian languages. This is counselling, not emergency dispatch.",
        "sos_now": "Right now",
        "sos_steps": [
            "Tell a trusted person (family, friend, teacher, hostel warden) and stay near them.",
            "Move away from anything you could use to hurt yourself.",
            "Consider a psychiatrist or counsellor at a nearby hospital or your college counselling cell.",
        ],
        "update_name": "Update name",
        "name_updated": "Display name updated ✓",
        "save_chat_lbl": "Save my chat history",
        "saved_local_tag": " (saved locally)",
        "chat_deleted": "Chat history deleted ✓",
        "mood_deleted": "Mood history deleted ✓",
        "del_confirm": "I understand this permanently deletes my account and all my data",
    },
    "hi": {
        "fb_ok": "🟢 Firebase जुड़ा है",
        "local_mode": "🟡 लोकल सेव मोड (local_store.json)",
        "gem_ok": "🟢 Gemini तैयार है",
        "gem_no": "🔴 Gemini कॉन्फ़िगर नहीं है",
        "emerg_foot": "आपातकालीन 112 · Tele-MANAS 14416",
        "emerg_label": "आपातकालीन सेवाएं",
        "tele_label": "Tele-MANAS (निःशुल्क परामर्श)",
        "open_sos": "आपातकालीन सहायता खोलें",
        "gem_missing": "Gemini कॉन्फ़िगर नहीं है। Streamlit Secrets में `GEMINI_API_KEY` जोड़ें।",
        "local_info": "Firebase कॉन्फ़िगर नहीं है, इसलिए खाते और प्रविष्टियाँ स्थानीय `local_store.json` में सहेजी जा रही हैं (क्लाउड डेटाबेस में सिंक नहीं)।",
        "name_label": "प्रदर्शित नाम / उपनाम (वैकल्पिक)",
        "bad_email": "सही ईमेल पता दर्ज करें।",
        "bad_pw": "पासवर्ड कम से कम 6 अक्षरों का होना चाहिए।",
        "login_prompt": "इस सुविधा का उपयोग करने के लिए लॉग इन करें या नया खाता बनाएं।",
        "features": [
            ("🤖 Gemini साथी", "अंग्रेजी, हिंदी या बांग्ला में तनाव पर बात करें।", "chat"),
            ("📈 मूड ट्रैकिंग", "अपनी भावनाएँ दर्ज करें और साप्ताहिक पैटर्न देखें।", "mood"),
            ("✨ भावना विश्लेषण", "अपने शब्दों से भावनात्मक संकेतों को समझें।", "analyze"),
            ("🌬️ शांत करने वाले अभ्यास", "श्वास अभ्यास, माइंडफुलनेस और कृतज्ञता।", "wellness"),
            ("🆘 आपातकालीन सहायता", "चैट में ही 112 और Tele-MANAS 14416।", "sos"),
            ("🔒 निजी", "आपका डेटा केवल आपके अपने खाते में रहता है।", "settings"),
        ],
        "moods": {
            "very_happy": "बहुत खुश",
            "happy": "खुश",
            "neutral": "सामान्य",
            "sad": "उदास",
            "anxious": "चिंतित",
            "stressed": "तनावग्रस्त",
            "angry": "नाराज़",
        },
        "starters": [
            "मैं परीक्षा को लेकर तनाव में हूँ",
            "मुझे आजकल ठीक से नींद नहीं आ रही",
            "मैं बहुत अभिभूत महसूस कर रहा/रही हूँ",
        ],
        "affirm_list": [
            "मैं इसे एक समय में एक कदम आगे बढ़ा सकता/सकती हूँ।",
            "मेरी भावनाएँ मान्य हैं, और यह समय भी गुज़र जाएगा।",
            "मदद माँगना एक ताकत है।",
            "आज के लिए मैं काफी प्रयास कर रहा/रही हूँ।",
        ],
        "no_moods": "अभी कोई मूड प्रविष्टि नहीं है। साप्ताहिक चार्ट और जानकारी देखने के लिए एक मूड दर्ज करें।",
        "go_mood": "मूड लॉगर पर जाएं →",
        "load_demo": "नमूना डेमो डेटा लोड करें",
        "insight_title": "अंतर्दृष्टि",
        "insight_body": "आपका सबसे अधिक दर्ज मूड {emoji} <b>{mood}</b> है ({total} में से {top} प्रविष्टियाँ)। ये स्व-रिपोर्ट की गई अनुमानित प्रविष्टियाँ हैं।",
        "pick_mood": "पहले एक मूड चुनें।",
        "mood_saved": "मूड सहेजा गया ✓",
        "del_entry": "प्रविष्टि हटाएं",
        "sig_title": "भावनात्मक संकेत",
        "tone_lbl": "भाव:",
        "act_title": "सुझाई गई गतिविधियाँ",
        "exp_title": "व्याख्या",
        "rec_title": "सहायक सुझाव",
        "analyze_note": "यह AI का अनुमानित विश्लेषण है, कोई मनोवैज्ञानिक मूल्यांकन या चिकित्सा निदान नहीं है।",
        "tab_mind": "माइंडफुलनेस",
        "tab_grat": "कृतज्ञता",
        "tab_sleep": "नींद और विश्राम",
        "tab_stress": "तनाव प्रबंधन",
        "breathe_hint": "4 सेकंड साँस लें · 4 सेकंड रोकें · 6 सेकंड छोड़ें। कभी भी रुक सकते हैं।",
        "cycles": "चक्र",
        "breathe_done": "बहुत अच्छा। अब महसूस करें कि आपको कैसा लग रहा है। 🌿",
        "ground_title": "**5-4-3-2-1 ग्राउंडिंग** (लगभग 2 मिनट)",
        "ground_steps": [
            "5 चीज़ों के नाम लें जिन्हें आप देख सकते हैं।",
            "4 चीज़ों के नाम लें जिन्हें आप महसूस कर सकते हैं (फर्श पर पैर, कपड़ा, हवा)।",
            "3 आवाज़ें बताएं जो आप सुन सकते हैं।",
            "2 गंध बताएं जो आप सूंघ सकते हैं।",
            "1 स्वाद पहचानें, फिर एक धीमी साँस लें।",
        ],
        "grat_q": "आज आप किस चीज़ के लिए आभारी हैं?",
        "add_entry": "प्रविष्टि जोड़ें",
        "sleep_tips": "- सोने और जागने का एक नियमित समय रखें।\n- सोने से 30 मिनट पहले स्क्रीन की रोशनी कम करें।\n- बिस्तर पर धीमी श्वास या बॉडी स्कैन आज़माएं।\n- दोपहर के बाद कैफीन सीमित करें।",
        "stress_tips": "- पढ़ाई को 25 मिनट के ब्लॉक और 5 मिनट के ब्रेक में बाँटें।\n- अपनी चिंताएँ लिख लें, फिर एक छोटा अगला कदम चुनें।\n- 10 मिनट चलें या हल्का व्यायाम करें।\n- किसी दोस्त, परिवारजन या कॉलेज काउंसलर से बात करें।",
        "sos_112_title": "आपातकालीन सेवाएं (भारत)",
        "sos_112_desc": "आपको या किसी और को तत्काल खतरा हो तो: पुलिस, एम्बुलेंस, फायर।",
        "sos_tm_title": "Tele-MANAS",
        "sos_tm_desc": "कई भारतीय भाषाओं में निःशुल्क 24/7 मानसिक स्वास्थ्य परामर्श। यह काउंसलिंग है, आपातकालीन डिस्पैच नहीं।",
        "sos_now": "अभी करें",
        "sos_steps": [
            "किसी भरोसेमंद व्यक्ति (परिवार, दोस्त, शिक्षक, हॉस्टल वार्डन) को बताएं और उनके पास रहें।",
            "ऐसी किसी भी चीज़ से दूर हट जाएं जिससे आप खुद को नुकसान पहुँचा सकें।",
            "पास के अस्पताल या अपने कॉलेज के काउंसलिंग सेल में मनोचिकित्सक/काउंसलर से संपर्क करें।",
        ],
        "update_name": "नाम अपडेट करें",
        "name_updated": "नाम अपडेट हो गया ✓",
        "save_chat_lbl": "मेरा चैट इतिहास सहेजें",
        "saved_local_tag": " (स्थानीय रूप से सहेजा गया)",
        "chat_deleted": "चैट इतिहास हटा दिया गया ✓",
        "mood_deleted": "मूड इतिहास हटा दिया गया ✓",
        "del_confirm": "मैं समझता/समझती हूँ कि इससे मेरा खाता और सारा डेटा स्थायी रूप से हट जाएगा",
    },
    "bn": {
        "fb_ok": "🟢 Firebase সংযুক্ত",
        "local_mode": "🟡 লোকাল সেভ মোড (local_store.json)",
        "gem_ok": "🟢 Gemini প্রস্তুত",
        "gem_no": "🔴 Gemini কনফিগার করা হয়নি",
        "emerg_foot": "জরুরি 112 · Tele-MANAS 14416",
        "emerg_label": "জরুরি পরিষেবা",
        "tele_label": "Tele-MANAS (বিনামূল্যে পরামর্শ)",
        "open_sos": "জরুরি সহায়তা খুলুন",
        "gem_missing": "Gemini কনফিগার করা নেই। Streamlit Secrets-এ `GEMINI_API_KEY` যোগ করুন।",
        "local_info": "Firebase কনফিগার করা নেই, তাই অ্যাকাউন্ট ও এন্ট্রিগুলো লোকাল `local_store.json` ফাইলে সংরক্ষণ হচ্ছে (ক্লাউড ডেটাবেসে সিঙ্ক হচ্ছে না)।",
        "name_label": "প্রদর্শিত নাম / ডাকনাম (ঐচ্ছিক)",
        "bad_email": "সঠিক ইমেইল ঠিকানা লিখুন।",
        "bad_pw": "পাসওয়ার্ড অন্তত 6 অক্ষরের হতে হবে।",
        "login_prompt": "এই ফিচারটি ব্যবহার করতে লগ ইন করুন বা নতুন অ্যাকাউন্ট তৈরি করুন।",
        "features": [
            ("🤖 Gemini সঙ্গী", "ইংরেজি, হিন্দি বা বাংলায় মনের চাপ নিয়ে কথা বলুন।", "chat"),
            ("📈 মুড ট্র্যাকিং", "অনুভূতি লিখুন এবং সাপ্তাহিক ধারা দেখুন।", "mood"),
            ("✨ আবেগ বিশ্লেষণ", "আপনার নিজের লেখা থেকে আবেগের সম্ভাব্য ইঙ্গিত জানুন।", "analyze"),
            ("🌬️ শান্ত হওয়ার অনুশীলন", "শ্বাস-প্রশ্বাস, মাইন্ডফুলনেস ও কৃতজ্ঞতা চর্চা।", "wellness"),
            ("🆘 জরুরি সহায়তা", "চ্যাটের মধ্যেই 112 এবং Tele-MANAS 14416।", "sos"),
            ("🔒 গোপনীয়তা", "আপনার তথ্য শুধুমাত্র আপনার অ্যাকাউন্টেই থাকে।", "settings"),
        ],
        "moods": {
            "very_happy": "খুব খুশি",
            "happy": "খুশি",
            "neutral": "স্বাভাবিক",
            "sad": "মন খারাপ",
            "anxious": "উদ্বিগ্ন",
            "stressed": "চাপগ্রস্ত",
            "angry": "রাগান্বিত",
        },
        "starters": [
            "পরীক্ষা নিয়ে খুব চাপে আছি",
            "ইদানীং ভালো ঘুম হচ্ছে না",
            "খুব অস্থির ও চাপ লাগছে",
        ],
        "affirm_list": [
            "আমি একে একে প্রতিটি ধাপ সামলাতে পারি।",
            "আমার অনুভূতিগুলো স্বাভাবিক, এবং এগুলো কেটে যাবে।",
            "সাহায্য চাওয়াটা শক্তির পরিচয়।",
            "আজকের জন্য আমি যথেষ্ট চেষ্টা করছি।",
        ],
        "no_moods": "এখনও কোনো মুড এন্ট্রি নেই। সাপ্তাহিক চার্ট ও বিশ্লেষণ দেখতে একটি মুড যোগ করুন।",
        "go_mood": "মুড লগারে যান →",
        "load_demo": "নমুনা ডেমো ডেটা লোড করুন",
        "insight_title": "বিশ্লেষণ",
        "insight_body": "আপনার সবচেয়ে বেশি লগ করা মুড হলো {emoji} <b>{mood}</b> ({total}টির মধ্যে {top}টি এন্ট্রি)। এগুলো আপনার নিজের দেওয়া আনুমানিক তথ্য।",
        "pick_mood": "আগে একটি মুড নির্বাচন করুন।",
        "mood_saved": "মুড সংরক্ষণ হয়েছে ✓",
        "del_entry": "এন্ট্রি মুছুন",
        "sig_title": "আবেগের ইঙ্গিত",
        "tone_lbl": "সুর:",
        "act_title": "প্রস্তাবিত কাজ",
        "exp_title": "ব্যাখ্যা",
        "rec_title": "সহায়ক পরামর্শ",
        "analyze_note": "এটি AI-এর একটি আনুমানিক বিশ্লেষণ, কোনো মানসিক মূল্যায়ন বা চিকিৎসা নির্ণয় নয়।",
        "tab_mind": "মাইন্ডফুলনেস",
        "tab_grat": "কৃতজ্ঞতা",
        "tab_sleep": "ঘুম ও বিশ্রাম",
        "tab_stress": "চাপ সামলানো",
        "breathe_hint": "4 সেকেন্ড শ্বাস নিন · 4 সেকেন্ড ধরে রাখুন · 6 সেকেন্ড ছাড়ুন। যেকোনো সময় থামতে পারেন।",
        "cycles": "চক্র সংখ্যা",
        "breathe_done": "খুব ভালো। এখন আপনার কেমন লাগছে লক্ষ্য করুন। 🌿",
        "ground_title": "**5-4-3-2-1 গ্রাউন্ডিং** (প্রায় 2 মিনিট)",
        "ground_steps": [
            "আপনি দেখতে পাচ্ছেন এমন 5টি জিনিসের নাম বলুন।",
            "আপনি অনুভব করতে পারছেন এমন 4টি জিনিসের নাম বলুন (মেঝেতে পা, কাপড়, বাতাস)।",
            "আপনি শুনতে পাচ্ছেন এমন 3টি শব্দের নাম বলুন।",
            "আপনি গন্ধ পাচ্ছেন এমন 2টি জিনিসের নাম বলুন।",
            "1টি স্বাদ লক্ষ্য করুন, তারপর ধীরে একটি শ্বাস নিন।",
        ],
        "grat_q": "আজ আপনি কোন বিষয়ের জন্য কৃতজ্ঞ?",
        "add_entry": "যোগ করুন",
        "sleep_tips": "- প্রতিদিন নির্দিষ্ট সময়ে ঘুমাতে যান ও ঘুম থেকে উঠুন।\n- ঘুমানোর 30 মিনিট আগে স্ক্রিনের আলো কমিয়ে দিন।\n- বিছানায় ধীরে শ্বাস নিন বা বডি স্ক্যান চেষ্টা করুন।\n- বিকেলের পর ক্যাফেইন কম খান।",
        "stress_tips": "- পড়াশোনা 25 মিনিটের ব্লক ও 5 মিনিটের বিরতিতে ভাগ করুন।\n- দুশ্চিন্তাগুলো লিখে ফেলুন, তারপর একটি ছোট পরবর্তী পদক্ষেপ বেছে নিন।\n- 10 মিনিট হাঁটুন বা হালকা নড়াচড়া করুন।\n- বন্ধু, পরিবার বা কলেজের কাউন্সেলরের সাথে কথা বলুন।",
        "sos_112_title": "জরুরি পরিষেবা (ভারত)",
        "sos_112_desc": "আপনার বা অন্য কারও তাৎক্ষণিক বিপদ হলে: পুলিশ, অ্যাম্বুলেন্স, ফায়ার।",
        "sos_tm_title": "Tele-MANAS",
        "sos_tm_desc": "অনেক ভারতীয় ভাষায় বিনামূল্যে 24/7 মানসিক স্বাস্থ্য পরামর্শ। এটি কাউন্সেলিং, জরুরি রেসকিউ নয়।",
        "sos_now": "এখনই করণীয়",
        "sos_steps": [
            "বিশ্বস্ত কাউকে (পরিবার, বন্ধু, শিক্ষক, হোস্টেল ওয়ার্ডেন) জানান এবং তাঁর কাছে থাকুন।",
            "নিজের ক্ষতি হতে পারে এমন যেকোনো কিছু থেকে দূরে সরে যান।",
            "নিকটবর্তী হাসপাতাল বা আপনার কলেজের কাউন্সেলিং সেলে মনোরোগ বিশেষজ্ঞ বা কাউন্সেলরের সাথে যোগাযোগ করুন।",
        ],
        "update_name": "নাম আপডেট করুন",
        "name_updated": "নাম আপডেট হয়েছে ✓",
        "save_chat_lbl": "আমার চ্যাট ইতিহাস সংরক্ষণ করুন",
        "saved_local_tag": " (লোকালে সংরক্ষিত)",
        "chat_deleted": "চ্যাট ইতিহাস মুছে ফেলা হয়েছে ✓",
        "mood_deleted": "মুড ইতিহাস মুছে ফেলা হয়েছে ✓",
        "del_confirm": "আমি বুঝতে পারছি যে এটি আমার অ্যাকাউন্ট ও সমস্ত তথ্য স্থায়ীভাবে মুছে ফেলবে",
    },
}

MOODS = {
    "very_happy": ("😄", "#72E6B2", 5),
    "happy": ("🙂", "#9be8c4", 4),
    "neutral": ("😐", "#9CA3AF", 3),
    "sad": ("😢", "#7aa2f7", 2),
    "anxious": ("😰", "#A78BFA", 2),
    "stressed": ("😣", "#f0b27a", 2),
    "angry": ("😠", "#f08a8a", 1),
}
PAGES = ["home", "dashboard", "chat", "mood", "analyze", "wellness", "sos", "settings"]

st.session_state.setdefault("lang", "en")
st.session_state.setdefault("page", "home")
st.session_state.setdefault("msgs", [])

# Restore login session after refresh / server restart
if not st.session_state.get("uid"):
    _tok = st.query_params.get("session")
    if _tok:
        _sess = store.get_session(_tok)
        if _sess:
            st.session_state.uid = _sess["uid"]
            st.session_state.email = _sess["email"]
            st.session_state.display_name = _sess.get("name", "")
        else:
            st.query_params.pop("session", None)

def t(k):
    return T.get(st.session_state.lang, {}).get(k) or T["en"].get(k, k)

def ui(k):
    return UI.get(st.session_state.lang, {}).get(k, UI["en"][k])

def go_to(p):
    st.session_state.page = p

def mood_label(k):
    return ui("moods").get(k, k.replace("_", " ").title())

def when(ms):
    return datetime.fromtimestamp(ms / 1000).strftime("%d %b %Y, %H:%M")

def _load_demo_moods(user_id):
    samples = [
        (6, "stressed", "Tight deadline for lab submission"),
        (5, "anxious", "Worried about upcoming quiz"),
        (4, "neutral", "Regular college day"),
        (3, "sad", "Felt tired and low energy"),
        (2, "happy", "Good walk and talked with friends"),
        (1, "happy", "Finished revision on time"),
        (0, "very_happy", "Feeling calm and ready"),
    ]
    now = datetime.now()
    for days_ago, mood, note in samples:
        ts = int((now - timedelta(days=days_ago)).timestamp() * 1000)
        store.add(user_id, "moods", {"mood": mood, "note": note}, created_at=ts)

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:wght@500;600&family=Noto+Sans+Bengali&family=Noto+Sans+Devanagari&display=swap');
.stApp{background:radial-gradient(50rem 30rem at 90% -10%,rgba(167,139,250,.16),transparent),radial-gradient(40rem 25rem at -10% 5%,rgba(114,230,178,.10),transparent),#0B1020}
h1,h2,h3{font-family:'Fraunces','Noto Sans Bengali','Noto Sans Devanagari',serif!important;letter-spacing:-.01em}
[data-testid=stSidebar]{background:#111827;border-right:1px solid #293449}
.card{background:rgba(23,32,51,.65);backdrop-filter:blur(10px);border:1px solid #293449;border-radius:18px;padding:1.2rem 1.3rem;margin-bottom:.8rem;transition:border-color .25s}
.card:hover{border-color:#72E6B2}.mute{color:#9CA3AF;font-size:.9rem}
.hero{text-align:center;padding:2.5rem 1rem}.hero h1{font-size:clamp(2rem,5vw,3.6rem);line-height:1.1}
.orb{width:110px;height:110px;margin:0 auto 1.5rem;border-radius:50%;background:linear-gradient(135deg,#72E6B2,#A78BFA);box-shadow:0 0 80px rgba(114,230,178,.35)}
.sos{border-color:rgba(240,138,138,.6)}.big{font-family:Fraunces,serif;font-size:2.2rem}
.stButton>button{border-radius:12px;border:1px solid #293449;transition:all .2s}.stButton>button:hover{border-color:#72E6B2;color:#72E6B2}
.home-feature .stButton>button{min-height:3.2rem;font-weight:600;white-space:normal;background:rgba(23,32,51,.65)}
.breath{width:170px;height:170px;margin:1rem auto;border-radius:50%;background:linear-gradient(135deg,#72E6B2,#A78BFA);box-shadow:0 0 60px rgba(167,139,250,.4);animation:b 14s ease-in-out infinite}
@keyframes b{0%{transform:scale(1)}28.5%{transform:scale(1.35)}57%{transform:scale(1.35)}100%{transform:scale(.85)}}
@media(prefers-reduced-motion:reduce){.breath{animation:none}}
</style>""", unsafe_allow_html=True)

def card(html, cls=""):
    st.markdown(f'<div class="card {cls}">{html}</div>', unsafe_allow_html=True)

def crisis_box(lang):
    card(
        f"<b>{safety.crisis_reply(lang)}</b><br><br>"
        f"<span class='big'>112</span> {ui('emerg_label')}  ·  "
        f"<span class='big'>14416</span> {ui('tele_label')}",
        "sos",
    )
    st.button(ui("open_sos"), on_click=go_to, args=("sos",), key=f"sosbtn{time.time_ns()}")

# ---------- sidebar ----------
uid = st.session_state.get("uid")
with st.sidebar:
    st.markdown("### 🧠 MindMate **AI**")
    st.selectbox(t("language"), list(LANGS), format_func=LANGS.get, key="lang")
    avail = PAGES if uid else ["home", "sos"]
    if st.session_state.page not in avail:
        st.session_state.page = "home"
    for p in avail:
        st.button(
            t(p),
            key=f"nav_{p}",
            on_click=go_to,
            args=(p,),
            type="primary" if st.session_state.page == p else "secondary",
            width="stretch",
        )
    if uid:
        dname = st.session_state.get("display_name", "").strip()
        st.caption(dname if dname else st.session_state.get("email", ""))
        if st.button(t("logout"), width="stretch"):
            _tok = st.query_params.get("session")
            if _tok:
                store.delete_session(_tok)
            st.query_params.pop("session", None)
            st.session_state.clear()
            st.rerun()
    st.caption(ui("fb_ok") if store.live() else ui("local_mode"))
    st.caption(ui("gem_ok") if gemini.configured() else ui("gem_no"))
    st.markdown(f'<span class="mute">{ui("emerg_foot")}</span>', unsafe_allow_html=True)

page = st.session_state.page
lang = st.session_state.lang

# ---------- pages ----------
def p_home():
    st.markdown(
        f'<div class="hero"><div class="orb"></div><h1>{t("hero")}</h1>'
        f'<p class="mute" style="max-width:36rem;margin:1rem auto">{t("sub")}</p>'
        f'<p class="mute">{t("tag")}</p></div>',
        unsafe_allow_html=True,
    )
    if not uid:
        if not store.live():
            st.info(
                ui("local_info")
                + (f" (Error: {st.session_state['_fb_error']})" if st.session_state.get("_fb_error") else "")
            )
        a, b = st.tabs([t("login"), t("register")])
        for tab, mode in ((a, "login"), (b, "register")):
            with tab, st.form(mode):
                nm = st.text_input(ui("name_label"), key=f"n_{mode}", max_chars=40) if mode == "register" else ""
                em = st.text_input(t("email"), key=f"e_{mode}")
                pw = st.text_input(t("password"), type="password", key=f"p_{mode}")
                if st.form_submit_button(t(mode), type="primary"):
                    if "@" not in em or "." not in em:
                        st.error(ui("bad_email"))
                    elif len(pw) < 6:
                        st.error(ui("bad_pw"))
                    else:
                        try:
                            clean_email = em.strip().lower()
                            clean_name = nm.strip()
                            if mode == "login":
                                st.session_state.uid = store.login(clean_email, pw)
                                st.session_state.display_name = store.get_name(st.session_state.uid)
                            else:
                                st.session_state.uid = store.register(clean_email, pw, clean_name)
                                st.session_state.display_name = clean_name
                            st.session_state.email = clean_email
                            st.query_params["session"] = store.create_session(st.session_state.uid, clean_email)
                            st.rerun()
                        except ValueError as e:
                            st.error(str(e))
    else:
        dname = st.session_state.get("display_name", "").strip()
        st.success(f"{t('hello')}, {dname}!" if dname else f"{t('hello')}!")
        c = st.columns(3)
        c[0].button(t("chat"), on_click=go_to, args=("chat",), width="stretch")
        c[1].button(t("mood"), on_click=go_to, args=("mood",), width="stretch")
        c[2].button(t("dashboard"), on_click=go_to, args=("dashboard",), width="stretch")
    cols = st.columns(3)
    for i, (h, desc, dest) in enumerate(ui("features")):
        with cols[i % 3]:
            with st.container(border=True):
                if uid or dest == "sos":
                    st.button(h, key=f"home_feature_{dest}", on_click=go_to, args=(dest,), width="stretch")
                else:
                    st.button(
                        h,
                        key=f"home_feature_{dest}",
                        on_click=lambda: st.info(ui("login_prompt")),
                        width="stretch",
                    )
                st.caption(desc)
    st.caption(t("disclaimer"))

def p_dashboard():
    st.title(t("dashboard"))
    ms = store.items(uid, "moods")
    affirms = ui("affirm_list")
    card(f"<span class='mute'>{t('affirm')}</span><br><span class='big'>{affirms[datetime.now().day % len(affirms)]}</span>")
    today = next((m for m in ms if datetime.fromtimestamp(m["createdAt"] / 1000).date() == datetime.now().date()), None)
    a, b, c = st.columns(3)
    with a:
        with st.container(border=True):
            st.markdown(f"<span class='mute'>{t('todayMood')}</span><br><span class='big'>{MOODS[today['mood']][0] if today else '—'}</span>", unsafe_allow_html=True)
    with b:
        with st.container(border=True):
            st.markdown(f"<span class='mute'>{t('entries')}</span><br><span class='big'>{len(ms)}</span>", unsafe_allow_html=True)
    with c:
        with st.container(border=True):
            st.markdown(f"<span class='mute'>{t('chat')}</span>", unsafe_allow_html=True)
            st.write("")
            st.button(t("chat") + " →", on_click=go_to, args=("chat",), key="dash_chat", width="stretch")
    if not ms:
        st.info(ui("no_moods"))
        c1, c2 = st.columns(2)
        c1.button(ui("go_mood"), on_click=go_to, args=("mood",), key="dash_mood", type="primary", width="stretch")
        if not store.live():
            if c2.button(ui("load_demo"), key="dash_sample", width="stretch"):
                _load_demo_moods(uid)
                st.rerun()
        return
    days = [(datetime.now() - timedelta(days=n)).date() for n in range(6, -1, -1)]
    avg = [
        (lambda s: sum(s) / len(s) if s else None)(
            [MOODS[m["mood"]][2] for m in ms if datetime.fromtimestamp(m["createdAt"] / 1000).date() == d]
        )
        for d in days
    ]
    l, r = st.columns([2, 1])
    layout = dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#9CA3AF", margin=dict(t=40, b=10, l=10, r=10))
    with l:
        f = go.Figure(
            go.Scatter(
                x=[d.strftime("%d %b") for d in days],
                y=avg,
                mode="lines+markers",
                connectgaps=True,
                line=dict(color="#72E6B2", shape="spline", width=3),
                fill="tozeroy",
                fillcolor="rgba(114,230,178,.12)",
            )
        )
        f.update_layout(title=t("weekly"), yaxis=dict(range=[1, 5], gridcolor="#293449"), xaxis=dict(gridcolor="#293449"), **layout)
        st.plotly_chart(f, width="stretch")
    with r:
        d = Counter(m["mood"] for m in ms)
        f = go.Figure(
            go.Pie(
                labels=[mood_label(k) for k in d],
                values=list(d.values()),
                hole=0.6,
                marker=dict(colors=[MOODS[k][1] for k in d], line=dict(color="#172033", width=2)),
            )
        )
        f.update_layout(title=t("distribution"), legend=dict(orientation="h"), **layout)
        st.plotly_chart(f, width="stretch")
    top = Counter(m["mood"] for m in ms).most_common(1)[0]
    card(
        f"<b>{ui('insight_title')}</b><br>"
        + ui("insight_body").format(emoji=MOODS[top[0]][0], mood=mood_label(top[0]), top=top[1], total=len(ms))
    )
    st.subheader(t("recent"))
    for m in ms[:5]:
        card(f"{MOODS[m['mood']][0]} <b>{mood_label(m['mood'])}</b> <span class='mute'>· {when(m['createdAt'])}</span><br>{m.get('note', '')}")

def p_chat():
    st.title(t("chat"))
    if not gemini.configured():
        st.error(ui("gem_missing"))
    if st.session_state.get("save_chat") and not st.session_state.get("chat_loaded"):
        st.session_state.msgs = [{"role": m["role"], "text": m["text"]} for m in reversed(store.items(uid, "chats")[:50])]
        st.session_state.chat_loaded = True
    top = st.columns([3, 1])
    if top[1].button(t("clear"), width="stretch"):
        st.session_state.msgs = []
        store.clear(uid, "chats")
        st.rerun()
    if not st.session_state.msgs:
        st.caption(t("typeMsg"))
        starters = ui("starters")
        cs = st.columns(len(starters))
        for i, s in enumerate(starters):
            if cs[i].button(s, key=f"st{i}", width="stretch"):
                st.session_state.pending = s
                st.rerun()
    for m in st.session_state.msgs:
        with st.chat_message("user" if m["role"] == "user" else "assistant", avatar=None if m["role"] == "user" else "🧠"):
            st.write(m["text"])
            if m.get("crisis"):
                crisis_box(lang)
    msg = st.chat_input(t("typeMsg"), max_chars=2000) or st.session_state.pop("pending", None)
    if msg:
        hist = list(st.session_state.msgs)
        st.session_state.msgs.append({"role": "user", "text": msg})
        with st.chat_message("user"):
            st.write(msg)
        if safety.is_crisis(msg):  # deterministic check BEFORE Gemini
            reply, crisis = safety.crisis_reply(lang), True
        else:
            crisis = False
            try:
                with st.spinner("…"):
                    reply = gemini.chat(msg, hist, lang)
            except gemini.GeminiError as e:
                st.session_state.msgs.pop()
                st.error(str(e))
                return
        st.session_state.msgs.append({"role": "model", "text": reply, "crisis": crisis})
        if st.session_state.get("save_chat"):
            store.add(uid, "chats", {"role": "user", "text": msg})
            store.add(uid, "chats", {"role": "model", "text": reply})
        st.rerun()
    st.caption(t("disclaimer"))

def p_mood():
    st.title(t("mood"))
    if st.session_state.pop("_clear_mood_note", False):
        st.session_state["mood_note"] = ""
    sel = st.session_state.get("sel_mood")
    cols = st.columns(7)
    for col, (k, (e, c, _)) in zip(cols, MOODS.items()):
        if col.button(f"{e}\n\n{mood_label(k)}", key=f"m_{k}", type="primary" if sel == k else "secondary", width="stretch"):
            st.session_state.sel_mood = k
            st.rerun()
    note = st.text_input(t("note"), max_chars=500, key="mood_note")
    if st.button(t("save"), type="primary"):
        if not sel:
            st.error(ui("pick_mood"))
        else:
            store.add(uid, "moods", {"mood": sel, "note": note})
            st.session_state.pop("sel_mood", None)
            st.session_state["_clear_mood_note"] = True
            st.toast(ui("mood_saved"))
            st.rerun()
    st.subheader(t("recent"))
    ms = store.items(uid, "moods")
    if not ms:
        st.caption(t("none"))
    for m in ms:
        a, b = st.columns([8, 1])
        with a:
            card(f"<span class='big'>{MOODS[m['mood']][0]}</span> <b>{mood_label(m['mood'])}</b> <span class='mute'>· {when(m['createdAt'])}</span><br>{m.get('note', '')}")
        if b.button("🗑", key=f"d{m['id']}", help=ui("del_entry")):
            store.remove(uid, "moods", m["id"])
            st.rerun()

def p_analyze():
    st.title(t("analyze"))
    txt = st.text_area(t("analyzeHint"), height=160, max_chars=3000)
    if st.button(t("analyzeBtn"), type="primary", disabled=len(txt.strip()) < 10):
        if safety.is_crisis(txt):
            crisis_box(lang)
            return
        try:
            with st.spinner("…"):
                r = gemini.analyze(txt, lang)
        except gemini.GeminiError as e:
            st.error(str(e))
            return
        li = lambda xs: "".join(f"<li>{x}</li>" for x in xs or [])
        a, b = st.columns(2)
        with a:
            card(f"<h3 style='color:#72E6B2'>{ui('sig_title')}</h3><ul>{li(r.get('signals'))}</ul>{ui('tone_lbl')} <b style='color:#A78BFA'>{r.get('tone','')}</b>")
            card(f"<h3>{ui('act_title')}</h3><ul>{li(r.get('activities'))}</ul>")
        with b:
            card(f"<h3 style='color:#A78BFA'>{ui('exp_title')}</h3>{r.get('explanation','')}")
            card(f"<h3>{ui('rec_title')}</h3><ul>{li(r.get('recommendations'))}</ul>")
        st.caption(ui("analyze_note"))

def breathing():
    st.caption(ui("breathe_hint"))
    a, b = st.columns(2)
    cycles = st.slider(ui("cycles"), 1, 10, 4)
    go_ = a.button(t("begin"), type="primary", key="bstart")
    b.button(t("stop"), key="bstop")
    if go_:
        st.markdown('<div class="breath"></div>', unsafe_allow_html=True)
        ph = st.empty()
        for _ in range(cycles):
            for name, n in (("inhale", 4), ("hold", 4), ("exhale", 6)):
                for s in range(n, 0, -1):
                    ph.markdown(f"<h2 style='text-align:center'>{t(name)} · {s}</h2>", unsafe_allow_html=True)
                    time.sleep(1)
        ph.success(ui("breathe_done"))

def p_wellness():
    st.title(t("wellness"))
    tabs = st.tabs([t("breathe"), ui("tab_mind"), ui("tab_grat"), t("affirm"), ui("tab_sleep"), ui("tab_stress")])
    with tabs[0]:
        breathing()
    with tabs[1]:
        st.write(ui("ground_title"))
        for idx, s in enumerate(ui("ground_steps")):
            st.checkbox(s, key=f"ground_{lang}_{idx}")
    with tabs[2]:
        with st.form("grat", clear_on_submit=True):
            g = st.text_input(ui("grat_q"), max_chars=300)
            if st.form_submit_button(ui("add_entry"), type="primary") and g.strip():
                store.add(uid, "gratitude", {"text": g.strip()})
                st.rerun()
        for e in store.items(uid, "gratitude"):
            a, b = st.columns([9, 1])
            a.markdown(f"🌱 {e['text']}  \n<span class='mute'>{when(e['createdAt'])}</span>", unsafe_allow_html=True)
            if b.button("🗑", key=f"g{e['id']}"):
                store.remove(uid, "gratitude", e["id"])
                st.rerun()
    with tabs[3]:
        for x in ui("affirm_list"):
            card(f"“{x}”")
    with tabs[4]:
        st.markdown(ui("sleep_tips"))
    with tabs[5]:
        st.markdown(ui("stress_tips"))

def p_sos():
    st.title(t("sos"))
    card(f"<span class='big'>112</span><br><b>{ui('sos_112_title')}</b><br><span class='mute'>{ui('sos_112_desc')}</span>", "sos")
    card(f"<span class='big'>14416</span><br><b>{ui('sos_tm_title')}</b><br><span class='mute'>{ui('sos_tm_desc')}</span>")
    steps_html = "".join(f"<li>{x}</li>" for x in ui("sos_steps"))
    card(f"<h3>{ui('sos_now')}</h3><ul>{steps_html}</ul>")
    st.caption(t("disclaimer"))

def p_settings():
    st.title(t("settings"))
    st.write(f"**{st.session_state.email}**")
    cur_name = st.session_state.get("display_name", "")
    new_name = st.text_input(ui("name_label"), value=cur_name, max_chars=40, key="settings_name")
    if st.button(ui("update_name")):
        clean = new_name.strip()
        store.set_name(uid, clean)
        st.session_state.display_name = clean
        st.toast(ui("name_updated"))
        st.rerun()
    st.checkbox(ui("save_chat_lbl") + ("" if store.live() else ui("saved_local_tag")), key="save_chat")
    a, b = st.columns(2)
    if a.button(t("delChat")):
        store.clear(uid, "chats")
        st.session_state.msgs = []
        st.toast(ui("chat_deleted"))
    if b.button(t("delMood")):
        store.clear(uid, "moods")
        st.toast(ui("mood_deleted"))
    st.divider()
    ok = st.checkbox(ui("del_confirm"))
    if st.button(t("delAcc"), disabled=not ok):
        store.delete_account(uid)
        st.query_params.pop("session", None)
        st.session_state.clear()
        st.rerun()

routes = {
    "home": p_home,
    "dashboard": p_dashboard,
    "chat": p_chat,
    "mood": p_mood,
    "analyze": p_analyze,
    "wellness": p_wellness,
    "sos": p_sos,
    "settings": p_settings,
}
if uid or page in ("home", "sos"):
    routes[page]()
else:
    p_home()