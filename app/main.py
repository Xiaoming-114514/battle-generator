"""FastAPI 应用入口。提供 REST API 并托管前端静态文件。"""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.session import create_session, get_session, save_session
from app.engine.questioner import generate_next_question
from app.engine.researcher import conduct_research
from app.engine.validator import validate_campaign
from app.engine.generator import generate_structured, generate_narrative, expand_paragraph

import uvicorn
from app.config import PORT, ROOT_DIR

app = FastAPI(title="战役生成器", description="基于 LLM 的架空历史战役创作工具")

# ---- 请求/响应模型 ----

class StartRequest(BaseModel):
    user_input: str

class AnswerRequest(BaseModel):
    answer: str

class OutcomeRequest(BaseModel):
    expected_outcome: str

class ExpandRequest(BaseModel):
    paragraph: str
    direction: str = "详细描写该阶段的战术展开过程"

# ---- API 路由 ----

@app.post("/api/session/start")
async def api_start(req: StartRequest):
    """创建新战役会话，返回第一个引导问题。"""
    session = create_session(req.user_input)
    result = await generate_next_question(session)
    save_session(session["session_id"], session)
    return {
        "session_id": session["session_id"],
        "done": result.get("done", False),
        "question": result.get("question", ""),
        "field": result.get("field", ""),
        "summary": result.get("summary_so_far", ""),
    }


@app.post("/api/session/{session_id}/answer")
async def api_answer(session_id: str, req: AnswerRequest):
    """提交当前问题的回答，返回下一个问题。"""
    session = get_session(session_id)
    if not session:
        raise HTTPException(404, "会话不存在")

    # 若当前有 pending field，将答案存入
    last_q = session["questions_asked"][-1] if session["questions_asked"] else None
    if last_q:
        field = last_q["field"]
        session["answers"][field] = req.answer
        last_q["answer"] = req.answer

    result = await generate_next_question(session)
    if result.get("done"):
        session["stage"] = "ready_for_research"
    else:
        session["questions_asked"].append({
            "field": result["field"],
            "question": result["question"],
        })

    save_session(session_id, session)
    return {
        "done": result.get("done", False),
        "question": result.get("question", ""),
        "field": result.get("field", ""),
        "summary": result.get("summary_so_far", ""),
    }


@app.post("/api/session/{session_id}/research")
async def api_research(session_id: str):
    """触发联网调研，返回搜索结果。"""
    session = get_session(session_id)
    if not session:
        raise HTTPException(404, "会话不存在")

    results = await conduct_research(session)
    session["stage"] = "researching"
    save_session(session_id, session)

    # 统计结果数量
    count = sum(len(r.get("results", [])) for r in results)
    return {"queries": len(results), "total_results": count, "results": results}


@app.post("/api/session/{session_id}/validate")
async def api_validate(session_id: str, req: OutcomeRequest):
    """设置战役结果并执行合理性验证。"""
    session = get_session(session_id)
    if not session:
        raise HTTPException(404, "会话不存在")

    session["answers"]["expected_outcome"] = req.expected_outcome
    result = await validate_campaign(session)

    if result.get("passed"):
        session["stage"] = "ready_to_generate"
    else:
        session["stage"] = "needs_fix"

    save_session(session_id, session)
    return {
        "passed": result.get("passed", True),
        "issues": result.get("issues", []),
        "suggestions": result.get("suggestions", []),
    }


@app.post("/api/session/{session_id}/fix")
async def api_fix(session_id: str, req: AnswerRequest):
    """用户补充细节后重新验证。"""
    session = get_session(session_id)
    if not session:
        raise HTTPException(404, "会话不存在")

    answers = session.get("answers", {})
    existing = answers.get("additional_details", "")
    answers["additional_details"] = (existing + "\n" + req.answer).strip()
    session["answers"] = answers

    result = await validate_campaign(session)

    if result.get("passed"):
        session["stage"] = "ready_to_generate"
    else:
        session["stage"] = "needs_fix"

    save_session(session_id, session)
    return {
        "passed": result.get("passed", True),
        "issues": result.get("issues", []),
        "suggestions": result.get("suggestions", []),
    }


@app.post("/api/session/{session_id}/generate")
async def api_generate(session_id: str):
    """生成最终输出：结构化档案 + 史叙记述。"""
    session = get_session(session_id)
    if not session:
        raise HTTPException(404, "会话不存在")

    structured = await generate_structured(session)
    narrative = await generate_narrative(session)  # 返回 dict，不再是 str

    session["stage"] = "done"
    save_session(session_id, session)

    return {
        "session_id": session_id,
        "structured": structured,
        "narrative": narrative,  # {title, sections[], full_text, assessment, word_count}
    }


@app.post("/api/session/{session_id}/expand")
async def api_expand(session_id: str, req: ExpandRequest):
    """扩写指定段落。"""
    session = get_session(session_id)
    if not session:
        raise HTTPException(404, "会话不存在")

    expanded = await expand_paragraph(req.paragraph, req.direction)
    return {"expanded": expanded}


@app.get("/api/session/{session_id}")
async def api_get_session(session_id: str):
    """获取会话完整状态。"""
    session = get_session(session_id)
    if not session:
        raise HTTPException(404, "会话不存在")
    return session


# ---- 静态文件 ----

static_dir = ROOT_DIR / "static"
app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")


# ---- 启动入口 ----

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=PORT, reload=True)
