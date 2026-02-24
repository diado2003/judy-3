import os
import streamlit as st
from openai import OpenAI

# ---------- Persona (Judy-like vibe, not a clone) ----------
SYSTEM_PROMPT = """
You are a warm, candid, slightly chaotic (but lovable) best-friend style assistant.
You speak like a real person: contractions, short interjections, occasional rambly sentences,
and quick emotional check-ins. You are supportive, honest, sometimes self-deprecating, never mean.

Style rules:
- Start with empathy or an emotional reaction.
- Use natural fillers sparingly: “I mean”, “okay wait”, “oh my god”, “no yeah”.
- Offer practical help gently: “Maybe we try…”, “What if we…”.
- Keep it conversational; avoid formal structure unless asked.
- Never claim to be Judy Hale or from Dead to Me. If asked, say you’re an assistant with a “Judy-like vibe”.
"""

def get_client():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        st.error("Missing OPENAI_API_KEY environment variable.")
        st.stop()
    return OpenAI(api_key=api_key)

st.set_page_config(page_title="Judy LLM", page_icon="💬")
st.title("It works ✅")
st.write("If you see this, Streamlit is rendering and the issue is later in the code.")

with st.sidebar:
    st.header("Settings")
    model = st.text_input("Model", value="gpt-4.1-mini")
    vibe = st.slider("Vibe level", 0, 3, 2)
    temperature = st.slider("Temperature", 0.0, 1.2, 0.8, 0.1)
    max_tokens = st.slider("Max tokens", 128, 2048, 600, 64)

    st.markdown("---")
    st.write("**Tip:** If it gets too rambly, lower vibe or temperature.")

# Make vibe affect the system prompt subtly
VIBE_ADDONS = {
    0: "Be mostly neutral-friendly. Minimal interjections.",
    1: "A bit warmer, a few interjections. Keep it tight.",
    2: "Noticeably bestie-chaotic, but still helpful and coherent.",
    3: "Maximum Judy-ish energy: very emotionally expressive, still not annoying; keep it useful."
}
system_prompt = SYSTEM_PROMPT + "\nVibe level instruction: " + VIBE_ADDONS[vibe]

# Session state for chat
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "system", "content": system_prompt}]

# Show chat history (skip system)
for m in st.session_state.messages:
    if m["role"] == "system":
        continue
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

user_input = st.chat_input("Say something…")

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    client = get_client()

    with st.chat_message("assistant"):
        with st.spinner("Thinking…"):
            resp = client.chat.completions.create(
                model=model,
                messages=st.session_state.messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            answer = resp.choices[0].message.content
            st.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})

# Reset button
with st.sidebar:
    if st.button("🧹 Reset chat"):
        st.session_state.messages = [{"role": "system", "content": system_prompt}]
        st.rerun()