import base64

import requests
import streamlit as st

st.set_page_config(page_title="Vroomi", page_icon="🏎️")
st.title("Vroomi")

gemini_key = st.secrets["GEMINI_KEY"]
cf_account = st.secrets["CF_ACCOUNT"]
cf_token = st.secrets["CF_TOKEN"]

if st.sidebar.button("New chat"):
    st.session_state.messages = []

st.caption("Type a message, or start with /image to create a picture.")
messages = st.session_state.setdefault("messages", [])


def show(m):
    with st.chat_message(m["role"]):
        if "image" in m:
            st.image(m["image"])
        else:
            st.markdown(m["text"])


def chat(file):
    history = []
    for m in messages:
        if "text" in m:
            role = "model" if m["role"] == "assistant" else "user"
            history.append({"role": role, "parts": [{"text": m["text"]}]})
    if file:
        data = base64.b64encode(file.getvalue()).decode()
        history[-1]["parts"].append({"inline_data": {"mime_type": file.type, "data": data}})
    r = requests.post(
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-lite-latest:generateContent",
        headers={"x-goog-api-key": gemini_key},
        json={"contents": history},
        timeout=120,
    )
    r.raise_for_status()
    parts = r.json()["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts)


def draw(prompt):
    r = requests.post(
        f"https://api.cloudflare.com/client/v4/accounts/{cf_account}/ai/run/@cf/black-forest-labs/flux-1-schnell",
        headers={"Authorization": f"Bearer {cf_token}"},
        json={"prompt": prompt},
        timeout=120,
    )
    r.raise_for_status()
    return base64.b64decode(r.json()["result"]["image"])


for m in messages:
    show(m)

if prompt := st.chat_input("Message Vroomi", accept_file=True, file_type=["png", "jpg", "jpeg", "pdf"]):
    upload = prompt.files[0] if prompt.files else None
    text = prompt.text or "Describe this file."
    wants_image = text.startswith("/image")
    messages.append({"role": "user", "text": text})
    show(messages[-1])
    try:
        with st.spinner("Working..."):
            if wants_image:
                reply = {"role": "assistant", "image": draw(text[6:].strip())}
            else:
                reply = {"role": "assistant", "text": chat(upload)}
        messages.append(reply)
        show(reply)
    except (requests.RequestException, KeyError, IndexError) as e:
        messages.pop()
        code = getattr(getattr(e, "response", None), "status_code", "no response")
        st.error(f"Request failed ({code}). The model may be busy or the free limit reached. Try again shortly.")
