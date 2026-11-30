"""add shortfall to usage

Revision ID: 991eddcc000e
Revises: 3c7e1a9b2d40
Create Date: 2026-11-30 15:54:06.685553

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '991eddcc000e'
down_revision: Union[str, Sequence[str], None] = '3c7e1a9b2d40'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'usage',
        sa.Column('shortfall', sa.Integer(), nullable=False, server_default='0'),
    )
    op.create_check_constraint('usage_shortfall_check', 'usage', 'shortfall >= 0')


def downgrade() -> None:
    op.drop_constraint('usage_shortfall_check', 'usage', type_='check')
    op.drop_column('usage', 'shortfall')
