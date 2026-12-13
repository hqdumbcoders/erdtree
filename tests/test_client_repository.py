import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.client import MasterClient
from app.repositories.client import ClientRepository


def count_links(db: Session, master_id: uuid.UUID | None = None) -> int:
    statement = select(func.count()).select_from(MasterClient)
    if master_id is not None:
        statement = statement.where(MasterClient.master_id == master_id)
    return db.scalar(statement) or 0


def test_create_or_get_persists_link(
    db_session: Session, fresh_session: Session, master_id: uuid.UUID
) -> None:
    client_id = uuid.uuid4()

    link, created = ClientRepository(db_session).create_or_get(master_id, client_id)

    stored = fresh_session.scalar(
        select(MasterClient).where(
            MasterClient.master_id == master_id,
            MasterClient.client_id == client_id,
        )
    )
    assert created is True
    assert link.client_id == client_id
    assert stored is not None
    assert stored.created_at is not None
    assert count_links(fresh_session) == 1


def test_create_or_get_is_idempotent(
    db_session: Session, fresh_session: Session, master_id: uuid.UUID
) -> None:
    client_id = uuid.uuid4()
    repository = ClientRepository(db_session)

    first, first_created = repository.create_or_get(master_id, client_id)
    second, second_created = repository.create_or_get(master_id, client_id)

    stored = fresh_session.scalar(
        select(MasterClient).where(
            MasterClient.master_id == master_id,
            MasterClient.client_id == client_id,
        )
    )
    assert first_created is True
    assert second_created is False
    assert stored is not None
    assert stored.created_at == first.created_at
    assert second.client_id == first.client_id
    assert count_links(fresh_session) == 1


def test_same_client_can_belong_to_two_masters(
    db_session: Session, fresh_session: Session, master_id: uuid.UUID
) -> None:
    other_master_id = uuid.uuid4()
    client_id = uuid.uuid4()
    repository = ClientRepository(db_session)

    first, first_created = repository.create_or_get(master_id, client_id)
    second, second_created = repository.create_or_get(other_master_id, client_id)

    assert first_created is True
    assert second_created is True
    assert first.master_id == master_id
    assert second.master_id == other_master_id
    assert count_links(fresh_session) == 2


def test_composite_primary_key_rejects_duplicate(
    db_session: Session, master_id: uuid.UUID
) -> None:
    client_id = uuid.uuid4()
    ClientRepository(db_session).create_or_get(master_id, client_id)

    duplicate = MasterClient(master_id=master_id, client_id=client_id)
    db_session.add(duplicate)

    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_list_by_master_is_scoped(db_session: Session, master_id: uuid.UUID) -> None:
    other_master_id = uuid.uuid4()
    repository = ClientRepository(db_session)
    own_client = uuid.uuid4()
    other_client = uuid.uuid4()
    repository.create_or_get(master_id, own_client)
    repository.create_or_get(other_master_id, other_client)

    links = repository.list_by_master(master_id)

    assert [link.client_id for link in links] == [own_client]
