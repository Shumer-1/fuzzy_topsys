from types import SimpleNamespace

import pytest

from app.domain.criteria import CRITERIA
from app.domain.fuzzy_topsis import FuzzyTOPSIS, vertex_distance


def make_alternative(name: str, salary: float, education_years: float):
    return SimpleNamespace(
        name=name,
        salary_k_rub=salary,
        demand_score=7.0,
        growth_score=7.0,
        creativity_score=7.0,
        remote_score=7.0,
        work_life_score=7.0,
        education_years=education_years,
    )


def make_weights(salary="M", education="M"):
    weights = {criterion.key: "VL" for criterion in CRITERIA}
    weights["salary_k_rub"] = salary
    weights["education_years"] = education
    return weights


def test_cost_criterion_prefers_shorter_education():
    alternatives = [
        make_alternative("Долгая подготовка", salary=100, education_years=6),
        make_alternative("Короткая подготовка", salary=100, education_years=4),
    ]
    ranked = FuzzyTOPSIS().rank(alternatives, make_weights(salary="VL", education="VH"))
    assert ranked[0].alternative.name == "Короткая подготовка"


def test_benefit_criterion_prefers_higher_salary():
    alternatives = [
        make_alternative("Ниже зарплата", salary=90, education_years=4),
        make_alternative("Выше зарплата", salary=180, education_years=4),
    ]
    ranked = FuzzyTOPSIS().rank(alternatives, make_weights(salary="VH", education="VL"))
    assert ranked[0].alternative.name == "Выше зарплата"


def test_closeness_is_between_zero_and_one_and_sorted():
    alternatives = [
        make_alternative("A", salary=90, education_years=6),
        make_alternative("B", salary=180, education_years=4),
        make_alternative("C", salary=130, education_years=5),
    ]
    ranked = FuzzyTOPSIS().rank(alternatives, {criterion.key: "M" for criterion in CRITERIA})
    assert [item.rank for item in ranked] == [1, 2, 3]
    assert all(0 <= item.score <= 1 for item in ranked)
    assert [item.score for item in ranked] == sorted((item.score for item in ranked), reverse=True)


def test_invalid_linguistic_weight_fails_clearly():
    alternative = make_alternative("A", salary=100, education_years=4)
    with pytest.raises(ValueError, match="Неизвестная лингвистическая оценка веса"):
        FuzzyTOPSIS().rank([alternative], make_weights(salary="MAX"))


def test_vertex_distance_of_identical_triangles_is_zero():
    number = (0.2, 0.5, 0.9)
    assert vertex_distance(number, number) == 0
