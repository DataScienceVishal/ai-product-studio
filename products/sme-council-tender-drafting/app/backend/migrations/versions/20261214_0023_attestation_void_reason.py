"""claim_attestations.void_reason: tell a withdrawn attestation from one superseded by a re-check or a new draft version (T-313b)

Existing voided rows were all withdrawn by a person (nothing superseded them before this migration), so they are backfilled
as 'withdrawn'. A superseded row has voided_by NULL (the system voided it).

Revision ID: 0023
Revises: 0022
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = '0023'
down_revision: Union[str, None] = '0022'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('claim_attestations', sa.Column('void_reason', sa.String(length=20), nullable=True))
    op.execute("UPDATE claim_attestations SET void_reason = 'withdrawn' WHERE voided_at IS NOT NULL")


def downgrade() -> None:
    op.drop_column('claim_attestations', 'void_reason')
