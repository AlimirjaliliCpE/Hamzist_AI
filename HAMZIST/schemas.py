
from pydantic import BaseModel
from typing import Optional


class FactoryCreate(BaseModel):
    name: str
    industry: Optional[str] = None
    city: Optional[str] = None
    phone: Optional[str] = None
    description: Optional[str] = None


class WasteCreate(BaseModel):
    factory_id: int
    title: str
    category: str
    description: Optional[str] = None
    quantity: float
    unit: str = "kg"
    quality: Optional[str] = None
    price: float = 0


class DemandCreate(BaseModel):
    factory_id: int
    title: str
    category: str
    specifications: Optional[str] = None
    quantity: float
    unit: str = "kg"
    max_price: float = 0
    city: Optional[str] = None

class MatchRequestCreate(BaseModel):
    waste_id: int
    demand_id: int
    message: Optional[str] = None