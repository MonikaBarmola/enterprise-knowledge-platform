import os

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="Enterprise Knowledge Platform", page_icon="🔐")

st.title("🔐 Enterprise Knowledge Platform")
st.caption("Secure RAG with retrieval-level RBAC")

if "user" not in st.session_state:
    st.session_state.user = None

if st.session_state.user is None:
    st.subheader("Login")

    if st.session_state.get("notice"):
        st.warning(st.session_state.pop("notice"))

    with st.form("login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in")

    if submitted:
        try:
            resp = requests.post(
                f"{API_URL}/login",
                json={"username": username, "password": password},
                timeout=30,
            )
        except requests.RequestException:
            st.error("Cannot reach the API server. Please try again in a moment.")
            st.stop()

        if resp.status_code == 200:
            st.session_state.user = resp.json()
            st.rerun()
        st.error("Invalid username or password.")

    st.info("Demo accounts are listed in the README.")
    st.stop()

user = st.session_state.user

with st.sidebar:
    st.success(f"Logged in: {user['username']}")
    st.write(f"Role: **{user['role']}**")
    st.write("Allowed departments:")
    for dept in user["allowed_departments"]:
        st.write(f"- {dept}")

    if st.button("Log out"):
        try:
            requests.post(
                f"{API_URL}/logout",
                headers={"Authorization": f"Bearer {user['access_token']}"},
                timeout=10,
            )
        except requests.RequestException:
            pass
        st.session_state.user = None
        st.rerun()

question = st.text_area(
    "Ask a question",
    placeholder="Example: What is the engineering deployment process?"
)

if st.button("Ask", type="primary", disabled=not question.strip()):
    try:
        resp = requests.post(
            f"{API_URL}/ask",
            json={"question": question},
            headers={"Authorization": f"Bearer {user['access_token']}"},
            timeout=120,
        )
    except requests.RequestException:
        st.error("Cannot reach the API server. Please try again in a moment.")
        st.stop()

    if resp.status_code == 401:
        st.session_state.user = None
        st.session_state.notice = "Your session expired. Please sign in again."
        st.rerun()

    if resp.status_code != 200:
        st.error(resp.json().get("detail", "Something went wrong."))
        st.stop()

    result = resp.json()

    if result["chunks"] == 0:
        st.warning(result["answer"])
    else:
        st.subheader("Answer")
        st.write(result["answer"])

        if result["sources"]:
            st.subheader("Sources")
            for source in result["sources"]:
                st.write(f"- {source}")