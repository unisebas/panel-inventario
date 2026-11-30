"""Conexión a la base de datos y modelos."""

from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker
from sqlalchemy.pool import StaticPool


class Base(DeclarativeBase):
    pass


class Product(Base):
    __tablename__ = "products"
    # La base de datos también impide existencias negativas, no solo la API.
    __table_args__ = (CheckConstraint("stock >= 0", name="stock_no_negativo"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    category: Mapped[str] = mapped_column(String(40), index=True)
    unit_price: Mapped[int]  # pesos colombianos, sin decimales
    stock: Mapped[int]
    min_stock: Mapped[int]

    movements: Mapped[list["Movement"]] = relationship(back_populates="product")


class Movement(Base):
    __tablename__ = "movements"
    __table_args__ = (CheckConstraint("quantity > 0", name="cantidad_positiva"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    kind: Mapped[str] = mapped_column(String(3))  # "in" (entrada) o "out" (salida)
    quantity: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(index=True)

    product: Mapped[Product] = relationship(back_populates="movements")


def make_session_factory(url: str):
    """Crea el motor, las tablas y devuelve la fábrica de sesiones."""
    options = {}
    if url.startswith("sqlite"):
        options["connect_args"] = {"check_same_thread": False}
        if url in ("sqlite://", "sqlite:///:memory:"):
            options["poolclass"] = StaticPool  # una sola conexión para las pruebas
    engine = create_engine(url, **options)
    Base.metadata.create_all(engine)
    return sessionmaker(engine, expire_on_commit=False)
