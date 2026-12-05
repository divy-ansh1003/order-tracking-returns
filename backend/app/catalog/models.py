from sqlalchemy import BigInteger, Boolean, CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Product(Base):
    __tablename__ = "product"
    __table_args__ = (CheckConstraint("return_window_days >= 0", name="ck_product_window"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    returnable: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    return_window_days: Mapped[int] = mapped_column(Integer, default=7, server_default="7")

    variants: Mapped[list["ProductVariant"]] = relationship(back_populates="product")


class ProductVariant(Base):
    """A size/colour of a product, with its own SKU, price and stock."""

    __tablename__ = "product_variant"
    __table_args__ = (
        CheckConstraint("price_paise >= 0", name="ck_variant_price"),
        CheckConstraint("stock_qty >= 0", name="ck_variant_stock"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), index=True)
    sku: Mapped[str] = mapped_column(String(40), unique=True)
    size: Mapped[str | None] = mapped_column(String(10))
    colour: Mapped[str | None] = mapped_column(String(30))
    price_paise: Mapped[int] = mapped_column(BigInteger)
    stock_qty: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

    product: Mapped[Product] = relationship(back_populates="variants")

    @property
    def label(self) -> str:
        """e.g. 'M / Blue'."""
        return " / ".join(part for part in (self.size, self.colour) if part)
