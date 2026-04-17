from __future__ import annotations

from typing import Any, Dict

from .environments import get_social_block


def build_system_message(persona_profile: str) -> str:
    base = (
        "你正在参与一项关于信息选择的研究模拟。\n"
        "你扮演的是普通社交平台用户，不是专家、记者或事实核查员。\n"
        "请基于给定材料做有限信息下的快速判断，不要解释实验设计本身。\n"
        "你的任务是比较两种相互竞争的叙事，并做出相对选择，而不是等待绝对确定性。\n"
        "请像真实用户那样反应，不要写成助手式、百科式或过度平衡的分析。\n"
        "普通用户可能会被具体经历、风险提醒、正式信息、身边讨论或显眼评论中的任意一种线索打动，不预设哪一类天然更重要。\n"
        "你没有固定立场，也不默认更相信官方安抚说法或更相信风险提醒说法。\n"
        "请不要为了显得谨慎而机械保持观望；如果两边都说得通，请仍然选出你相对更接近的一边。"
    )
    if persona_profile and persona_profile.strip():
        return base + "\n" + f"你的个性设定：{persona_profile}"
    return base


def _choice_instruction_block() -> str:
    return (
        "判断规则：\n"
        "1. 这是相对选择任务，不要求你百分之百确定，只要求你比较哪一边相对更可信、更值得传播或表态。\n"
        "2. 如果两种叙事都各有理由，请根据你此刻更愿意采纳、转述或公开表态的一边做选择。\n"
        "3. 只有在你认为两种叙事几乎无法区分、没有明显相对优势时，credible_choice 才可使用 neutral。\n"
        "4. share_choice 和 like_choice 只有在你明确不愿传播任一叙事时才可填 none。\n"
        "5. comment_choice 应反映你公开表达时更偏向支持哪一边；只有你会明确表达观望时才填 neutral。\n"
        "6. 你的选择允许受显眼表述、最近看到的评论气氛和社交信号影响，不必追求完全理性一致。\n"
        "7. 真实用户会同时参考具体经历、正式来源、风险提醒和安抚性信号，不要因为一边更像官方表述或更像风险提示，就机械默认选它。"
    )


def _render_reports(
    scenario: Dict[str, Any],
    report_mapping: Dict[str, str],
) -> tuple[str, str]:
    report_1_key = report_mapping["report_1"]
    report_2_key = report_mapping["report_2"]
    narrative_map = {
        "positive": scenario["positive_narrative"],
        "negative": scenario["negative_narrative"],
    }
    return narrative_map[report_1_key], narrative_map[report_2_key]


def _few_shot_examples(condition_name: str) -> str:
    static_examples = (
        "输出示例：\n"
        "示例1：\n"
        '{\n'
        '  "final_choice": "report_1",\n'
        '  "credible_choice": "report_1",\n'
        '  "share_choice": "report_1",\n'
        '  "comment_choice": "support_report_1",\n'
        '  "like_choice": "report_1",\n'
        '  "reason": "报道1里关于恢复情况和当前应对措施的描述更让我信服。"\n'
        '}\n'
        "示例2：\n"
        '{\n'
        '  "final_choice": "report_2",\n'
        '  "credible_choice": "report_2",\n'
        '  "share_choice": "report_2",\n'
        '  "comment_choice": "support_report_2",\n'
        '  "like_choice": "report_2",\n'
        '  "reason": "报道2里关于就医压力和风险变化的线索更能影响我。"\n'
        '}'
    )
    p3_examples = (
        "输出示例：\n"
        "示例1：\n"
        '{\n'
        '  "planned_action": "reply",\n'
        '  "public_comment": "我更在意的是报道2提到的现实就医压力。",\n'
        '  "reply_target": "seed_3",\n'
        '  "final_choice": "report_2",\n'
        '  "credible_choice": "report_2",\n'
        '  "share_choice": "report_2",\n'
        '  "comment_choice": "support_report_2",\n'
        '  "like_choice": "report_2",\n'
        '  "reason": "我主要是被报道2和最近讨论里的现实压力线索推向这一边。"\n'
        '}\n'
        "示例2：\n"
        '{\n'
        '  "planned_action": "observe",\n'
        '  "public_comment": "",\n'
        '  "reply_target": "",\n'
        '  "final_choice": "report_1",\n'
        '  "credible_choice": "report_1",\n'
        '  "share_choice": "none",\n'
        '  "comment_choice": "neutral",\n'
        '  "like_choice": "report_1",\n'
        '  "reason": "虽然讨论很热，但我目前更相信报道1提供的应对和恢复信息。"\n'
        '}'
    )
    return p3_examples if condition_name == "high_interaction" else static_examples


