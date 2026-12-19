from database import get_db
from models import Item, Usage
from schemas import ItemCreate, ItemUpdate, ItemOut
from errors import AppError

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import select, func


router = APIRouter(prefix="/items", tags=["items"])


def find_item_or_404(db: Session, item_id: int) -> Item:
    item = db.get(Item, item_id)
    if item is None:
        raise AppError(404, "ITEM_NOT_FOUND", f"Item {item_id} not found")
    return item


def ensure_name_available(db: Session, name: str, exclude_id: int | None = None) -> None:
    """品項名稱不分大小寫必須唯一；修改時排除品項自己"""
    stmt = select(Item).where(func.lower(Item.name) == func.lower(name))
    if exclude_id is not None:
        stmt = stmt.where(Item.id != exclude_id)
    existing = db.scalars(stmt).first()
    if existing is not None:
        raise AppError(
            409,
            "ITEM_NAME_EXISTS",
            f"An item named '{existing.name}' already exists",
            details={
                "existing_item_id": existing.id,
                "existing_name": existing.name,
                "current_quantity": existing.quantity,
            },
        )


@router.get("", response_model=list[ItemOut])
def list_items(db: Session = Depends(get_db)):
    return db.scalars(select(Item).order_by(Item.id)).all()

@router.get("/{item_id}", response_model=ItemOut)
def get_item(item_id: int, db: Session = Depends(get_db)):
    return find_item_or_404(db, item_id)

@router.post("", response_model=ItemOut, status_code=201)
def create_item(payload: ItemCreate, db: Session = Depends(get_db)):
    ensure_name_available(db, payload.name)
    item = Item(**payload.model_dump())
    db.add(item)      # 放進「訂單」
    db.commit()       # 簽名送出，這一刻才真正寫入
    db.refresh(item)  # 從資料庫拿回自動產生的 id
    return item

@router.put("/{item_id}", response_model=ItemOut)
def update_item(item_id: int, data: ItemUpdate, db: Session = Depends(get_db)):
    item = find_item_or_404(db, item_id)
    ensure_name_available(db, data.name, exclude_id=item_id)
    for key, value in data.model_dump().items():
        setattr(item, key, value)   # 把新值一個個蓋上去
    db.commit()
    db.refresh(item)
    return item

@router.delete("/{item_id}", status_code=204)
def delete_item(item_id: int, db: Session = Depends(get_db)):
    item = find_item_or_404(db,item_id)

    has_usage = db.query(Usage).filter(Usage.item_id == item_id).first()
    if has_usage is not None:
            raise AppError(409, "ITEM_HAS_USAGE", "Item has usage records and cannot be deleted")
    
    db.delete(item)
    db.commit()