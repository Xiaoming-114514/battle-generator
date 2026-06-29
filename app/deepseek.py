"""DeepSeek API 客户端封装。"""

import httpx

from app.config import DEEPSEEK_API_KEY, DEEPSEEK_MODEL, DEEPSEEK_BASE_URL


class DeepSeekError(Exception):
    pass


async def chat(messages: list[dict], temperature: float = 0.7, max_tokens: int = 2048) -> str:
    """调用 DeepSeek Chat API，返回模型回复文本。"""
    if not DEEPSEEK_API_KEY:
        raise DeepSeekError("未配置 DEEPSEEK_API_KEY，请在 .env 文件中设置。")

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{DEEPSEEK_BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": DEEPSEEK_MODEL,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
            timeout=120.0,
        )
        if resp.status_code != 200:
            raise DeepSeekError(f"DeepSeek API 错误 ({resp.status_code}): {resp.text[:300]}")

        data = resp.json()
        return data["choices"][0]["message"]["content"]