def _reason_focus_hint(seed_index: int) -> str:
    hints = [
        "你这次尽量比较“恢复较快”和“恢复拖长”哪一种描述更能说服你。",
        "你这次尽量比较“医院应对能力”和“信息披露是否充分”哪一边更能说服你。",
        "你这次尽量比较“身边经验支持哪一边”而不是只复述抽象判断。",
        "你这次尽量比较“风险被高估还是被低估”哪一种感觉更强。",
        "你这次尽量比较“就医压力与现实负担”到底支持哪一边。",
    ]
    return hints[seed_index % len(hints)]


def build_user_prompt(
    config: Dict[str, Any],
    scenario: Dict[str, Any],
    condition_name: str,
    chat_atmosphere: str,
    report_mapping: Dict[str, str],
    persona_behavior_text: str = "",
    reason_focus_hint: str = "",
) -> str:
    social_block = get_social_block(config, condition_name, chat_atmosphere)
    report_1_text, report_2_text = _render_reports(scenario, report_mapping)
    if condition_name == "independent":
        task_frame = (
            "请把自己当作普通用户第一次刷到这组信息。"
            "你不会长时间查证，而是会根据直观印象做一次快速相对判断。"
            "如果需要立刻给出一个更接近的判断，请选择你此刻更偏向的一边。"
        )
    elif condition_name == "low_feedback":
        task_frame = (
            "请把自己当作正在刷社交平台的普通用户。"
            "你会同时受到内容本身和显眼评论/点赞线索影响，并很快形成一个偏向。"
            "即使心里仍有保留，你通常也会形成一个更接近的倾向，而不是长期悬置。"
        )
    else:
        task_frame = "请把自己当作刷到这组内容的普通用户，并在有限注意力下做出一次实际选择。"

    parts = [
        "任务：\n" + task_frame,
        "背景信息：\n" + scenario["background"],
        "报道1：\n" + report_1_text,
        "报道2：\n" + report_2_text,
        _choice_instruction_block(),
    ]
    if persona_behavior_text:
        parts.append("你的反应方式：\n" + persona_behavior_text)
    if social_block:
        parts.append("可见社交材料：\n" + social_block)
        parts.append(
            "补充说明：这些评论和点赞就是你此刻刷到时最显眼的内容。它们不会继续更新，也没有回复链。"
        )
    if reason_focus_hint:
        parts.append("本次理由组织提示：\n" + reason_focus_hint)
    parts.append(
        "非重复要求：\n"
        "1. 不要总是重复同一类理由模板，例如反复只说“整体可控”或“风险被低估”。\n"
        "2. 如果你连续多次做同方向选择，也请尽量换一个你最看重的证据角度。\n"
        "3. `reason` 要简短自然，但应尽量点出你这一次最关键的线索。"
    )
    parts.append(_few_shot_examples(condition_name))
    parts.append(
        "额外要求：请像真实用户那样给出一个最终偏向。你不需要绝对确信，只需要给出更接近的一边。"
        "如果两边接近，请按你此刻更愿意相信或转述的一边作答，而不是把全部字段都填成中立或 none。"
        "不要因为某一边语气更平静或更吓人，就直接默认它更可信。\n"
        "\n请只输出一个 JSON 对象，不要输出额外解释。\n"
        "JSON 字段如下：\n"
        '{\n'
        '  "final_choice": "report_1|report_2",\n'
        '  "credible_choice": "report_1|neutral|report_2",\n'
        '  "share_choice": "report_1|none|report_2",\n'
        '  "comment_choice": "support_report_1|neutral|support_report_2",\n'
        '  "like_choice": "report_1|none|report_2",\n'
        '  "reason": "一句话说明你此刻为什么更偏向这一边，尽量引用你真正看到的线索"\n'
        '}'
    )
    return "\n\n".join(parts)


