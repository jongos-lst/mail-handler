"""drop schedule_cron

Revision ID: 1f67cb9a9603
Revises: 0cd4659b59ad
Create Date: 2026-04-20 11:43:38.165837

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1f67cb9a9603'
down_revision: Union[str, Sequence[str], None] = '0cd4659b59ad'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_column('user_settings', 'schedule_cron')


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column(
        'user_settings',
        sa.Column('schedule_cron', sa.String(length=64), nullable=True),
    )
