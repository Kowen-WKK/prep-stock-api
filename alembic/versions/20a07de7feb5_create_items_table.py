"""create items table

Revision ID: 20a07de7feb5
Revises: 
Create Date: 2026-12-19 11:36:26.143999

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '20a07de7feb5'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 照 sql/01_create_items.sql 當初的樣子建表；
    # unit、safety_stock 由 8a5ca1ef593f 加上，quantity 由 6ed0d543216f 轉成 integer
    op.create_table(
        'items',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('quantity', sa.Numeric(), nullable=False, server_default=sa.text('0')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('items')
