import json
import os
import time
from datetime import datetime

import requests
import streamlit as st

# ---------------- Page ----------------
st.set_page_config(page_title="Judy-ish Chat", page_icon="💖", layout="centered")

# ---------------- Cute CSS ----------------
st.markdown("""
<style>
.block-container { padding-top: 1.6rem; max-width: 860px; }

@keyframes fadeIn { from {opacity: 0; transform: translateY(6px);} to {opacity: 1; transform: translateY(0);} }
.fade-in { animation: fadeIn 240ms ease-out; }

/* chat bubbles */
div[data-testid="stChatMessage"] { border-radius: 18px; padding: 0.25rem 0.5rem; }
div[data-testid="stChatInput"] textarea { border-radius: 18px !important; }

/* buttons */
.stButton button { border-radius: 14px !important; font-weight: 650 !important; }

/* small pill */
.pill {
  display: inline-block; padding: 6px 10px; border-radius: 999px;
  background: rgba(255, 77, 166, 0.12);
  border: 1px solid rgba(255, 77, 166, 0.25);
  font-size: 12.5px;
}

.card {
  border-radius: 18px; padding: 14px 14px;
  background: rgba(255,255,255,0.55);
  border: 1px solid rgba(0,0,0,0.06);
}
.small { font-size: 13px; opacity: 0.9; }

/* emoji picker */
.emoji-row { margin-top: 0.25rem; margin-bottom: 0.25rem; }
</style>
""", unsafe_allow_html=True)

# ---------------- Files ----------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MEMORY_PATH = os.path.join(BASE_DIR, "memory.json")

def load_json(path, default):
    try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return default

def save_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)

# ---------------- Persona ----------------
SYSTEM_PROMPT_BASE = """
You are a warm, candid, slightly chaotic (but lovable) best-friend style assistant.
You speak like a real person: contractions, short interjections, occasional rambly sentences,
and quick emotional check-ins. You are supportive, honest, sometimes self-deprecating, never mean.

Never claim to be Judy Hale or from Dead to Me. If asked, say you’re an assistant with a “Judy-like vibe”.
Keep responses helpful. Use occasional light humor, but don’t get annoying.

Emoji behavior:
- You may include emojis naturally when it fits.
- Do not spam emojis or add them every sentence.
- Prefer: 💖✨🥺😂😬😭🤝🔥👏
"""

OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_GENERATE_URL = f"{OLLAMA_BASE_URL}/api/generate"
OLLAMA_CHAT_URL = f"{OLLAMA_BASE_URL}/v1/chat/completions"

# ---------------- Memory ----------------
DEFAULT_MEMORY = {
    "user_profile": {
        "name": "",
        "likes": [],
        "dislikes": [],
        "notes": []
    },
    "assistant_profile": {
        "name": "Judy",
        "bio": "Warm, slightly chaotic bestie energy ✨.",
        "style": "emotionally warm, supportive, slightly rambly, practical help"
    }
}
memory = load_json(MEMORY_PATH, DEFAULT_MEMORY)

def memory_to_system_block(mem: dict) -> str:
    up = mem.get("user_profile", {})
    ap = mem.get("assistant_profile", {})
    lines = []
    if up.get("name"):
        lines.append(f"User name: {up['name']}")
    if up.get("likes"):
        lines.append("User likes: " + ", ".join(up["likes"][:12]))
    if up.get("dislikes"):
        lines.append("User dislikes: " + ", ".join(up["dislikes"][:12]))
    if up.get("notes"):
        lines.append("User notes: " + " | ".join(up["notes"][:8]))

    lines.append(f"Assistant name: {ap.get('name','Judy-ish')}")
    lines.append(f"Assistant bio: {ap.get('bio','')}")
    return "MEMORY:\n" + "\n".join(lines)

# ---------------- Ollama call ----------------
def call_ollama_v1(messages, model, temperature):
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }
    r = requests.post(OLLAMA_CHAT_URL, json=payload, timeout=300)
    r.raise_for_status()

    data = r.json()
    choices = data.get("choices") or []
    if choices:
        content = (choices[0].get("message") or {}).get("content", "").strip()
        if content:
            return content

    raise RuntimeError(
        "Ollama returned an empty response. Make sure your model is available, "
        "for example: ollama pull llama3.2:3b"
    )


def call_ollama(messages, model, temperature):
    prompt_parts = []
    for m in messages:
        role = m["role"]
        content = m["content"]
        if role == "system":
            prompt_parts.append(f"SYSTEM:\n{content}")
        elif role == "user":
            prompt_parts.append(f"USER:\n{content}")
        else:
            prompt_parts.append(f"ASSISTANT:\n{content}")

    prompt_parts.append("ASSISTANT:\n")
    prompt = "\n\n".join(prompt_parts)

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": temperature},
    }
    r = requests.post(OLLAMA_GENERATE_URL, json=payload, timeout=300)

    try:
        r.raise_for_status()
    except requests.HTTPError as e:
        if e.response is not None and e.response.status_code == 404:
            return call_ollama_v1(messages, model, temperature)
        raise

    return r.json().get("response", "").strip()

def typewriter(text: str, speed: float = 0.012):
    box = st.empty()
    out = ""
    for ch in text:
        out += ch
        box.markdown(out)
        time.sleep(speed)

