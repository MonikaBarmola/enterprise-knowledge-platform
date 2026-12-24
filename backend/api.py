import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from auth import ROLE_PERMISSIONS, authenticate_user, setup_database
from rag import NotIngestedError, answer_question, log_query, retrieve

SESSION_MINUTES = 60

NO_ACCESS_MESSAGE = (
    "I couldn't find any information you are authorized to access for this question."
)

app = FastAPI(title="Enterprise Knowledge Platform API")
bearer = HTTPBearer()

# Logged-in users, kept in server memory: {session_id: {username, role, expires}}.
# Sessions are lost when the server restarts, so users just sign in again.
sessions = {}

setup_database()


class LoginRequest(BaseModel):
    username: str
    password: str


class AskRequest(BaseModel):
    question: str


def create_session(user):
    # Random, unguessable ID. The server remembers who it belongs to.
    session_id = secrets.token_urlsafe(32)
    sessions[session_id] = {
        "username": user["username"],
        "role": user["role"],
        "expires": datetime.now(timezone.utc) + timedelta(minutes=SESSION_MINUTES),
    }
    return session_id


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    session_id = credentials.credentials
    session = sessions.get(session_id)

    if session is None:
        raise HTTPException(status_code=401, detail="Invalid session. Please sign in again.")

    if session["expires"] < datetime.now(timezone.utc):
        del sessions[session_id]
        raise HTTPException(status_code=401, detail="Session expired. Please sign in again.")

    role = session["role"]
    return {
        "session_id": session_id,
        "username": session["username"],
        "role": role,
        # Always looked up on the server, never sent by the client
        "allowed_departments": ROLE_PERMISSIONS.get(role, []),
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/login")
def login(body: LoginRequest):
    user = authenticate_user(body.username, body.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password.")

    return {
        "access_token": create_session(user),
        "token_type": "bearer",
        "username": user["username"],
        "role": user["role"],
        "allowed_departments": user["allowed_departments"],
    }


@app.post("/logout")
def logout(user=Depends(get_current_user)):
    sessions.pop(user["session_id"], None)
    return {"status": "logged out"}


@app.post("/ask")
def ask(body: AskRequest, user=Depends(get_current_user)):
    question = body.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        chunks = retrieve(question, user["allowed_departments"])
    except NotIngestedError as e:
        raise HTTPException(status_code=503, detail=str(e))

    if not chunks:
        answer = NO_ACCESS_MESSAGE
        sources = []
    else:
        answer, sources = answer_question(question, chunks)

    log_query(
        user["username"],
        user["role"],
        question,
        user["allowed_departments"],
        sources,
        len(chunks),
    )

    return {"answer": answer, "sources": sources, "chunks": len(chunks)}