from __future__ import annotations

from typing import Any

from app.db import execute, fetch_all, fetch_one

ALLOWED_PRIORITIES = {'Низкий', 'Средний', 'Высокий', 'Критический'}
ALLOWED_STATUSES = {'Новое', 'В работе', 'Согласовано', 'Выполнено', 'Отклонено'}
ALLOWED_CATEGORIES = {'Функциональное', 'Нефункциональное', 'Бизнес-требование'}



def normalize_value(value: str) -> str:
    return ' '.join(value.strip().split())



def validate_requirement(data: dict[str, Any]) -> tuple[bool, str]:
    required_fields = ['title', 'description', 'category', 'priority', 'status', 'author']
    for field in required_fields:
        if not str(data.get(field, '')).strip():
            return False, f'Поле "{field}" не должно быть пустым.'

    if data['priority'] not in ALLOWED_PRIORITIES:
        return False, 'Недопустимый приоритет.'
    if data['status'] not in ALLOWED_STATUSES:
        return False, 'Недопустимый статус.'
    if data['category'] not in ALLOWED_CATEGORIES:
        return False, 'Недопустимая категория.'

    return True, ''



def list_requirements(search: str = '', status: str = '', priority: str = '') -> list[dict[str, Any]]:
    sql = 'SELECT * FROM requirements WHERE 1=1'
    params: list[Any] = []

    if search:
        sql += ' AND (title LIKE ? OR description LIKE ? OR author LIKE ?)'
        pattern = f'%{search}%'
        params.extend([pattern, pattern, pattern])
    if status:
        sql += ' AND status = ?'
        params.append(status)
    if priority:
        sql += ' AND priority = ?'
        params.append(priority)

    sql += ' ORDER BY id DESC'
    rows = fetch_all(sql, tuple(params))
    return [dict(row) for row in rows]



def get_requirement(requirement_id: int) -> dict[str, Any] | None:
    row = fetch_one('SELECT * FROM requirements WHERE id = ?', (requirement_id,))
    return dict(row) if row else None



def create_requirement(data: dict[str, Any]) -> int:
    return execute(
        '''
        INSERT INTO requirements (
            title, description, category, priority, status,
            author, planned_release, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now', 'localtime'), datetime('now', 'localtime'))
        ''',
        (
            normalize_value(data['title']),
            normalize_value(data['description']),
            data['category'],
            data['priority'],
            data['status'],
            normalize_value(data['author']),
            normalize_value(data.get('planned_release', '')),
        ),
    )



def update_requirement(requirement_id: int, data: dict[str, Any]) -> None:
    execute(
        '''
        UPDATE requirements
        SET title = ?,
            description = ?,
            category = ?,
            priority = ?,
            status = ?,
            author = ?,
            planned_release = ?,
            updated_at = datetime('now', 'localtime')
        WHERE id = ?
        ''',
        (
            normalize_value(data['title']),
            normalize_value(data['description']),
            data['category'],
            data['priority'],
            data['status'],
            normalize_value(data['author']),
            normalize_value(data.get('planned_release', '')),
            requirement_id,
        ),
    )



def delete_requirement(requirement_id: int) -> None:
    execute('DELETE FROM requirements WHERE id = ?', (requirement_id,))



def change_status(requirement_id: int, new_status: str) -> None:
    execute(
        '''
        UPDATE requirements
        SET status = ?, updated_at = datetime('now', 'localtime')
        WHERE id = ?
        ''',
        (new_status, requirement_id),
    )
