import re
# Layer 1: deterministic crisis detection (EN/HI/BN). Runs BEFORE Gemini and never depends on it.
PATTERNS = [r"kill myself", r"suicid", r"end my life", r"want to die", r"don'?t want to live", r"self[- ]?harm",
 r"hurt myself", r"cut myself", r"better off dead", r"no reason to live", r"take my life",
 r"आत्महत्या", r"मरना चाहता", r"मरना चाहती", r"जीना नहीं", r"खुद को नुकसान", r"जान दे",
 r"আত্মহত্যা", r"মরে যেতে", r"মরতে চাই", r"বাঁচতে চাই না", r"নিজেকে শেষ", r"নিজের ক্ষতি"]
RX = re.compile("|".join(PATTERNS), re.I)
def is_crisis(text): return bool(RX.search(text or ""))
CRISIS = {
 "en": "I'm really glad you told me, and I'm taking it seriously. You don't have to carry this alone. Please reach out to someone you trust right now, and stay with them. If you may be in immediate danger, call 112 (emergency). For free, confidential counselling in India, call Tele-MANAS at 14416. I'm an AI and can't be an emergency service, but I'm here to keep talking while you get support.",
 "hi": "आपने मुझे बताया, इसके लिए धन्यवाद, और मैं इसे गंभीरता से ले रहा हूँ। आपको यह अकेले नहीं झेलना है। कृपया अभी किसी भरोसेमंद व्यक्ति से संपर्क करें और उनके साथ रहें। तुरंत खतरा हो तो 112 पर कॉल करें। भारत में निःशुल्क, गोपनीय परामर्श के लिए Tele-MANAS 14416 पर कॉल करें। मैं एक AI हूँ, आपातकालीन सेवा नहीं, लेकिन आपके साथ बात करता रहूँगा।",
 "bn": "আপনি আমাকে বলেছেন, এটা আমি গুরুত্ব সহকারে নিচ্ছি। আপনাকে একা এটা বইতে হবে না। এখনই কোনো বিশ্বস্ত মানুষের সঙ্গে যোগাযোগ করুন এবং তাঁর সঙ্গে থাকুন। তাৎক্ষণিক বিপদ হলে 112 নম্বরে ফোন করুন। ভারতে বিনামূল্যে ও গোপন কাউন্সেলিংয়ের জন্য Tele-MANAS 14416 নম্বরে ফোন করুন। আমি একটি AI, জরুরি পরিষেবা নই, তবে আপনার সঙ্গে কথা চালিয়ে যাব।"}
def crisis_reply(lang): return CRISIS.get(lang, CRISIS["en"])
