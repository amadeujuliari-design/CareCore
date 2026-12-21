"""criar e tocar: periodos do boletim

Revision ID: l0m1n2o3p4q5
Revises: k9f0a1b2c3d4
Create Date: 2026-12-21
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "l0m1n2o3p4q5"
down_revision = "k9f0a1b2c3d4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    tabelas = set(insp.get_table_names())
    if "criar_boletim_periodos" in tabelas:
        return
    op.create_table(
        "criar_boletim_periodos",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("instituicao_id", sa.String(), sa.ForeignKey("instituicoes.id"), nullable=False),
        sa.Column("codigo", sa.String(), nullable=False),
        sa.Column("rotulo", sa.String(), nullable=False),
        sa.Column("modo", sa.String(), nullable=False, server_default="bimestral"),
        sa.Column("ano", sa.Integer(), nullable=False),
        sa.Column("ordem", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("criado_em", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("instituicao_id", "codigo", name="uq_criar_boletim_periodo_codigo"),
    )
    op.create_index(
        "ix_criar_boletim_periodos_instituicao",
        "criar_boletim_periodos",
        ["instituicao_id"],
    )


def downgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    if "criar_boletim_periodos" not in set(insp.get_table_names()):
        return
    op.drop_index("ix_criar_boletim_periodos_instituicao", table_name="criar_boletim_periodos")
    op.drop_table("criar_boletim_periodos")
