from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

from .schemas import DiscussionAgent


@dataclass
class StepSchedule:
    timestep: int
    active_agents: list[DiscussionAgent]


class ForumScheduler:
    """Mesa 风格的轻量时间步调度器。

    这里仍保持可复现，但加入轻量的活跃度差异：
    高活跃用户几乎每步都可能出现，中活跃用户隔步出现，
    低活跃用户更稀疏地进入讨论。
    """

    def __init__(self, agents: Sequence[DiscussionAgent]) -> None:
        self._agents = list(agents)

    def build_schedule(self, max_timestep: int) -> list[StepSchedule]:
        schedules: list[StepSchedule] = []
        for timestep in range(1, max_timestep + 1):
            schedules.append(
                StepSchedule(
                    timestep=timestep,
                    active_agents=self._pick_active_agents(timestep),
                )
            )
        return schedules

    def _pick_active_agents(self, timestep: int) -> list[DiscussionAgent]:
        if not self._agents:
            return []
        cadence = {"high": 1, "medium": 2, "low": 3}
        eligible = [
            agent
            for agent in self._agents
            if (timestep - 1) % cadence.get(agent.activity_level, 2) == 0
        ]
        if not eligible:
            eligible = list(self._agents)

        window_size = min(3, len(eligible))
        start = (timestep - 1) % len(eligible)
        doubled = eligible + eligible
        return doubled[start : start + window_size]

    @staticmethod
    def summarize(schedule: Iterable[StepSchedule]) -> list[dict[str, object]]:
        rows: list[dict[str, object]] = []
        for item in schedule:
            rows.append(
                {
                    "timestep": item.timestep,
                    "active_agents": ",".join(agent.agent_id for agent in item.active_agents),
                    "n_active_agents": len(item.active_agents),
                }
            )
        return rows
