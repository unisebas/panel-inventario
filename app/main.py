"""API REST del panel de inventario."""

import os
from datetime import datetime
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from . import services
from .database import Movement, Product, make_session_factory
from .seed import seed

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sku: str
    name: str
    category: str
    unit_price: int
    stock: int
    min_stock: int


class MovementIn(BaseModel):
    product_id: int
    kind: Literal["in", "out"]
    quantity: int = Field(gt=0, le=1000)


class MovementOut(BaseModel):
    id: int
    product: str
    kind: str
    quantity: int
    created_at: datetime


def create_app(database_url: str | None = None, demo_data: bool = True) -> FastAPI:
    url = database_url or os.getenv("DATABASE_URL", "sqlite:///inventario.db")
    sessions = make_session_factory(url)
    if demo_data:
        with sessions() as db:
            seed(db)

    app = FastAPI(title="Panel de inventario", version="1.0.0")

    def get_db():
        with sessions() as db:
            yield db

    Days = Query(30, ge=7, le=90)

    @app.get("/api/summary")
    def get_summary(days: int = Days, db: Session = Depends(get_db)):
        return services.summary(db, days)

    @app.get("/api/movements/daily")
    def get_daily(days: int = Days, db: Session = Depends(get_db)):
        return services.daily_movements(db, days)

    @app.get("/api/categories")
    def get_categories(db: Session = Depends(get_db)):
        return services.value_by_category(db)

    @app.get("/api/products", response_model=list[ProductOut])
    def get_products(search: str = Query("", max_length=50), db: Session = Depends(get_db)):
        query = select(Product).order_by(Product.name)
        if search:
            query = query.where(or_(Product.name.icontains(search, autoescape=True),
                                    Product.sku.icontains(search, autoescape=True)))
        return db.scalars(query).all()

    @app.get("/api/movements", response_model=list[MovementOut])
    def get_movements(limit: int = Query(8, ge=1, le=50), db: Session = Depends(get_db)):
        rows = db.scalars(
            select(Movement).options(joinedload(Movement.product))
            .order_by(Movement.created_at.desc(), Movement.id.desc()).limit(limit)
        ).all()
        return [MovementOut(id=m.id, product=m.product.name, kind=m.kind,
                            quantity=m.quantity, created_at=m.created_at) for m in rows]

    @app.post("/api/movements", status_code=201)
    def post_movement(data: MovementIn, db: Session = Depends(get_db)):
        try:
            movement = services.register_movement(db, data.product_id, data.kind, data.quantity)
        except services.ProductNotFound:
            raise HTTPException(404, "El producto no existe")
        except services.NotEnoughStock as error:
            raise HTTPException(409, str(error))
        return {"id": movement.id}

    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
    return app
