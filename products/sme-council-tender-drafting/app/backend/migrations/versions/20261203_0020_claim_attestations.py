"""claim_attestations: a named signer's attestation of an `unsupported` claim, with the source note (T-312, ADR 0002)

Soft-void only (voided_at). claim_id has no foreign key: a re-check replaces claim rows and the attestation is kept for audit.
At most one active attestation per claim (partial unique index).

Revision ID: 0020
Revises: 0019
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = '0020'
down_revision: Union[str, None] = '0019'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('claim_attestations',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('tenant_id', sa.Uuid(), nullable=False),
    sa.Column('pack_id', sa.Uuid(), nullable=False),
    sa.Column('claim_id', sa.Uuid(), nullable=False),
    sa.Column('draft_id', sa.Uuid(), nullable=False),
    sa.Column('text_sha256', sa.String(length=64), nullable=False),
    sa.Column('claim_span', sa.Text(), nullable=False),
    sa.Column('signer_user_id', sa.Uuid(), nullable=True),
    sa.Column('note', sa.String(length=500), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('voided_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('voided_by', sa.Uuid(), nullable=True),
    sa.ForeignKeyConstraint(['signer_user_id'], ['users.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['voided_by'], ['users.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['tenant_id', 'draft_id'], ['drafts.tenant_id', 'drafts.id'], name='fk_claim_attestations_draft', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tenant_id', 'pack_id'], ['tender_packs.tenant_id', 'tender_packs.id'], name='fk_claim_attestations_pack', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('tenant_id', 'id', name='uq_claim_attestations_tenant_id')
    )
    op.create_index(op.f('ix_claim_attestations_pack_id'), 'claim_attestations', ['pack_id'], unique=False)
    op.create_index(op.f('ix_claim_attestations_draft_id'), 'claim_attestations', ['draft_id'], unique=False)
    op.create_index(op.f('ix_claim_attestations_tenant_id'), 'claim_attestations', ['tenant_id'], unique=False)
    op.create_index('uq_claim_attestations_active', 'claim_attestations', ['tenant_id', 'claim_id'], unique=True,
                    postgresql_where=sa.text('voided_at IS NULL'))


def downgrade() -> None:
    # DESTRUCTIVE: drops the attestation audit rows. After this, every previously attested claim blocks export again.
    op.drop_table('claim_attestations')
