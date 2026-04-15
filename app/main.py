from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from app.db import init_db
from app.services import (
    ALLOWED_CATEGORIES,
    ALLOWED_PRIORITIES,
    ALLOWED_STATUSES,
    change_status,
    create_requirement,
    delete_requirement,
    get_requirement,
    list_requirements,
    update_requirement,
    validate_requirement,
)

BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / 'app' / 'templates'))


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title='Лабораторная работа №5 - Требования к программному продукту',
    description='Веб-приложение для учета требований к программному продукту.',
    version='1.0.0',
    lifespan=lifespan,
)
app.mount('/static', StaticFiles(directory=str(BASE_DIR / 'app' / 'static')), name='static')


class RequirementIn(BaseModel):
    title: str
    description: str
    category: str
    priority: str
    status: str
    author: str
    planned_release: str = ''


@app.get('/')
def root() -> RedirectResponse:
    return RedirectResponse(url='/requirements', status_code=302)


@app.get('/requirements')
def requirements_page(request: Request, q: str = '', status: str = '', priority: str = ''):
    items = list_requirements(search=q, status=status, priority=priority)
    return templates.TemplateResponse(
        request,
        'list.html',
        {
            'items': items,
            'q': q,
            'status': status,
            'priority': priority,
            'statuses': sorted(ALLOWED_STATUSES),
            'priorities': sorted(ALLOWED_PRIORITIES),
        },
    )


@app.get('/requirements/new')
def new_requirement_form(request: Request):
    return templates.TemplateResponse(
        request,
        'form.html',
        {
            'item': None,
            'error': '',
            'categories': sorted(ALLOWED_CATEGORIES),
            'priorities': sorted(ALLOWED_PRIORITIES),
            'statuses': sorted(ALLOWED_STATUSES),
        },
    )


@app.post('/requirements/new')
def create_requirement_form(
    request: Request,
    title: str = Form(...),
    description: str = Form(...),
    category: str = Form(...),
    priority: str = Form(...),
    status: str = Form(...),
    author: str = Form(...),
    planned_release: str = Form(''),
):
    data = {
        'title': title,
        'description': description,
        'category': category,
        'priority': priority,
        'status': status,
        'author': author,
        'planned_release': planned_release,
    }
    is_valid, error = validate_requirement(data)
    if not is_valid:
        return templates.TemplateResponse(
            request,
            'form.html',
            {
                'item': data,
                'error': error,
                'categories': sorted(ALLOWED_CATEGORIES),
                'priorities': sorted(ALLOWED_PRIORITIES),
                'statuses': sorted(ALLOWED_STATUSES),
            },
            status_code=400,
        )

    create_requirement(data)
    return RedirectResponse('/requirements', status_code=303)


@app.get('/requirements/{requirement_id}')
def view_requirement(request: Request, requirement_id: int):
    item = get_requirement(requirement_id)
    if not item:
        raise HTTPException(status_code=404, detail='Требование не найдено')
    return templates.TemplateResponse(request, 'detail.html', {'item': item})


@app.get('/requirements/{requirement_id}/edit')
def edit_requirement_form(request: Request, requirement_id: int):
    item = get_requirement(requirement_id)
    if not item:
        raise HTTPException(status_code=404, detail='Требование не найдено')
    return templates.TemplateResponse(
        request,
        'form.html',
        {
            'item': item,
            'error': '',
            'categories': sorted(ALLOWED_CATEGORIES),
            'priorities': sorted(ALLOWED_PRIORITIES),
            'statuses': sorted(ALLOWED_STATUSES),
        },
    )


@app.post('/requirements/{requirement_id}/edit')
def edit_requirement_submit(
    request: Request,
    requirement_id: int,
    title: str = Form(...),
    description: str = Form(...),
    category: str = Form(...),
    priority: str = Form(...),
    status: str = Form(...),
    author: str = Form(...),
    planned_release: str = Form(''),
):
    item = get_requirement(requirement_id)
    if not item:
        raise HTTPException(status_code=404, detail='Требование не найдено')

    data = {
        'title': title,
        'description': description,
        'category': category,
        'priority': priority,
        'status': status,
        'author': author,
        'planned_release': planned_release,
    }
    is_valid, error = validate_requirement(data)
    if not is_valid:
        data['id'] = requirement_id
        return templates.TemplateResponse(
            request,
            'form.html',
            {
                'item': data,
                'error': error,
                'categories': sorted(ALLOWED_CATEGORIES),
                'priorities': sorted(ALLOWED_PRIORITIES),
                'statuses': sorted(ALLOWED_STATUSES),
            },
            status_code=400,
        )

    update_requirement(requirement_id, data)
    return RedirectResponse(f'/requirements/{requirement_id}', status_code=303)


@app.post('/requirements/{requirement_id}/delete')
def delete_requirement_submit(requirement_id: int):
    item = get_requirement(requirement_id)
    if not item:
        raise HTTPException(status_code=404, detail='Требование не найдено')
    delete_requirement(requirement_id)
    return RedirectResponse('/requirements', status_code=303)


@app.post('/requirements/{requirement_id}/status')
def change_requirement_status(requirement_id: int, new_status: str = Form(...)):
    item = get_requirement(requirement_id)
    if not item:
        raise HTTPException(status_code=404, detail='Требование не найдено')
    if new_status not in ALLOWED_STATUSES:
        raise HTTPException(status_code=400, detail='Недопустимый статус')
    change_status(requirement_id, new_status)
    return RedirectResponse(f'/requirements/{requirement_id}', status_code=303)


@app.get('/api/requirements')
def api_list_requirements(q: str = '', status: str = '', priority: str = ''):
    return list_requirements(search=q, status=status, priority=priority)


@app.get('/api/requirements/{requirement_id}')
def api_get_requirement(requirement_id: int):
    item = get_requirement(requirement_id)
    if not item:
        raise HTTPException(status_code=404, detail='Требование не найдено')
    return item


@app.post('/api/requirements', status_code=201)
def api_create_requirement(payload: RequirementIn):
    data = payload.model_dump()
    is_valid, error = validate_requirement(data)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error)
    new_id = create_requirement(data)
    return get_requirement(new_id)


@app.put('/api/requirements/{requirement_id}')
def api_update_requirement(requirement_id: int, payload: RequirementIn):
    item = get_requirement(requirement_id)
    if not item:
        raise HTTPException(status_code=404, detail='Требование не найдено')
    data = payload.model_dump()
    is_valid, error = validate_requirement(data)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error)
    update_requirement(requirement_id, data)
    return get_requirement(requirement_id)


@app.delete('/api/requirements/{requirement_id}')
def api_delete_requirement(requirement_id: int):
    item = get_requirement(requirement_id)
    if not item:
        raise HTTPException(status_code=404, detail='Требование не найдено')
    delete_requirement(requirement_id)
    return {'message': 'Требование удалено'}
