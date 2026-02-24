import streamlit as st
import requests

st.set_page_config(page_title="Judy-ish Chat (Local)", page_icon="💬")
st.markdown("""
<style>
/* overall spacing */
.block-container { padding-top: 2rem; }

/* cute rounded cards */
div[data-testid="stChatMessage"] {
  border-radius: 18px;
  padding: 0.25rem 0.5rem;
}

/* make chat input rounded */
div[data-testid="stChatInput"] textarea {
  border-radius: 18px !important;
}

/* buttons */
.stButton button {
  border-radius: 14px !important;
  padding: 0.5rem 0.9rem !important;
  font-weight: 600 !important;
}

/* sidebar title vibe */
section[data-testid="stSidebar"] h2, section[data-testid="stSidebar"] h3 {
  letter-spacing: 0.2px;
}
</style>
""", unsafe_allow_html=True)

st.title("💖 Judy-ish Chat 💖")
st.caption("Runs locally via Ollama — no API key, no quota issues.")

SYSTEM_PROMPT = """
You are a warm, candid, slightly chaotic (but lovable) best-friend style assistant.
You speak like a real person: contractions, short interjections, occasional rambly sentences,
and quick emotional check-ins. You are supportive, honest, sometimes self-deprecating, never mean.

Never claim to be Judy Hale or from Dead to Me. If asked, say you’re an assistant with a “Judy-like vibe”.
"""

OLLAMA_URL = "http://localhost:11434/api/generate"

with st.sidebar:
    st.header("Settings")
    model = st.text_input("Model", value="llama3.2:3b")
    temperature = st.slider("Temperature", 0.0, 1.2, 0.8, 0.1)
    st.markdown("---")
    if st.button("💖 Reset chat"):
        st.session_state.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        st.rerun()

if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "system", "content": SYSTEM_PROMPT}]

# Render chat history (skip system)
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

    # Build a single prompt for /api/generate
    prompt_parts = []
    for m in st.session_state.messages:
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

    with st.chat_message("assistant"):
        with st.spinner("Thinking…"):
            try:
                r = requests.post(OLLAMA_URL, json=payload, timeout=300)
                r.raise_for_status()
                answer = r.json().get("response", "").strip()
            except Exception as e:
                st.error(f"Ollama call failed: {e}")
                st.stop()

            st.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})