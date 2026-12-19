"""Domain definitions for the seven profession-selection criteria."""

from dataclasses import dataclass
from typing import Literal

Direction = Literal["benefit", "cost"]


@dataclass(frozen=True, slots=True)
class Criterion:
    key: str
    label: str
    unit: str
    direction: Direction
    description: str


CRITERIA: tuple[Criterion, ...] = (
    Criterion(
        key="salary_k_rub",
        label="Потенциал заработной платы",
        unit="тыс. руб. в месяц",
        direction="benefit",
        description="Ориентировочная зарплата: чем выше, тем привлекательнее.",
    ),
    Criterion(
        key="demand_score",
        label="Востребованность на рынке труда",
        unit="баллы из 10",
        direction="benefit",
        description="Условная оценка спроса на специалистов по шкале 1–10.",
    ),
    Criterion(
        key="growth_score",
        label="Перспективы карьерного роста",
        unit="баллы из 10",
        direction="benefit",
        description="Возможности профессионального развития и роста.",
    ),
    Criterion(
        key="creativity_score",
        label="Творческая составляющая",
        unit="баллы из 10",
        direction="benefit",
        description="Насколько работа предполагает создание новых идей и решений.",
    ),
    Criterion(
        key="remote_score",
        label="Возможность удалённой работы",
        unit="баллы из 10",
        direction="benefit",
        description="Насколько часто задачи профессии можно выполнять дистанционно.",
    ),
    Criterion(
        key="work_life_score",
        label="Баланс работы и личной жизни",
        unit="баллы из 10",
        direction="benefit",
        description="Условная оценка возможности поддерживать устойчивый график.",
    ),
    Criterion(
        key="education_years",
        label="Продолжительность подготовки",
        unit="лет обучения",
        direction="cost",
        description="Срок получения базовой квалификации: чем меньше, тем лучше.",
    ),
)

CRITERION_BY_KEY = {criterion.key: criterion for criterion in CRITERIA}

# Linguistic importance weights from Table 1.12 in Papathanasiou & Ploskas.
# Each value is a positive triangular fuzzy number (l, m, u).
FUZZY_WEIGHTS: dict[str, tuple[float, float, float]] = {
    "VL": (0.0, 0.0, 0.1),
    "L": (0.0, 0.1, 0.3),
    "ML": (0.1, 0.3, 0.5),
    "M": (0.3, 0.5, 0.7),
    "MH": (0.5, 0.7, 0.9),
    "H": (0.7, 0.9, 1.0),
    "VH": (0.9, 1.0, 1.0),
}

WEIGHT_LABELS: dict[str, str] = {
    "VL": "Очень низкая",
    "L": "Низкая",
    "ML": "Ниже средней",
    "M": "Средняя",
    "MH": "Выше средней",
    "H": "Высокая",
    "VH": "Очень высокая",
}
