# schemas.py
from pydantic import BaseModel
from typing import Optional
from datetime import date

class EventCreate(BaseModel):
    title: str
    description: Optional[str] = None
    subject: Optional[str] = None
    type: Optional[str] = None
    date: date
    is_public: bool = True

class AdminEventCreate(EventCreate):
    has_solution: bool = False
    solution_content: Optional[str] = None
    solution_file_url: Optional[str] = None

class AdminLogin(BaseModel):
    username: str
    password: str

class SolutionUpdate(BaseModel):
    has_solution: bool
    solution_content: Optional[str] = None
    solution_file_url: Optional[str] = None