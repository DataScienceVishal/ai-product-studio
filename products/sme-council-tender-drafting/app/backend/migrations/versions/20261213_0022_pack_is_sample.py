"""tender_packs.is_sample: a real flag for the demo sample pack instead of a buyer-string marker (T-393, T-381 review)

Packs seeded before this migration were marked by buyer == 'Fictional council (sample data)'; they are backfilled
to is_sample = true so old demo tenants keep their banner.

Revision ID: 0022
Revises: 0021
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = '0022'
down_revision: Union[str, None] = '0021'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('tender_packs', sa.Column('is_sample', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.execute(sa.text("UPDATE tender_packs SET is_sample = true WHERE buyer = 'Fictional council (sample data)'"))


def downgrade() -> None:
    op.drop_column('tender_packs', 'is_sample')
