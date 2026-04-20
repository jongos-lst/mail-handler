"""add read_at to classified_emails

Revision ID: b2be90dddd8e
Revises: ae1d062d75e6
Create Date: 2026-04-20 12:33:56.166643

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b2be90dddd8e'
down_revision: Union[str, Sequence[str], None] = 'ae1d062d75e6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'classified_emails',
        sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        'ix_classified_emails_read_at', 'classified_emails', ['read_at']
    )


def downgrade() -> None:
    op.drop_index('ix_classified_emails_read_at', table_name='classified_emails')
    op.drop_column('classified_emails', 'read_at')
