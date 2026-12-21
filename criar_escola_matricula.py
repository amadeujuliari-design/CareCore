"""Matrícula em turma: no Criar a chamada usa só os alunos vinculados."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import AtividadeMatriculaDB, ConviventeDB


async def ids_matriculados(
    db: AsyncSession,
    atividade_id: str,
    restringir_sempre: bool = False,
) -> set[str] | None:
    ids = (
        await db.execute(
            select(AtividadeMatriculaDB.convivente_id).where(
                AtividadeMatriculaDB.atividade_id == atividade_id,
                AtividadeMatriculaDB.ativo.is_(True),
            )
        )
    ).scalars().all()
    if not ids:
        return set() if restringir_sempre else None
    return set(ids)


async def filtrar_conviventes_da_atividade(
    db: AsyncSession,
    atividade_id: str,
    conviventes: list[ConviventeDB],
    restringir_sempre: bool = False,
) -> list[ConviventeDB]:
    matriculados = await ids_matriculados(db, atividade_id, restringir_sempre)
    if matriculados is None:
        return conviventes
    return [item for item in conviventes if item.id in matriculados]


async def convivente_pode_frequentar(
    db: AsyncSession,
    atividade_id: str,
    convivente_id: str,
    restringir_sempre: bool = False,
) -> bool:
    matriculados = await ids_matriculados(db, atividade_id, restringir_sempre)
    if matriculados is None:
        return True
    return convivente_id in matriculados
