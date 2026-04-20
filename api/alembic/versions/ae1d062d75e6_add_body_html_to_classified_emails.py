"""add body_html to classified_emails

Revision ID: ae1d062d75e6
Revises: 1f67cb9a9603
Create Date: 2026-04-20 12:28:13.670199

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ae1d062d75e6'
down_revision: Union[str, Sequence[str], None] = '1f67cb9a9603'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'classified_emails',
        sa.Column('body_html', sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('classified_emails', 'body_html')
