"""Small in-process event bus to keep application actions decoupled."""

import logging
from collections import defaultdict
from collections.abc import Callable
from typing import Any

logger = logging.getLogger("career_choice.events")


class EventBus:
    def __init__(self) -> None:
        self._handlers: dict[type, list[Callable[[Any], None]]] = defaultdict(list)

    def subscribe(self, event_type: type, handler: Callable[[Any], None]) -> None:
        self._handlers[event_type].append(handler)

    def publish(self, event: Any) -> None:
        for handler in self._handlers[type(event)]:
            handler(event)


def log_recommendation_event(event: Any) -> None:
    logger.info(
        "RecommendationCalculated winner_id=%s winner=%r alternatives=%s weights=%s",
        event.winner_id,
        event.winner_name,
        event.alternatives_count,
        event.weights,
    )
