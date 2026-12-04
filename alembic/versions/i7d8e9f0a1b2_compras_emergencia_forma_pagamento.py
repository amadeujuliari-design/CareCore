"""compras: emergência forma de pagamento (pedido | nota_fiscal)

Revision ID: i7d8e9f0a1b2
Revises: h6c7d8e9f0a1
Create Date: 2026-12-04
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "i7d8e9f0a1b2"
down_revision = "h6c7d8e9f0a1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    cols = {c["name"] for c in insp.get_columns("compras_pedidos")}
    if "emergencia_forma_pagamento" not in cols:
        op.add_column(
            "compras_pedidos",
            sa.Column("emergencia_forma_pagamento", sa.String(), nullable=True),
        )


def downgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    cols = {c["name"] for c in insp.get_columns("compras_pedidos")}
    if "emergencia_forma_pagamento" in cols:
        op.drop_column("compras_pedidos", "emergencia_forma_pagamento")
