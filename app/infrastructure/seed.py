"""Load the initial profession catalogue from data/professions.json."""

import argparse
import json
from pathlib import Path

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.infrastructure.database import Base, SessionLocal, engine
from app.infrastructure.models import Profession

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "professions.json"


def seed_database(session: Session, reset: bool = False) -> int:
    if reset:
        session.execute(delete(Profession))
        session.commit()
    current_count = session.scalar(select(func.count()).select_from(Profession)) or 0
    if current_count > 0:
        return 0

    records = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    for item in records:
        session.add(Profession(**item))
    session.commit()
    return len(records)


def main() -> None:
    parser = argparse.ArgumentParser(description="Загрузка демонстрационного каталога профессий в PostgreSQL")
    parser.add_argument("--reset", action="store_true", help="Удалить существующие записи и загрузить каталог заново")
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        inserted = seed_database(session, reset=args.reset)
        if inserted:
            print(f"Добавлено профессий: {inserted}")
        else:
            print("Каталог уже заполнен; изменений нет.")


if __name__ == "__main__":
    main()
