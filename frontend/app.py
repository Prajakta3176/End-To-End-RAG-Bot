import os
import uuid
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "https://end-to-end-rag-bot-backend.onrender.com")

st.set_page_config(page_title="RAG Production Bot", page_icon="🤖", layout="wide")
st.title("🤖 Production RAG Assistant")

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []

# --- Sidebar: Upload & Document Management ---
with st.sidebar:
    st.header("📁 Upload Documents")
    uploaded_file = st.file_uploader(
        "Supported: PDF, Word, Excel, CSV, TXT, MD",
        type=["pdf", "docx", "xlsx", "xls", "csv", "txt", "md"],
    )

    if uploaded_file and st.button("Ingest File", type="primary", use_container_width=True):
        with st.spinner(f"Ingesting {uploaded_file.name}..."):
            try:
                files = {"file": (uploaded_file.name, uploaded_file.getvalue())}
                res = requests.post(f"{API_URL}/documents/upload", files=files, timeout=120)
                if res.status_code == 200:
                    data = res.json()
                    st.success(f"Uploaded! ({data.get('chunks_created', 0)} chunks)")
                else:
                    try:
                        err = res.json().get("detail", "Upload failed")
                    except Exception:
                        err = f"Upload failed ({res.status_code}): {res.text[:300]}"
                    st.error(err)
            except requests.exceptions.RequestException as e:
                st.error(f"Could not reach backend ({API_URL}): {e}")

    st.divider()
    st.subheader("📚 Indexed Documents")
    try:
        docs_res = requests.get(f"{API_URL}/documents", timeout=15)
        docs = docs_res.json().get("documents", []) if docs_res.status_code == 200 else []
    except Exception:
        docs = []

    if not docs:
        st.caption("No documents uploaded yet.")
    else:
        for doc in docs:
            col1, col2 = st.columns([4, 1])
            col1.write(f"📄 {doc['filename']}")
            if col2.button("🗑️", key=doc["doc_id"]):
                try:
                    requests.delete(f"{API_URL}/documents/{doc['doc_id']}", timeout=15)
                except Exception as e:
                    st.error(f"Delete failed: {e}")
                st.rerun()

# --- Main Area: Chat Interface ---
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander("📌 Sources"):
                for s in msg["sources"]:
                    loc = f"Page {s['page']}" if s.get("page") else (f"Sheet: {s['sheet_name']}" if s.get("sheet_name") else "")
                    st.write(f"- **{s['filename']}** {loc} (score: `{s['score']}`)")

if prompt := st.chat_input("Ask a question about your documents..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                res = requests.post(
                    f"{API_URL}/chat",
                    json={"query": prompt, "session_id": st.session_state.session_id, "stream": False},
                    timeout=90,
                )
                if res.status_code == 200:
                    data = res.json()
                    answer = data["answer"]
                    sources = data.get("sources", [])
                    st.markdown(answer)
                    if sources:
                        with st.expander("📌 Sources"):
                            for s in sources:
                                loc = f"Page {s['page']}" if s.get("page") else (f"Sheet: {s['sheet_name']}" if s.get("sheet_name") else "")
                                st.write(f"- **{s['filename']}** {loc} (score: `{s['score']}`)")
                    st.session_state.messages.append({"role": "assistant", "content": answer, "sources": sources})
                else:
                    try:
                        err = res.json().get("detail", "Error generating response")
                    except Exception:
                        err = f"Server error ({res.status_code}): {res.text[:300]}"
                    st.error(err)
            except requests.exceptions.RequestException as e:
                st.error(f"Could not reach backend ({API_URL}): {e}")
