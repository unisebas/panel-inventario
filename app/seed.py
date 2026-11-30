"""Datos inventados para la demostración. No corresponden a ninguna empresa."""

import random
from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import Product
from .services import NotEnoughStock, register_movement

# (sku, nombre, categoría, precio, existencias iniciales, mínimo)
CATALOG = [
    ("EQP-001", "Portátil 14 pulgadas", "Equipos", 2_450_000, 14, 5),
    ("EQP-002", "Monitor 24 pulgadas", "Equipos", 620_000, 22, 8),
    ("EQP-003", "Mini PC de oficina", "Equipos", 1_380_000, 9, 4),
    ("RED-001", "Router empresarial", "Redes", 540_000, 12, 5),
    ("RED-002", "Switch de 24 puertos", "Redes", 890_000, 7, 3),
    ("RED-003", "Bobina de cable UTP Cat6", "Redes", 410_000, 18, 6),
    ("RED-004", "Punto de acceso WiFi", "Redes", 360_000, 16, 6),
    ("PER-001", "Teclado mecánico", "Periféricos", 185_000, 30, 10),
    ("PER-002", "Mouse inalámbrico", "Periféricos", 68_000, 45, 15),
    ("PER-003", "Diadema con micrófono", "Periféricos", 132_000, 26, 10),
    ("PER-004", "Cámara web HD", "Periféricos", 155_000, 20, 8),
    ("ALM-001", "Disco SSD 1 TB", "Almacenamiento", 320_000, 24, 8),
    ("ALM-002", "Memoria USB 64 GB", "Almacenamiento", 32_000, 60, 20),
    ("ALM-003", "Disco externo 2 TB", "Almacenamiento", 295_000, 11, 6),
    ("ENE-001", "UPS de 1000 VA", "Energía", 480_000, 10, 4),
    ("ENE-002", "Regleta con protección", "Energía", 58_000, 35, 12),
]


def seed(db: Session, days: int = 90) -> None:
    """Carga el catálogo y un historial de movimientos. No hace nada si ya hay datos."""
    if db.scalar(select(Product.id).limit(1)) is not None:
        return

    rng = random.Random(7)  # semilla fija: la demostración siempre se ve igual
    products = [Product(sku=s, name=n, category=c, unit_price=p, stock=q, min_stock=m)
                for s, n, c, p, q, m in CATALOG]
    db.add_all(products)
    db.commit()

    first_day = date.today() - timedelta(days=days - 1)
    for offset in range(days):
        day = first_day + timedelta(days=offset)
        if day.weekday() == 6:  # los domingos no hay movimientos
            continue
        for _ in range(rng.randint(2, 6)):
            product = rng.choice(products)
            db.refresh(product)
            needs_restock = product.stock <= product.min_stock
            kind = "in" if needs_restock and rng.random() < 0.7 else "out"
            quantity = rng.randint(6, 14) if kind == "in" else rng.randint(1, 4)
            when = datetime.combine(day, time(rng.randint(8, 17), rng.randint(0, 59)))
            try:
                register_movement(db, product.id, kind, quantity, when)
            except NotEnoughStock:
                pass
