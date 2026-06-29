"""
输出生成器。

分三层生成：
  1. 结构化战役档案（JSON，含逐日时间线 + 子战斗）
  2. 战役叙述大纲（确定章节结构与每节要点）
  3. 逐章节详写 → 拼装为完整战役纪事

风格参考：滑铁卢战役记述 — 逐日推进、子战斗细节、指挥决策、态势分析。
"""

import json

from app.deepseek import chat


# ============================================================
# 1. 结构化战役档案
# ============================================================

STRUCTURED_PROMPT = """你是一位军事档案员。请根据以下战役设定，生成一份详尽的结构化战役档案 JSON。

## 战役信息
{campaign_context}

## 参考资料
{research_context}

## 输出格式（严格 JSON，不含额外文字）
{{
  "meta": {{
    "name": "战役名称",
    "era": "时代背景",
    "location": "战场地点（含地理特征）",
    "duration": "战役总持续时间",
    "date_range": "起止日期（架空历法即可）",
    "weather": "战役期间天气概况"
  }},
  "factions": [
    {{
      "name": "势力名称",
      "commander": "主将姓名及简要履历",
      "secondaries": ["副将/各军团指挥官姓名及职责"],
      "strength": "总兵力",
      "composition": "兵种构成（步兵/骑兵/炮兵/特殊兵种及数量）",
      "objective": "战略目标",
      "supply_status": "补给线状况",
      "morale": "士气评估",
      "outcome": "最终结果"
    }}
  ],
  "terrain": "战场地形详细描述（山脉、河流、道路、据点等）",
  "timeline": [
    {{
      "day": "第X日",
      "date": "架空日期",
      "summary": "当日总体态势概述（1-2句）",
      "engagements": [
        {{
          "name": "子战斗/交战名称",
          "time": "时段（如：清晨/午前/下午/黄昏/夜间）",
          "location": "具体交战地点",
          "attacker": "进攻方",
          "defender": "防守方",
          "action": "战斗经过简述",
          "outcome": "该子战斗结果",
          "significance": "对全局的影响"
        }}
      ],
      "end_of_day": "日终态势（双方位置变化、伤亡概况、士气变化）"
    }}
  ],
  "decisive_factor": "决定性因素分析",
  "casualties": "双方伤亡估计（分阶段）",
  "consequences": "战役后果与长远影响"
}}"""


# ============================================================
# 2. 叙述大纲
# ============================================================

OUTLINE_PROMPT = """你是一位战史学家，正在为一部详尽的战史著作规划章节。请根据以下战役档案，生成一份详细的叙述大纲。

## 战役档案
{structured_json}

## 写作要求
- 风格参考滑铁卢战役的标准战史记述：逐日推进、子战斗详写、指挥官决策过程、战场态势变化
- 不是冷冰冰的概括，而是有血有肉的完整战役纪事
- 每个章节都要有明确的叙事焦点

## 输出格式（严格 JSON）
{{
  "title": "战役纪事标题",
  "sections": [
    {{
      "id": "section-1",
      "title": "章节标题",
      "focus": "本章叙事焦点（1-2句话说明要写什么）",
      "key_points": ["需要覆盖的要点1", "需要覆盖的要点2", "..."],
      "estimated_words": 800,
      "source_day": "对应 timeline 中的第X日（如适用）"
    }}
  ],
  "total_estimated_words": 6000
}}

章节应包含但不限于：
- 战略背景与战前态势
- 每个战役日（逐日推进，每日可拆分为晨/午/暮/夜）
- 关键子战斗的独立详写
- 指挥官的关键决策时刻
- 战役转折点的深度分析
- 战后清算与历史影响
- 史家评述

请确保大纲覆盖完整战役进程，不遗漏任何一个作战日。"""


# ============================================================
# 3. 逐章节生成
# ============================================================

SECTION_PROMPT = """你是一位战史学家，正在撰写一部详尽战役纪事中的一个章节。请根据以下材料，写出本章的完整正文。

## 战役完整档案
{structured_json}

## 本章信息
- 章节标题：{section_title}
- 叙事焦点：{section_focus}
- 需要覆盖的要点：{key_points}

## 写作要求
- 风格：现代史叙风格，参考《剑桥战争史》中滑铁卢战役章节的笔法
- 必须有叙事感：写出战斗的动态发展过程，不是静态描述
- 包含以下要素（视章节内容适用）：
  · 时间线推进：明确写出"清晨""午前""时至下午"等时间锚点
  · 地理空间感：部队在战场上的位置移动、地形利用
  · 指挥决策：指挥官为何做出某个决定，其考量是什么
  · 子战斗细节：具体的交锋过程，谁进攻、谁防守、如何变化
  · 态势变化：战斗中力量对比的消长
  · 人的因素：疲劳、士气、误判、意外事件
- 语言精练有力，避免空泛修辞，用具体的军事细节支撑叙述
- 字数：约 {estimated_words} 字
- 直接输出正文，不要加标题前缀（系统会自动添加）
- 不要输出任何元说明（如"以下是正文"之类）"""


# ============================================================
# 4. 史家评述
# ============================================================

ASSESSMENT_PROMPT = """你是一位战史学家。请基于以下完整战役纪事，撰写一段"史家评述"。

## 战役纪事
{narrative_text}

## 要求
- 站在后世史学家的视角，分析这场战役的胜败关键
- 评价双方指挥官的决策得失
- 指出战役中的偶然性与必然性
- 讨论这场战役在军事史上的典型意义
- 约 300-500 字
- 直接输出正文"""


# ============================================================
# 5. 扩写
# ============================================================

