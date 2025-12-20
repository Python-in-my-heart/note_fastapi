from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from database import get_db
import crud
import schemas

app = FastAPI(title="Notes API", version="1.0.0")


@app.post("/notes/", response_model=schemas.Note)
def create_note_endpoint(
    note: schemas.NoteCreate,
    db: Session = Depends(get_db)
):
    """Создание новой заметки"""
    return crud.convert_to_schema(crud.create_note(db, note))


@app.get("/notes/", response_model=schemas.NotesList)
def read_notes(
    skip: int = Query(0, ge=0, description="Смещение для пагинации"),
    limit: int = Query(100, ge=1, le=500, description="Лимит записей"),
    search: Optional[str] = Query(None, description="Поиск по заголовку и содержимому"),
    tag: Optional[str] = Query(None, description="Фильтр по тегу"),
    db: Session = Depends(get_db)
):
    """Получение списка заметок с пагинацией"""
    notes = crud.get_notes(db, skip=skip, limit=limit, search=search, tag=tag)
    total = crud.get_note_count(db)
    
    # Преобразуем модели БД в схемы
    notes_schemas = [crud.convert_to_schema(note) for note in notes]
    
    return schemas.NotesList(
        total=total,
        skip=skip,
        limit=limit,
        notes=notes_schemas
    )


@app.get("/notes/{note_id}", response_model=schemas.Note)
def read_note(note_id: int, db: Session = Depends(get_db)):
    """Получение заметки по ID"""
    db_note = crud.get_note(db, note_id)
    if db_note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return crud.convert_to_schema(db_note)


@app.put("/notes/{note_id}", response_model=schemas.Note)
def update_note_endpoint(
    note_id: int,
    note_update: schemas.NoteUpdate,
    db: Session = Depends(get_db)
):
    """Обновление заметки"""
    db_note = crud.update_note(db, note_id, note_update)
    if db_note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return crud.convert_to_schema(db_note)


@app.delete("/notes/{note_id}", status_code=204)
def delete_note_endpoint(note_id: int, db: Session = Depends(get_db)):
    """Удаление заметки"""
    if not crud.delete_note(db, note_id):
        raise HTTPException(status_code=404, detail="Note not found")
    return {"ok": True}


@app.get("/notes/tags/bulk", response_model=List[schemas.Note])
def get_notes_by_multiple_tags(
    tags: List[str] = Query(..., description="Список тегов для фильтрации"),
    db: Session = Depends(get_db)
):
    """Получение заметок по нескольким тегам"""
    notes = crud.get_notes_by_tags(db, tags)
    return [crud.convert_to_schema(note) for note in notes]


@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Проверка здоровья приложения и подключения к БД"""
    try:
        # Простой запрос для проверки подключения
        db.execute("SELECT 1")
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
