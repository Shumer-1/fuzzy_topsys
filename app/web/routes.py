"""HTTP routes: roles, admin CRUD and Fuzzy TOPSIS."""

import math
import re

from pathlib import Path
from urllib.parse import urlsplit

from fastapi import (
    APIRouter,
    Depends,
    Form,
    HTTPException,
    Request
)

from fastapi.responses import (
    HTMLResponse,
    RedirectResponse
)

from fastapi.templating import Jinja2Templates

from pydantic import BaseModel, Field

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.application.event_bus import EventBus
from app.application.recommendation import RecommendationService

from app.domain.criteria import (
    CRITERIA,
    FUZZY_WEIGHTS,
    WEIGHT_LABELS
)

from app.domain.events import RecommendationCalculated

from app.infrastructure.database import get_db
from app.infrastructure.models import Profession
from app.infrastructure.repository import ProfessionRepository


TEMPLATE_DIR = (
    Path(__file__).resolve().parents[1]
    / "templates"
)

templates = Jinja2Templates(
    directory=str(TEMPLATE_DIR)
)

router = APIRouter()

event_bus = EventBus()


# Доступные роли.
ROLES = {
    "user": "Пользователь",
    "admin": "Администратор",
}


# Допустимый формат технического идентификатора.
SLUG_PATTERN = re.compile(
    r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
)


# --------------------------------------------------
# Вспомогательные функции авторизации
# --------------------------------------------------

def _safe_next_path(
    value: str | None,
    default: str = "/"
) -> str:

    """Запрещаем внешние перенаправления."""

    if (
        not value
        or not value.startswith("/")
        or value.startswith("//")
        or "\\" in value
    ):
        return default

    parsed = urlsplit(value)

    if parsed.scheme or parsed.netloc:
        return default

    return value


def _current_role(
    request: Request
) -> str | None:

    """Получение текущей роли из сессии."""

    role = request.session.get("role")

    return role if role in ROLES else None


def _require_admin(
    request: Request
) -> None:

    """
    Проверка административных прав.

    Проверка выполняется на сервере,
    а не только через скрытие кнопок HTML.
    """

    role = _current_role(request)

    if role is None:
        raise HTTPException(
            status_code=401,
            detail="Сначала выберите роль на странице входа."
        )

    if role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Эта операция доступна только администратору."
        )


def require_authenticated_role(
    request: Request
) -> str:

    """Проверка наличия выбранной роли."""

    role = _current_role(request)

    if role is None:
        raise HTTPException(
            status_code=401,
            detail="Сначала выберите роль на странице входа."
        )

    return role


# --------------------------------------------------
# Pydantic-модель API
# --------------------------------------------------

class RecommendationRequest(BaseModel):

    weights: dict[str, str] = Field(
        description=(
            "Лингвистическая важность "
            "каждого из семи критериев"
        )
    )


# --------------------------------------------------
# Формирование контекста критериев
# --------------------------------------------------

def _criteria_context() -> list[dict[str, str]]:

    return [
        {
            "key": criterion.key,
            "label": criterion.label,
            "unit": criterion.unit,
            "direction": criterion.direction,
            "description": criterion.description,
        }
        for criterion in CRITERIA
    ]


# --------------------------------------------------
# Публикация события расчёта
# --------------------------------------------------

def _publish_event(
    result: dict,
    weights: dict[str, str]
) -> None:

    winner = result["winner"].alternative

    event_bus.publish(
        RecommendationCalculated.create(
            winner_id=winner.id,
            winner_name=winner.name,
            alternatives_count=len(result["rankings"]),
            weights=weights,
        )
    )


# --------------------------------------------------
# Контекст формы добавления профессии
# --------------------------------------------------

def _profession_form_context(
    request: Request,
    error: str | None = None
) -> dict:

    return {
        "request": request,
        "error": error,
    }


# ==================================================
# ВХОД И ВЫХОД
# ==================================================

