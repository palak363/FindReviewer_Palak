# app/schemas.py

from pydantic import BaseModel
from typing import List, Optional

class PaperBase(BaseModel):
    title: str
    year: int
    doi: Optional[str] = None
    url: Optional[str] = None

class PaperCreate(PaperBase):
    pass

class Paper(PaperBase):
    paper_id: int

    class Config:
        orm_mode = True

class AuthorBase(BaseModel):
    name: str

class AuthorCreate(AuthorBase):
    pass

class Author(AuthorBase):
    author_id: int

    class Config:
        orm_mode = True
