# ============================================
# models.py - Pydantic модели
# ============================================

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    priority: str = Field(default="medium", pattern="^(low|medium|high)$")

class TaskUpdate(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    priority: str = Field(..., pattern="^(low|medium|high)$")
    completed: bool

class TaskResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    priority: str
    completed: bool
    created_at: str


# ============================================
# database.py - Работа с SQLite
# ============================================

import sqlite3
from typing import Optional, List, Dict

DATABASE_NAME = "tasks.db"

def init_db():
    """Создание базы данных и таблицы tasks"""
    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT,
                    priority TEXT NOT NULL,
                    completed INTEGER DEFAULT 0,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            conn.commit()
            print("База данных инициализирована")
    except sqlite3.Error as e:
        print(f"Ошибка при создании базы данных: {e}")
        raise

def add_task(title: str, description: Optional[str], priority: str) -> int:
    """Добавление задачи в БД"""
    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO tasks (title, description, priority)
                VALUES (?, ?, ?)
            ''', (title, description, priority))
            conn.commit()
            return cursor.lastrowid
    except sqlite3.Error as e:
        print(f"Ошибка при добавлении задачи: {e}")
        raise

def get_all_tasks(completed: Optional[bool] = None) -> List[Dict]:
    """Получение всех задач с опциональным фильтром"""
    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            
            if completed is None:
                cursor.execute('SELECT * FROM tasks ORDER BY created_at DESC')
            else:
                completed_value = 1 if completed else 0
                cursor.execute(
                    'SELECT * FROM tasks WHERE completed = ? ORDER BY created_at DESC',
                    (completed_value,)
                )
            
            rows = cursor.fetchall()
            tasks = []
            for row in rows:
                tasks.append({
                    "id": row[0],
                    "title": row[1],
                    "description": row[2],
                    "priority": row[3],
                    "completed": bool(row[4]),
                    "created_at": row[5]
                })
            return tasks
    except sqlite3.Error as e:
        print(f"Ошибка при получении задач: {e}")
        raise

def get_task_by_id(task_id: int) -> Optional[Dict]:
    """Получение задачи по ID"""
    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM tasks WHERE id = ?', (task_id,))
            row = cursor.fetchone()
            
            if row is None:
                return None
            
            return {
                "id": row[0],
                "title": row[1],
                "description": row[2],
                "priority": row[3],
                "completed": bool(row[4]),
                "created_at": row[5]
            }
    except sqlite3.Error as e:
        print(f"Ошибка при получении задачи: {e}")
        raise

def update_task(task_id: int, title: str, description: Optional[str], 
                priority: str, completed: bool) -> bool:
    """Полное обновление задачи"""
    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            completed_value = 1 if completed else 0
            cursor.execute('''
                UPDATE tasks 
                SET title = ?, description = ?, priority = ?, completed = ?
                WHERE id = ?
            ''', (title, description, priority, completed_value, task_id))
            conn.commit()
            return cursor.rowcount > 0
    except sqlite3.Error as e:
        print(f"Ошибка при обновлении задачи: {e}")
        raise

def complete_task(task_id: int) -> bool:
    """Отметить задачу как выполненную"""
    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE tasks SET completed = 1 WHERE id = ?
            ''', (task_id,))
            conn.commit()
            return cursor.rowcount > 0
    except sqlite3.Error as e:
        print(f"Ошибка при завершении задачи: {e}")
        raise

def delete_task(task_id: int) -> bool:
    """Удаление задачи"""
    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM tasks WHERE id = ?', (task_id,))
            conn.commit()
            return cursor.rowcount > 0
    except sqlite3.Error as e:
        print(f"Ошибка при удалении задачи: {e}")
        raise

