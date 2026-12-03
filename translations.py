"""Multilingual translations (English, Kannada, Telugu) and Web Speech voice helpers."""

from __future__ import annotations

import json
from typing import Dict

import streamlit.components.v1 as components

LANG_OPTIONS = {
    "en": "English",
    "kn": "ಕನ್ನಡ (Kannada)",
    "te": "తెలుగు (Telugu)",
}

SPEECH_LOCALE = {
    "en": "en-IN",
    "kn": "kn-IN",
    "te": "te-IN",
}

UI_STRINGS: Dict[str, Dict[str, str]] = {
    "en": {
        "tagline": "Find hospitals. Book doctors. Skip queues.",
        "sos_banner": "EMERGENCY SOS: Call 112 (National Emergency) or 108 (Ambulance) immediately — no login required.",
        "sos_btn": "Call 112 Now",
        "amb_btn": "Call 108 Ambulance",
        "nav_home": "Dashboard & Live Queue",
        "nav_discover": "Find Hospitals & Doctors",
        "nav_book": "Book Appointment",
        "nav_records": "Health Records & Timeline",
        "nav_rx": "Prescriptions & PDF",
        "nav_meds": "Smart Medicine Reminders",
        "nav_abha": "ABHA & National Policy",
        "nav_ai": "AI Health Assistant (Voice)",
        "nav_emergency": "AI Emergency & SOS 112",
        "ai_disclaimer": "AI provides general health guidance and first-aid awareness only. It does NOT prescribe medicines or replace a qualified doctor.",
        "speak_hint": "Speak in English, Kannada, or Telugu, or record audio below.",
        "listen_btn": "Listen Aloud",
    },
    "kn": {
        "tagline": "ಆಸ್ಪತ್ರೆ ಹುಡುಕಿ. ವೈದ್ಯರನ್ನು ಬುಕ್ ಮಾಡಿ. ಸರದಿ ತಪ್ಪಿಸಿ.",
        "sos_banner": "ತುರ್ತು SOS: ತಕ್ಷಣ 112 (ರಾಷ್ಟ್ರೀಯ ತುರ್ತು) ಅಥವಾ 108 (ಆಂಬ್ಯುಲೆನ್ಸ್) ಗೆ ಕರೆ ಮಾಡಿ — ಲಾಗಿನ್ ಅಗತ್ಯವಿಲ್ಲ.",
        "sos_btn": "ಈಗಲೇ 112 ಕರೆ ಮಾಡಿ",
        "amb_btn": "108 ಆಂಬ್ಯುಲೆನ್ಸ್ ಕರೆ",
        "nav_home": "ಡ್ಯಾಶ್‌ಬೋರ್ಡ್ ಮತ್ತು ಲೈವ್ ಸರದಿ",
        "nav_discover": "ಆಸ್ಪತ್ರೆ ಮತ್ತು ವೈದ್ಯರನ್ನು ಹುಡುಕಿ",
        "nav_book": "ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ಬುಕ್ ಮಾಡಿ",
        "nav_records": "ಆರೋಗ್ಯ ದಾಖಲೆಗಳು ಮತ್ತು ಟೈಮ್‌ಲೈನ್",
        "nav_rx": "ಪ್ರಿಸ್ಕ್ರಿಪ್ಷನ್ ಮತ್ತು PDF",
        "nav_meds": "ಸ್ಮಾರ್ಟ್ ಔಷಧ ಜ್ಞಾಪನೆಗಳು",
        "nav_abha": "ABHA ಮತ್ತು ರಾಷ್ಟ್ರೀಯ ಆರೋಗ್ಯ ನೀತಿ",
        "nav_ai": "AI ಆರೋಗ್ಯ ಸಹಾಯಕ (ಧ್ವನಿ)",
        "nav_emergency": "AI ತುರ್ತು ಸಹಾಯ & SOS 112",
        "ai_disclaimer": "AI ಸಾಮಾನ್ಯ ಆರೋಗ್ಯ ಮಾಹಿತಿ ಮತ್ತು ಪ್ರಥಮ ಚಿಕಿತ್ಸೆ ಮಾರ್ಗದರ್ಶನವನ್ನು ಮಾತ್ರ ನೀಡುತ್ತದೆ. ಇದು ಔಷಧಿಗಳನ್ನು ಸೂಚಿಸುವುದಿಲ್ಲ ಅಥವಾ ವೈದ್ಯರ ಬದಲಿಯಾಗುವುದಿಲ್ಲ.",
        "speak_hint": "ಕನ್ನಡ, ತೆಲುಗು ಅಥವಾ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ಮಾತನಾಡಿ ಅಥವಾ ಆಡಿಯೋ ರೆಕಾರ್ಡ್ ಮಾಡಿ.",
        "listen_btn": "ಧ್ವನಿಯಲ್ಲಿ ಕೇಳಿ",
    },
    "te": {
        "tagline": "ఆసుపత్రులను కనుగొనండి. డాక్టర్‌ను బుక్ చేయండి. క్యూ దాటండి.",
        "sos_banner": "అత్యవసర SOS: వెంటనే 112 (జాతీయ అత్యవసర) లేదా 108 (అంబులెన్స్) కు కాల్ చేయండి — లాగిన్ అవసరం లేదు.",
        "sos_btn": "ఇప్పుడే 112 కాల్ చేయండి",
        "amb_btn": "108 అంబులెన్స్ కాల్",
        "nav_home": "డ్యాష్‌బోర్డ్ & లైవ్ క్యూ",
        "nav_discover": "ఆసుపత్రులు & డాక్టర్లను కనుగొనండి",
        "nav_book": "అపాయింట్‌మెంట్ బుక్ చేయండి",
        "nav_records": "ఆరోగ్య రికార్డులు & టైమ్‌లైన్",
        "nav_rx": "ప్రిస్క్రిప్షన్లు & PDF",
        "nav_meds": "స్మార్ట్ మందుల రిమైండర్లు",
        "nav_abha": "ABHA & జాతీయ ఆరోగ్య విధానం",
        "nav_ai": "AI ఆరోగ్య సహాయకుడు (వాయిస్)",
        "nav_emergency": "AI అత్యవసర సహాయం & SOS 112",
        "ai_disclaimer": "AI సాధారణ ఆరోగ్య సమాచారం మరియు ప్రథమ చికిత్స సూచనలను మాత్రమే ఇస్తుంది. ఇది మందులు రాయదు మరియు డాక్టర్‌కు ప్రత్యామ్నాయం కాదు.",
        "speak_hint": "తెలుగు, కన్నడ లేదా ఇంగ్లీష్‌లో మాట్లాడండి లేదా కింద ఆడియో రికార్డ్ చేయండి.",
        "listen_btn": "వినండి (Read Aloud)",
    },
}


