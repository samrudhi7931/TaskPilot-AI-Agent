from typing import Any, Dict, List

from pydantic import BaseModel


class TaskRequest(BaseModel):
    query: str


class TaskResponse(BaseModel):
    answer: str
    steps: List[Dict[str, Any]]


class HistoryItem(BaseModel):
    id: int
    query: str
    answer: str
