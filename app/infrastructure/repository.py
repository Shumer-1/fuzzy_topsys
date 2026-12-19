"""Repository for reading and managing professions."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.infrastructure.models import Profession


class ProfessionRepository:

    def __init__(
        self,
        session: Session
    ) -> None:

        self.session = session

    def list_all(self) -> list[Profession]:

        statement = (
            select(Profession)
            .order_by(Profession.name)
        )

        return list(
            self.session.scalars(statement).all()
        )

    def count(self) -> int:

        return len(self.list_all())

    def get_by_id(
        self,
        profession_id: int
    ) -> Profession | None:

        return self.session.get(
            Profession,
            profession_id
        )

    def add(
        self,
        profession: Profession
    ) -> Profession:

        """
        Добавление новой профессии в PostgreSQL.
        """

        self.session.add(profession)

        self.session.commit()

        self.session.refresh(profession)

        return profession

    def delete_by_id(
        self,
        profession_id: int
    ) -> bool:

        """
        Физическое удаление профессии из PostgreSQL.
        """

        profession = self.get_by_id(
            profession_id
        )

        if profession is None:
            return False

        self.session.delete(profession)

        self.session.commit()

        return True