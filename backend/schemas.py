from pydantic import BaseModel, Field, ConfigDict
from typing import Literal, Optional
from datetime import datetime


class KnowledgeCreate(BaseModel):
    source_type: Literal["note", "url"]
    content: str = Field(min_length=1)


class KnowledgeResponse(BaseModel):
    id: int
    source_type: str
    content: str
    url: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)