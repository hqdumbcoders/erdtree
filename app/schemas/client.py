import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ClientCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_id: uuid.UUID


class ClientResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    client_id: uuid.UUID
    created_at: datetime
