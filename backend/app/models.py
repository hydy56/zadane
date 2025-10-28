# models.py
from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import date, datetime

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str
    email: str
    password_hash: str
    is_admin: bool = False
    created_at: datetime = Field(default_factory=datetime.now)

class Event(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    description: Optional[str] = None
    subject: Optional[str] = None
    type: Optional[str] = None
    date: date
    is_public: bool = True
    has_solution: bool = False
    solution_content: Optional[str] = None
    solution_file_url: Optional[str] = None
    created_by: Optional[int] = Field(default=None, foreign_key="user.id")
    created_at: datetime = Field(default_factory=datetime.now)