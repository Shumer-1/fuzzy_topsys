"""Domain event raised after a recommendation ranking has been calculated."""

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True, slots=True)
class RecommendationCalculated:
    winner_id: int
    winner_name: str
    alternatives_count: int
    weights: dict[str, str]
    occurred_at: datetime

    @classmethod
    def create(
        cls,
        winner_id: int,
        winner_name: str,
        alternatives_count: int,
        weights: dict[str, str],
    ) -> "RecommendationCalculated":
        return cls(
            winner_id=winner_id,
            winner_name=winner_name,
            alternatives_count=alternatives_count,
            weights=dict(weights),
            occurred_at=datetime.now(timezone.utc),
        )
