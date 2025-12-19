from pydantic import BaseModel
from typing import List
from datetime import datetime


class Note(BaseModel):
    id: int
    title: str
    content: str
    created_at: datetime
    updated_at: datetime
    tags: List[str]