def search_tasks(keyword: Optional[str] = None, 
                 priority: Optional[str] = None) -> List[Dict]:
    """Поиск задач по ключевому слову и приоритету"""
    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            query = 'SELECT * FROM tasks WHERE 1=1'
            params = []
            
            if keyword:
                query += ' AND (title LIKE ? OR description LIKE ?)'
                params.extend([f'%{keyword}%', f'%{keyword}%'])
            
            if priority:
                query += ' AND priority = ?'
                params.append(priority)
            
            query += ' ORDER BY created_at DESC'
            cursor.execute(query, params)
            
            rows = cursor.fetchall()
            tasks = []
            for row in rows:
                tasks.append({
                    "id": row[0],
                    "title": row[1],
                    "description": row[2],
                    "priority": row[3],
                    "completed": bool(row[4]),
                    "created_at": row[5]
                })
            return tasks
    except sqlite3.Error as e:
        print(f"Ошибка при поиске задач: {e}")
        raise

def get_statistics() -> Dict:
    """Получение статистики по задачам"""
    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            
            # Общее количество
            cursor.execute('SELECT COUNT(*) FROM tasks')
            total = cursor.fetchone()[0]
            
            # Выполненные
            cursor.execute('SELECT COUNT(*) FROM tasks WHERE completed = 1')
            completed = cursor.fetchone()[0]
            
            # Невыполненные
            pending = total - completed
            
            # По приоритетам
            cursor.execute('''
                SELECT priority, COUNT(*) 
                FROM tasks 
                GROUP BY priority
            ''')
            by_priority = {row[0]: row[1] for row in cursor.fetchall()}
            
            return {
                "total": total,
                "completed": completed,
                "pending": pending,
                "by_priority": by_priority
            }
    except sqlite3.Error as e:
        print(f"Ошибка при получении статистики: {e}")
        raise


# ============================================
# main.py - FastAPI приложение
# ============================================

from fastapi import FastAPI, HTTPException, Query
from typing import Optional

# Импорты из других файлов (в реальном проекте это отдельные файлы)
# from models import TaskCreate, TaskUpdate, TaskResponse
# from database import *

app = FastAPI(
    title="Task Management API",
    description="API для управления задачами",
    version="1.0.0"
)

# Инициализация базы данных при запуске
@app.on_event("startup")
async def startup_event():
    init_db()

# Часть 1: Базовые эндпоинты

@app.get("/")
async def root():
    """Приветственное сообщение"""
    return {"message": "Welcome to Task Management API", "version": "1.0"}

