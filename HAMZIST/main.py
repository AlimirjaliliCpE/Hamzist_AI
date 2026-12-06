
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from database import engine, Base, get_db
import models
import schemas
from matching import find_matches


Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="HAMZIST API",
    description="Industrial Symbiosis Platform",
    version="1.0.0"
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# -------------------------
# HOME AND HEALTH
# -------------------------

@app.get("/")
def home():
    return {
        "message": "Welcome to HAMZIST",
        "status": "running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "database": "connected"
    }


# -------------------------
# FACTORIES
# -------------------------

@app.post("/factories")
def create_factory(
    data: schemas.FactoryCreate,
    db: Session = Depends(get_db)
):
    factory = models.Factory(
        name=data.name,
        industry=data.industry,
        location=data.city,
        phone=data.phone,
        description=data.description
    )

    db.add(factory)
    db.commit()
    db.refresh(factory)

    return {
        "message": "Factory created successfully",
        "factory_id": factory.id,
        "name": factory.name
    }


@app.get("/factories")
def get_factories(db: Session = Depends(get_db)):
    return db.query(models.Factory).all()


@app.delete("/factories/{factory_id}")
def delete_factory(
    factory_id: int,
    db: Session = Depends(get_db)
):
    factory = db.query(models.Factory).filter(
        models.Factory.id == factory_id
    ).first()

    if not factory:
        raise HTTPException(
            status_code=404,
            detail="Factory not found"
        )

    wastes = db.query(models.Waste).filter(
        models.Waste.factory_id == factory_id
    ).all()

    demands = db.query(models.Demand).filter(
        models.Demand.factory_id == factory_id
    ).all()

    waste_ids = [waste.id for waste in wastes]
    demand_ids = [demand.id for demand in demands]

    # Delete requests connected to this factory's wastes or demands
    if waste_ids:
        db.query(models.MatchRequest).filter(
            models.MatchRequest.waste_id.in_(waste_ids)
        ).delete(synchronize_session=False)

    if demand_ids:
        db.query(models.MatchRequest).filter(
            models.MatchRequest.demand_id.in_(demand_ids)
        ).delete(synchronize_session=False)

    # Delete the factory's wastes and demands
    db.query(models.Waste).filter(
        models.Waste.factory_id == factory_id
    ).delete(synchronize_session=False)

    db.query(models.Demand).filter(
        models.Demand.factory_id == factory_id
    ).delete(synchronize_session=False)

    # Finally delete the factory
    db.delete(factory)
    db.commit()

    return {
        "message": "Factory and related data deleted successfully",
        "factory_id": factory_id,
        "deleted_wastes": len(waste_ids),
        "deleted_demands": len(demand_ids)
    }


# -------------------------
# WASTES
# -------------------------

@app.post("/wastes")
def create_waste(
    data: schemas.WasteCreate,
    db: Session = Depends(get_db)
):
    factory = db.query(models.Factory).filter(
        models.Factory.id == data.factory_id
    ).first()

    if not factory:
        raise HTTPException(
            status_code=404,
            detail="Factory not found"
        )

    waste = models.Waste(
        factory_id=data.factory_id,
        title=data.title,
        category=data.category,
        description=data.description,
        quantity=data.quantity,
        unit=data.unit,
        quality=data.quality,
        price=data.price
    )

    db.add(waste)
    db.commit()
    db.refresh(waste)

    return {
        "message": "Waste created successfully",
        "waste_id": waste.id,
        "title": waste.title
    }


@app.get("/wastes")
def get_wastes(db: Session = Depends(get_db)):
    return db.query(models.Waste).all()


# -------------------------
# DEMANDS
# -------------------------

@app.post("/demands")
def create_demand(
    data: schemas.DemandCreate,
    db: Session = Depends(get_db)
):
    factory = db.query(models.Factory).filter(
        models.Factory.id == data.factory_id
    ).first()

    if not factory:
        raise HTTPException(
            status_code=404,
            detail="Factory not found"
        )

    demand = models.Demand(
        factory_id=data.factory_id,
        title=data.title,
        category=data.category,
        description=data.specifications,
        quantity=data.quantity,
        unit=data.unit,
        max_price=data.max_price
    )

    db.add(demand)
    db.commit()
    db.refresh(demand)

    return {
        "message": "Demand created successfully",
        "demand_id": demand.id,
        "title": demand.title
    }