def t(key: str, lang: str = "en") -> str:
    return UI_STRINGS.get(lang, UI_STRINGS["en"]).get(key, UI_STRINGS["en"].get(key, key))


def render_tts_button(text: str, lang: str = "en", button_label: str = "Listen Aloud") -> None:
    """Render an interactive Web Speech API Text-to-Speech player for Kannada, Telugu, or English."""
    locale = SPEECH_LOCALE.get(lang, "en-IN")
    safe_text = json.dumps(text[:1800])
    safe_label = json.dumps(button_label)
    html = f"""
    <div style="display:flex;align-items:center;gap:10px;margin:4px 0;">
      <button onclick="speakNow()" style="
        background:linear-gradient(135deg,#0f766e,#0d9488);
        color:white;border:none;padding:8px 16px;border-radius:8px;
        font-weight:600;cursor:pointer;font-size:13px;font-family:sans-serif;">
        🔊 {button_label}
      </button>
      <button onclick="stopSpeak()" style="
        background:#f1f5f9;color:#334155;border:1px solid #cbd5e1;
        padding:8px 12px;border-radius:8px;cursor:pointer;font-size:13px;font-family:sans-serif;">
        ⏹ Stop
      </button>
      <span id="tts_status" style="font-size:12px;color:#64748b;font-family:sans-serif;"></span>
    </div>
    <script>
      const msgText = {safe_text};
      const targetLang = "{locale}";
      function speakNow() {{
        if (!('speechSynthesis' in window)) {{
          document.getElementById('tts_status').innerText = 'Voice playback not supported in this browser.';
          return;
        }}
        window.speechSynthesis.cancel();
        const utter = new SpeechSynthesisUtterance(msgText);
        utter.lang = targetLang;
        utter.rate = 0.95;
        const voices = window.speechSynthesis.getVoices();
        const match = voices.find(v => v.lang && v.lang.toLowerCase().startsWith(targetLang.slice(0,2).toLowerCase()));
        if (match) utter.voice = match;
        utter.onstart = () => {{ document.getElementById('tts_status').innerText = 'Speaking (' + targetLang + ')...'; }};
        utter.onend = () => {{ document.getElementById('tts_status').innerText = 'Finished.'; }};
        window.speechSynthesis.speak(utter);
      }}
      function stopSpeak() {{
        if ('speechSynthesis' in window) window.speechSynthesis.cancel();
        document.getElementById('tts_status').innerText = 'Stopped.';
      }}
    </script>
    """
    components.html(html, height=52)


