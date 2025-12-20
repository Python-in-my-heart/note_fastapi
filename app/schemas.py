from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class NoteBase(BaseModel):
    """Базовая схема для заметки"""
    title: str = Field(..., min_length=1, max_length=200, description="Заголовок заметки")
    content: Optional[str] = Field(None, max_length=5000, description="Содержимое заметки")
    tags: List[str] = Field(default=[], description="Список тегов")


class NoteCreate(NoteBase):
    """Схема для создания заметки"""
    pass


class NoteUpdate(BaseModel):
    """Схема для обновления заметки (все поля опциональны)"""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    content: Optional[str] = Field(None, max_length=5000)
    tags: Optional[List[str]] = None


class Note(NoteBase):
    """Полная схема заметки (для ответов)"""
    id: int
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True  # Ранее orm_mode в Pydantic v2


class NoteWithStats(Note):
    """Схема заметки со статистикой"""
    character_count: int = Field(description="Количество символов в содержимом")
    word_count: int = Field(description="Количество слов в содержимом")


class NotesList(BaseModel):
    """Схема для списка заметок с пагинацией"""
    total: int
    skip: int
    limit: int
    notes: List[Note]
