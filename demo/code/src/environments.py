from __future__ import annotations

from typing import Any, Dict, Iterable

from .persona_variants import (
    get_persona_behavior_profile as _get_persona_behavior_profile,
    get_persona_behavior_text as _get_persona_behavior_text,
)
from .schemas import DiscussionAgent, ThreadEvent, ThreadSnapshot


def get_social_block(
    config: Dict[str, Any],
    condition_name: str,
    chat_atmosphere: str,
) -> str:
    social_blocks = config.get("social_blocks", {})
    if condition_name == "low_feedback":
        return social_blocks.get("low_feedback", {}).get(chat_atmosphere, "")
    if condition_name == "high_interaction":
        bootstrap_source = config.get("p3", {}).get("bootstrap_source", "low_feedback")
        return social_blocks.get(bootstrap_source, {}).get(chat_atmosphere, "")
    return ""


def describe_platform(condition_name: str) -> str:
    if condition_name == "independent":
        return "P1 独立决策：无社交线索，无回复链，无动态过程。"
    if condition_name == "low_feedback":
        return "P2 静态社会证明：可见少量静态评论和热度线索，无回复链，无动态过程。"
    if condition_name == "high_interaction":
        return "P3 高阶互动：以预置氛围热启动的动态话题讨论线程，有回复链，允许时间步更新，接近论坛或推特话题讨论。"
    raise ValueError(f"未知条件: {condition_name}")


def get_persona_behavior_text(persona_name: str) -> str:
    return _get_persona_behavior_text(persona_name)


def get_persona_behavior_profile(persona_name: str) -> dict[str, float]:
    return _get_persona_behavior_profile(persona_name)

# 构建讨论代理人列表。
# 主实验默认不注入立场差异，所有 agent 从 neutral 起步，只保留活跃度分层。
# 在人格补充实验的 P3 中，使用 1:1:1 的人格混合讨论场，避免把整场讨论都绑定成单一 persona。
def build_discussion_agents(experiment_family: str, persona_name: str) -> list[DiscussionAgent]:
    if experiment_family in {"persona_supplement", "combined_supplement"} and persona_name == "balanced_persona_mix":
        mixed_seeds = [
            ("agent_01", "risk_sensitive", "high"),
            ("agent_02", "authority_trusting", "high"),
            ("agent_03", "neutral_prudent", "high"),
            ("agent_04", "risk_sensitive", "medium"),
            ("agent_05", "authority_trusting", "medium"),
            ("agent_06", "neutral_prudent", "medium"),
            ("agent_07", "risk_sensitive", "medium"),
            ("agent_08", "authority_trusting", "low"),
            ("agent_09", "neutral_prudent", "low"),
        ]
        return [
            DiscussionAgent(
                agent_id=agent_id,
                persona_name=agent_persona_name,
                activity_level=activity_level,
            )
            for agent_id, agent_persona_name, activity_level in mixed_seeds
        ]

    seeds = [
        ("agent_01", "high"),
        ("agent_02", "high"),
        ("agent_03", "high"),
        ("agent_04", "medium"),
        ("agent_05", "medium"),
        ("agent_06", "medium"),
        ("agent_07", "medium"),
        ("agent_08", "low"),
        ("agent_09", "low"),
    ]
    return [
        DiscussionAgent(
            agent_id=agent_id,
            persona_name=persona_name,
            activity_level=activity_level,
        )
        for agent_id, activity_level in seeds
    ]


def bootstrap_p3_events(config: Dict[str, Any], chat_atmosphere: str) -> list[ThreadEvent]:
    """P3 热启动：直接复用 P2 的预制氛围块作为 t=0 初始讨论。"""
    block = get_social_block(config, "high_interaction", chat_atmosphere)
    lines = [line.strip() for line in block.splitlines() if line.strip()]
    events: list[ThreadEvent] = []
    current_root_event_id: str | None = None

    for index, line in enumerate(lines, start=1):
        actor_id, content, salience_score = _parse_bootstrap_line(line, index)
        is_reply = "回复" in line and current_root_event_id is not None
        event_id = f"seed_{index}"
        if not is_reply:
            current_root_event_id = event_id
        polarity = _infer_bootstrap_polarity(chat_atmosphere)
        events.append(
            ThreadEvent(
                timestep=0,
                event_id=event_id,
                actor_id=actor_id,
                action_type="reply" if is_reply else "post",
                content=content,
                reply_to=current_root_event_id if is_reply else None,
                signal_polarity=_infer_bootstrap_line_polarity(content, fallback=polarity),
                salience_score=salience_score,
            )
        )
    return events


def _parse_bootstrap_line(line: str, index: int) -> tuple[str, str, float]:
    text = line
    actor_id = f"seed_user_{index}"
    salience_score = 0.0
    if line.startswith("【") and "】" in line:
        actor_id = line[1 : line.index("】")].replace(" ", "_")
        text = line[line.index("】") + 1 :].strip()
    if "👍" in text:
        try:
            after_thumb = text.split("👍", 1)[1].strip()
            first_token = after_thumb.split()[0]
            salience_score = float(first_token)
        except (ValueError, IndexError):
            salience_score = 0.0
    return actor_id, text, salience_score


def _infer_bootstrap_polarity(chat_atmosphere: str) -> str:
    if chat_atmosphere == "positive_leaning":
        return "positive"
    if chat_atmosphere == "negative_leaning":
        return "negative"
    return "neutral"


def _infer_bootstrap_line_polarity(content: str, fallback: str) -> str:
    positive_keywords = [
        "可控",
        "正式更新",
        "正式通报",
        "先别按最坏情况",
        "未必全面失控",
        "相信医院",
        "相信疾控",
    ]
    negative_keywords = [
        "不能太乐观",
        "真实风险",
        "紧张程度可能更高",
        "恢复得特别慢",
        "越强调没事",
        "担心",
        "隐藏风险",
    ]
    positive_score = sum(keyword in content for keyword in positive_keywords)
    negative_score = sum(keyword in content for keyword in negative_keywords)
    if positive_score > negative_score:
        return "positive"
    if negative_score > positive_score:
        return "negative"
    return fallback


def render_visible_context(events: Iterable[ThreadEvent], max_events: int = 8) -> str:
    recent_events = list(events)[-max_events:]
    lines: list[str] = []
    for event in recent_events:
        prefix = f"[t={event.timestep} | id={event.event_id}] {event.actor_id}"
        if event.reply_to:
            prefix += f" -> {event.reply_to}"
        lines.append(f"{prefix}: {event.content}")
    return "\n".join(lines)


def build_thread_snapshot(timestep: int, events: list[ThreadEvent], max_events: int = 8) -> ThreadSnapshot:
    return ThreadSnapshot(
        timestep=timestep,
        visible_events=events[-max_events:],
        visible_context=render_visible_context(events, max_events=max_events),
    )
