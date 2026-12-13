import uuid

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.client import MasterClient


class ClientRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_or_get(
        self, master_id: uuid.UUID, client_id: uuid.UUID
    ) -> tuple[MasterClient, bool]:
        statement = (
            insert(MasterClient)
            .values(master_id=master_id, client_id=client_id)
            .on_conflict_do_nothing(index_elements=["master_id", "client_id"])
            .returning(MasterClient)
        )
        link = self.db.scalar(statement)
        if link is not None:
            self._commit()
            return link, True

        link = self.db.scalar(
            select(MasterClient).where(
                MasterClient.master_id == master_id,
                MasterClient.client_id == client_id,
            )
        )
        if link is None:
            raise RuntimeError("Client link conflict without a stored row")
        return link, False

    def list_by_master(self, master_id: uuid.UUID) -> list[MasterClient]:
        statement = (
            select(MasterClient)
            .where(MasterClient.master_id == master_id)
            .order_by(MasterClient.created_at, MasterClient.client_id)
        )
        return list(self.db.scalars(statement))

    def _commit(self) -> None:
        try:
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
