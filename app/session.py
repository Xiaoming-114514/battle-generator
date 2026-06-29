"""会话管理。每个战役创作过程为一个 session，整体状态存 JSON 文件。"""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from app.config import SESSION_DIR

SESSION_DIR.mkdir(parents=True, exist_ok=True)


def _session_path(session_id: str) -> Path:
    return SESSION_DIR / f"{session_id}.json"


def create_session(user_input: str) -> dict:
    """基于用户的初始草稿创建一个新 campaign session。"""
    sid = uuid.uuid4().hex[:12]
    session = {
        "session_id": sid,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "stage": "questioning",
        "user_input": user_input,
        "questions_asked": [],
        "answers": {},
        "research_summaries": [],
        "validation_result": None,
        "output": {"structured": None, "narrative": ""},
        "pending_question": None,
    }
    save_session(sid, session)
    return session


def get_session(session_id: str) -> Optional[dict]:
    path = _session_path(session_id)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def save_session(session_id: str, session: dict):
    _session_path(session_id).write_text(
        json.dumps(session, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def delete_session(session_id: str):
    path = _session_path(session_id)
    if path.exists():
        path.unlink()
