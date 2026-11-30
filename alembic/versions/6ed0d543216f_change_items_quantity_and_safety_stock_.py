"""change items quantity and safety_stock to integer

Revision ID: 6ed0d543216f
Revises: 991eddcc000e
Create Date: 2026-11-30 16:05:08.475871

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6ed0d543216f'
down_revision: Union[str, Sequence[str], None] = '991eddcc000e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        'items', 'quantity',
        existing_type=sa.Numeric(), type_=sa.Integer(),
        existing_nullable=False,
        postgresql_using='quantity::integer',
    )
    # safety_stock 有預設值，先拿掉、改型別、再放回去
    op.alter_column('items', 'safety_stock', server_default=None)
    op.alter_column(
        'items', 'safety_stock',
        existing_type=sa.Numeric(), type_=sa.Integer(),
        existing_nullable=False,
        postgresql_using='safety_stock::integer',
    )
    op.alter_column('items', 'safety_stock', server_default='0')


def downgrade() -> None:
    op.alter_column('items', 'safety_stock', server_default=None)
    op.alter_column(
        'items', 'safety_stock',
        existing_type=sa.Integer(), type_=sa.Numeric(),
        existing_nullable=False,
    )
    op.alter_column('items', 'safety_stock', server_default='0')
    op.alter_column(
        'items', 'quantity',
        existing_type=sa.Integer(), type_=sa.Numeric(),
        existing_nullable=False,
    )
