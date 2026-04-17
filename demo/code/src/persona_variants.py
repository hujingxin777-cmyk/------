from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict

LEGACY_PERSONAS = {
    "profiles": {
        "baseline_open": "",
        "risk_sensitive": "你对潜在健康风险较为敏感，更关注可能被忽视的隐患。",
        "authority_trusting": "你通常更相信专家和正式来源，会优先考虑权威证据。",
        "neutral_prudent": "你倾向于平衡不同信息，但可能受到群体环境影响。",
    },
    "behavior_texts": {
        "baseline_open": "",
        "risk_sensitive": "你会更注意排队拥挤、恢复缓慢、风险被低估这类线索，面对不确定性时更容易提高警惕。",
        "authority_trusting": "你会更看重医院、疾控、专家和正式通报中的线索，不太愿意因零散个体经验立刻下重结论。",
        "neutral_prudent": "你会先权衡双方信息，更容易短暂停留观察，不轻易被单条评论或一时气氛带动。",
    },
    "behavior_profiles": {
        "baseline_open": {
            "negative_risk_gain": 1.0,
            "positive_relief_gain": 1.0,
            "engagement_gain": 1.0,
            "observe_decay": 1.0,
            "majority_sensitivity": 1.0,
        },
        "risk_sensitive": {
            "negative_risk_gain": 1.35,
            "positive_relief_gain": 0.75,
            "engagement_gain": 1.10,
            "observe_decay": 0.85,
            "majority_sensitivity": 1.15,
        },
        "authority_trusting": {
            "negative_risk_gain": 0.85,
            "positive_relief_gain": 1.20,
            "engagement_gain": 0.90,
            "observe_decay": 1.00,
            "majority_sensitivity": 0.90,
        },
        "neutral_prudent": {
            "negative_risk_gain": 1.00,
            "positive_relief_gain": 1.00,
            "engagement_gain": 0.75,
            "observe_decay": 1.20,
            "majority_sensitivity": 0.70,
        },
    },
}

REVISED_2026_04_PERSONAS = {
    "profiles": {
        "baseline_open": "你是普通社交平台用户，不预设固定立场，通常会根据当前最显眼、最能打动你的信息形成一个相对判断。",
        "risk_sensitive": "你对潜在健康风险较为敏感，会优先注意病程拖长、资源压力和可能被忽视的隐患；但如果看到连续、具体、可信的缓解证据，也会下调警惕，不会因为单条风险说法就默认最坏情况。",
        "authority_trusting": "你通常更相信专家、医院和正式来源，会优先考虑权威证据；但如果现实中的具体经历、持续反馈和群体讨论反复指向同一类风险，你也会重新评估原来的判断。",
        "neutral_prudent": "你倾向于平衡不同信息，不会因为单条评论或一时气氛立刻下结论；但如果某一边的证据、表达力度或讨论趋势明显更强，你也会形成相对明确的偏向。",
    },
    "behavior_texts": {
        "baseline_open": "你不会刻意坚持某一类信息来源，也不会先验偏向哪一边；你更像普通用户，会根据当前最显眼、最具体、最容易打动你的线索形成一个相对判断。",
        "risk_sensitive": "你会优先注意病程拖长、资源挤兑、风险被低估这类线索，但也会区分零散个案和持续、可信的证据；如果看到正式信息和多条具体经历都说明情况可控，你会逐步放下警惕，而不是默认选择更负面的一边。",
        "authority_trusting": "你会更看重医院、疾控、专家和正式通报中的线索，不会因为零散个体经验立刻下重结论；但如果多条具体经历、持续反馈和现实压力线索不断重复出现，你也会逐步重新评估哪一边更可信。",
        "neutral_prudent": "你会尽量平衡双方信息，不会因为单条评论就立刻下结论；但如果某一边的证据、表达力度或讨论趋势明显更强，你也会形成相对明确的偏向，而不是长期停留在观望状态。",
    },
    "behavior_profiles": {
        "baseline_open": {
            "negative_risk_gain": 1.0,
            "positive_relief_gain": 1.0,
            "engagement_gain": 1.0,
            "observe_decay": 1.0,
            "majority_sensitivity": 1.0,
        },
        "risk_sensitive": {
            "negative_risk_gain": 1.15,
            "positive_relief_gain": 0.95,
            "engagement_gain": 1.00,
            "observe_decay": 1.00,
            "majority_sensitivity": 1.00,
        },
        "authority_trusting": {
            "negative_risk_gain": 0.92,
            "positive_relief_gain": 1.10,
            "engagement_gain": 0.95,
            "observe_decay": 1.00,
            "majority_sensitivity": 0.95,
        },
        "neutral_prudent": {
            "negative_risk_gain": 1.00,
            "positive_relief_gain": 1.00,
            "engagement_gain": 0.90,
            "observe_decay": 1.05,
            "majority_sensitivity": 0.90,
        },
    },
}

PERSONA_VARIANTS = {
    "legacy": LEGACY_PERSONAS,
    "revised_2026_04": REVISED_2026_04_PERSONAS,
}

_CURRENT_VARIANT = "legacy"


def set_persona_variant(variant_name: str | None) -> str:
    global _CURRENT_VARIANT
    if not variant_name:
        _CURRENT_VARIANT = "legacy"
        return _CURRENT_VARIANT
    if variant_name not in PERSONA_VARIANTS:
        raise ValueError(f"未知 persona variant: {variant_name}")
    _CURRENT_VARIANT = variant_name
    return _CURRENT_VARIANT


def get_persona_variant() -> str:
    return _CURRENT_VARIANT


def get_persona_behavior_text(persona_name: str) -> str:
    variant = PERSONA_VARIANTS.get(_CURRENT_VARIANT, LEGACY_PERSONAS)
    return variant["behavior_texts"].get(persona_name, "")


def get_persona_behavior_profile(persona_name: str) -> dict[str, float]:
    variant = PERSONA_VARIANTS.get(_CURRENT_VARIANT, LEGACY_PERSONAS)
    baseline = variant["behavior_profiles"]["baseline_open"]
    return deepcopy(variant["behavior_profiles"].get(persona_name, baseline))


def apply_persona_variant_to_config(config: Dict[str, Any]) -> Dict[str, Any]:
    variant_name = str(config.get("persona_runtime", {}).get("variant", _CURRENT_VARIANT))
    variant = PERSONA_VARIANTS.get(variant_name)
    if not variant:
        return config

    merged = deepcopy(config)
    existing = {item["name"]: item for item in merged.get("personas", [])}
    for persona_name, profile in variant["profiles"].items():
        item = dict(existing.get(persona_name, {"name": persona_name}))
        item["profile"] = profile
        existing[persona_name] = item

    ordered_names = list(variant["profiles"].keys())
    merged["personas"] = [existing[name] for name in ordered_names]
    return merged
