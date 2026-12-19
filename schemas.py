from datetime import datetime, date
from pydantic import BaseModel, Field, ConfigDict, StringConstraints
from typing import Annotated

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
Unit = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]


class ItemCreate(BaseModel):   # 對方送進來的
    model_config = ConfigDict(extra="forbid")
    name: Name
    quantity: int = Field(ge=0)
    unit: Unit = "bag"
    safety_stock: int = Field(ge=0, default=0)


class ItemUpdate(BaseModel):   # PUT 用：四個欄位全部必填，不套預設值
    model_config = ConfigDict(extra="forbid")
    name: Name
    quantity: int = Field(ge=0)
    unit: Unit
    safety_stock: int = Field(ge=0)


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    quantity: int
    created_at: datetime
    unit: str
    safety_stock: int


class UsageCreate(BaseModel):      # 使用者送進來的
    model_config = ConfigDict(extra="forbid")
    item_id: int = Field(gt=0)
    quantity: int = Field(gt=0)


class UsageOut(BaseModel):         # API 回傳出去的
    id: int
    item_id: int
    used_on: date
    quantity: int
    stock_after: int

    model_config = {"from_attributes": True}

class UsageWithItem(BaseModel):
    used_on: date
    name: str
    quantity: int
    unit: str


class SuggestionItem(BaseModel):
    item_id: int
    name: str
    unit: str
    avg_usage: float | None      # 8 週內沒紀錄 → null
    days_used: int
    based_on_dates: list[date]
    forecast: int | None         # 預估明天用量（整包，無條件進位）
    safety_stock: int
    current_stock: int
    suggested: int | None        # 建議備料量；沒資料 → null


class SuggestionsOut(BaseModel):
    target_date: date
    day_type: str                # "saturday" 或 "other"
    items: list[SuggestionItem]