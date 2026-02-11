from pydantic import BaseModel
from typing import List, Optional

class WebsiteContent(BaseModel):
    mongo_id: str
    title: str
    content: str
    contentType: str
    slug: str
    language: str
    tags: Optional[List[str]] = []
