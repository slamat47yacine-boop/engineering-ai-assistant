from pydantic import BaseModel
from typing import Optional

class ExpensesCreate(BaseModel):
    title: str
    amount: float
