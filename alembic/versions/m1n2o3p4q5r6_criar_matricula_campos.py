"""criar e tocar: campos de matricula e e-mail do contribuinte

Revision ID: m1n2o3p4q5r6
Revises: l0m1n2o3p4q5
Create Date: 2026-12-21
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "m1n2o3p4q5r6"
down_revision = "l0m1n2o3p4q5"
branch_labels = None
depends_on = None


COLS_CONVIVENTES = (
    ("periodo_projeto", sa.String()),
    ("escola_matriculado", sa.Boolean()),
    ("escola_nome", sa.String()),
    ("escola_periodo", sa.String()),
    ("escola_rede", sa.String()),
    ("escola_nivel", sa.String()),
    ("escola_serie", sa.String()),
    ("possui_deficiencia", sa.Boolean()),
    ("deficiencia_qual", sa.Text()),
    ("deficiencia_laudo", sa.Boolean()),
    ("possui_neurodesenvolvimento", sa.Boolean()),
    ("neurodesenvolvimento_qual", sa.Text()),
    ("neurodesenvolvimento_laudo", sa.Boolean()),
    ("restricao_alimentar", sa.Text()),
)


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    cols_conv = {c["name"] for c in insp.get_columns("conviventes")}
    for nome, tipo in COLS_CONVIVENTES:
        if nome not in cols_conv:
            op.add_column("conviventes", sa.Column(nome, tipo, nullable=True))
    cols_contrib = {c["name"] for c in insp.get_columns("contribuintes")}
    if "email" not in cols_contrib:
        op.add_column("contribuintes", sa.Column("email", sa.String(), nullable=True))


def downgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    cols_contrib = {c["name"] for c in insp.get_columns("contribuintes")}
    if "email" in cols_contrib:
        op.drop_column("contribuintes", "email")
    cols_conv = {c["name"] for c in insp.get_columns("conviventes")}
    for nome, _ in reversed(COLS_CONVIVENTES):
        if nome in cols_conv:
            op.drop_column("conviventes", nome)
