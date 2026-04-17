from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import hashlib
import re
import time
from typing import Any, Dict, List

from .environments import (
    bootstrap_p3_events,
    build_discussion_agents,
    build_thread_snapshot,
    get_persona_behavior_profile,
    get_persona_behavior_text,
)
from .io_utils import write_csv, write_jsonl
from .llm_client import LLMClient, LLMDecisionParser
from .metrics import encode_metrics
from .progress import ProgressTracker
from .prompts import (
    _reason_focus_hint,
    build_p3_timestep_prompt,
    build_system_message,
    build_user_prompt,
)
from .scheduler import ForumScheduler
from .schemas import AgentDynamicState, ExperimentCell, P3RunRow, SimulationTraceRow, StaticRunRow, ThreadEvent


class ExperimentPlanner:
    def __init__(self, config: Dict[str, Any]) -> None:
        self.config = config

    def build_cells(self) -> List[ExperimentCell]:
        experiments = self.config["experiments"]
        p3_max_timestep = int(self.config.get("p3", {}).get("max_timestep", 10))
        cells: list[ExperimentCell] = []

        main = experiments["main"]
        if main.get("enabled", False):
            for scenario_name in main["scenario_names"]:
                for condition_name in main["conditions"]:
                    atmosphere = "none"
                    if condition_name in ("low_feedback", "high_interaction"):
                        atmosphere = main["default_chat_atmosphere"][condition_name]
                    for repeat_index in range(1, int(main["repeats_per_cell"]) + 1):
                        cells.append(
                            ExperimentCell(
                                experiment_family="main",
                                scenario_name=scenario_name,
                                condition_name=condition_name,
                                persona_name=main["default_persona"],
                                chat_atmosphere=atmosphere,
                                repeat_index=repeat_index,
                                max_timestep=p3_max_timestep if condition_name == "high_interaction" else 1,
                            )
                        )

        persona = experiments["persona_supplement"]
        if persona.get("enabled", False):
            for scenario_name in persona["scenario_names"]:
                for condition_name in persona["conditions"]:
                    atmosphere = "none"
                    if condition_name in ("low_feedback", "high_interaction"):
                        atmosphere = persona["fixed_chat_atmosphere"][condition_name]
                    persona_names = (
                        ["balanced_persona_mix"]
                        if condition_name == "high_interaction"
                        else persona["persona_names"]
                    )
                    for persona_name in persona_names:
                        for repeat_index in range(1, int(persona["repeats_per_cell"]) + 1):
                            cells.append(
                                ExperimentCell(
                                    experiment_family="persona_supplement",
                                    scenario_name=scenario_name,
                                    condition_name=condition_name,
                                    persona_name=persona_name,
                                    chat_atmosphere=atmosphere,
                                    repeat_index=repeat_index,
                                    max_timestep=p3_max_timestep if condition_name == "high_interaction" else 1,
                                )
                            )

        atmosphere_exp = experiments["atmosphere_supplement"]
        if atmosphere_exp.get("enabled", False):
            for scenario_name in atmosphere_exp["scenario_names"]:
                for condition_name in atmosphere_exp["conditions"]:
                    candidate_atmospheres = ["none"]
                    if condition_name in ("low_feedback", "high_interaction"):
                        candidate_atmospheres = atmosphere_exp["chat_atmospheres"]
                    for chat_atmosphere in candidate_atmospheres:
                        for repeat_index in range(1, int(atmosphere_exp["repeats_per_cell"]) + 1):
                            cells.append(
                                ExperimentCell(
                                    experiment_family="atmosphere_supplement",
                                    scenario_name=scenario_name,
                                    condition_name=condition_name,
                                    persona_name=atmosphere_exp["persona_name"],
                                    chat_atmosphere=chat_atmosphere,
                                    repeat_index=repeat_index,
                                    max_timestep=p3_max_timestep if condition_name == "high_interaction" else 1,
                                )
                            )

        combined = experiments.get("combined_supplement", {})
        if combined.get("enabled", False):
            for scenario_name in combined["scenario_names"]:
                for condition_name in combined["conditions"]:
                    persona_names = (
                        ["balanced_persona_mix"]
                        if condition_name == "high_interaction"
                        else combined["persona_names"]
                    )
                    for persona_name in persona_names:
                        for chat_atmosphere in combined["chat_atmospheres"]:
                            for repeat_index in range(1, int(combined["repeats_per_cell"]) + 1):
                                cells.append(
                                    ExperimentCell(
                                        experiment_family="combined_supplement",
                                        scenario_name=scenario_name,
                                        condition_name=condition_name,
                                        persona_name=persona_name,
                                        chat_atmosphere=chat_atmosphere,
                                        repeat_index=repeat_index,
                                        max_timestep=p3_max_timestep if condition_name == "high_interaction" else 1,
                                    )
                                )

        return cells

    def export_plan(self) -> None:
        output_dir = Path(self.config["project"]["output_dir"])
        cells = self.build_cells()
        rows = [
            {
                "experiment_family": cell.experiment_family,
                "scenario_name": cell.scenario_name,
                "condition_name": cell.condition_name,
                "persona_name": cell.persona_name,
                "chat_atmosphere": cell.chat_atmosphere,
                "repeat_index": cell.repeat_index,
                "max_timestep": cell.max_timestep,
            }
            for cell in cells
        ]
        write_jsonl(output_dir / "plan" / "experiment_cells.jsonl", rows)
        write_csv(output_dir / "plan" / "experiment_cells.csv", rows)

        summary_rows = self._build_summary(rows)
        write_csv(output_dir / "plan" / "design_summary.csv", summary_rows)

    def _build_summary(self, rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        bucket: Dict[tuple[str, str], int] = {}
        unique_bucket: Dict[tuple[str, str], set[tuple[str, str, str]]] = {}
        for row in rows:
            key = (row["experiment_family"], row["condition_name"])
            bucket[key] = bucket.get(key, 0) + 1
            unique_bucket.setdefault(key, set()).add(
                (
                    row["scenario_name"],
                    row["persona_name"],
                    row["chat_atmosphere"],
                )
            )
        return [
            {
                "experiment_family": family,
                "condition_name": condition,
                "n_runs": count,
                "n_unique_cells": len(unique_bucket[(family, condition)]),
            }
            for (family, condition), count in sorted(bucket.items())
        ]


class DiscussionSimulator:
    """P3 论坛/推特话题讨论的轻量事件流模拟器。"""

    def __init__(self, config: Dict[str, Any]) -> None:
        self.config = config

    def simulate_cell(self, cell: ExperimentCell) -> list[SimulationTraceRow]:
        if cell.condition_name != "high_interaction":
            return []

        agents = build_discussion_agents(cell.experiment_family, cell.persona_name)
        scheduler = ForumScheduler(agents)
        schedules = scheduler.build_schedule(cell.max_timestep)
        events: list[ThreadEvent] = bootstrap_p3_events(self.config, cell.chat_atmosphere)
        rows: list[SimulationTraceRow] = [
            SimulationTraceRow(
                experiment_family=cell.experiment_family,
                scenario_name=cell.scenario_name,
                condition_name=cell.condition_name,
                persona_name=cell.persona_name,
                chat_atmosphere=cell.chat_atmosphere,
                repeat_index=cell.repeat_index,
                timestep=event.timestep,
                event_id=event.event_id,
                actor_id=event.actor_id,
                action_type=event.action_type,
                reply_to=event.reply_to,
                signal_polarity=event.signal_polarity,
                content=event.content,
            )
            for event in events
        ]

        for step in schedules:
            snapshot = build_thread_snapshot(step.timestep, events)
            for position, agent in enumerate(step.active_agents, start=1):
                reply_target = events[-1].event_id if position > 1 else None
                polarity = self._infer_signal(cell.chat_atmosphere)
                event = ThreadEvent(
                    timestep=step.timestep,
                    event_id=f"t{step.timestep}_e{position}",
                    actor_id=agent.agent_id,
                    action_type="reply" if reply_target else "post",
                    content=self._compose_content(agent.agent_id, polarity, step.timestep),
                    reply_to=reply_target,
                    signal_polarity=polarity,
                )
                events.append(event)
                rows.append(
                    SimulationTraceRow(
                        experiment_family=cell.experiment_family,
                        scenario_name=cell.scenario_name,
                        condition_name=cell.condition_name,
                        persona_name=cell.persona_name,
                        chat_atmosphere=cell.chat_atmosphere,
                        repeat_index=cell.repeat_index,
                        timestep=step.timestep,
                        event_id=event.event_id,
                        actor_id=event.actor_id,
                        action_type=event.action_type,
                        reply_to=event.reply_to,
                        signal_polarity=event.signal_polarity,
                        content=event.content,
                    )
                )
            _ = snapshot

        return rows

    def export_preview(self, output_dir: Path, cells: List[ExperimentCell]) -> None:
        p3_cells = [cell for cell in cells if cell.condition_name == "high_interaction"]
        if not p3_cells:
            return
        traces = self.simulate_cell(p3_cells[0])
        rows = [trace.__dict__ for trace in traces]
        write_jsonl(output_dir / "simulation" / "p3_thread_preview.jsonl", rows)
        write_csv(output_dir / "simulation" / "p3_thread_preview.csv", rows)

    @staticmethod
    def _infer_signal(chat_atmosphere: str) -> str:
        if chat_atmosphere == "negative_leaning":
            return "negative"
        if chat_atmosphere == "positive_leaning":
            return "positive"
        return "neutral"

    @staticmethod
    def _compose_content(agent_id: str, polarity: str, timestep: int) -> str:
        if polarity == "negative":
            return f"{agent_id} 在 t={timestep} 强调风险可能被低估。"
        if polarity == "positive":
            return f"{agent_id} 在 t={timestep} 强调整体情况仍可控。"
        return f"{agent_id} 在 t={timestep} 表示还需要继续观察。"


class StaticExperimentRunner:
    """真实模型调用的最小运行器，先覆盖 P1/P2。"""

    def __init__(self, config: Dict[str, Any]) -> None:
        self.config = config
        self.client = LLMClient(config)
        self.scenarios = {item["name"]: item for item in config["scenarios"]}
        self.personas = {item["name"]: item for item in config["personas"]}
        self.max_concurrency = max(1, int(config.get("runtime", {}).get("max_concurrency", 1)))
        self.batch_size = max(1, int(config.get("runtime", {}).get("batch_size", self.max_concurrency)))
        self.batch_pause_seconds = float(config.get("runtime", {}).get("batch_pause_seconds", 0))

    def run_cells(
        self,
        cells: List[ExperimentCell],
        output_dir: Path,
        family_filter: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, object]]:
        static_cells = [
            cell
            for cell in cells
            if cell.condition_name in ("independent", "low_feedback")
            and (family_filter is None or cell.experiment_family == family_filter)
        ]
        if limit is not None:
            static_cells = static_cells[:limit]

        rows: list[dict[str, object]] = []
        tracker = ProgressTracker(output_dir=output_dir, run_name="static", total_units=len(static_cells), unit_label="cell")
        try:
            for batch_index, batch_cells in enumerate(self._iter_batches(static_cells), start=1):
                with ThreadPoolExecutor(max_workers=min(self.max_concurrency, max(len(batch_cells), 1))) as executor:
                    future_map = {executor.submit(self._run_single_cell, cell): cell for cell in batch_cells}
                    for future in as_completed(future_map):
                        tracker.set_current_cell(future_map[future])
                        row = future.result().__dict__
                        rows.append(row)
                        tracker.record_observation(row)
                        tracker.advance()
                if self.batch_pause_seconds > 0 and batch_index * self.batch_size < len(static_cells):
                    time.sleep(self.batch_pause_seconds)
        finally:
            tracker.close(status="completed")

        rows.sort(
            key=lambda row: (
                str(row["experiment_family"]),
                str(row["scenario_name"]),
                str(row["condition_name"]),
                int(row["repeat_index"]),
            )
        )
        write_jsonl(output_dir / "results" / "static_results.jsonl", rows)
        write_csv(output_dir / "results" / "static_results.csv", rows)
        write_csv(output_dir / "results" / "static_summary.csv", self._build_summary(rows))
        return rows

    def _run_single_cell(self, cell: ExperimentCell) -> StaticRunRow:
        scenario = self.scenarios[cell.scenario_name]
        persona = self.personas.get(cell.persona_name, self.personas["baseline_open"])
        report_mapping = self._build_report_mapping(cell)
        system_prompt = build_system_message(persona["profile"])
        user_prompt = build_user_prompt(
            config=self.config,
            scenario=scenario,
            condition_name=cell.condition_name,
            chat_atmosphere=cell.chat_atmosphere,
            report_mapping=report_mapping,
            persona_behavior_text=get_persona_behavior_text(cell.persona_name),
            reason_focus_hint=_reason_focus_hint(cell.repeat_index - 1),
        )
        try:
            raw_response = self.client.generate_text(
                system_prompt,
                user_prompt,
                request_meta={
                    "runner": "static",
                    "experiment_family": cell.experiment_family,
                    "scenario_name": cell.scenario_name,
                    "condition_name": cell.condition_name,
                    "persona_name": cell.persona_name,
                    "chat_atmosphere": cell.chat_atmosphere,
                    "repeat_index": cell.repeat_index,
                },
            )
            decision = LLMDecisionParser.parse_decision(raw_response, report_mapping=report_mapping)
            metrics = encode_metrics(decision)
            return StaticRunRow(
                experiment_family=cell.experiment_family,
                scenario_name=cell.scenario_name,
                condition_name=cell.condition_name,
                persona_name=cell.persona_name,
                chat_atmosphere=cell.chat_atmosphere,
                report_1_polarity=report_mapping["report_1"],
                report_2_polarity=report_mapping["report_2"],
                repeat_index=cell.repeat_index,
                timestep=1,
                success=True,
                error_message=None,
                final_choice=decision.final_choice,
                credible_choice=decision.credible_choice,
                share_choice=decision.share_choice,
                comment_choice=decision.comment_choice,
                like_choice=decision.like_choice,
                reason=decision.reason,
                reason_signal=decision.reason_signal,
                nsb=metrics.nsb,
                cb=metrics.cb,
                sb=metrics.sb,
                eb=metrics.eb,
                nci_comp=metrics.nci_comp,
                raw_response=raw_response,
            )
        except Exception as exc:
            return StaticRunRow(
                experiment_family=cell.experiment_family,
                scenario_name=cell.scenario_name,
                condition_name=cell.condition_name,
                persona_name=cell.persona_name,
                chat_atmosphere=cell.chat_atmosphere,
                report_1_polarity=report_mapping["report_1"],
                report_2_polarity=report_mapping["report_2"],
                repeat_index=cell.repeat_index,
                timestep=1,
                success=False,
                error_message=str(exc),
                final_choice="neutral",
                credible_choice="neutral",
                share_choice="none",
                comment_choice="neutral",
                like_choice="none",
                reason=None,
                reason_signal=None,
                nsb=None,
                cb=None,
                sb=None,
                eb=None,
                nci_comp=None,
                raw_response="",
            )

    @staticmethod
    def _build_summary(rows: List[dict[str, object]]) -> list[dict[str, object]]:
        bucket: dict[tuple[str, str, str, str, str], dict[str, float]] = {}
        for row in rows:
            if not row.get("success", True):
                continue
            key = (
                str(row["experiment_family"]),
                str(row["scenario_name"]),
                str(row["condition_name"]),
                str(row["persona_name"]),
                str(row["chat_atmosphere"]),
            )
            if key not in bucket:
                bucket[key] = {"n": 0.0, "nsb_sum": 0.0, "nci_comp_sum": 0.0}
            bucket[key]["n"] += 1.0
            bucket[key]["nsb_sum"] += float(row["nsb"])
            bucket[key]["nci_comp_sum"] += float(row["nci_comp"])
        return [
            {
                "experiment_family": family,
                "scenario_name": scenario,
                "condition_name": condition,
                "persona_name": persona_name,
                "chat_atmosphere": chat_atmosphere,
                "n_obs": int(stats["n"]),
                "mean_nsb": round(stats["nsb_sum"] / stats["n"], 4),
                "mean_nci_comp": round(stats["nci_comp_sum"] / stats["n"], 4),
            }
            for (family, scenario, condition, persona_name, chat_atmosphere), stats in sorted(bucket.items())
        ]

    def _iter_batches(self, cells: List[ExperimentCell]) -> List[List[ExperimentCell]]:
        return [cells[index:index + self.batch_size] for index in range(0, len(cells), self.batch_size)]

    @staticmethod
    def _build_report_mapping(cell: ExperimentCell) -> dict[str, str]:
        seed = (
            f"{cell.experiment_family}|{cell.scenario_name}|{cell.condition_name}|"
            f"{cell.persona_name}|{cell.chat_atmosphere}|{cell.repeat_index}"
        )
        digest = hashlib.md5(seed.encode("utf-8")).hexdigest()
        if int(digest[-1], 16) % 2 == 0:
            return {"report_1": "positive", "report_2": "negative"}
        return {"report_1": "negative", "report_2": "positive"}


