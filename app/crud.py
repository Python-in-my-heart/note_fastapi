from sqlalchemy.orm import Session
from sqlalchemy import or_
import json
from datetime import datetime
from typing import List, Optional

from models import Note
from schemas import Note as NoteSchema, NoteCreate, NoteUpdate


# ============================================
# CREATE операции
# ============================================

def create_note(db: Session, note_data: NoteCreate) -> Note:
    """
    Создание новой заметки в базе данных
    
    Args:
        db: Сессия базы данных
        note_data: Данные для создания заметки (схема NoteCreate)
        
    Returns:
        Созданный объект Note из базы данных
    """
    # Преобразуем список тегов в JSON строку для хранения в БД
    tags_json = json.dumps(note_data.tags)
    
    # Создаем объект модели Note
    db_note = Note(
        title=note_data.title,
        content=note_data.content,
        tags_json=tags_json
        # created_at и updated_at заполнятся автоматически через серверные значения
    )
    
    # Добавляем в сессию
    db.add(db_note)
    # Сохраняем изменения в БД
    db.commit()
    # Обновляем объект из БД (получаем сгенерированный ID и т.д.)
    db.refresh(db_note)
    
    return db_note


# ============================================
# READ операции (получение данных)
# ============================================

def get_note(db: Session, note_id: int) -> Optional[Note]:
    """
    Получение одной заметки по ID
    
    Args:
        db: Сессия базы данных
        note_id: ID заметки
        
    Returns:
        Объект Note или None если не найден
    """
    # Используем filter_by для поиска по первичному ключу
    # first() возвращает первый результат или None
    return db.query(Note).filter(Note.id == note_id).first()


def get_notes(
    db: Session, 
    skip: int = 0, 
    limit: int = 100,
    search: Optional[str] = None,
    tag: Optional[str] = None
) -> List[Note]:
    """
    Получение списка заметок с пагинацией и фильтрацией
    
    Args:
        db: Сессия базы данных
        skip: Сколько записей пропустить (для пагинации)
        limit: Максимальное количество записей
        search: Строка для поиска в заголовке и содержимом
        tag: Тег для фильтрации заметок
        
    Returns:
        Список объектов Note
    """
    # Начинаем построение запроса
    query = db.query(Note)
    
    # Применяем поиск, если указан
    if search:
        # Ищем в title и content (регистронезависимо)
        query = query.filter(
            or_(
                Note.title.ilike(f"%{search}%"),
                Note.content.ilike(f"%{search}%")
            )
        )
    
    # Фильтрация по тегу
    if tag:
        # Ищем тег в JSON строке (используем JSON-функции SQLite/PostgreSQL)
        query = query.filter(Note.tags_json.contains(f'"{tag}"'))
        # Альтернативный вариант для PostgreSQL:
        # query = query.filter(Note.tags_json.contains([tag]))
    
    # Применяем сортировку (новые сначала) и пагинацию
    return query.order_by(Note.created_at.desc()).offset(skip).limit(limit).all()


def get_note_count(db: Session) -> int:
    """
    Получение общего количества заметок
    
    Args:
        db: Сессия базы данных
        
    Returns:
        Количество заметок в БД
    """
    return db.query(Note).count()


# ============================================
# UPDATE операции
# ============================================

def update_note(db: Session, note_id: int, note_data: NoteUpdate) -> Optional[Note]:
    """
    Обновление существующей заметки
    
    Args:
        db: Сессия базы данных
        note_id: ID обновляемой заметки
        note_data: Данные для обновления
        
    Returns:
        Обновленный объект Note или None если не найден
    """
    # Сначала находим заметку
    db_note = get_note(db, note_id)
    if not db_note:
        return None
    
    # Обновляем только переданные поля
    update_data = note_data.dict(exclude_unset=True)
    
    if "title" in update_data:
        db_note.title = update_data["title"]
    
    if "content" in update_data:
        db_note.content = update_data["content"]
    
    if "tags" in update_data:
        # Преобразуем список тегов в JSON
        db_note.tags_json = json.dumps(update_data["tags"])
    
    # SQLAlchemy автоматически обновит updated_at через onupdate=func.now()
    
    # Сохраняем изменения
    db.commit()
    db.refresh(db_note)
    
    return db_note


# ============================================
# DELETE операции
# ============================================

def delete_note(db: Session, note_id: int) -> bool:
    """
    Удаление заметки по ID
    
    Args:
        db: Сессия базы данных
        note_id: ID удаляемой заметки
        
    Returns:
        True если удалено успешно, False если заметка не найдена
    """
    db_note = get_note(db, note_id)
    if not db_note:
        return False
    
    # Удаляем объект
    db.delete(db_note)
    db.commit()
    
    return True


# ============================================
# Вспомогательные функции
# ============================================

def convert_to_schema(db_note: Note) -> NoteSchema:
    """
    Преобразование модели БД в Pydantic схему
    
    Args:
        db_note: Объект Note из базы данных
        
    Returns:
        Объект схемы NoteSchema с преобразованными тегами
    """
    # Преобразуем JSON строку обратно в список
    tags = json.loads(db_note.tags_json) if db_note.tags_json else []
    
    return NoteSchema(
        id=db_note.id,
        title=db_note.title,
        content=db_note.content,
        created_at=db_note.created_at,
        updated_at=db_note.updated_at,
        tags=tags
    )


def get_notes_by_tags(db: Session, tags: List[str]) -> List[Note]:
    """
    Получение заметок по нескольким тегам (логическое И)
    
    Args:
        db: Сессия базы данных
        tags: Список тегов для фильтрации
        
    Returns:
        Список заметок, содержащих все указанные теги
    """
    query = db.query(Note)
    
    for tag in tags:
        # Фильтруем по каждому тегу
        query = query.filter(Note.tags_json.contains(f'"{tag}"'))
    
    return query.order_by(Note.created_at.desc()).all()


def bulk_create_notes(db: Session, notes_data: List[NoteCreate]) -> List[Note]:
    """
    Массовое создание заметок
    
    Args:
        db: Сессия базы данных
        notes_data: Список данных для создания заметок
        
    Returns:
        Список созданных заметок
    """
    notes = []
    for note_data in notes_data:
        tags_json = json.dumps(note_data.tags)
        note = Note(
            title=note_data.title,
            content=note_data.content,
            tags_json=tags_json
        )
        notes.append(note)
    # Массовое добавление
    db.add_all(notes)
    db.commit()
    # Обновляем все объекты
    for note in notes:
        db.refresh(note)
    return notes
