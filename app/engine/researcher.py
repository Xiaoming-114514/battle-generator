"""联网调研模块。通过 Tavily API 检索相关历史战例和资料。"""

import json

import httpx

from app.config import TAVILY_API_KEY, TAVILY_BASE_URL
from app.deepseek import chat

SEARCH_QUERY_PROMPT = """你是一位军事历史研究员。根据以下架空战役设定，生成3-5个精确的英文搜索短语，用于在搜索引擎中查找相关历史资料。每条搜索短语针对一个维度（历史类似战役、兵种技术、地形战术、后勤补给等）。

战役设定：{context}

返回严格 JSON 数组，不含额外文字：
["搜索短语1", "搜索短语2", "搜索短语3"]
"""


async def build_search_queries(session: dict) -> list[str]:
    """根据 session 中的战役信息，让 LLM 生成搜索词。"""
    answers = session.get("answers", {})
    context = json.dumps(answers, ensure_ascii=False)
    prompt = SEARCH_QUERY_PROMPT.format(context=context)

    resp = await chat(
        [{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=256,
    )
    try:
        queries = json.loads(resp.strip())
        if isinstance(queries, list):
            return queries[:5]
    except json.JSONDecodeError:
        pass
    return []


async def tavily_search(query: str, max_results: int = 3) -> list[dict]:
    """调用 Tavily Search API 搜索。"""
    if not TAVILY_API_KEY:
        return []

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            TAVILY_BASE_URL,
            json={
                "api_key": TAVILY_API_KEY,
                "query": query,
                "max_results": max_results,
                "search_depth": "basic",
            },
            headers={"Content-Type": "application/json"},
            timeout=30.0,
        )
        if resp.status_code != 200:
            return []
        data = resp.json()
        results = data.get("results", [])
        return [
            {"title": r.get("title", ""), "url": r.get("url", ""), "content": r.get("content", "")}
            for r in results
        ]


async def conduct_research(session: dict) -> list[dict]:
    """执行联网调研，返回搜索结果列表。"""
    queries = await build_search_queries(session)
    all_results = []

    for query in queries:
        results = await tavily_search(query, max_results=3)
        all_results.append({"query": query, "results": results})

    session["research_summaries"] = all_results
    return all_results
