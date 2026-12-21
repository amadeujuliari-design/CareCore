"""criar e tocar: matricula, contribuintes, boletim e calendario

Revision ID: k9f0a1b2c3d4
Revises: j8e9f0a1b2c3
Create Date: 2026-12-21
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "k9f0a1b2c3d4"
down_revision = "j8e9f0a1b2c3"
branch_labels = None
depends_on = None


def _tabelas(insp) -> set[str]:
    return set(insp.get_table_names())


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    tabelas = _tabelas(insp)

    if "atividade_matriculas" not in tabelas:
        op.create_table(
            "atividade_matriculas",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("instituicao_id", sa.String(), sa.ForeignKey("instituicoes.id"), nullable=False),
            sa.Column("atividade_id", sa.String(), sa.ForeignKey("atividades.id"), nullable=False),
            sa.Column("convivente_id", sa.String(), sa.ForeignKey("conviventes.id"), nullable=False),
            sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("criado_em", sa.DateTime(), nullable=True),
            sa.UniqueConstraint("atividade_id", "convivente_id", name="uq_atividade_matricula_aluno"),
        )
        op.create_index("ix_atividade_matriculas_instituicao", "atividade_matriculas", ["instituicao_id"])
        op.create_index("ix_atividade_matriculas_convivente", "atividade_matriculas", ["convivente_id"])

    if "contribuintes" not in tabelas:
        op.create_table(
            "contribuintes",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("instituicao_id", sa.String(), sa.ForeignKey("instituicoes.id"), nullable=False),
            sa.Column("nome", sa.String(), nullable=False),
            sa.Column("cpf", sa.String(), nullable=True),
            sa.Column("telefone", sa.String(), nullable=True),
            sa.Column("status", sa.String(), nullable=False, server_default="cadastrado"),
            sa.Column("meio_pagamento", sa.String(), nullable=True),
            sa.Column("dia_vencimento", sa.Integer(), nullable=True),
            sa.Column("valor_mensal", sa.Float(), nullable=True),
            sa.Column("bolsa", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("apadrinhamento", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("origem", sa.String(), nullable=False, server_default="2026"),
            sa.Column("observacao", sa.Text(), nullable=True),
            sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("criado_em", sa.DateTime(), nullable=True),
            sa.Column("atualizado_em", sa.DateTime(), nullable=True),
        )
        op.create_index("ix_contribuintes_instituicao", "contribuintes", ["instituicao_id"])
        op.create_index("ix_contribuintes_instituicao_ativo", "contribuintes", ["instituicao_id", "ativo"])

    if "contribuinte_alunos" not in tabelas:
        op.create_table(
            "contribuinte_alunos",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("instituicao_id", sa.String(), sa.ForeignKey("instituicoes.id"), nullable=False),
            sa.Column("contribuinte_id", sa.String(), sa.ForeignKey("contribuintes.id"), nullable=False),
            sa.Column("convivente_id", sa.String(), sa.ForeignKey("conviventes.id"), nullable=False),
            sa.Column("papel", sa.String(), nullable=False, server_default="responsavel"),
            sa.Column("criado_em", sa.DateTime(), nullable=True),
            sa.UniqueConstraint("contribuinte_id", "convivente_id", "papel", name="uq_contribuinte_aluno_papel"),
        )
        op.create_index("ix_contribuinte_alunos_convivente", "contribuinte_alunos", ["convivente_id"])

    if "contribuicao_lancamentos" not in tabelas:
        op.create_table(
            "contribuicao_lancamentos",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("instituicao_id", sa.String(), sa.ForeignKey("instituicoes.id"), nullable=False),
            sa.Column("contribuinte_id", sa.String(), sa.ForeignKey("contribuintes.id"), nullable=False),
            sa.Column("competencia", sa.String(), nullable=False),
            sa.Column("valor", sa.Float(), nullable=True),
            sa.Column("pago", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("meio_pagamento", sa.String(), nullable=True),
            sa.Column("observacao", sa.Text(), nullable=True),
            sa.Column("criado_em", sa.DateTime(), nullable=True),
            sa.UniqueConstraint("contribuinte_id", "competencia", name="uq_contribuicao_competencia"),
        )
        op.create_index("ix_contribuicao_lancamentos_instituicao", "contribuicao_lancamentos", ["instituicao_id"])

    if "atividade_notas" not in tabelas:
        op.create_table(
            "atividade_notas",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("instituicao_id", sa.String(), sa.ForeignKey("instituicoes.id"), nullable=False),
            sa.Column("convivente_id", sa.String(), sa.ForeignKey("conviventes.id"), nullable=False),
            sa.Column("atividade_id", sa.String(), sa.ForeignKey("atividades.id"), nullable=True),
            sa.Column("periodo", sa.String(), nullable=False),
            sa.Column("componente", sa.String(), nullable=False),
            sa.Column("turma_rotulo", sa.String(), nullable=True),
            sa.Column("nota", sa.Float(), nullable=True),
            sa.Column("criado_em", sa.DateTime(), nullable=True),
            sa.Column("atualizado_em", sa.DateTime(), nullable=True),
            sa.UniqueConstraint(
                "convivente_id",
                "periodo",
                "componente",
                name="uq_atividade_nota_periodo_componente",
            ),
        )
        op.create_index("ix_atividade_notas_instituicao", "atividade_notas", ["instituicao_id"])
        op.create_index("ix_atividade_notas_convivente", "atividade_notas", ["convivente_id"])

    if "projeto_calendario_eventos" not in tabelas:
        op.create_table(
            "projeto_calendario_eventos",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("instituicao_id", sa.String(), sa.ForeignKey("instituicoes.id"), nullable=False),
            sa.Column("data", sa.Date(), nullable=False),
            sa.Column("titulo", sa.String(), nullable=False),
            sa.Column("cor", sa.String(), nullable=True),
            sa.Column("origem", sa.String(), nullable=True),
            sa.Column("criado_em", sa.DateTime(), nullable=True),
        )
        op.create_index(
            "ix_projeto_calendario_instituicao_data",
            "projeto_calendario_eventos",
            ["instituicao_id", "data"],
        )


def downgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    tabelas = _tabelas(insp)
    for nome in (
        "projeto_calendario_eventos",
        "atividade_notas",
        "contribuicao_lancamentos",
        "contribuinte_alunos",
        "contribuintes",
        "atividade_matriculas",
    ):
        if nome in tabelas:
            op.drop_table(nome)