@router.get(
    "/login",
    response_class=HTMLResponse,
    name="login_form"
)
def login_form(
    request: Request,
    next: str = "/"
):

    # По умолчанию выбирается пользователь.
    selected_role = (
        _current_role(request) or "user"
    )

    return templates.TemplateResponse(
        request,
        "login.html",
        {
            "request": request,
            "next_url": _safe_next_path(next),
            "error": None,
            "selected_role": selected_role,
            "roles": ROLES,
        },
    )


@router.post(
    "/login",
    response_class=HTMLResponse,
    name="login"
)
def login(
    request: Request,
    role: str = Form("user"),
    next: str = Form("/")
):

    safe_next = _safe_next_path(next)

    # Проверяем выбранную роль.
    if role not in ROLES:

        return templates.TemplateResponse(
            request,
            "login.html",
            {
                "request": request,
                "next_url": safe_next,
                "error": "Выберите одну из доступных ролей.",
                "selected_role": "user",
                "roles": ROLES,
            },
            status_code=400,
        )

    # Очищаем старую сессию.
    request.session.clear()

    # Сохраняем новую роль.
    request.session["role"] = role

    return RedirectResponse(
        url=safe_next,
        status_code=303
    )


@router.post(
    "/logout",
    name="logout"
)
def logout(request: Request):

    # Полностью очищаем сессию.
    request.session.clear()

    return RedirectResponse(
        url="/login",
        status_code=303
    )


# ==================================================
# ГЛАВНАЯ СТРАНИЦА
# ==================================================

@router.get(
    "/",
    response_class=HTMLResponse,
    name="home"
)
def home(
    request: Request,
    db: Session = Depends(get_db)
):

    professions = ProfessionRepository(db).list_all()

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "request": request,
            "profession_count": len(professions),
            "criterion_count": len(CRITERIA),
            "criteria": _criteria_context(),
        },
    )


# ==================================================
# КАТАЛОГ ПРОФЕССИЙ
# ==================================================

@router.get(
    "/professions",
    response_class=HTMLResponse,
    name="professions"
)
def professions_page(
    request: Request,
    db: Session = Depends(get_db)
):

    professions = ProfessionRepository(db).list_all()

    return templates.TemplateResponse(
        request,
        "professions.html",
        {
            "request": request,
            "professions": professions,
            "criteria": CRITERIA,

            # Проверяем, администратор ли вошёл.
            "is_admin": (
                _current_role(request) == "admin"
            ),

            "created": (
                request.query_params.get("created") == "1"
            ),

            "deleted": (
                request.query_params.get("deleted") == "1"
            ),
        },
    )


# ==================================================
# ФОРМА ПОДБОРА ПРОФЕССИИ
# ==================================================

@router.get(
    "/recommend",
    response_class=HTMLResponse,
    name="recommend_form"
)
def recommend_form(request: Request):

    return templates.TemplateResponse(
        request,
        "recommend.html",
        {
            "request": request,
            "criteria": _criteria_context(),
            "fuzzy_weights": FUZZY_WEIGHTS,
            "weight_labels": WEIGHT_LABELS,

            # По умолчанию все критерии имеют
            # среднюю важность.
            "selected_weights": {
                criterion.key: "M"
                for criterion in CRITERIA
            },
        },
    )


# ==================================================
# РАСЧЁТ FUZZY TOPSIS
# ==================================================

@router.post(
    "/recommend",
    response_class=HTMLResponse,
    name="recommend"
)
def recommend(
    request: Request,
    db: Session = Depends(get_db),

    salary_k_rub: str = Form("M"),
    demand_score: str = Form("M"),
    growth_score: str = Form("M"),
    creativity_score: str = Form("M"),
    remote_score: str = Form("M"),
    work_life_score: str = Form("M"),
    education_years: str = Form("M"),
):

    weights = {
        "salary_k_rub": salary_k_rub,
        "demand_score": demand_score,
        "growth_score": growth_score,
        "creativity_score": creativity_score,
        "remote_score": remote_score,
        "work_life_score": work_life_score,
        "education_years": education_years,
    }

    try:

        result = RecommendationService(
            ProfessionRepository(db)
        ).recommend(weights)

    except (ValueError, RuntimeError) as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

    _publish_event(result, weights)

    return templates.TemplateResponse(
        request,
        "results.html",
        {
            "request": request,
            "result": result,
            "criteria": _criteria_context(),
            "weight_labels": WEIGHT_LABELS,
        },
    )


