from datetime import datetime

from pydantic import BaseModel


class UserProfile(BaseModel):
    id: str
    name: str
    email: str
    created_at: datetime