@app.get("/demands")
def get_demands(db: Session = Depends(get_db)):
    return db.query(models.Demand).all()


# -------------------------
# MATCHING
# -------------------------

@app.get("/matches/{demand_id}")
def get_matches(
    demand_id: int,
    db: Session = Depends(get_db)
):
    matches = find_matches(db, demand_id)

    if matches is None:
        raise HTTPException(
            status_code=404,
            detail="Demand not found"
        )

    return matches


# -------------------------
# DASHBOARD
# -------------------------

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={}
    )


# -------------------------
# MATCH REQUESTS
# -------------------------

@app.post("/match-requests")
def create_match_request(
    data: schemas.MatchRequestCreate,
    db: Session = Depends(get_db)
):
    waste = db.query(models.Waste).filter(
        models.Waste.id == data.waste_id
    ).first()

    demand = db.query(models.Demand).filter(
        models.Demand.id == data.demand_id
    ).first()

    if not waste or not demand:
        raise HTTPException(
            status_code=404,
            detail="Waste or demand not found"
        )

    if waste.factory_id == demand.factory_id:
        raise HTTPException(
            status_code=400,
            detail="A factory cannot request its own waste"
        )

    match_request = models.MatchRequest(
        waste_id=data.waste_id,
        demand_id=data.demand_id,
        message=data.message,
        status="pending"
    )

    db.add(match_request)
    db.commit()
    db.refresh(match_request)

    return {
        "message": "Match request created successfully",
        "request_id": match_request.id,
        "status": match_request.status
    }


@app.get("/match-requests")
def get_match_requests(db: Session = Depends(get_db)):
    requests = db.query(models.MatchRequest).order_by(
        models.MatchRequest.created_at.desc()
    ).all()

    result = []

    for request_item in requests:
        waste = db.query(models.Waste).filter(
            models.Waste.id == request_item.waste_id
        ).first()

        demand = db.query(models.Demand).filter(
            models.Demand.id == request_item.demand_id
        ).first()

        supplier = None
        buyer = None

        if waste:
            supplier = db.query(models.Factory).filter(
                models.Factory.id == waste.factory_id
            ).first()

        if demand:
            buyer = db.query(models.Factory).filter(
                models.Factory.id == demand.factory_id
            ).first()

        result.append({
            "id": request_item.id,
            "waste_id": request_item.waste_id,
            "demand_id": request_item.demand_id,

            "waste_title": waste.title if waste else "ضایعات حذف‌شده",
            "waste_category": waste.category if waste else None,
            "waste_quantity": waste.quantity if waste else None,
            "waste_unit": waste.unit if waste else None,

            "demand_title": demand.title if demand else "نیاز حذف‌شده",
            "demand_category": demand.category if demand else None,
            "demand_quantity": demand.quantity if demand else None,
            "demand_unit": demand.unit if demand else None,

            "supplier_factory": supplier.name if supplier else "نامشخص",
            "supplier_city": supplier.location if supplier else None,

            "buyer_factory": buyer.name if buyer else "نامشخص",
            "buyer_city": buyer.location if buyer else None,

            "message": request_item.message,
            "status": request_item.status,
            "created_at": request_item.created_at
        })

    return result


@app.patch("/match-requests/{request_id}")
def update_match_request(
    request_id: int,
    status: str,
    db: Session = Depends(get_db)
):
    if status not in ["accepted", "rejected"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid status"
        )

    match_request = db.query(models.MatchRequest).filter(
        models.MatchRequest.id == request_id
    ).first()

    if not match_request:
        raise HTTPException(
            status_code=404,
            detail="Request not found"
        )

    if match_request.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="This request has already been processed"
        )

    match_request.status = status

    db.commit()
    db.refresh(match_request)

    return {
        "message": "Request status updated successfully",
        "request_id": match_request.id,
        "status": match_request.status
    }
