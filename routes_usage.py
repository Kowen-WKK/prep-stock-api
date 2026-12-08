import logging

from database import get_db
from datetime import date, timedelta
from fastapi import APIRouter, Depends, status
from models import Item, Usage
from sqlalchemy import select
from sqlalchemy.orm import Session
from schemas import UsageCreate, UsageOut,UsageWithItem
from utils import today_london
from errors import AppError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/usage", tags=["usage"])


@router.post("", response_model=UsageOut, status_code=status.HTTP_201_CREATED)
def create_usage(payload: UsageCreate, db: Session = Depends(get_db)):
    # 1. 先確認品項存在
    item = db.query(Item).filter(Item.id == payload.item_id).with_for_update().first()
    if item is None:
        raise AppError(404, "ITEM_NOT_FOUND", f"Item {payload.item_id} not found")

    # 2. 扣存貨前先記下原本的存貨，算出不夠的量
    stock_before = item.quantity
    shortfall = max(payload.quantity - stock_before, 0)
    item.quantity = max(stock_before - payload.quantity, 0)

    # 3. 建立紀錄：日期由系統決定，只能是今天
    usage = Usage(
        item_id=item.id,
        quantity=payload.quantity,
        used_on=today_london(),
        shortfall=shortfall,
    )
    db.add(usage)
    # 4. 存進資料庫（失敗時由 get_db 的 close() 自動 rollback）
    db.commit()

    if shortfall > 0:
        logger.warning(
            "Stock shortfall: item %s (%s) used %s, stock was %s, short by %s", 
            item.id, item.name, payload.quantity, stock_before, shortfall
        )

    db.refresh(usage)        # 拿到資料庫給的 id
    return {
        "id": usage.id,
        "item_id": usage.item_id,
        "quantity": usage.quantity,
        "used_on": usage.used_on,
        "stock_after": item.quantity,
    }

@router.get("", response_model=list[UsageWithItem])
def list_usage(
    item_id: int,
    start: date | None = None,
    end: date | None = None,
    db: Session = Depends(get_db),
):
    # 1. 日期沒給就用預設值
    end = end or today_london()
    start = start or end - timedelta(days=6)

    # 2. 檢查 start 不能晚於 end
    if start > end:
        raise AppError(422, "INVALID_DATE_RANGE", "start must not be later than end")

    # 3. 檢查品項存在（跟 GET /items/{id} 一樣）
    item = db.query(Item).filter(Item.id == item_id).first()

    if not item:
        raise AppError(404, "ITEM_NOT_FOUND", f"Item {item_id} not found")

    # 4. 組查詢、執行、回傳
    stmt = (
        select(Usage.used_on, Item.name, Usage.quantity, Item.unit)
        .join(Item, Usage.item_id == Item.id)
        .where(Usage.item_id == item_id)
        .where(Usage.used_on.between(start, end))
        .order_by(Usage.used_on)
    )
    return db.execute(stmt).mappings().all()