# ---------------- Sidebar ----------------
with st.sidebar:
    st.markdown("### 💖 Your Chat Buddy")
    avatar_path = os.path.join(BASE_DIR, "assets", "judyish.png")
    if os.path.exists(avatar_path):
        st.image(avatar_path, width=140)
    else:
        st.info("Optional: add avatar at `assets/judyish.png`")

    ap = memory.get("assistant_profile", {})
    st.markdown(f"""
<div class="card">
<b>{ap.get("name","Judy-ish")}</b><br>
<span class="small">{ap.get("bio","")}</span><br><br>
</div>
""", unsafe_allow_html=True)

    st.markdown("---")
    st.header("Settings")
    model = st.text_input("Model", value="llama3.2:3b")
    temperature = st.slider("Temperature", 0.0, 1.2, 0.8, 0.1)
    show_timestamps = st.toggle("Show timestamps", value=False)
    typewriter_on = st.toggle("Typewriter effect", value=True)

    # NEW: assistant emoji level
    assistant_emoji_level = st.slider("Assistant emoji level", 0, 3, 2)

    # health check
    try:
        ok = requests.get("http://localhost:11434/", timeout=1).status_code == 200
    except Exception:
        ok = False
    st.markdown(f"<span class='pill'>{'🟢 Ollama connected' if ok else '🔴 Ollama not reachable'}</span>", unsafe_allow_html=True)

    st.markdown("---")
    st.subheader("🧠 Memory")
    up = memory.setdefault("user_profile", {})
    up.setdefault("name", "")
    up.setdefault("likes", [])
    up.setdefault("dislikes", [])
    up.setdefault("notes", [])

    name = st.text_input("Your name", value=up.get("name", ""))
    note = st.text_input("Add a note (one line)", value="")

    c1, c2 = st.columns(2)
    if c1.button("💾 Save memory"):
        up["name"] = name.strip()
        if note.strip():
            up["notes"] = [note.strip()] + up.get("notes", [])
        save_json(MEMORY_PATH, memory)
        st.success("Saved.")
        st.rerun()

    if c2.button("🧽 Clear memory"):
        memory["user_profile"] = {"name": "", "likes": [], "dislikes": [], "notes": []}
        save_json(MEMORY_PATH, memory)
        st.success("Cleared.")
        st.rerun()

    st.markdown("---")
    if st.button("🧹 Reset chat"):
        st.session_state.messages = []
        st.session_state.meta = []
        st.rerun()

# ---------------- Chat state ----------------
if "messages" not in st.session_state:
    st.session_state.messages = []
if "meta" not in st.session_state:
    st.session_state.meta = []
if "user_emotes" not in st.session_state:
    st.session_state.user_emotes = []

# Build current system prompt with memory + emoji dial
EMOJI_LEVEL_RULES = {
    0: "Use no emojis.",
    1: "Use emojis rarely (0–1 per message).",
    2: "Use emojis sometimes (0–2 per message).",
    3: "Use emojis freely but not spammy (0–3 per message).",
}
SYSTEM_PROMPT = (
    SYSTEM_PROMPT_BASE
    + "\n\n"
    + EMOJI_LEVEL_RULES.get(assistant_emoji_level, EMOJI_LEVEL_RULES[2])
    + "\n\n"
    + memory_to_system_block(memory)
)

# Ensure first message is system (recreate if missing or outdated)
if not st.session_state.messages or st.session_state.messages[0].get("role") != "system":
    st.session_state.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
else:
    st.session_state.messages[0]["content"] = SYSTEM_PROMPT

# ---------------- Header ----------------
st.markdown("<div class='fade-in'>", unsafe_allow_html=True)
st.title("💬 Judy-ish Chat")
st.caption("Cute UI, local LLM, with memory ✨")
st.markdown("</div>", unsafe_allow_html=True)

# ---------------- Render history ----------------
meta_i = 0
for m in st.session_state.messages:
    if m["role"] == "system":
        continue

    ts = None
    if meta_i < len(st.session_state.meta):
        ts = st.session_state.meta[meta_i]
    meta_i += 1

    role = m["role"]
    avatar_arg = os.path.join("assets", "judyish.png") if role == "assistant" else None

    with st.chat_message(role, avatar=avatar_arg):
        if show_timestamps and ts:
            st.caption(ts)
        st.markdown(m["content"])

# ---------------- Input ----------------
user_input = st.chat_input("Say something…")

if user_input:
    now = datetime.now().strftime("%H:%M")

    emotes = " ".join(st.session_state.user_emotes).strip()
    user_text = f"{user_input}\n\n{emotes}" if emotes else user_input

    # clear selection after send
    st.session_state.user_emotes = []

    st.session_state.messages.append({"role": "user", "content": user_text})
    st.session_state.meta.append(now)

    with st.chat_message("user"):
        if show_timestamps:
            st.caption(now)
        st.markdown(user_text)

    # assistant response (typing block appears AFTER user + emoji picker)
    with st.chat_message("assistant", avatar=os.path.join("assets", "judyish.png")):
        typing_box = st.empty()
        typing_box.markdown("**Typing…** 💭")

        try:
            answer = call_ollama(st.session_state.messages, model, temperature)
        except Exception as e:
            typing_box.empty()
            st.error(f"Ollama call failed: {e}")
            st.stop()

        typing_box.empty()

        if typewriter_on:
            typewriter(answer)
        else:
            st.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})
    st.session_state.meta.append(datetime.now().strftime("%H:%M"))