"""export_keyset_indexes: (tenant_id, id) indexes on document_pages, claims and exports (T-413, T-401 review R2)

The account export pages these tables by `WHERE tenant_id = :t AND id > :last ORDER BY id LIMIT n`. The other tables
get this index from their UNIQUE (tenant_id, id); these three had only a single-column tenant_id index, so each page
sorted all of the tenant's rows.

Revision ID: 0021
Revises: 0020
"""
from typing import Sequence, Union

from alembic import op

revision: str = '0021'
down_revision: Union[str, None] = '0020'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_INDEXES = (("ix_document_pages_tenant_id_id", "document_pages"), ("ix_claims_tenant_id_id", "claims"),
            ("ix_exports_tenant_id_id", "exports"))


def upgrade() -> None:
    for name, table in _INDEXES:
        op.create_index(name, table, ['tenant_id', 'id'], unique=False)


def downgrade() -> None:
    for name, table in reversed(_INDEXES):
        op.drop_index(name, table_name=table)
