"""
Реализация нечёткого метода TOPSIS по методологии Чена
с использованием треугольных нечётких чисел.

Последовательность этапов соответствует книге
Papathanasiou и Ploskas (2018), глава 1, раздел 1.3.2,
формулы (1.19)-(1.35).

Числовые характеристики профессий представляются в виде
узких треугольных нечётких чисел для учёта небольшой
неопределённости измерений и моделирования.

Лингвистические веса критериев, задаваемые школьником,
используют точную семиуровневую шкалу из таблицы 1.12 книги.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from typing import Any, Mapping, Sequence

from app.domain.criteria import CRITERIA, FUZZY_WEIGHTS, Criterion


FuzzyNumber = tuple[float, float, float]

# 5% от наблюдаемого диапазона значений критерия с каждой стороны.
FUZZIFICATION_SPREAD = 0.05


@dataclass(frozen=True, slots=True)
class RankedAlternative:
    alternative: Any
    score: float
    distance_to_ideal: float
    distance_to_anti_ideal: float
    rank: int


def _get_value(alternative: Any, key: str) -> float:
    if isinstance(alternative, Mapping):
        value = alternative[key]
    else:
        value = getattr(alternative, key)

    return float(value)


def _normalize_benefit(
    number: FuzzyNumber,
    column: Sequence[FuzzyNumber]
) -> FuzzyNumber:
    # Формулы (1.24)-(1.26):
    # деление каждой компоненты на максимальную верхнюю границу
    # нечёткого значения критерия среди всех альтернатив.

    c_star = max(item[2] for item in column)

    if c_star <= 0:
        raise ValueError(
            "Критерий выгоды должен содержать положительные значения."
        )

    return tuple(
        component / c_star
        for component in number
    )  # type: ignore[return-value]


def _normalize_cost(
    number: FuzzyNumber,
    column: Sequence[FuzzyNumber]
) -> FuzzyNumber:
    # Формулы (1.25)-(1.27):
    # изменение порядка крайних компонент нечёткого числа
    # при нормализации критерия затрат.

    a_minus = min(item[0] for item in column)

    a, b, c = number

    if min(a, b, c) <= 0:
        raise ValueError(
            "Для критерия затрат значения должны быть положительными."
        )

    return (
        a_minus / c,
        a_minus / b,
        a_minus / a
    )


def vertex_distance(
    first: FuzzyNumber,
    second: FuzzyNumber
) -> float:
    """
    Расстояние между двумя треугольными нечёткими числами
    по методу вершин Чена, формула (1.17).
    """

    return sqrt(
        sum(
            (x - y) ** 2
            for x, y in zip(first, second)
        ) / 3.0
    )


class FuzzyTOPSIS:
    """
    Класс для ранжирования альтернатив по степени их близости
    к положительному нечёткому идеальному решению.
    """

    def __init__(
        self,
        criteria: Sequence[Criterion] = CRITERIA,
        fuzzification_spread: float = FUZZIFICATION_SPREAD,
    ) -> None:

        if not 0 <= fuzzification_spread < 0.5:
            raise ValueError(
                "fuzzification_spread должен быть в диапазоне [0; 0.5)."
            )

        self.criteria = tuple(criteria)
        self.fuzzification_spread = fuzzification_spread

    def rank(
        self,
        alternatives: Sequence[Any],
        linguistic_weights: Mapping[str, str],
    ) -> list[RankedAlternative]:

        if not alternatives:
            raise ValueError("Нет профессий для ранжирования.")

        missing = [
            c.key
            for c in self.criteria
            if c.key not in linguistic_weights
        ]

        if missing:
            raise ValueError(
                f"Не заданы веса критериев: {', '.join(missing)}"
            )

        # Преобразование лингвистических оценок весов
        # в треугольные нечёткие числа.

        fuzzy_weights: list[FuzzyNumber] = []

        for criterion in self.criteria:

            code = str(
                linguistic_weights[criterion.key]
            ).upper()

            if code not in FUZZY_WEIGHTS:
                raise ValueError(
                    f"Неизвестная лингвистическая оценка веса: {code}"
                )

            fuzzy_weights.append(FUZZY_WEIGHTS[code])

        # Шаги 1-3: формирование нечёткой матрицы решений
        # и получение лингвистических нечётких весов.

        crisp_columns = [
            [
                _get_value(alternative, criterion.key)
                for alternative in alternatives
            ]
            for criterion in self.criteria
        ]

        fuzzy_columns: list[list[FuzzyNumber]] = []

        for values in crisp_columns:

            spread = (
                max(values) - min(values)
            ) * self.fuzzification_spread

            if spread <= 0:

                fuzzy_columns.append([
                    (v, v, v)
                    for v in values
                ])

            else:

                fuzzy_columns.append([
                    (
                        v - spread,
                        v,
                        v + spread
                    )
                    for v in values
                ])

        # Шаг 4: нормализация нечёткой матрицы решений
        # с учётом критериев выгоды и критериев затрат.

        normalized_columns: list[list[FuzzyNumber]] = []

        for criterion, column in zip(
            self.criteria,
            fuzzy_columns
        ):

            normalize = (
                _normalize_benefit
                if criterion.direction == "benefit"
                else _normalize_cost
            )

            normalized_columns.append([
                normalize(number, column)
                for number in column
            ])

        # Шаг 5: формирование взвешенной нечёткой матрицы
        # путём покомпонентного умножения нормализованных
        # значений на нечёткие веса критериев.

        weighted: list[list[FuzzyNumber]] = []

        for alternative_index in range(len(alternatives)):

            row: list[FuzzyNumber] = []

            for criterion_index in range(len(self.criteria)):

                normalized = normalized_columns[
                    criterion_index
                ][alternative_index]

                weight = fuzzy_weights[criterion_index]

                row.append(
                    tuple(
                        x * y
                        for x, y in zip(normalized, weight)
                    )
                )  # type: ignore[arg-type]

            weighted.append(row)

        # Шаг 6: определение положительного и отрицательного
        # идеальных решений:
        # FPIS = (1, 1, 1), FNIS = (0, 0, 0).
        # Используется формула (1.32).

        positive_ideal: FuzzyNumber = (
            1.0, 1.0, 1.0
        )

        negative_ideal: FuzzyNumber = (
            0.0, 0.0, 0.0
        )

        # Шаги 7-8: вычисление суммарных расстояний
        # до положительного и отрицательного идеальных решений,
        # а также расчёт коэффициента относительной близости.

        positive_distances: list[float] = []
        negative_distances: list[float] = []

        for row in weighted:

            positive_distances.append(
                sum(
                    vertex_distance(value, positive_ideal)
                    for value in row
                )
            )

            negative_distances.append(
                sum(
                    vertex_distance(value, negative_ideal)
                    for value in row
                )
            )

        scores: list[float] = []

        for d_positive, d_negative in zip(
            positive_distances,
            negative_distances
        ):

            denominator = d_positive + d_negative

            scores.append(
                d_negative / denominator
                if denominator
                else 0.0
            )

        # Шаг 9: ранжирование альтернатив по убыванию
        # коэффициента близости. Чем ближе коэффициент к 1,
        # тем предпочтительнее соответствующая альтернатива.

        order = sorted(
            range(len(alternatives)),
            key=lambda idx: scores[idx],
            reverse=True
        )

        return [
            RankedAlternative(
                alternative=alternatives[idx],
                score=scores[idx],
                distance_to_ideal=positive_distances[idx],
                distance_to_anti_ideal=negative_distances[idx],
                rank=position,
            )
            for position, idx in enumerate(order, start=1)
        ]