def render_browser_voice_dictation(lang: str = "en") -> None:
    """Render a live browser Speech-to-Text helper in Kannada, Telugu, or English."""
    locale = SPEECH_LOCALE.get(lang, "en-IN")
    html = f"""
    <div style="background:#f0fdfa;border:1px solid #99f6e4;border-radius:10px;padding:10px 14px;font-family:sans-serif;">
      <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
        <button id="micBtn" onclick="startDictation()" style="
          background:#0284c7;color:white;border:none;padding:8px 14px;border-radius:8px;
          font-weight:600;cursor:pointer;font-size:13px;">
          🎙️ Start Live Voice ({locale})
        </button>
        <button onclick="copyTranscript()" style="
          background:#ffffff;color:#0f172a;border:1px solid #cbd5e1;padding:8px 12px;border-radius:8px;
          cursor:pointer;font-size:13px;">
          📋 Copy Spoken Text
        </button>
        <span id="micStatus" style="font-size:12px;color:#0f766e;">Click mic to speak your symptoms</span>
      </div>
      <textarea id="speechBox" rows="2" placeholder="Your spoken words in {locale} will appear here..."
        style="width:100%;margin-top:8px;padding:8px;border:1px solid #cbd5e1;border-radius:6px;font-size:13px;box-sizing:border-box;"></textarea>
    </div>
    <script>
      let recognition = null;
      function startDictation() {{
        const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SpeechRec) {{
          document.getElementById('micStatus').innerText = 'Live browser mic unavailable; please use the Audio Recorder or text box below.';
          return;
        }}
        recognition = new SpeechRec();
        recognition.lang = "{locale}";
        recognition.interimResults = true;
        recognition.onstart = () => {{ document.getElementById('micStatus').innerText = 'Listening in {locale}...'; }};
        recognition.onresult = (e) => {{
          let txt = '';
          for (let i = 0; i < e.results.length; i++) txt += e.results[i][0].transcript + ' ';
          document.getElementById('speechBox').value = txt.trim();
        }};
        recognition.onerror = (e) => {{ document.getElementById('micStatus').innerText = 'Mic error: ' + e.error + ' (use Audio Recorder below)'; }};
        recognition.onend = () => {{ document.getElementById('micStatus').innerText = 'Done listening. Copy & paste or use Audio Recorder.'; }};
        recognition.start();
      }}
      function copyTranscript() {{
        const box = document.getElementById('speechBox');
        if (box.value) {{
          navigator.clipboard.writeText(box.value);
          document.getElementById('micStatus').innerText = 'Copied! Paste into the message box below.';
        }}
      }}
    </script>
    """
    components.html(html, height=130)