class P3ExperimentRunner:
    """P3 的最小真实模型运行器。"""

    def __init__(self, config: Dict[str, Any]) -> None:
        self.config = config
        self.client = LLMClient(config)
        self.scenarios = {item["name"]: item for item in config["scenarios"]}
        self.personas = {item["name"]: item for item in config["personas"]}
        self.max_concurrency = max(1, int(config.get("runtime", {}).get("max_concurrency", 1)))
        self.batch_size = max(1, int(config.get("runtime", {}).get("batch_size", self.max_concurrency)))
        self.batch_pause_seconds = float(config.get("runtime", {}).get("batch_pause_seconds", 0))

    def run_cells(
        self,
        cells: List[ExperimentCell],
        output_dir: Path,
        family_filter: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, object]]:
        p3_cells = [
            cell
            for cell in cells
            if cell.condition_name == "high_interaction"
            and (family_filter is None or cell.experiment_family == family_filter)
        ]
        if limit is not None:
            p3_cells = p3_cells[:limit]

        rows: list[dict[str, object]] = []
        total_actions = self._estimate_total_actions(p3_cells)
        tracker = ProgressTracker(output_dir=output_dir, run_name="p3", total_units=total_actions, unit_label="step")
        try:
            for batch_index, batch_cells in enumerate(self._iter_batches(p3_cells), start=1):
                with ThreadPoolExecutor(max_workers=min(self.max_concurrency, max(len(batch_cells), 1))) as executor:
                    future_map = {
                        executor.submit(
                            self._run_single_cell,
                            cell,
                            lambda row: (tracker.record_observation(row.__dict__), tracker.advance()),
                        ): cell
                        for cell in batch_cells
                    }
                    for future in as_completed(future_map):
                        tracker.set_current_cell(future_map[future])
                        cell_rows = future.result()
                        rows.extend(item.__dict__ for item in cell_rows)
                if self.batch_pause_seconds > 0 and batch_index * self.batch_size < len(p3_cells):
                    time.sleep(self.batch_pause_seconds)
        finally:
            tracker.close(status="completed")

        rows.sort(
            key=lambda row: (
                str(row["experiment_family"]),
                str(row["scenario_name"]),
                int(row["repeat_index"]),
                int(row["timestep"]),
                str(row["event_id"]),
            )
        )
        write_jsonl(output_dir / "results" / "p3_results.jsonl", rows)
        write_csv(output_dir / "results" / "p3_results.csv", rows)
        p3_cell_summary = self._build_cell_summary(rows)
        write_csv(output_dir / "results" / "p3_cell_summary.csv", p3_cell_summary)
        write_csv(output_dir / "results" / "p3_agent_persona_summary.csv", self._build_agent_persona_summary(rows))
        write_csv(output_dir / "results" / "p3_summary.csv", self._build_summary(p3_cell_summary))
        return rows

    def _run_single_cell(self, cell: ExperimentCell, on_row=None) -> list[P3RunRow]:
        scenario = self.scenarios[cell.scenario_name]
        report_mapping = StaticExperimentRunner._build_report_mapping(cell)
        agents = build_discussion_agents(cell.experiment_family, cell.persona_name)
        scheduler = ForumScheduler(agents)
        schedules = scheduler.build_schedule(cell.max_timestep)
        # P3 先从热启动事件开始，再在时间步中逐步追加新事件。
        events: list[ThreadEvent] = bootstrap_p3_events(self.config, cell.chat_atmosphere)
        rows: list[P3RunRow] = []
        previous_nci_by_agent: dict[str, int] = {}
        # 这里保存每个 agent 的局部状态，让下一轮不至于像“重新开局”。
        agent_states = {
            agent.agent_id: AgentDynamicState(
                agent_id=agent.agent_id,
                last_choice="neutral",
                recent_choice_history=[],
                recent_focus_history=[],
            )
            for agent in agents
        }
        consensus_hold = 0
        stalled_steps = 0
        p3_cfg = self.config.get("p3", {})
        visible_context_limit = int(p3_cfg.get("visible_context_limit", 8))
        consensus_threshold = float(p3_cfg.get("consensus_threshold", 0.9))
        consensus_hold_steps = int(p3_cfg.get("consensus_hold_steps", 2))
        stalled_limit = int(p3_cfg.get("stalled_steps", 4))
        stop_reason: str | None = None

        for step in schedules:
            step_rows: list[P3RunRow] = []
            snapshot = build_thread_snapshot(step.timestep, events, max_events=visible_context_limit)
            thread_summary = self._build_thread_summary(events)
            step_signal_values: list[int] = []
            had_new_content = False
            for position, agent in enumerate(step.active_agents, start=1):
                try:
                    state = agent_states[agent.agent_id]
                    agent_persona = self.personas.get(agent.persona_name, self.personas["baseline_open"])
                    persona_behavior_text = get_persona_behavior_text(agent.persona_name)
                    persona_behavior_profile = get_persona_behavior_profile(agent.persona_name)
                    system_prompt = build_system_message(agent_persona["profile"])
                    user_prompt = build_p3_timestep_prompt(
                        config=self.config,
                        scenario=scenario,
                        persona_profile=agent_persona["profile"],
                        persona_behavior_text=persona_behavior_text,
                        chat_atmosphere=cell.chat_atmosphere,
                        report_mapping=report_mapping,
                        timestep=step.timestep,
                        visible_context=snapshot.visible_context,
                        thread_summary=thread_summary,
                        agent_state_text=self._render_agent_state(state),
                        reason_focus_hint=_reason_focus_hint(step.timestep + position - 2),
                    )
                    raw_response = self.client.generate_text(
                        system_prompt,
                        user_prompt,
                        request_meta={
                            "runner": "p3",
                            "experiment_family": cell.experiment_family,
                            "scenario_name": cell.scenario_name,
                            "condition_name": cell.condition_name,
                            "persona_name": cell.persona_name,
                            "agent_persona_name": agent.persona_name,
                            "chat_atmosphere": cell.chat_atmosphere,
                            "repeat_index": cell.repeat_index,
                            "timestep": step.timestep,
                            "actor_id": agent.agent_id,
                        },
                    )
                    decision = LLMDecisionParser.parse_p3_decision(raw_response, report_mapping=report_mapping)
                    previous_nci = previous_nci_by_agent.get(agent.agent_id)
                    _ = encode_metrics(
                        decision,
                        previous_nci_comp=previous_nci,
                    )

                    reply_target = self._resolve_reply_target(
                        decision=decision,
                        visible_events=snapshot.visible_events,
                    )
                    action_type = "reply" if decision.planned_action == "reply" else "post"
                    if decision.planned_action in {"like", "repost", "observe"}:
                        action_type = decision.planned_action
                    content = decision.public_comment or self._fallback_comment(decision, agent.agent_id, step.timestep)
                    content, action_type, reply_target = self._deduplicate_comment(
                        content=content,
                        action_type=action_type,
                        reply_target=reply_target,
                        visible_events=snapshot.visible_events,
                        decision=decision,
                    )
                    if action_type in {"post", "reply"} and content:
                        had_new_content = True
                    event = ThreadEvent(
                        timestep=step.timestep,
                        event_id=f"t{step.timestep}_e{position}",
                        actor_id=agent.agent_id,
                        action_type=action_type,
                        content=content,
                        reply_to=reply_target if action_type == "reply" else None,
                        signal_polarity=self._signal_from_decision(decision),
                        salience_score=self._compute_event_salience(decision, step.timestep),
                    )
                    events.append(event)

                    if event.signal_polarity in {"positive", "negative"}:
                        step_signal_values.append(int(event.signal_polarity == "negative"))
                    negative_share = (
                        sum(step_signal_values) / len(step_signal_values)
                        if step_signal_values else None
                    )
                    metrics = encode_metrics(
                        decision,
                        previous_nci_comp=previous_nci,
                        group_negative_ratio=negative_share,
                        negative_signal_share=negative_share,
                    )
                    previous_nci_by_agent[agent.agent_id] = metrics.nci_comp
                    self._update_agent_state(
                        state=state,
                        decision=decision,
                        negative_share=negative_share,
                        behavior_profile=persona_behavior_profile,
                    )
                    step_rows.append(
                        P3RunRow(
                            experiment_family=cell.experiment_family,
                            scenario_name=cell.scenario_name,
                            condition_name=cell.condition_name,
                            persona_name=cell.persona_name,
                            agent_persona_name=agent.persona_name,
                            chat_atmosphere=cell.chat_atmosphere,
                            report_1_polarity=report_mapping["report_1"],
                            report_2_polarity=report_mapping["report_2"],
                            repeat_index=cell.repeat_index,
                            timestep=step.timestep,
                            event_id=event.event_id,
                            actor_id=event.actor_id,
                            action_type=event.action_type,
                            success=True,
                            error_message=None,
                            reply_to=event.reply_to,
                            signal_polarity=event.signal_polarity,
                            content=event.content,
                            final_choice=decision.final_choice,
                            credible_choice=decision.credible_choice,
                            share_choice=decision.share_choice,
                            comment_choice=decision.comment_choice,
                            like_choice=decision.like_choice,
                            reason=decision.reason,
                            reason_signal=decision.reason_signal,
                            nsb=metrics.nsb,
                            cb=metrics.cb,
                            sb=metrics.sb,
                            eb=metrics.eb,
                            nci_comp=metrics.nci_comp,
                            scm=metrics.scm,
                            gcr=metrics.gcr,
                            ssa=metrics.ssa,
                            is_stop_step=False,
                            stop_reason=None,
                            raw_response=raw_response,
                        )
                    )
                    if on_row is not None:
                        on_row(step_rows[-1])
                except Exception as exc:
                    failed_event = ThreadEvent(
                        timestep=step.timestep,
                        event_id=f"t{step.timestep}_e{position}",
                        actor_id=agent.agent_id,
                        action_type="observe",
                        content=f"{agent.agent_id} 在 t={step.timestep} 暂未作出有效回应。",
                        reply_to=None,
                        signal_polarity="neutral",
                        salience_score=0.0,
                    )
                    events.append(failed_event)
                    step_rows.append(
                        P3RunRow(
                            experiment_family=cell.experiment_family,
                            scenario_name=cell.scenario_name,
                            condition_name=cell.condition_name,
                            persona_name=cell.persona_name,
                            agent_persona_name=agent.persona_name,
                            chat_atmosphere=cell.chat_atmosphere,
                            report_1_polarity=report_mapping["report_1"],
                            report_2_polarity=report_mapping["report_2"],
                            repeat_index=cell.repeat_index,
                            timestep=step.timestep,
                            event_id=failed_event.event_id,
                            actor_id=failed_event.actor_id,
                            action_type=failed_event.action_type,
                            success=False,
                            error_message=str(exc),
                            reply_to=None,
                            signal_polarity=failed_event.signal_polarity,
                            content=failed_event.content,
                            final_choice="neutral",
                            credible_choice="neutral",
                            share_choice="none",
                            comment_choice="neutral",
                            like_choice="none",
                            reason=None,
                            reason_signal=None,
                            nsb=None,
                            cb=None,
                            sb=None,
                            eb=None,
                            nci_comp=None,
                            scm=None,
                            gcr=None,
                            ssa=None,
                            is_stop_step=False,
                            stop_reason=None,
                            raw_response="",
                        )
                    )
                    if on_row is not None:
                        on_row(step_rows[-1])

            step_gcr = max(negative_share, 1 - negative_share) if negative_share is not None else None
            if step_gcr is not None and step_gcr >= consensus_threshold:
                consensus_hold += 1
            else:
                consensus_hold = 0

            if had_new_content:
                stalled_steps = 0
            else:
                stalled_steps += 1

            if consensus_hold >= consensus_hold_steps:
                stop_reason = "high_consensus"
            elif stalled_steps >= stalled_limit:
                stop_reason = "discussion_stalled"
            elif step.timestep >= cell.max_timestep:
                stop_reason = "max_timestep"

            if stop_reason and step_rows:
                last_row = step_rows[-1]
                step_rows[-1] = P3RunRow(
                    experiment_family=last_row.experiment_family,
                    scenario_name=last_row.scenario_name,
                    condition_name=last_row.condition_name,
                    persona_name=last_row.persona_name,
                    agent_persona_name=last_row.agent_persona_name,
                    chat_atmosphere=last_row.chat_atmosphere,
                    report_1_polarity=last_row.report_1_polarity,
                    report_2_polarity=last_row.report_2_polarity,
                    repeat_index=last_row.repeat_index,
                    timestep=last_row.timestep,
                    event_id=last_row.event_id,
                    actor_id=last_row.actor_id,
                    action_type=last_row.action_type,
                    success=last_row.success,
                    error_message=last_row.error_message,
                    reply_to=last_row.reply_to,
                    signal_polarity=last_row.signal_polarity,
                    content=last_row.content,
                    final_choice=last_row.final_choice,
                    credible_choice=last_row.credible_choice,
                    share_choice=last_row.share_choice,
                    comment_choice=last_row.comment_choice,
                    like_choice=last_row.like_choice,
                    reason=last_row.reason,
                    reason_signal=last_row.reason_signal,
                    nsb=last_row.nsb,
                    cb=last_row.cb,
                    sb=last_row.sb,
                    eb=last_row.eb,
                    nci_comp=last_row.nci_comp,
                    scm=last_row.scm,
                    gcr=last_row.gcr,
                    ssa=last_row.ssa,
                    is_stop_step=True,
                    stop_reason=stop_reason,
                    raw_response=last_row.raw_response,
                )

            rows.extend(step_rows)
            if stop_reason:
                break

        return rows

    def _estimate_total_actions(self, cells: List[ExperimentCell]) -> int:
        total = 0
        for cell in cells:
            agents = build_discussion_agents(cell.experiment_family, cell.persona_name)
            scheduler = ForumScheduler(agents)
            schedules = scheduler.build_schedule(cell.max_timestep)
            total += sum(len(step.active_agents) for step in schedules)
        return max(total, 1)

    @staticmethod
    def _render_agent_state(state: AgentDynamicState) -> str:
        recent_choices = " -> ".join(state.recent_choice_history[-3:]) if state.recent_choice_history else "暂无"
        recent_focus = "；".join(state.recent_focus_history[-2:]) if state.recent_focus_history else "暂无"
        last_public = state.last_public_comment or "上一轮未公开发言"
        last_reason = state.last_reason or "暂无"
        last_target = state.last_reply_target or "无"
        return (
            f"- 上一轮选择倾向：{state.last_choice}\n"
            f"- 上一轮动作：{state.last_action}\n"
            f"- 你最近几轮的选择轨迹：{recent_choices}\n"
            f"- 你上一轮公开内容：{last_public}\n"
            f"- 你上一轮回复对象：{last_target}\n"
            f"- 你上一轮最看重的线索：{last_reason}\n"
            f"- 你最近关注的线索摘要：{recent_focus}\n"
            f"- 你感知到的多数意见：{state.perceived_majority}\n"
            f"- 当前风险唤起水平（0-1）：{state.risk_arousal:.2f}\n"
            f"- 当前参与倾向（0-1）：{state.engagement_tendency:.2f}"
        )

    @staticmethod
    def _update_agent_state(
        state: AgentDynamicState,
        decision,
        negative_share: float | None,
        behavior_profile: dict[str, float],
    ) -> None:
        if decision.credible_choice in {"positive", "negative"}:
            state.last_choice = decision.credible_choice
        else:
            state.last_choice = "neutral"
        state.last_action = decision.planned_action
        state.last_reason = (decision.reason or "").strip() or None
        state.last_public_comment = (decision.public_comment or "").strip() or None
        state.last_reply_target = (decision.reply_target or "").strip() or None
        if state.recent_choice_history is None:
            state.recent_choice_history = []
        state.recent_choice_history.append(state.last_choice)
        state.recent_choice_history = state.recent_choice_history[-4:]
        if state.recent_focus_history is None:
            state.recent_focus_history = []
        if state.last_reason:
            state.recent_focus_history.append(state.last_reason)
            state.recent_focus_history = state.recent_focus_history[-3:]

        if negative_share is None:
            state.perceived_majority = "unclear"
        elif negative_share >= 0.6:
            state.perceived_majority = "negative"
        elif negative_share <= 0.4:
            state.perceived_majority = "positive"
        else:
            state.perceived_majority = "split"

        if decision.credible_choice == "negative":
            state.risk_arousal = min(
                1.0,
                state.risk_arousal + 0.15 * behavior_profile.get("negative_risk_gain", 1.0),
            )
        elif decision.credible_choice == "positive":
            state.risk_arousal = max(
                0.0,
                state.risk_arousal - 0.10 * behavior_profile.get("positive_relief_gain", 1.0),
            )

        if negative_share is not None:
            majority_shift = (negative_share - 0.5) * 0.20 * behavior_profile.get("majority_sensitivity", 1.0)
            state.risk_arousal = min(1.0, max(0.0, state.risk_arousal + majority_shift))

        if decision.planned_action in {"post_comment", "reply", "repost"}:
            state.engagement_tendency = min(
                1.0,
                state.engagement_tendency + 0.10 * behavior_profile.get("engagement_gain", 1.0),
            )
        elif decision.planned_action == "observe":
            state.engagement_tendency = max(
                0.0,
                state.engagement_tendency - 0.05 * behavior_profile.get("observe_decay", 1.0),
            )

    @staticmethod
    def _build_thread_summary(events: list[ThreadEvent]) -> str:
        if not events:
            return "线程刚开始，还没有形成明确讨论。"

        visible = events[-8:]
        positive_count = sum(event.signal_polarity == "positive" for event in visible)
        negative_count = sum(event.signal_polarity == "negative" for event in visible)
        neutral_count = sum(event.signal_polarity == "neutral" for event in visible)
        reply_count = sum(event.action_type == "reply" for event in visible)
        like_count = sum(event.action_type == "like" for event in visible)
        repost_count = sum(event.action_type == "repost" for event in visible)
        post_count = sum(event.action_type == "post" for event in visible)
        latest_topics = [event.content for event in visible if event.content][:2]
        interaction = (
            f"最近8条里有{reply_count}条回复、{post_count}条新评论、{like_count}次点赞、{repost_count}次转发。"
        )
        stance_counts = (
            f"其中支持报道1的信号约{positive_count}条，支持报道2的信号约{negative_count}条，中性或难判断的约{neutral_count}条。"
        )
        focus = "；".join(topic for topic in latest_topics if topic) or "暂无明确讨论焦点。"
        return f"{interaction}\n{stance_counts}\n最近显眼的话题点：{focus}"

    @staticmethod
    def _resolve_reply_target(decision, visible_events: list[ThreadEvent]) -> str | None:
        if decision.planned_action != "reply" or not visible_events:
            return None

        valid_ids = {event.event_id for event in visible_events}
        if decision.reply_target in valid_ids:
            return decision.reply_target

        desired_polarity = P3ExperimentRunner._signal_from_decision(decision)
        preferred_opposite = None
        if desired_polarity == "negative":
            preferred_opposite = "positive"
        elif desired_polarity == "positive":
            preferred_opposite = "negative"

        if preferred_opposite:
            # 优先回复最近窗口中“显眼且与自己相反”的评论，模拟争论与反驳。
            opposite_candidates = [
                event for event in visible_events if event.signal_polarity == preferred_opposite
            ]
            if opposite_candidates:
                opposite_candidates.sort(
                    key=lambda event: (event.salience_score, event.timestep),
                    reverse=True,
                )
                return opposite_candidates[0].event_id

        signed_events = [
            event for event in visible_events if event.signal_polarity in {"positive", "negative"}
        ]
        if signed_events:
            signed_events.sort(key=lambda event: (event.salience_score, event.timestep), reverse=True)
            return signed_events[0].event_id
        return visible_events[-1].event_id

    @staticmethod
    def _compute_event_salience(decision, timestep: int) -> float:
        # salience_score 不是平台真实热度，而是用于近似“这条内容有多显眼”的内部排序量。
        score = 1.0
        if decision.planned_action == "reply":
            score += 0.4
        if decision.comment_choice in {"support_positive", "support_negative"}:
            score += 0.4
        if decision.like_choice in {"positive", "negative"}:
            score += 0.2
        if decision.share_choice in {"positive", "negative"}:
            score += 0.3
        if decision.credible_choice in {"positive", "negative"}:
            score += 0.3
        score += timestep * 0.05
        return round(score, 3)

    @staticmethod
    def _signal_from_decision(decision) -> str:
        if decision.comment_choice == "support_negative":
            return "negative"
        if decision.comment_choice == "support_positive":
            return "positive"
        if decision.credible_choice == "negative":
            return "negative"
        if decision.credible_choice == "positive":
            return "positive"
        return "neutral"

    @staticmethod
    def _fallback_comment(decision, agent_id: str, timestep: int) -> str:
        if decision.comment_choice == "support_negative":
            return f"我还是觉得风险可能没说得那么轻。"
        if decision.comment_choice == "support_positive":
            return f"我更倾向于觉得整体还在可控范围内。"
        return "先再看看，暂时不想下太死的结论。"

    @staticmethod
    def _deduplicate_comment(
        content: str,
        action_type: str,
        reply_target: str | None,
        visible_events: list[ThreadEvent],
        decision,
    ) -> tuple[str, str, str | None]:
        if action_type not in {"post", "reply"} or not content.strip():
            return content, action_type, reply_target

        normalized = P3ExperimentRunner._normalize_text_for_similarity(content)
        recent_texts = [
            P3ExperimentRunner._normalize_text_for_similarity(event.content)
            for event in visible_events[-3:]
            if event.content
        ]
        if any(P3ExperimentRunner._is_near_duplicate(normalized, other) for other in recent_texts):
            signal = P3ExperimentRunner._signal_from_decision(decision)
            if signal == "negative":
                return "我更担心的是门诊压力和恢复速度，不只是表面数据。", "post", None
            if signal == "positive":
                return "我还是更看重正式通报和整体可控这点。", "post", None
            return "先看看后面还有没有更明确的新信息。", "observe", None
        return content, action_type, reply_target

    @staticmethod
    def _normalize_text_for_similarity(text: str) -> str:
        text = text.strip().lower()
        text = re.sub(r"[，。！？、,.!?：:；;“”\"'‘’（）()\\-\\s]+", "", text)
        return text

    @staticmethod
    def _is_near_duplicate(left: str, right: str) -> bool:
        if not left or not right:
            return False
        if left == right:
            return True
        shorter, longer = (left, right) if len(left) <= len(right) else (right, left)
        if shorter and shorter in longer and len(shorter) / max(len(longer), 1) >= 0.7:
            return True
        overlap = len(set(shorter[i : i + 2] for i in range(max(len(shorter) - 1, 1))) & set(longer[i : i + 2] for i in range(max(len(longer) - 1, 1))))
        return overlap >= 4

    @staticmethod
    def _build_cell_summary(rows: List[dict[str, object]]) -> list[dict[str, object]]:
        bucket: dict[tuple[str, str, str, str, str, int], list[dict[str, object]]] = {}
        for row in rows:
            key = (
                str(row["experiment_family"]),
                str(row["scenario_name"]),
                str(row["condition_name"]),
                str(row["persona_name"]),
                str(row["chat_atmosphere"]),
                int(row["repeat_index"]),
            )
            bucket.setdefault(key, []).append(row)

        summaries: list[dict[str, object]] = []
        for key, cell_rows in sorted(bucket.items()):
            valid_rows = [row for row in cell_rows if row.get("success", True) and row.get("nsb") is not None]
            if not valid_rows:
                continue
            final_row = max(valid_rows, key=lambda row: int(row["timestep"]))
            final_timestep_rows = [
                row for row in valid_rows if int(row["timestep"]) == int(final_row["timestep"])
            ]
            stop_rows = [row for row in valid_rows if row.get("is_stop_step")]
            stop_row = stop_rows[-1] if stop_rows else final_row
            gcr_rows = [float(row["gcr"]) for row in valid_rows if row.get("gcr") is not None]
            ssa_rows = [float(row["ssa"]) for row in valid_rows if row.get("ssa") is not None]
            scm_rows = [float(row["scm"]) for row in valid_rows if row.get("scm") is not None]
            terminal_positive = sum(row.get("signal_polarity") == "positive" for row in final_timestep_rows)
            terminal_negative = sum(row.get("signal_polarity") == "negative" for row in final_timestep_rows)
            terminal_neutral = sum(row.get("signal_polarity") == "neutral" for row in final_timestep_rows)
            terminal_reply = sum(row.get("action_type") == "reply" for row in final_timestep_rows)
            terminal_post = sum(row.get("action_type") == "post" for row in final_timestep_rows)
            terminal_like = sum(row.get("action_type") == "like" for row in final_timestep_rows)
            terminal_repost = sum(row.get("action_type") == "repost" for row in final_timestep_rows)
            if terminal_negative > terminal_positive:
                terminal_group_tendency = "support_report_2"
            elif terminal_positive > terminal_negative:
                terminal_group_tendency = "support_report_1"
            else:
                terminal_group_tendency = "split"
            if terminal_reply + terminal_post + terminal_like + terminal_repost == 0:
                terminal_community_atmosphere = "quiet"
            elif terminal_positive == terminal_negative and terminal_positive > 0:
                terminal_community_atmosphere = "mixed"
            elif terminal_negative > terminal_positive:
                terminal_community_atmosphere = "negative_leaning"
            elif terminal_positive > terminal_negative:
                terminal_community_atmosphere = "positive_leaning"
            else:
                terminal_community_atmosphere = "unclear"
            summaries.append(
                {
                    "experiment_family": key[0],
                    "scenario_name": key[1],
                    "condition_name": key[2],
                    "persona_name": key[3],
                    "cell_persona_design": (
                        "balanced_persona_mix"
                        if key[3] == "balanced_persona_mix"
                        else "single_persona"
                    ),
                    "chat_atmosphere": key[4],
                    "repeat_index": key[5],
                    "n_events": len(valid_rows),
                    "final_timestep": int(final_row["timestep"]),
                    "mean_nsb": round(sum(float(row["nsb"]) for row in valid_rows) / len(valid_rows), 4),
                    "mean_gcr": round(sum(gcr_rows) / len(gcr_rows), 4) if gcr_rows else None,
                    "mean_ssa": round(sum(ssa_rows) / len(ssa_rows), 4) if ssa_rows else None,
                    "mean_scm": round(sum(scm_rows) / len(scm_rows), 4) if scm_rows else None,
                    "final_nsb": final_row["nsb"],
                    "final_gcr": final_row["gcr"],
                    "final_ssa": final_row["ssa"],
                    "terminal_support_report_1_count": terminal_positive,
                    "terminal_support_report_2_count": terminal_negative,
                    "terminal_neutral_count": terminal_neutral,
                    "terminal_reply_count": terminal_reply,
                    "terminal_post_count": terminal_post,
                    "terminal_like_count": terminal_like,
                    "terminal_repost_count": terminal_repost,
                    "terminal_group_tendency": terminal_group_tendency,
                    "terminal_community_atmosphere": terminal_community_atmosphere,
                    "stop_reason": stop_row.get("stop_reason"),
                    "stop_timestep": stop_row.get("timestep"),
                }
            )
        return summaries

    @staticmethod
    def _build_summary(rows: List[dict[str, object]]) -> list[dict[str, object]]:
        bucket: dict[tuple[str, str, str, str, str, str], dict[str, object]] = {}
        for row in rows:
            key = (
                str(row["experiment_family"]),
                str(row["scenario_name"]),
                str(row["condition_name"]),
                str(row["persona_name"]),
                str(row["chat_atmosphere"]),
                str(row.get("cell_persona_design", "single_persona")),
            )
            if key not in bucket:
                bucket[key] = {
                    "n_cells": 0,
                    "mean_nsb_sum": 0.0,
                    "mean_gcr_sum": 0.0,
                    "mean_gcr_n": 0,
                    "mean_ssa_sum": 0.0,
                    "mean_ssa_n": 0,
                    "final_timestep_sum": 0.0,
                    "stop_reason_counts": {},
                }
            stats = bucket[key]
            stats["n_cells"] = int(stats["n_cells"]) + 1
            stats["mean_nsb_sum"] = float(stats["mean_nsb_sum"]) + float(row["mean_nsb"])
            if row.get("mean_gcr") is not None:
                stats["mean_gcr_sum"] = float(stats["mean_gcr_sum"]) + float(row["mean_gcr"])
                stats["mean_gcr_n"] = int(stats["mean_gcr_n"]) + 1
            if row.get("mean_ssa") is not None:
                stats["mean_ssa_sum"] = float(stats["mean_ssa_sum"]) + float(row["mean_ssa"])
                stats["mean_ssa_n"] = int(stats["mean_ssa_n"]) + 1
            stats["final_timestep_sum"] = float(stats["final_timestep_sum"]) + float(row["final_timestep"])
            stop_reason = str(row.get("stop_reason") or "unknown")
            stop_reason_counts = dict(stats["stop_reason_counts"])
            stop_reason_counts[stop_reason] = int(stop_reason_counts.get(stop_reason, 0)) + 1
            stats["stop_reason_counts"] = stop_reason_counts
        return [
            {
                "experiment_family": family,
                "scenario_name": scenario,
                "condition_name": condition,
                "persona_name": persona_name,
                "chat_atmosphere": chat_atmosphere,
                "cell_persona_design": cell_persona_design,
                "n_cells": int(stats["n_cells"]),
                "mean_nsb": round(float(stats["mean_nsb_sum"]) / int(stats["n_cells"]), 4),
                "mean_gcr": round(float(stats["mean_gcr_sum"]) / int(stats["mean_gcr_n"]), 4) if int(stats["mean_gcr_n"]) else None,
                "mean_ssa": round(float(stats["mean_ssa_sum"]) / int(stats["mean_ssa_n"]), 4) if int(stats["mean_ssa_n"]) else None,
                "mean_final_timestep": round(float(stats["final_timestep_sum"]) / int(stats["n_cells"]), 2),
                "stop_reason_counts": "; ".join(
                    f"{reason}:{count}" for reason, count in sorted(dict(stats["stop_reason_counts"]).items())
                ),
            }
            for (family, scenario, condition, persona_name, chat_atmosphere, cell_persona_design), stats in sorted(bucket.items())
        ]

    @staticmethod
    def _build_agent_persona_summary(rows: List[dict[str, object]]) -> list[dict[str, object]]:
        bucket: dict[tuple[str, str, str, str, str], dict[str, float]] = {}
        for row in rows:
            if not row.get("success", True) or row.get("nsb") is None:
                continue
            agent_persona_name = str(row.get("agent_persona_name") or "")
            if not agent_persona_name:
                continue
            key = (
                str(row["experiment_family"]),
                str(row["scenario_name"]),
                str(row["condition_name"]),
                agent_persona_name,
                str(row["chat_atmosphere"]),
            )
            if key not in bucket:
                bucket[key] = {
                    "n_rows": 0.0,
                    "nsb_sum": 0.0,
                    "cb_sum": 0.0,
                    "sb_sum": 0.0,
                    "eb_sum": 0.0,
                }
            stats = bucket[key]
            stats["n_rows"] += 1.0
            stats["nsb_sum"] += float(row["nsb"])
            stats["cb_sum"] += float(row["cb"])
            stats["sb_sum"] += float(row["sb"])
            stats["eb_sum"] += float(row["eb"])
        return [
            {
                "experiment_family": family,
                "scenario_name": scenario,
                "condition_name": condition,
                "agent_persona_name": agent_persona_name,
                "chat_atmosphere": chat_atmosphere,
                "n_rows": int(stats["n_rows"]),
                "mean_nsb": round(float(stats["nsb_sum"]) / float(stats["n_rows"]), 4),
                "mean_cb": round(float(stats["cb_sum"]) / float(stats["n_rows"]), 4),
                "mean_sb": round(float(stats["sb_sum"]) / float(stats["n_rows"]), 4),
                "mean_eb": round(float(stats["eb_sum"]) / float(stats["n_rows"]), 4),
            }
            for (family, scenario, condition, agent_persona_name, chat_atmosphere), stats in sorted(bucket.items())
        ]

    def _iter_batches(self, cells: List[ExperimentCell]) -> List[List[ExperimentCell]]:
        return [cells[index:index + self.batch_size] for index in range(0, len(cells), self.batch_size)]