EXPAND_PROMPT = """你是一位战史作家。以下是一篇战役纪事中的某个段落，请根据要求对其进行扩写。

## 原段落
{paragraph}

## 扩写方向
{direction}

## 要求
- 保持与原文一致的现代史叙风格
- 扩写后约 500-1000 字
- 补充具体的战斗细节、指挥决策、态势变化
- 直接输出扩写后的段落"""


# ============================================================
# 生成函数
# ============================================================

async def generate_structured(session: dict) -> dict:
    """生成结构化战役档案（含逐日时间线与子战斗）。"""
    answers = session.get("answers", {})
    research = session.get("research_summaries", [])

    campaign_ctx = json.dumps(answers, ensure_ascii=False, indent=2)
    research_ctx = json.dumps(research, ensure_ascii=False, indent=2)

    prompt = STRUCTURED_PROMPT.format(
        campaign_context=campaign_ctx,
        research_context=research_ctx if research_ctx else "无参考资料",
    )

    resp = await chat(
        [{"role": "user", "content": prompt}],
        temperature=0.5,
        max_tokens=8192,
    )

    # 清理可能的 markdown 代码块包裹
    text = resp.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text[3:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()

    try:
        result = json.loads(text)
    except json.JSONDecodeError:
        # 尝试提取 JSON 部分
        try:
            start = text.index("{")
            end = text.rindex("}") + 1
            result = json.loads(text[start:end])
        except (ValueError, json.JSONDecodeError):
            result = {"raw": resp.strip()}

    session.setdefault("output", {})
    session["output"]["structured"] = result
    return result


async def generate_outline(structured: dict) -> dict:
    """根据结构化档案生成叙述大纲。"""
    structured_json = json.dumps(structured, ensure_ascii=False, indent=2)

    prompt = OUTLINE_PROMPT.format(structured_json=structured_json)

    resp = await chat(
        [{"role": "user", "content": prompt}],
        temperature=0.4,
        max_tokens=4096,
    )

    text = resp.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text[3:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()

    try:
        result = json.loads(text)
    except json.JSONDecodeError:
        try:
            start = text.index("{")
            end = text.rindex("}") + 1
            result = json.loads(text[start:end])
        except (ValueError, json.JSONDecodeError):
            result = {"title": "战役纪事", "sections": [], "total_estimated_words": 0}

    return result


async def generate_section(structured: dict, section: dict) -> str:
    """生成单个章节的正文。"""
    structured_json = json.dumps(structured, ensure_ascii=False, indent=2)

    key_points_str = "\n".join(f"  - {p}" for p in section.get("key_points", []))

    prompt = SECTION_PROMPT.format(
        structured_json=structured_json,
        section_title=section.get("title", ""),
        section_focus=section.get("focus", ""),
        key_points=key_points_str or "（无特定要点，按章节标题自由展开）",
        estimated_words=section.get("estimated_words", 800),
    )

    resp = await chat(
        [{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=4096,
    )

    return resp.strip()


async def generate_assessment(narrative_text: str) -> str:
    """生成史家评述。"""
    # 截取前 4000 字避免超长
    truncated = narrative_text[:4000] if len(narrative_text) > 4000 else narrative_text

    prompt = ASSESSMENT_PROMPT.format(narrative_text=truncated)

    resp = await chat(
        [{"role": "user", "content": prompt}],
        temperature=0.6,
        max_tokens=2048,
    )

    return resp.strip()


async def generate_narrative(session: dict) -> dict:
    """
    生成完整战役纪事。

    流程：结构化档案 → 叙述大纲 → 逐章节生成 → 拼装 → 史家评述

    返回:
        {
            "title": "战役纪事标题",
            "sections": [
                {"title": "...", "content": "..."},
                ...
            ],
            "full_text": "完整纯文本",
            "assessment": "史家评述",
            "word_count": 总字数
        }
    """
    structured = session.get("output", {}).get("structured", {})
    if not structured:
        structured = await generate_structured(session)

    # 1. 生成大纲
    outline = await generate_outline(structured)

    title = outline.get("title", "战役纪事")
    sections_meta = outline.get("sections", [])

    if not sections_meta:
        # 兜底：如果没有大纲，至少生成一个总览章节
        sections_meta = [{
            "id": "section-1",
            "title": "战役全过程",
            "focus": "完整记述战役从开始到结束的过程",
            "key_points": [],
            "estimated_words": 2000,
        }]

    # 2. 逐章节生成
    sections_output = []
    full_parts = []

    for section in sections_meta:
        content = await generate_section(structured, section)
        sec_title = section.get("title", "")
        sections_output.append({
            "title": sec_title,
            "content": content,
            "id": section.get("id", ""),
        })
        full_parts.append(f"## {sec_title}\n\n{content}")

    # 3. 拼装全文
    full_text = f"# {title}\n\n" + "\n\n".join(full_parts)

    # 4. 史家评述
    assessment = await generate_assessment(full_text)

    # 统计字数（中文字符数）
    word_count = len(full_text.replace(" ", "").replace("\n", ""))

    result = {
        "title": title,
        "sections": sections_output,
        "full_text": full_text,
        "assessment": assessment,
        "word_count": word_count,
        "section_count": len(sections_output),
    }

    session.setdefault("output", {})
    session["output"]["narrative"] = result
    return result


async def expand_paragraph(paragraph: str, direction: str) -> str:
    """扩写指定段落。"""
    prompt = EXPAND_PROMPT.format(paragraph=paragraph, direction=direction)
    return await chat(
        [{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=2048,
    )
