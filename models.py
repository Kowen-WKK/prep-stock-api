from datetime import datetime, date
from sqlalchemy import Text, DateTime, func, CheckConstraint, ForeignKey, Integer, Index
from sqlalchemy.orm import Mapped, mapped_column
from database import Base

class Item(Base):
    __tablename__ = "items"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Text)
    quantity: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    unit: Mapped[str] = mapped_column(Text, server_default="bag")
    safety_stock: Mapped[int] = mapped_column(Integer, server_default="0")


# 品項名稱不分大小寫必須唯一（Pork 和 pork 算同一個）；由 migration a1c3e5f7b9d2 建立
Index("uq_items_name_lower", func.lower(Item.name), unique=True)


class Usage(Base):
    __tablename__ = "usage"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="usage_quantity_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"))
    used_on: Mapped[date] = mapped_column(server_default=func.current_date())
    quantity: Mapped[int]
    shortfall: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")