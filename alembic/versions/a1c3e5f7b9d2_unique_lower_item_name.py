"""unique lower item name

Revision ID: a1c3e5f7b9d2
Revises: 6ed0d543216f
Create Date: 2026-12-19 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1c3e5f7b9d2'
down_revision: Union[str, Sequence[str], None] = '6ed0d543216f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 先檢查有沒有只差大小寫的重名品項；有的話建索引一定會失敗，
    # 所以直接列出來，讓人先手動處理
    conn = op.get_bind()
    duplicates = conn.execute(sa.text(
        "SELECT lower(name), string_agg(id::text, ', ' ORDER BY id) "
        "FROM items GROUP BY lower(name) HAVING count(*) > 1"
    )).all()
    if duplicates:
        found = "; ".join(f"'{name}' (ids {ids})" for name, ids in duplicates)
        raise RuntimeError(
            f"Duplicate item names (ignoring case) must be fixed before this migration: {found}"
        )

    op.create_index(
        'uq_items_name_lower',
        'items',
        [sa.text('lower(name)')],
        unique=True,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('uq_items_name_lower', table_name='items')
