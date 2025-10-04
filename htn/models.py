from __future__ import annotations

from typing import List, Optional, Literal
from pydantic import BaseModel, Field


TaskStatus = Literal["pending", "in_progress", "done", "failed"]


class SubTask(BaseModel):
    title: str
    description: Optional[str] = None


class Task(BaseModel):
    title: str
    description: Optional[str] = None
    dependencies: Optional[List[int]] = Field(default=None, description="Indices of prerequisite tasks")
    subtasks: Optional[List[SubTask]] = None
    status: TaskStatus = "pending"
    owner: Optional[str] = None
    eta: Optional[str] = None


class HTNPlan(BaseModel):
    goal: str
    context: Optional[str] = None
    tasks: List[Task]


class TaskUpdate(BaseModel):
    index: int
    status: Optional[TaskStatus] = None
    owner: Optional[str] = None
    eta: Optional[str] = None
