
from sqlalchemy import Column, Integer, String, Float, Text, ForeignKey, DateTime
from sqlalchemy.sql import func
from database import Base


class Factory(Base):
    __tablename__ = "factories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    industry = Column(String(100))
    location = Column(String(150))
    phone = Column(String(30))
    description = Column(Text)


class Waste(Base):
    __tablename__ = "wastes"

    id = Column(Integer, primary_key=True, index=True)
    factory_id = Column(Integer, ForeignKey("factories.id"), nullable=False)

    title = Column(String(150), nullable=False)
    category = Column(String(100), nullable=False)
    description = Column(Text)

    quantity = Column(Float, nullable=False)
    unit = Column(String(30), default="کیلوگرم")
    quality = Column(String(100))

    price = Column(Float, default=0)
    image_path = Column(String(255))

    status = Column(String(30), default="available")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Demand(Base):
    __tablename__ = "demands"

    id = Column(Integer, primary_key=True, index=True)
    factory_id = Column(Integer, ForeignKey("factories.id"), nullable=False)

    title = Column(String(150), nullable=False)
    category = Column(String(100), nullable=False)
    description = Column(Text)

    quantity = Column(Float, nullable=False)
    unit = Column(String(30), default="کیلوگرم")
    required_quality = Column(String(100))

    max_price = Column(Float, default=0)
    status = Column(String(30), default="active")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class MatchRequest(Base):
    __tablename__ = "match_requests"

    id = Column(Integer, primary_key=True, index=True)

    waste_id = Column(Integer, ForeignKey("wastes.id"), nullable=False)
    demand_id = Column(Integer, ForeignKey("demands.id"), nullable=False)

    message = Column(Text)
    status = Column(String(30), default="pending")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
