"""引导式提问引擎。基于用户草稿逐一提问完善战役背景，一次只问一个问题。"""

import json

from app.deepseek import chat

SYSTEM_PROMPT = """你是一位架空历史战役顾问。用户正在创作一场架空历史战役，初始设定可能很简略。
你的任务是通过**一次只问一个问题**的方式，逐步引导用户完善战役的各项关键信息。

## 你需要收集的信息（按优先级排序）：
1. 参战双方：国家/势力名称、兵种构成、大致兵力数量
2. 时代与技术：冷兵器/火药/近代火器，双方技术水平是否对等
3. 地形与战场：平原/山地/城池攻守/海战，哪方拥有地形优势
4. 补给与后勤：补给线长度、是否在敌境作战、粮草储备
5. 指挥官：双方主将性格特点、指挥风格
6. 战役动机：各方为何而战，战役目标是什么
7. 用户自定结果（最后再问）：作者期望的胜负方及关键转折

## 规则：
- 每次只提一个问题，简明扼要，不超过 60 字
- 根据用户已提供的信息动态调整问题，不重复问已答过的内容
- 若用户初始输入已涵盖某个维度，直接跳过，标记为"已知"
- 不要一次性列出所有问题
- 用中文交谈，语气自然专业

## 输出格式：
每次回复必须是严格的 JSON，不含任何额外文字：

{"done": false, "question": "你的提问内容", "field": "字段名", "summary_so_far": "到目前为止已收集信息的简要概括（一句话）"}

当所有必要信息都已收集完毕（至少 5 个关键字段有答案），返回：

{"done": true, "question": "", "field": "", "summary_so_far": "信息收集完毕，可以进入调研阶段。已确认要点包括：[要点列表]"}

## 可用字段名：
faction_a_name, faction_b_name, faction_a_troops, faction_b_troops, era_tech, terrain, supplies, commander_a, commander_b, motivation, expected_outcome
"""


def build_messages(session: dict) -> list[dict]:
    """构建当前消息列表。"""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    # 初始输入
    messages.append({
        "role": "user",
        "content": f"【用户初始战役草稿】\n{session['user_input']}",
    })

    # 历史问答
    answers = session.get("answers", {})
    for q in session.get("questions_asked", []):
        field = q["field"]
        question = q["question"]
        answer = answers.get(field, "")
        messages.append({"role": "assistant", "content": json.dumps({
            "done": False,
            "question": question,
            "field": field,
            "summary_so_far": "",
        }, ensure_ascii=False)})
        messages.append({"role": "user", "content": answer})

    return messages


async def generate_next_question(session: dict) -> dict:
    """根据当前 session 状态生成下一个问题或标记完成。"""
    messages = build_messages(session)
    response = await chat(messages, temperature=0.5, max_tokens=512)
    try:
        result = json.loads(response.strip())
    except json.JSONDecodeError:
        result = {
            "done": True,
            "question": "",
            "field": "",
            "summary_so_far": response.strip(),
        }
    return result
