from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / 'requirements.db'


SCHEMA_SQL = '''
CREATE TABLE IF NOT EXISTS requirements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL,
    priority TEXT NOT NULL,
    status TEXT NOT NULL,
    author TEXT NOT NULL,
    planned_release TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
'''


SEED_DATA = [
    {
        'title': 'Авторизация по логину и паролю',
        'description': 'Пользователь должен иметь возможность войти в систему по логину и паролю.',
        'category': 'Функциональное',
        'priority': 'Высокий',
        'status': 'Новое',
        'author': 'Аналитик',
        'planned_release': 'Версия 1.0',
    },
    {
        'title': 'Поиск требований по ключевым словам',
        'description': 'Система должна предоставлять поиск требований по названию и описанию.',
        'category': 'Функциональное',
        'priority': 'Средний',
        'status': 'В работе',
        'author': 'Разработчик',
        'planned_release': 'Версия 1.1',
    },
    {
        'title': 'Время ответа интерфейса не более 2 секунд',
        'description': 'При стандартной нагрузке время открытия списка требований не должно превышать 2 секунд.',
        'category': 'Нефункциональное',
        'priority': 'Высокий',
        'status': 'Согласовано',
        'author': 'Тестировщик',
        'planned_release': 'Версия 1.0',
    },
]


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn



def init_db() -> None:
    with closing(get_connection()) as conn:
        conn.executescript(SCHEMA_SQL)
        count = conn.execute('SELECT COUNT(*) FROM requirements').fetchone()[0]
        if count == 0:
            conn.executemany(
                '''
                INSERT INTO requirements (
                    title, description, category, priority, status,
                    author, planned_release, created_at, updated_at
                ) VALUES (
                    :title, :description, :category, :priority, :status,
                    :author, :planned_release, datetime('now', 'localtime'), datetime('now', 'localtime')
                )
                ''',
                SEED_DATA,
            )
        conn.commit()



def fetch_all(query: str, params: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
    with closing(get_connection()) as conn:
        return conn.execute(query, params).fetchall()



def fetch_one(query: str, params: tuple[Any, ...] = ()) -> sqlite3.Row | None:
    with closing(get_connection()) as conn:
        return conn.execute(query, params).fetchone()



def execute(query: str, params: tuple[Any, ...] = ()) -> int:
    with closing(get_connection()) as conn:
        cursor = conn.execute(query, params)
        conn.commit()
        return cursor.lastrowid
