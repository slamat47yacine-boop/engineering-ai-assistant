from pydantic import BaseModel
from typing import Optional

class ClientsCreate(BaseModel):
    name: str
    company: str
    email: str

class ProjectsCreate(BaseModel):
    name: str
    client_id: int
    budget: float
    status: str
    created_at: Optional[str] = None

class TasksCreate(BaseModel):
    title: str
    project_id: int
    priority: str
    done: Optional[bool] = None
    due_date: Optional[str] = None
