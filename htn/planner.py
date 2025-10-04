from __future__ import annotations

from typing import List, Optional

from .models import HTNPlan, Task, TaskUpdate
from .gemini_client import GeminiClient
from .utils import parse_json_maybe


PLAN_JSON_INSTRUCTIONS = """
You are an expert planner using Hierarchical Task Network (HTN) decomposition.
Return ONLY valid JSON that conforms to this schema:
{
  "goal": string,
  "context": string (optional),
  "tasks": [
    {
      "title": string,
      "description": string (optional),
      "dependencies": [int, ...] (optional),
      "subtasks": [ { "title": string, "description": string (optional) }, ...] (optional),
      "status": "pending" | "in_progress" | "done" | "failed",
      "owner": string (optional),
      "eta": string (optional)
    }, ...
  ]
}
No comments, no code fences, no trailing commas.
"""


class HTNPlanner:
    def __init__(self, model_name: str = "gemini-2.5-flash", temperature: float = 0.4) -> None:
        self.model_name = model_name
        self.temperature = temperature
        self.client = GeminiClient(model_name=model_name, temperature=temperature)

    def _make_plan_prompt(self, goal: str, context: str) -> str:
        return (
            f"{PLAN_JSON_INSTRUCTIONS}\n\n"
            f"Goal: {goal}\n"
            f"Context: {context}\n\n"
            "Decompose the goal into 5-12 tasks with clear dependencies and optional subtasks."
        )

    def _make_replan_prompt(self, current_plan: HTNPlan, goal: str, context: str) -> str:
        return (
            f"{PLAN_JSON_INSTRUCTIONS}\n\n"
            "You are replanning given an existing plan that may have some failed steps or new constraints.\n"
            "You may update dependencies and reorder tasks as needed to satisfy the new context.\n\n"
            f"Existing plan JSON:\n{current_plan.model_dump()}\n\n"
            f"Updated goal: {goal}\n"
            f"Updated context: {context}\n\n"
            "Return a complete updated plan (not a diff)."
        )

    def plan(self, goal: str, context: str = "", stream: bool = True) -> tuple[Optional[HTNPlan], str]:
        prompt = self._make_plan_prompt(goal, context)
        try:
            raw = self.client.generate(prompt, stream=stream)
        except Exception as e:
            return None, f"ERROR: {e}"
        data = parse_json_maybe(raw)
        if not data:
            return None, raw
        try:
            plan = HTNPlan.model_validate(data)
            return plan, raw
        except Exception:
            return None, raw

    def replan(
        self,
        current_plan: HTNPlan,
        goal: str,
        context: str = "",
        stream: bool = True,
    ) -> tuple[Optional[HTNPlan], str]:
        prompt = self._make_replan_prompt(current_plan, goal, context)
        try:
            raw = self.client.generate(prompt, stream=stream)
        except Exception as e:
            return None, f"ERROR: {e}"
        data = parse_json_maybe(raw)
        if not data:
            return None, raw
        try:
            plan = HTNPlan.model_validate(data)
            return plan, raw
        except Exception:
            return None, raw

    def apply_updates(self, plan: HTNPlan, updates: List[TaskUpdate]) -> HTNPlan:
        tasks: List[Task] = list(plan.tasks)
        for upd in updates:
            if 0 <= upd.index < len(tasks):
                t = tasks[upd.index].model_copy(update={})
                if upd.status is not None:
                    t.status = upd.status
                if upd.owner is not None:
                    t.owner = upd.owner
                if upd.eta is not None:
                    t.eta = upd.eta
                tasks[upd.index] = t
        return HTNPlan(goal=plan.goal, context=plan.context, tasks=tasks)