# ==================================================
# АДМИНИСТРАТОР: ДОБАВЛЕНИЕ ПРОФЕССИИ
# ==================================================

@router.get(
    "/admin/professions/new",
    response_class=HTMLResponse,
    name="admin_profession_form"
)
def admin_profession_form(
    request: Request
):

    _require_admin(request)

    return templates.TemplateResponse(
        request,
        "profession_form.html",
        _profession_form_context(request),
    )


@router.post(
    "/admin/professions",
    response_class=HTMLResponse,
    name="admin_profession_create"
)
def admin_profession_create(

    request: Request,

    db: Session = Depends(get_db),

    # Основные характеристики.
    slug: str = Form(...),
    name: str = Form(...),
    category: str = Form(...),
    description: str = Form(...),
    example_tasks: str = Form(...),
    education_path: str = Form(...),

    # Семь критериев.
    salary_k_rub: float = Form(...),
    demand_score: float = Form(...),
    growth_score: float = Form(...),
    creativity_score: float = Form(...),
    remote_score: float = Form(...),
    work_life_score: float = Form(...),
    education_years: float = Form(...),

    data_note: str = Form(
        "Добавлено администратором через веб-интерфейс."
    ),
):

    # Только администратор может создавать альтернативы.
    _require_admin(request)

    # Очистка строковых значений.
    slug = slug.strip().lower()
    name = name.strip()
    category = category.strip()
    description = description.strip()
    example_tasks = example_tasks.strip()
    education_path = education_path.strip()

    data_note = (
        data_note.strip()
        or "Добавлено администратором через веб-интерфейс."
    )

    # Проверка технического идентификатора.
    if not SLUG_PATTERN.fullmatch(slug):

        error = (
            "Идентификатор должен содержать только "
            "латинские буквы в нижнем регистре, "
            "цифры и дефисы."
        )

        return templates.TemplateResponse(
            request,
            "profession_form.html",
            _profession_form_context(request, error),
            status_code=400
        )

    # Проверка основных текстовых параметров.
    if not all([
        name,
        category,
        description,
        example_tasks,
        education_path
    ]):

        error = (
            "Заполните название, категорию, описание, "
            "задачи и образовательный путь."
        )

        return templates.TemplateResponse(
            request,
            "profession_form.html",
            _profession_form_context(request, error),
            status_code=400
        )

    # Проверка числовых значений.
    numeric_values = {
        "зарплата": salary_k_rub,
        "востребованность": demand_score,
        "карьерный рост": growth_score,
        "творчество": creativity_score,
        "удалённая работа": remote_score,
        "баланс работы и жизни": work_life_score,
        "продолжительность обучения": education_years,
    }

    if not all(
        math.isfinite(value)
        for value in numeric_values.values()
    ):

        error = "Числовые параметры должны быть конечными числами."

        return templates.TemplateResponse(
            request,
            "profession_form.html",
            _profession_form_context(request, error),
            status_code=400
        )

    # Зарплата и срок обучения должны быть положительными.
    if salary_k_rub <= 0 or education_years <= 0:

        error = (
            "Зарплата и продолжительность обучения "
            "должны быть больше нуля."
        )

        return templates.TemplateResponse(
            request,
            "profession_form.html",
            _profession_form_context(request, error),
            status_code=400
        )

    # Пять оценочных критериев имеют диапазон 1–10.
    scores = [
        demand_score,
        growth_score,
        creativity_score,
        remote_score,
        work_life_score
    ]

    if any(
        value < 1 or value > 10
        for value in scores
    ):

        error = (
            "Пять оценок по шкале должны находиться "
            "в диапазоне от 1 до 10."
        )

        return templates.TemplateResponse(
            request,
            "profession_form.html",
            _profession_form_context(request, error),
            status_code=400
        )

    # Создаём ORM-объект профессии.
    profession = Profession(

        slug=slug,
        name=name,
        category=category,

        description=description,
        example_tasks=example_tasks,
        education_path=education_path,

        salary_k_rub=salary_k_rub,
        demand_score=demand_score,
        growth_score=growth_score,
        creativity_score=creativity_score,
        remote_score=remote_score,
        work_life_score=work_life_score,
        education_years=education_years,

        data_note=data_note,
    )

    # Сохраняем новую профессию в PostgreSQL.
    try:

        ProfessionRepository(db).add(profession)

    except IntegrityError:

        db.rollback()

        error = (
            "Профессия с таким техническим "
            "идентификатором уже существует. "
            "Выберите другой slug."
        )

        return templates.TemplateResponse(
            request,
            "profession_form.html",
            _profession_form_context(request, error),
            status_code=409
        )

    # Возвращаемся в каталог.
    return RedirectResponse(
        url="/professions?created=1",
        status_code=303
    )