@app.get("/tasks", response_model=List[TaskResponse])
async def get_tasks(completed: Optional[bool] = Query(None)):
    """Получить все задачи с опциональным фильтром по статусу"""
    try:
        tasks = get_all_tasks(completed)
        return tasks
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/tasks/{task_id}", response_model=TaskResponse)
async def get_task(task_id: int):
    """Получить задачу по ID"""
    task = get_task_by_id(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return task

@app.post("/tasks", response_model=TaskResponse, status_code=201)
async def create_task(task: TaskCreate):
    """Создать новую задачу"""
    try:
        task_id = add_task(task.title, task.description, task.priority)
        created_task = get_task_by_id(task_id)
        return created_task
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Часть 2: Расширенные операции CRUD

@app.put("/tasks/{task_id}", response_model=TaskResponse)
async def update_task_full(task_id: int, task: TaskUpdate):
    """Полностью обновить задачу"""
    existing_task = get_task_by_id(task_id)
    if existing_task is None:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    
    try:
        success = update_task(
            task_id, 
            task.title, 
            task.description, 
            task.priority, 
            task.completed
        )
        if not success:
            raise HTTPException(status_code=500, detail="Не удалось обновить задачу")
        
        updated_task = get_task_by_id(task_id)
        return updated_task
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.patch("/tasks/{task_id}/complete", response_model=TaskResponse)
async def mark_task_complete(task_id: int):
    """Отметить задачу как выполненную"""
    existing_task = get_task_by_id(task_id)
    if existing_task is None:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    
    try:
        success = complete_task(task_id)
        if not success:
            raise HTTPException(status_code=500, detail="Не удалось завершить задачу")
        
        completed_task = get_task_by_id(task_id)
        return completed_task
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/tasks/{task_id}")
async def delete_task_endpoint(task_id: int):
    """Удалить задачу"""
    existing_task = get_task_by_id(task_id)
    if existing_task is None:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    
    try:
        success = delete_task(task_id)
        if not success:
            raise HTTPException(status_code=500, detail="Не удалось удалить задачу")
        
        return {"message": "Задача успешно удалена", "task_id": task_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/tasks/search/", response_model=List[TaskResponse])
async def search_tasks_endpoint(
    keyword: Optional[str] = Query(None),
    priority: Optional[str] = Query(None, pattern="^(low|medium|high)$")
):
    """Поиск задач по ключевому слову и приоритету"""
    try:
        tasks = search_tasks(keyword, priority)
        return tasks
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/tasks/stats/")
async def get_stats():
    """Получить статистику по задачам"""
    try:
        stats = get_statistics()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# README.md
# ============================================

README_CONTENT = """
# Task Management API

API для управления задачами (To-Do List) с использованием FastAPI и SQLite.

## Установка

```bash
pip install fastapi uvicorn pydantic
```

## Запуск

```bash
uvicorn main:app --reload
```

API будет доступно по адресу: http://127.0.0.1:8000

Документация Swagger UI: http://127.0.0.1:8000/docs

## Эндпоинты

### Базовые операции

#### GET / - Приветствие
```bash
curl http://127.0.0.1:8000/
```

#### GET /tasks - Получить все задачи
```bash
curl http://127.0.0.1:8000/tasks
curl "http://127.0.0.1:8000/tasks?completed=true"
```

#### GET /tasks/{task_id} - Получить задачу по ID
```bash
curl http://127.0.0.1:8000/tasks/1
```

#### POST /tasks - Создать задачу
```bash
curl -X POST http://127.0.0.1:8000/tasks \\
  -H "Content-Type: application/json" \\
  -d '{
    "title": "Изучить FastAPI",
    "description": "Пройти лабораторную работу",
    "priority": "high"
  }'
```

### CRUD операции

#### PUT /tasks/{task_id} - Полное обновление
```bash
curl -X PUT http://127.0.0.1:8000/tasks/1 \\
  -H "Content-Type: application/json" \\
  -d '{
    "title": "Изучить FastAPI - обновлено",
    "description": "Изучить документацию",
    "priority": "medium",
    "completed": false
  }'
```

#### PATCH /tasks/{task_id}/complete - Отметить выполненной
```bash
curl -X PATCH http://127.0.0.1:8000/tasks/1/complete
```

#### DELETE /tasks/{task_id} - Удалить задачу
```bash
curl -X DELETE http://127.0.0.1:8000/tasks/1
```

### Поиск и статистика

#### GET /tasks/search - Поиск задач
```bash
curl "http://127.0.0.1:8000/tasks/search/?keyword=FastAPI"
curl "http://127.0.0.1:8000/tasks/search/?priority=high"
```

#### GET /tasks/stats - Статистика
```bash
curl http://127.0.0.1:8000/tasks/stats/
```

## Примеры использования с Python

```python
import requests

BASE_URL = "http://127.0.0.1:8000"

# Создать задачу
response = requests.post(f"{BASE_URL}/tasks", json={
    "title": "Изучить FastAPI",
    "description": "Пройти лабораторную работу",
    "priority": "high"
})
print(response.json())

# Получить все задачи
response = requests.get(f"{BASE_URL}/tasks")
print(response.json())

# Отметить задачу как выполненную
response = requests.patch(f"{BASE_URL}/tasks/1/complete")
print(response.json())

# Получить статистику
response = requests.get(f"{BASE_URL}/tasks/stats/")
print(response.json())
```

## Структура проекта

```
lab6/
├── main.py          # FastAPI приложение
├── database.py      # Работа с SQLite
├── models.py        # Pydantic модели
├── tasks.db         # База данных (создаётся автоматически)
└── README.md        # Документация
```

## Модели данных

### TaskCreate
- title: str (1-100 символов)
- description: Optional[str]
- priority: str ("low", "medium", "high")

### TaskUpdate
- title: str (1-100 символов)
- description: Optional[str]
- priority: str ("low", "medium", "high")
- completed: bool

### TaskResponse
- id: int
- title: str
- description: Optional[str]
- priority: str
- completed: bool
- created_at: str
"""