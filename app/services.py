"""Reglas de negocio y consultas. La API solo llama a estas funciones."""

from datetime import date, datetime, time, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from .database import Movement, Product


class ProductNotFound(Exception):
    pass


class NotEnoughStock(Exception):
    def __init__(self, available: int):
        super().__init__(f"Existencias insuficientes: hay {available}")
        self.available = available


def register_movement(db: Session, product_id: int, kind: str, quantity: int,
                      when: datetime | None = None) -> Movement:
    """Registra una entrada o salida y actualiza las existencias en la misma transacción."""
    delta = quantity if kind == "in" else -quantity
    # UPDATE con condición: dos salidas simultáneas no pueden dejar el stock negativo.
    result = db.execute(
        update(Product)
        .where(Product.id == product_id, Product.stock + delta >= 0)
        .values(stock=Product.stock + delta)
    )
    if result.rowcount == 0:
        product = db.get(Product, product_id)
        db.rollback()
        if product is None:
            raise ProductNotFound()
        raise NotEnoughStock(product.stock)

    movement = Movement(product_id=product_id, kind=kind, quantity=quantity,
                        created_at=when or datetime.now())
    db.add(movement)
    db.commit()
    return movement


def _since(days: int) -> datetime:
    return datetime.combine(date.today() - timedelta(days=days - 1), time.min)


def summary(db: Session, days: int) -> dict:
    """Indicadores del encabezado del panel."""
    products, value, low = db.execute(
        select(
            func.count(Product.id),
            func.coalesce(func.sum(Product.stock * Product.unit_price), 0),
            func.count(Product.id).filter(Product.stock <= Product.min_stock),
        )
    ).one()
    totals = dict(db.execute(
        select(Movement.kind, func.sum(Movement.quantity))
        .where(Movement.created_at >= _since(days))
        .group_by(Movement.kind)
    ).all())
    return {"products": products, "inventory_value": value, "low_stock": low,
            "units_in": totals.get("in", 0), "units_out": totals.get("out", 0)}


def daily_movements(db: Session, days: int) -> list[dict]:
    """Entradas y salidas por día, incluyendo los días sin movimientos."""
    day = func.date(Movement.created_at)
    rows = db.execute(
        select(day, Movement.kind, func.sum(Movement.quantity))
        .where(Movement.created_at >= _since(days))
        .group_by(day, Movement.kind)
    ).all()
    found = {(str(d), kind): total for d, kind, total in rows}
    start = _since(days).date()
    return [
        {"date": d, "in": found.get((d, "in"), 0), "out": found.get((d, "out"), 0)}
        for d in ((start + timedelta(days=i)).isoformat() for i in range(days))
    ]


def value_by_category(db: Session) -> list[dict]:
    total = func.sum(Product.stock * Product.unit_price)
    rows = db.execute(
        select(Product.category, total).group_by(Product.category).order_by(total.desc())
    ).all()
    return [{"category": category, "value": value} for category, value in rows]
