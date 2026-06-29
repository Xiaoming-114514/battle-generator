"""合理性验证器。根据战役设定与历史资料，判断用户自定结果是否合乎战争逻辑。"""

import json

from app.deepseek import chat

VALIDATE_PROMPT = """你是一位军事分析专家，专门评估架空战役设定的逻辑合理性。

## 任务
根据以下战役信息，判断用户指定的战役结果是否合理（符合战争逻辑和军事常识）。

## 战役信息
{campaign_context}

## 参考资料
{research_context}

## 用户指定的结果
{expected_outcome}

## 判定标准
- 兵力悬殊（3:1以上）时弱方难以正面决胜，除非存在地形、战术、补给、天气或第三方等重大变量
- 技术水平差距过大时优势方不应轻易落败
- 补给不足的一方难以支撑长期作战
- 攻守双方在城防战中各有固有优势因素

## 输出格式
返回严格 JSON，不含额外文字：

若结果合理：
{{"passed": true, "issues": [], "suggestions": []}}

若存在逻辑矛盾：
{{
  "passed": false,
  "issues": ["矛盾点1", "矛盾点2"],
  "suggestions": [
    "建议1：补充某细节可使结果合理",
    "建议2：另一条合理化路径",
    "建议3：第三条路径"
  ]
}}

每个 issue 简明扼要，每个 suggestion 应具体可行。最多 3 条 issues，最多 3 条 suggestions。"""


async def validate_campaign(session: dict) -> dict:
    """对当前战役设定进行军事逻辑合理性验证。"""
    answers = session.get("answers", {})
    research = session.get("research_summaries", [])

    campaign_ctx = json.dumps(answers, ensure_ascii=False, indent=2)
    research_ctx = json.dumps(research, ensure_ascii=False, indent=2)
    expected = answers.get("expected_outcome", "未指定")

    prompt = VALIDATE_PROMPT.format(
        campaign_context=campaign_ctx,
        research_context=research_ctx if research_ctx else "无参考资料",
        expected_outcome=expected,
    )

    resp = await chat(
        [{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=1024,
    )

    try:
        result = json.loads(resp.strip())
    except json.JSONDecodeError:
        result = {"passed": True, "issues": [], "suggestions": []}

    session["validation_result"] = result
    return result
