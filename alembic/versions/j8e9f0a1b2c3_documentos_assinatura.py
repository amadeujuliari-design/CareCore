"""modulo documentos para assinatura (tabelas)

Revision ID: j8e9f0a1b2c3
Revises: i7d8e9f0a1b2
Create Date: 2026-12-15
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "j8e9f0a1b2c3"
down_revision = "i7d8e9f0a1b2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    tabelas = set(insp.get_table_names())

    if "documentos_assinatura" not in tabelas:
        op.create_table(
            "documentos_assinatura",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("organizacao_id", sa.String(), sa.ForeignKey("organizacoes.id"), nullable=False),
            sa.Column("instituicao_id", sa.String(), sa.ForeignKey("instituicoes.id"), nullable=False),
            sa.Column("titulo", sa.String(), nullable=False),
            sa.Column("descricao", sa.Text(), nullable=True),
            sa.Column("status", sa.String(), nullable=False, server_default="pendente"),
            sa.Column("precisa_rubrica", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("rubrica_aplicada", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("nome_arquivo", sa.String(), nullable=False),
            sa.Column("caminho_arquivo", sa.String(), nullable=False),
            sa.Column("content_type", sa.String(), nullable=True),
            sa.Column("tamanho_bytes", sa.Integer(), nullable=True),
            sa.Column("nome_arquivo_trabalho", sa.String(), nullable=True),
            sa.Column("caminho_arquivo_trabalho", sa.String(), nullable=True),
            sa.Column("nome_arquivo_assinado", sa.String(), nullable=True),
            sa.Column("caminho_arquivo_assinado", sa.String(), nullable=True),
            sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("criado_por_id", sa.String(), sa.ForeignKey("usuarios.id"), nullable=True),
            sa.Column("criado_em", sa.DateTime(), nullable=True),
            sa.Column("rubricado_por_id", sa.String(), sa.ForeignKey("usuarios.id"), nullable=True),
            sa.Column("rubricado_em", sa.DateTime(), nullable=True),
            sa.Column("assinado_por_id", sa.String(), sa.ForeignKey("usuarios.id"), nullable=True),
            sa.Column("assinado_em", sa.DateTime(), nullable=True),
            sa.Column("cancelado_por_id", sa.String(), sa.ForeignKey("usuarios.id"), nullable=True),
            sa.Column("cancelado_em", sa.DateTime(), nullable=True),
        )
        op.create_index(
            "ix_doc_assinatura_org_status",
            "documentos_assinatura",
            ["organizacao_id", "status"],
        )
        op.create_index(
            "ix_doc_assinatura_instituicao",
            "documentos_assinatura",
            ["instituicao_id"],
        )

    if "documentos_assinatura_eventos" not in tabelas:
        op.create_table(
            "documentos_assinatura_eventos",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column(
                "documento_id",
                sa.String(),
                sa.ForeignKey("documentos_assinatura.id"),
                nullable=False,
            ),
            sa.Column("tipo", sa.String(), nullable=False),
            sa.Column("texto", sa.Text(), nullable=True),
            sa.Column("usuario_id", sa.String(), sa.ForeignKey("usuarios.id"), nullable=True),
            sa.Column("status_anterior", sa.String(), nullable=True),
            sa.Column("status_novo", sa.String(), nullable=True),
            sa.Column("criado_em", sa.DateTime(), nullable=True),
        )
        op.create_index(
            "ix_doc_assinatura_evento_doc",
            "documentos_assinatura_eventos",
            ["documento_id"],
        )


def downgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    tabelas = set(insp.get_table_names())
    if "documentos_assinatura_eventos" in tabelas:
        op.drop_index("ix_doc_assinatura_evento_doc", table_name="documentos_assinatura_eventos")
        op.drop_table("documentos_assinatura_eventos")
    if "documentos_assinatura" in tabelas:
        op.drop_index("ix_doc_assinatura_instituicao", table_name="documentos_assinatura")
        op.drop_index("ix_doc_assinatura_org_status", table_name="documentos_assinatura")
        op.drop_table("documentos_assinatura")
