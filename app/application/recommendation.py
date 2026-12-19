"""Application service that coordinates the repository and Fuzzy TOPSIS domain service."""

from app.domain.criteria import CRITERIA, WEIGHT_LABELS
from app.domain.fuzzy_topsis import FuzzyTOPSIS
from app.infrastructure.repository import ProfessionRepository


class RecommendationService:
    def __init__(self, repository: ProfessionRepository) -> None:
        self.repository = repository
        self.algorithm = FuzzyTOPSIS()

    def recommend(self, weights: dict[str, str]) -> dict:
        professions = self.repository.list_all()
        if not professions:
            raise RuntimeError("Каталог профессий пуст. Запустите загрузку начальных данных.")

        ranked = self.algorithm.rank(professions, weights)
        return {
            "winner": ranked[0],
            "rankings": ranked,
            "weights": weights,
            "weight_labels": WEIGHT_LABELS,
            "criteria": CRITERIA,
            "method": "Chen Fuzzy TOPSIS",
        }
