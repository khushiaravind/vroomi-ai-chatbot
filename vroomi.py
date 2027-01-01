import base64

import requests
import streamlit as st

st.set_page_config(page_title="Vroomi", page_icon="🏎️")
st.title("Vroomi")

with st.sidebar:
    gemini_key = st.text_input("Gemini API key", type="password")
    cf_account = st.text_input("Cloudflare account ID")
    cf_token = st.text_input("Cloudflare API token", type="password")
    upload = st.file_uploader("Attach an image or PDF", type=["png", "jpg", "jpeg", "pdf"])
    if st.button("New chat"):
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
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent",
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

if text := st.chat_input("Message Vroomi"):
    wants_image = text.startswith("/image")
    if wants_image and not (cf_account and cf_token):
        st.warning("Add your Cloudflare ID and token in the sidebar.")
    elif not wants_image and not gemini_key:
        st.warning("Add your Gemini key in the sidebar.")
    else:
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
            st.error(f"Request failed ({code}). Check your keys or wait if you hit the free limit.")
