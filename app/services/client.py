import uuid

from app.exceptions import ClientNotFoundError
from app.glados import GladosApi
from app.models.client import MasterClient
from app.repositories.client import ClientRepository


class ClientService:
    def __init__(self, repository: ClientRepository, glados: GladosApi):
        self.repository = repository
        self.glados = glados

    def add_client(
        self, master_id: uuid.UUID, client_id: uuid.UUID
    ) -> tuple[MasterClient, bool]:
        if not self.glados.user_exists(client_id):
            raise ClientNotFoundError
        return self.repository.create_or_get(master_id, client_id)

    def list_clients(self, master_id: uuid.UUID) -> list[MasterClient]:
        return self.repository.list_by_master(master_id)