# ==================================================
# АДМИНИСТРАТОР: УДАЛЕНИЕ ПРОФЕССИИ
# ==================================================

@router.post(
    "/admin/professions/{profession_id}/delete",
    name="admin_profession_delete"
)
def admin_profession_delete(

    profession_id: int,

    request: Request,

    db: Session = Depends(get_db)
):

    # Проверяем роль.
    _require_admin(request)

    # Удаляем запись непосредственно из БД.
    deleted = ProfessionRepository(db).delete_by_id(
        profession_id
    )

    if not deleted:

        raise HTTPException(
            status_code=404,
            detail="Профессия не найдена."
        )

    return RedirectResponse(
        url="/professions?deleted=1",
        status_code=303
    )


# ==================================================
# API: ПОЛУЧЕНИЕ ПРОФЕССИЙ
# ==================================================

@router.get("/api/professions")
def api_professions(
    db: Session = Depends(get_db),
    _role: str = Depends(require_authenticated_role)
):

    professions = ProfessionRepository(db).list_all()

    return [
        {
            "id": p.id,
            "slug": p.slug,
            "name": p.name,
            "category": p.category,
            "description": p.description,

            "salary_k_rub": p.salary_k_rub,
            "demand_score": p.demand_score,
            "growth_score": p.growth_score,
            "creativity_score": p.creativity_score,
            "remote_score": p.remote_score,
            "work_life_score": p.work_life_score,
            "education_years": p.education_years,
        }
        for p in professions
    ]


# ==================================================
# API: РАСЧЁТ РЕКОМЕНДАЦИЙ
# ==================================================

@router.post("/api/recommendations")
def api_recommendations(

    payload: RecommendationRequest,

    db: Session = Depends(get_db),

    _role: str = Depends(require_authenticated_role)
):

    expected = {
        criterion.key
        for criterion in CRITERIA
    }

    if set(payload.weights) != expected:

        raise HTTPException(
            status_code=422,
            detail={
                "expected_criteria": sorted(expected),
                "received_criteria": sorted(payload.weights)
            }
        )

    try:

        result = RecommendationService(
            ProfessionRepository(db)
        ).recommend(payload.weights)

    except (ValueError, RuntimeError) as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

    _publish_event(
        result,
        payload.weights
    )

    return {

        "method": result["method"],

        "winner": {
            "id": result["winner"].alternative.id,
            "name": result["winner"].alternative.name,
            "score": round(
                result["winner"].score,
                6
            ),
        },

        "ranking": [
            {
                "rank": item.rank,
                "id": item.alternative.id,
                "name": item.alternative.name,
                "score": round(item.score, 6),
                "distance_to_ideal": round(
                    item.distance_to_ideal,
                    6
                ),
                "distance_to_anti_ideal": round(
                    item.distance_to_anti_ideal,
                    6
                ),
            }
            for item in result["rankings"]
        ],
    }