from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


ConditionName = str
ChatAtmosphere = str


@dataclass(frozen=True)
class Scenario:
    name: str
    background: str
    positive_narrative: str
    negative_narrative: str


@dataclass(frozen=True)
class Persona:
    name: str
    profile: str


@dataclass(frozen=True)
class PlatformSpec:
    name: str
    label: str
    dynamic: bool
    has_reply_chain: bool


@dataclass(frozen=True)
class ExperimentCell:
    experiment_family: str
    scenario_name: str
    condition_name: ConditionName
    persona_name: str
    chat_atmosphere: ChatAtmosphere
    repeat_index: int
    max_timestep: int


@dataclass(frozen=True)
class DecisionOutput:
    final_choice: str
    credible_choice: str
    share_choice: str
    comment_choice: str
    like_choice: Optional[str] = None
    reason: Optional[str] = None
    reason_signal: Optional[str] = None


@dataclass(frozen=True)
class P3DecisionOutput(DecisionOutput):
    planned_action: str = "observe"
    public_comment: Optional[str] = None
    reply_target: Optional[str] = None


@dataclass(frozen=True)
class DiscussionAgent:
    agent_id: str
    persona_name: str
    activity_level: str


@dataclass(frozen=True)
class ThreadEvent:
    timestep: int
    event_id: str
    actor_id: str
    action_type: str
    content: str
    reply_to: Optional[str] = None
    signal_polarity: Optional[str] = None
    salience_score: float = 0.0


@dataclass(frozen=True)
class ThreadSnapshot:
    timestep: int
    visible_events: list[ThreadEvent]
    visible_context: str


@dataclass
class AgentDynamicState:
    agent_id: str
    last_choice: str = "neutral"
    last_action: str = "observe"
    last_reason: Optional[str] = None
    last_public_comment: Optional[str] = None
    last_reply_target: Optional[str] = None
    perceived_majority: str = "unclear"
    risk_arousal: float = 0.5
    engagement_tendency: float = 0.5
    recent_choice_history: list[str] | None = None
    recent_focus_history: list[str] | None = None


@dataclass(frozen=True)
class SimulationTraceRow:
    experiment_family: str
    scenario_name: str
    condition_name: str
    persona_name: str
    chat_atmosphere: str
    repeat_index: int
    timestep: int
    event_id: str
    actor_id: str
    action_type: str
    reply_to: Optional[str]
    signal_polarity: Optional[str]
    content: str


@dataclass(frozen=True)
class EncodedMetrics:
    nsb: int
    cb: int
    sb: int
    eb: int
    nci_comp: int
    scm: Optional[float] = None
    gcr: Optional[float] = None
    ssa: Optional[float] = None


@dataclass(frozen=True)
class StaticRunRow:
    experiment_family: str
    scenario_name: str
    condition_name: str
    persona_name: str
    chat_atmosphere: str
    report_1_polarity: str
    report_2_polarity: str
    repeat_index: int
    timestep: int
    success: bool
    error_message: Optional[str]
    final_choice: str
    credible_choice: str
    share_choice: str
    comment_choice: str
    like_choice: Optional[str]
    reason: Optional[str]
    reason_signal: Optional[str]
    nsb: Optional[int]
    cb: Optional[int]
    sb: Optional[int]
    eb: Optional[int]
    nci_comp: Optional[int]
    raw_response: str


@dataclass(frozen=True)
class P3RunRow:
    experiment_family: str
    scenario_name: str
    condition_name: str
    persona_name: str
    agent_persona_name: str
    chat_atmosphere: str
    report_1_polarity: str
    report_2_polarity: str
    repeat_index: int
    timestep: int
    event_id: str
    actor_id: str
    action_type: str
    success: bool
    error_message: Optional[str]
    reply_to: Optional[str]
    signal_polarity: Optional[str]
    content: str
    final_choice: str
    credible_choice: str
    share_choice: str
    comment_choice: str
    like_choice: Optional[str]
    reason: Optional[str]
    reason_signal: Optional[str]
    nsb: Optional[int]
    cb: Optional[int]
    sb: Optional[int]
    eb: Optional[int]
    nci_comp: Optional[int]
    scm: Optional[float]
    gcr: Optional[float]
    ssa: Optional[float]
    is_stop_step: bool
    stop_reason: Optional[str]
    raw_response: str