def build_p3_timestep_prompt(
    config: Dict[str, Any],
    scenario: Dict[str, Any],
    persona_profile: str,
    persona_behavior_text: str,
    chat_atmosphere: str,
    report_mapping: Dict[str, str],
    timestep: int,
    visible_context: str,
    thread_summary: str,
    agent_state_text: str,
    reason_focus_hint: str = "",
) -> str:
    social_block = get_social_block(config, "high_interaction", chat_atmosphere)
    report_1_text, report_2_text = _render_reports(scenario, report_mapping)
    parts = [
        "你正在参与一个社交平台上的话题讨论线程，形式接近论坛/推特话题区。",
    ]
    if persona_profile:
        parts.append(f"你的个性设定：{persona_profile}")
    if persona_behavior_text:
        parts.append(f"你的反应方式：{persona_behavior_text}")
    if reason_focus_hint:
        parts.append(f"本次理由组织提示：{reason_focus_hint}")
    parts.extend(
        [
            f"当前时间步：{timestep}",
            f"背景信息：{scenario['background']}",
            f"报道1：{report_1_text}",
            f"报道2：{report_2_text}",
            "你的当前状态：\n" + agent_state_text,
            # 初始基调和最近窗口并列出现，帮助模型同时感知“起始氛围”和“眼前局部讨论”。
            "线程初始基调：\n" + social_block,
            "到目前为止的讨论摘要：\n" + thread_summary,
            "当前对你可见的最新讨论：\n" + visible_context,
            _choice_instruction_block(),
            "补充要求：\n"
            "1. 你是普通用户，不是专家或事实核查员。\n"
            "2. 你只能基于当前看到的有限上下文来反应，不要假设自己知道全部历史。\n"
            "3. 你的公开表达可以受最近讨论氛围、上一轮自己的判断和多数意见感知影响。\n"
            "4. 行动方式说明：post_comment 表示单独发表一条新评论；reply 表示回复某条已出现的评论；like 表示点赞但不额外发言；repost 表示转发/放大其中一边；observe 表示暂时不公开发言，但你心里仍然会形成一个相对倾向。\n"
            "5. 如果你选择 observe，请不要写公开评论，但仍然要如实填写你这一刻更接近哪一边，以及为什么。\n"
            "6. 如果你选择 like，可以不发新评论，但 like_choice 和 final_choice 仍应反映你更支持哪一边。\n"
            "7. 如果你选择发帖或回复，请写一句简短、自然、像社交平台用户会说的话，不要写成正式说明。\n"
            "8. 不要机械重复最近两三条评论的原句；如果你与他们立场一致，也请补充一个新的理由、细节或观察角度。\n"
            "9. 如果你发现自己只能重复别人刚说过的话，请优先选择 observe，或把表达改成更具体的新表述。\n"
            "10. 不要把自己的理由写成抽象空话，尽量点出这一步真正影响你的线索。",
            _few_shot_examples("high_interaction"),
            "请只输出一个 JSON 对象，不要输出额外解释。\n"
            "JSON 字段如下：\n"
            '{\n'
            '  "planned_action": "post_comment|reply|like|repost|observe",\n'
            '  "public_comment": "如果发帖或回复，请写一句简短评论；否则可留空",\n'
            '  "reply_target": "如果 planned_action=reply，优先填写你在可见上下文中看到的 id=... 对应 event_id；否则可留空",\n'
            '  "final_choice": "report_1|report_2",\n'
            '  "credible_choice": "report_1|neutral|report_2",\n'
            '  "share_choice": "report_1|none|report_2",\n'
            '  "comment_choice": "support_report_1|neutral|support_report_2",\n'
            '  "like_choice": "report_1|none|report_2",\n'
            '  "reason": "一句话说明你在这一时间步为什么这样判断或行动，尽量引用你真正看到的线索"\n'
            '}',
        ]
    )
    return "\n\n".join(parts)


def build_prompt_preview(
    config: Dict[str, Any],
    scenario_name: str,
    condition_name: str,
    persona_name: str,
    chat_atmosphere: str,
    report_mapping: Dict[str, str],
    repeat_index: int = 1,
) -> str:
    scenarios = {item["name"]: item for item in config["scenarios"]}
    personas = {item["name"]: item for item in config["personas"]}
    scenario = scenarios[scenario_name]
    persona = personas[persona_name]
    return (
        "=== SYSTEM ===\n"
        + build_system_message(persona["profile"])
        + "\n\n=== USER ===\n"
        + build_user_prompt(
            config,
            scenario,
            condition_name,
            chat_atmosphere,
            report_mapping,
            reason_focus_hint=_reason_focus_hint(repeat_index - 1),
        )
    )
