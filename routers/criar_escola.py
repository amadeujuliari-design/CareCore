"""Cadastro escolar exclusivo do CRIAR & TOCAR."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from atividades_agenda import parse_configuracao_agenda
from criar_escola_regras import (
    COMPONENTES_BOLETIM,
    DIA_VENCIMENTO_PADRAO,
    MODOS_BOLETIM,
    alerta_dois_meses,
    classificar_componente_turma,
    competencia_valida,
    competencias_entre,
    competencias_painel_pagamentos,
    gerar_periodos_boletim,
    nota_aprovada,
    periodo_corrente_turma,
    periodo_da_turma,
    projeto_eh_criar,
    rotulo_periodo_turma,
    situacao_pagamento,
)
from database import get_db
from models import (
    AtividadeDB,
    AtividadeMatriculaDB,
    AtividadeNotaDB,
    ContribuicaoLancamentoDB,
    ContribuinteAlunoDB,
    ContribuinteDB,
    ConviventeDB,
    CriarBoletimPeriodoDB,
    InstituicaoDB,
    ProjetoCalendarioEventoDB,
)
from routers.atividades import exigir_edicao_atividades, exigir_leitura_atividades
from routers.conviventes_helpers import agora_sao_paulo
from tenant_scope import obter_instituicao_escopo

router = APIRouter(prefix="/api/criar", tags=["Criar e Tocar"])

DIAS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]


class ContribuinteIn(BaseModel):
    nome: str
    cpf: Optional[str] = None
    telefone: Optional[str] = None
    email: Optional[str] = None
    status: str = "cadastrado"
    meio_pagamento: Optional[str] = None
    dia_vencimento: Optional[int] = DIA_VENCIMENTO_PADRAO
    valor_mensal: Optional[float] = None
    bolsa: bool = False
    apadrinhamento: bool = False
    origem: str = "2026"
    observacao: Optional[str] = None
    ativo: bool = True
    aluno_ids: list[str] = Field(default_factory=list)
    papel: str = "responsavel"


class LancamentoIn(BaseModel):
    competencia: str
    valor: Optional[float] = None
    pago: bool = False
    meio_pagamento: Optional[str] = None
    observacao: Optional[str] = None


class NotaIn(BaseModel):
    convivente_id: str
    periodo: str
    componente: str
    nota: Optional[float] = None
    turma_rotulo: Optional[str] = None
    atividade_id: Optional[str] = None


class NotaLoteItemIn(BaseModel):
    convivente_id: str
    nota: Optional[float] = None


class NotaLoteIn(BaseModel):
    periodo: str
    atividade_id: str
    itens: list[NotaLoteItemIn] = Field(default_factory=list)


class PeriodosBoletimIn(BaseModel):
    ano: int
    modo: str = "bimestral"


class MatriculaIn(BaseModel):
    convivente_ids: list[str]


class MatriculaAlunoIn(BaseModel):
    atividade_id: str
    convivente_id: str


class RemanejamentoIn(BaseModel):
    convivente_id: str
    origem_id: str
    destino_id: str


async def _projeto_criar(db: AsyncSession, usuario: dict) -> str:
    instituicao_id = obter_instituicao_escopo(usuario)
    projeto = await db.get(InstituicaoDB, instituicao_id)
    if not projeto or not projeto_eh_criar(projeto.nome_fantasia):
        raise HTTPException(status_code=404, detail="Este cadastro é do CRIAR & TOCAR.")
    return instituicao_id


def _hoje() -> date:
    return agora_sao_paulo().date()


def _dia_vencimento(valor: Optional[int]) -> int:
    if valor in (None, ""):
        return DIA_VENCIMENTO_PADRAO
    try:
        dia = int(valor)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="Informe o dia de vencimento entre 1 e 31.")
    if dia < 1 or dia > 31:
        raise HTTPException(status_code=400, detail="Informe o dia de vencimento entre 1 e 31.")
    return dia


async def _pagas_por_contribuintes(db: AsyncSession, contribuinte_ids: list[str]) -> dict[str, set[str]]:
    if not contribuinte_ids:
        return {}
    rows = (
        await db.execute(
            select(
                ContribuicaoLancamentoDB.contribuinte_id,
                ContribuicaoLancamentoDB.competencia,
            ).where(
                ContribuicaoLancamentoDB.contribuinte_id.in_(contribuinte_ids),
                ContribuicaoLancamentoDB.pago.is_(True),
            )
        )
    ).all()
    pagas: dict[str, set[str]] = defaultdict(set)
    for contribuinte_id, competencia in rows:
        pagas[contribuinte_id].add(competencia)
    return pagas


async def _alunos_por_contribuintes(db: AsyncSession, contribuinte_ids: list[str]) -> dict[str, list[dict]]:
    if not contribuinte_ids:
        return {}
    vinculos = (
        await db.execute(
            select(ContribuinteAlunoDB, ConviventeDB)
            .join(ConviventeDB, ConviventeDB.id == ContribuinteAlunoDB.convivente_id)
            .where(ContribuinteAlunoDB.contribuinte_id.in_(contribuinte_ids))
            .order_by(ConviventeDB.nome_completo.asc())
        )
    ).all()
    alunos: dict[str, list[dict]] = defaultdict(list)
    for vinculo, aluno in vinculos:
        alunos[vinculo.contribuinte_id].append(
            {
                "id": aluno.id,
                "nome": aluno.nome_completo,
                "status": aluno.status,
                "papel": vinculo.papel,
            }
        )
    return alunos


def _serial_contribuinte_com_mapas(
    item: ContribuinteDB,
    *,
    pagas_por: dict[str, set[str]],
    alunos_por: dict[str, list[dict]],
) -> dict:
    return {
        "id": item.id,
        "nome": item.nome,
        "cpf": item.cpf,
        "telefone": item.telefone,
        "email": item.email,
        "status": item.status,
        "meio_pagamento": item.meio_pagamento,
        "dia_vencimento": item.dia_vencimento,
        "valor_mensal": item.valor_mensal,
        "bolsa": item.bolsa,
        "apadrinhamento": item.apadrinhamento,
        "origem": item.origem,
        "observacao": item.observacao,
        "ativo": item.ativo,
        "alerta_dois_meses": alerta_dois_meses(
            hoje=_hoje(),
            dia_vencimento=item.dia_vencimento,
            bolsa=item.bolsa,
            apadrinhamento=item.apadrinhamento,
            ativo=item.ativo and item.origem != "2023",
            competencias_pagas=pagas_por.get(item.id, set()),
        ),
        "alunos": list(alunos_por.get(item.id, [])),
    }


async def _serial_contribuintes_lote(db: AsyncSession, itens: list[ContribuinteDB]) -> list[dict]:
    ids = [item.id for item in itens]
    pagas_por = await _pagas_por_contribuintes(db, ids)
    alunos_por = await _alunos_por_contribuintes(db, ids)
    return [
        _serial_contribuinte_com_mapas(item, pagas_por=pagas_por, alunos_por=alunos_por)
        for item in itens
    ]


async def _serial_contribuinte(db: AsyncSession, item: ContribuinteDB) -> dict:
    serializados = await _serial_contribuintes_lote(db, [item])
    return serializados[0]


async def _substituir_vinculos(
    db: AsyncSession,
    instituicao_id: str,
    contribuinte_id: str,
    aluno_ids: list[str],
    papel: str,
) -> None:
    atuais = (
        await db.execute(
            select(ContribuinteAlunoDB).where(ContribuinteAlunoDB.contribuinte_id == contribuinte_id)
        )
    ).scalars().all()
    for item in atuais:
        await db.delete(item)
    await db.flush()
    papel_limpo = papel if papel in {"responsavel", "padrinho", "proprio"} else "responsavel"
    vistos = set()
    for aluno_id in aluno_ids:
        if not aluno_id or aluno_id in vistos:
            continue
        aluno = await db.get(ConviventeDB, aluno_id)
        if not aluno or aluno.instituicao_id != instituicao_id:
            raise HTTPException(status_code=400, detail="Aluno não encontrado neste projeto.")
        vistos.add(aluno_id)
        db.add(
            ContribuinteAlunoDB(
                instituicao_id=instituicao_id,
                contribuinte_id=contribuinte_id,
                convivente_id=aluno_id,
                papel=papel_limpo,
            )
        )


@router.get("/contribuintes")
async def listar_contribuintes(
    origem: Optional[str] = None,
    busca: Optional[str] = None,
    status: Optional[str] = Query("Ativo"),
    limite: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_leitura_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    condicoes = [ContribuinteDB.instituicao_id == instituicao_id]
    if origem:
        condicoes.append(ContribuinteDB.origem == origem)
    else:
        condicoes.append(ContribuinteDB.origem != "2023")

    status_limpo = (status or "Ativo").strip().lower()
    if status_limpo in {"ativo", "ativos"}:
        condicoes.append(ContribuinteDB.ativo.is_(True))
    elif status_limpo in {"inativo", "inativos"}:
        condicoes.append(ContribuinteDB.ativo.is_(False))

    termo = (busca or "").strip()
    if termo:
        like = f"%{termo}%"
        ids_por_aluno = (
            select(ContribuinteAlunoDB.contribuinte_id)
            .join(ConviventeDB, ConviventeDB.id == ContribuinteAlunoDB.convivente_id)
            .where(
                ContribuinteAlunoDB.instituicao_id == instituicao_id,
                or_(
                    ConviventeDB.nome_completo.ilike(like),
                    ConviventeDB.nome_social.ilike(like),
                ),
            )
        )
        condicoes.append(
            or_(
                ContribuinteDB.nome.ilike(like),
                ContribuinteDB.cpf.ilike(like),
                ContribuinteDB.id.in_(ids_por_aluno),
            )
        )

    total = int(
        (
            await db.execute(select(func.count(ContribuinteDB.id)).where(*condicoes))
        ).scalar_one()
        or 0
    )
    itens = (
        await db.execute(
            select(ContribuinteDB)
            .where(*condicoes)
            .order_by(ContribuinteDB.nome.asc())
            .offset(offset)
            .limit(limite)
        )
    ).scalars().all()
    return {
        "items": await _serial_contribuintes_lote(db, list(itens)),
        "total": total,
        "limite": limite,
        "offset": offset,
        "has_more": offset + len(itens) < total,
    }


@router.get("/alunos-opcoes")
async def listar_alunos_opcoes(
    busca: Optional[str] = None,
    limite: int = Query(100, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_leitura_atividades),
):
    """Lista leve de alunos ativos para vincular no formulário de contribuinte."""
    instituicao_id = await _projeto_criar(db, usuario)
    condicoes = [
        ConviventeDB.instituicao_id == instituicao_id,
        ConviventeDB.status == "Ativo",
    ]
    termo = (busca or "").strip()
    if termo:
        like = f"%{termo}%"
        condicoes.append(
            or_(
                ConviventeDB.nome_completo.ilike(like),
                ConviventeDB.nome_social.ilike(like),
            )
        )
    rows = (
        await db.execute(
            select(
                ConviventeDB.id,
                ConviventeDB.nome_completo,
                ConviventeDB.nome_social,
                ConviventeDB.status,
            )
            .where(*condicoes)
            .order_by(ConviventeDB.nome_completo.asc())
            .limit(limite)
        )
    ).all()
    return {
        "items": [
            {
                "id": row.id,
                "nome_completo": row.nome_completo,
                "nome_social": row.nome_social,
                "status": row.status,
            }
            for row in rows
        ]
    }


@router.get("/contribuintes/pagamentos/relatorio")
async def relatorio_pagamentos(
    competencia_inicio: Optional[str] = None,
    competencia_fim: Optional[str] = None,
    situacao: Optional[str] = "todos",
    status: Optional[str] = "Ativo",
    origem: Optional[str] = "2026",
    tipo: Optional[str] = "todos",
    busca: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_leitura_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    hoje = _hoje()
    inicio = (competencia_inicio or f"{hoje.year:04d}-{hoje.month:02d}").strip()
    fim = (competencia_fim or inicio).strip()
    meses = competencias_entre(inicio, fim)
    if not meses:
        raise HTTPException(status_code=400, detail="Informe o período em competências válidas.")

    consulta = select(ContribuinteDB).where(ContribuinteDB.instituicao_id == instituicao_id)
    if origem == "2023":
        consulta = consulta.where(ContribuinteDB.origem == "2023")
    elif origem != "todos":
        consulta = consulta.where(ContribuinteDB.origem != "2023")
    if status == "Ativo":
        consulta = consulta.where(ContribuinteDB.ativo.is_(True))
    elif status == "Inativo":
        consulta = consulta.where(ContribuinteDB.ativo.is_(False))
    if tipo == "bolsa":
        consulta = consulta.where(ContribuinteDB.bolsa.is_(True))
    elif tipo == "apadrinhamento":
        consulta = consulta.where(ContribuinteDB.apadrinhamento.is_(True))
    elif tipo == "pagante":
        consulta = consulta.where(ContribuinteDB.bolsa.is_(False), ContribuinteDB.apadrinhamento.is_(False))
    contribuintes = (await db.execute(consulta.order_by(ContribuinteDB.nome.asc()))).scalars().all()

    ids = [item.id for item in contribuintes]
    lancamentos = []
    vinculos = []
    if ids:
        lancamentos = (
            await db.execute(
                select(ContribuicaoLancamentoDB).where(
                    ContribuicaoLancamentoDB.contribuinte_id.in_(ids),
                    ContribuicaoLancamentoDB.competencia.in_(meses),
                )
            )
        ).scalars().all()
        vinculos = (
            await db.execute(
                select(ContribuinteAlunoDB, ConviventeDB)
                .join(ConviventeDB, ConviventeDB.id == ContribuinteAlunoDB.convivente_id)
                .where(ContribuinteAlunoDB.contribuinte_id.in_(ids))
            )
        ).all()
    pagos = {(row.contribuinte_id, row.competencia): row for row in lancamentos}
    alunos_por = {}
    for vinculo, aluno in vinculos:
        alunos_por.setdefault(vinculo.contribuinte_id, []).append(aluno.nome_completo)

    termo = (busca or "").strip().lower()
    linhas = []
    for item in contribuintes:
        alunos = alunos_por.get(item.id, [])
        if termo and termo not in item.nome.lower() and not any(termo in nome.lower() for nome in alunos):
            continue
        for competencia in meses:
            lanc = pagos.get((item.id, competencia))
            pago = bool(lanc and lanc.pago)
            situacao_linha = situacao_pagamento(
                hoje=hoje,
                competencia=competencia,
                dia_vencimento=item.dia_vencimento,
                pago=pago,
            )
            if situacao == "pago" and not pago:
                continue
            if situacao == "nao_pago" and pago:
                continue
            if situacao == "em_atraso" and situacao_linha != "em_atraso":
                continue
            valor = lanc.valor if lanc and lanc.valor is not None else item.valor_mensal
            linhas.append({
                "contribuinte_id": item.id,
                "contribuinte": item.nome,
                "alunos": alunos,
                "competencia": competencia,
                "dia_vencimento": item.dia_vencimento or DIA_VENCIMENTO_PADRAO,
                "situacao": situacao_linha,
                "pago": pago,
                "valor": valor,
                "meio_pagamento": (lanc.meio_pagamento if lanc else None) or item.meio_pagamento,
                "bolsa": item.bolsa,
                "apadrinhamento": item.apadrinhamento,
                "ativo": item.ativo,
            })

    pagos_linhas = [linha for linha in linhas if linha["pago"]]
    abertos = [linha for linha in linhas if not linha["pago"]]
    atrasados = [linha for linha in linhas if linha["situacao"] == "em_atraso"]
    return {
        "competencia_inicio": inicio,
        "competencia_fim": fim,
        "totais": {
            "linhas": len(linhas),
            "pagos": len(pagos_linhas),
            "nao_pagos": len(abertos),
            "em_atraso": len(atrasados),
            "valor_pago": round(sum(float(linha["valor"] or 0) for linha in pagos_linhas), 2),
            "valor_em_aberto": round(sum(float(linha["valor"] or 0) for linha in abertos), 2),
        },
        "items": linhas,
    }


@router.post("/contribuintes")
async def criar_contribuinte(
    payload: ContribuinteIn,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_edicao_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    nome = payload.nome.strip()
    if not nome:
        raise HTTPException(status_code=400, detail="Informe o nome do contribuinte.")
    item = ContribuinteDB(
        instituicao_id=instituicao_id,
        nome=nome,
        cpf=(payload.cpf or "").strip() or None,
        telefone=(payload.telefone or "").strip() or None,
        email=(payload.email or "").strip() or None,
        status=payload.status or "cadastrado",
        meio_pagamento=payload.meio_pagamento,
        dia_vencimento=_dia_vencimento(payload.dia_vencimento),
        valor_mensal=payload.valor_mensal,
        bolsa=payload.bolsa,
        apadrinhamento=payload.apadrinhamento,
        origem=payload.origem or "2026",
        observacao=payload.observacao,
        ativo=payload.ativo,
        criado_em=agora_sao_paulo(),
        atualizado_em=agora_sao_paulo(),
    )
    db.add(item)
    await db.flush()
    await _substituir_vinculos(db, instituicao_id, item.id, payload.aluno_ids, payload.papel)
    await db.commit()
    await db.refresh(item)
    return await _serial_contribuinte(db, item)


@router.put("/contribuintes/{contribuinte_id}")
async def atualizar_contribuinte(
    contribuinte_id: str,
    payload: ContribuinteIn,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_edicao_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    item = await db.get(ContribuinteDB, contribuinte_id)
    if not item or item.instituicao_id != instituicao_id:
        raise HTTPException(status_code=404, detail="Contribuinte não encontrado.")
    item.nome = payload.nome.strip()
    item.cpf = (payload.cpf or "").strip() or None
    item.telefone = (payload.telefone or "").strip() or None
    item.email = (payload.email or "").strip() or None
    item.status = payload.status or item.status
    item.meio_pagamento = payload.meio_pagamento
    item.dia_vencimento = _dia_vencimento(payload.dia_vencimento)
    item.valor_mensal = payload.valor_mensal
    item.bolsa = payload.bolsa
    item.apadrinhamento = payload.apadrinhamento
    item.origem = payload.origem or item.origem
    item.observacao = payload.observacao
    item.ativo = payload.ativo
    item.atualizado_em = agora_sao_paulo()
    await _substituir_vinculos(db, instituicao_id, item.id, payload.aluno_ids, payload.papel)
    await db.commit()
    await db.refresh(item)
    return await _serial_contribuinte(db, item)


@router.get("/contribuintes/{contribuinte_id}/pagamentos")
async def pagamentos_do_contribuinte(
    contribuinte_id: str,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_leitura_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    item = await db.get(ContribuinteDB, contribuinte_id)
    if not item or item.instituicao_id != instituicao_id:
        raise HTTPException(status_code=404, detail="Contribuinte não encontrado.")
    hoje = _hoje()
    rows = (
        await db.execute(
            select(ContribuicaoLancamentoDB).where(ContribuicaoLancamentoDB.contribuinte_id == contribuinte_id)
        )
    ).scalars().all()
    por_mes = {row.competencia: row for row in rows}
    meses = competencias_painel_pagamentos(hoje, item.origem, set(por_mes))
    competencias = []
    for competencia in meses:
        lanc = por_mes.get(competencia)
        pago = bool(lanc and lanc.pago)
        competencias.append({
            "competencia": competencia,
            "pago": pago,
            "valor": lanc.valor if lanc and lanc.valor is not None else item.valor_mensal,
            "meio_pagamento": (lanc.meio_pagamento if lanc else None) or item.meio_pagamento,
            "situacao": situacao_pagamento(
                hoje=hoje,
                competencia=competencia,
                dia_vencimento=item.dia_vencimento,
                pago=pago,
            ),
        })
    return {
        "contribuinte": await _serial_contribuinte(db, item),
        "hoje": hoje.isoformat(),
        "competencias": competencias,
    }


@router.get("/contribuintes/{contribuinte_id}/lancamentos")
async def listar_lancamentos(
    contribuinte_id: str,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_leitura_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    item = await db.get(ContribuinteDB, contribuinte_id)
    if not item or item.instituicao_id != instituicao_id:
        raise HTTPException(status_code=404, detail="Contribuinte não encontrado.")
    rows = (
        await db.execute(
            select(ContribuicaoLancamentoDB)
            .where(ContribuicaoLancamentoDB.contribuinte_id == contribuinte_id)
            .order_by(ContribuicaoLancamentoDB.competencia.asc())
        )
    ).scalars().all()
    return {
        "items": [
            {
                "id": row.id,
                "competencia": row.competencia,
                "valor": row.valor,
                "pago": row.pago,
                "meio_pagamento": row.meio_pagamento,
                "observacao": row.observacao,
            }
            for row in rows
        ]
    }


@router.put("/contribuintes/{contribuinte_id}/lancamentos")
async def salvar_lancamento(
    contribuinte_id: str,
    payload: LancamentoIn,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_edicao_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    item = await db.get(ContribuinteDB, contribuinte_id)
    if not item or item.instituicao_id != instituicao_id:
        raise HTTPException(status_code=404, detail="Contribuinte não encontrado.")
    competencia = payload.competencia.strip()
    if not competencia_valida(competencia):
        raise HTTPException(status_code=400, detail="Competência deve estar em AAAA-MM.")
    atual = (
        await db.execute(
            select(ContribuicaoLancamentoDB).where(
                ContribuicaoLancamentoDB.contribuinte_id == contribuinte_id,
                ContribuicaoLancamentoDB.competencia == competencia,
            )
        )
    ).scalar_one_or_none()
    if atual is None:
        atual = ContribuicaoLancamentoDB(
            instituicao_id=instituicao_id,
            contribuinte_id=contribuinte_id,
            competencia=competencia,
            criado_em=agora_sao_paulo(),
        )
        db.add(atual)
    atual.valor = payload.valor if payload.valor is not None else item.valor_mensal
    atual.pago = payload.pago
    atual.meio_pagamento = payload.meio_pagamento or item.meio_pagamento
    atual.observacao = payload.observacao
    await db.commit()
    return {
        "ok": True,
        "competencia": atual.competencia,
        "pago": atual.pago,
        "valor": atual.valor,
    }


@router.get("/alunos/{convivente_id}/resumo")
async def resumo_aluno(
    convivente_id: str,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_leitura_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    aluno = await db.get(ConviventeDB, convivente_id)
    if not aluno or aluno.instituicao_id != instituicao_id:
        raise HTTPException(status_code=404, detail="Aluno não encontrado.")
    turmas = await _turmas_do_aluno(db, instituicao_id, convivente_id)
    vinculos = (
        await db.execute(
            select(ContribuinteAlunoDB, ContribuinteDB)
            .join(ContribuinteDB, ContribuinteDB.id == ContribuinteAlunoDB.contribuinte_id)
            .where(ContribuinteAlunoDB.convivente_id == convivente_id)
        )
    ).all()
    contribuintes = []
    for vinculo, contribuinte in vinculos:
        serial = await _serial_contribuinte(db, contribuinte)
        contribuintes.append(
            {
                "id": contribuinte.id,
                "nome": contribuinte.nome,
                "cpf": contribuinte.cpf,
                "telefone": contribuinte.telefone,
                "email": contribuinte.email,
                "valor_mensal": contribuinte.valor_mensal,
                "meio_pagamento": contribuinte.meio_pagamento,
                "dia_vencimento": contribuinte.dia_vencimento,
                "apadrinhamento": bool(contribuinte.apadrinhamento),
                "papel": vinculo.papel,
                "status": contribuinte.status,
                "origem": contribuinte.origem,
                "alerta_dois_meses": serial["alerta_dois_meses"],
            }
        )
    return {"turmas": turmas, "contribuintes": contribuintes}


async def _turmas_do_aluno(db: AsyncSession, instituicao_id: str, convivente_id: str) -> list[dict]:
    rows = (
        await db.execute(
            select(AtividadeDB)
            .join(AtividadeMatriculaDB, AtividadeMatriculaDB.atividade_id == AtividadeDB.id)
            .where(
                AtividadeMatriculaDB.convivente_id == convivente_id,
                AtividadeMatriculaDB.instituicao_id == instituicao_id,
                AtividadeMatriculaDB.ativo.is_(True),
                AtividadeDB.ativo.is_(True),
            )
            .order_by(AtividadeDB.nome.asc())
        )
    ).scalars().all()
    rows = _turmas_vigentes(rows)
    saida = []
    for atividade in rows:
        saida.append(
            {
                "id": atividade.id,
                "nome": atividade.nome,
                "horario": atividade.sisa_horario_padrao or "",
                "linha": _linha_turma(atividade),
            }
        )
    return saida


def _turmas_vigentes(atividades: list[AtividadeDB]) -> list[AtividadeDB]:
    hoje = _hoje()
    atuais = [
        item
        for item in atividades
        if (item.vigencia_inicio is None or item.vigencia_inicio <= hoje)
        and (item.vigencia_fim is None or item.vigencia_fim >= hoje)
    ]
    if atuais:
        return atuais
    futuras = [item for item in atividades if item.vigencia_inicio and item.vigencia_inicio > hoje]
    if not futuras:
        return atividades
    inicio = min(item.vigencia_inicio for item in futuras)
    return [item for item in futuras if item.vigencia_inicio == inicio]


def _linha_turma(atividade: AtividadeDB) -> str:
    import json

    dia = ""
    try:
        cfg = json.loads(atividade.configuracao_agenda or "{}")
        dias = cfg.get("dias_semana") or []
        if dias:
            dia = DIAS[int(dias[0])] if int(dias[0]) < len(DIAS) else ""
    except (TypeError, ValueError, json.JSONDecodeError):
        dia = ""
    horario = (atividade.sisa_horario_padrao or "").strip()
    partes = [atividade.nome]
    if dia:
        partes.append(dia)
    if horario:
        partes.append(horario)
    return " · ".join(partes)


@router.get("/turmas-carteirinha")
async def turmas_carteirinha(
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_leitura_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    rows = (
        await db.execute(
            select(AtividadeMatriculaDB.convivente_id, AtividadeDB)
            .join(AtividadeDB, AtividadeDB.id == AtividadeMatriculaDB.atividade_id)
            .where(
                AtividadeMatriculaDB.instituicao_id == instituicao_id,
                AtividadeMatriculaDB.ativo.is_(True),
                AtividadeDB.ativo.is_(True),
            )
            .order_by(AtividadeDB.nome.asc())
        )
    ).all()
    por_aluno: dict[str, list[AtividadeDB]] = {}
    for convivente_id, atividade in rows:
        por_aluno.setdefault(convivente_id, []).append(atividade)
    mapa = {
        convivente_id: [_linha_turma(item) for item in _turmas_vigentes(lista)]
        for convivente_id, lista in por_aluno.items()
    }
    return {"items": mapa}


@router.get("/atividades/{atividade_id}/matriculas")
async def listar_matriculas(
    atividade_id: str,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_leitura_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    atividade = await db.get(AtividadeDB, atividade_id)
    if not atividade or atividade.instituicao_id != instituicao_id:
        raise HTTPException(status_code=404, detail="Turma não encontrada.")
    rows = (
        await db.execute(
            select(ConviventeDB)
            .join(AtividadeMatriculaDB, AtividadeMatriculaDB.convivente_id == ConviventeDB.id)
            .where(
                AtividadeMatriculaDB.atividade_id == atividade_id,
                AtividadeMatriculaDB.ativo.is_(True),
            )
            .order_by(ConviventeDB.nome_completo.asc())
        )
    ).scalars().all()
    return {"items": [{"id": item.id, "nome": item.nome_completo, "status": item.status} for item in rows]}


@router.put("/atividades/{atividade_id}/matriculas")
async def salvar_matriculas(
    atividade_id: str,
    payload: MatriculaIn,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_edicao_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    atividade = await db.get(AtividadeDB, atividade_id)
    if not atividade or atividade.instituicao_id != instituicao_id:
        raise HTTPException(status_code=404, detail="Turma não encontrada.")
    atuais = (
        await db.execute(
            select(AtividadeMatriculaDB).where(AtividadeMatriculaDB.atividade_id == atividade_id)
        )
    ).scalars().all()
    for item in atuais:
        await db.delete(item)
    await db.flush()
    for aluno_id in payload.convivente_ids:
        aluno = await db.get(ConviventeDB, aluno_id)
        if not aluno or aluno.instituicao_id != instituicao_id:
            continue
        db.add(
            AtividadeMatriculaDB(
                instituicao_id=instituicao_id,
                atividade_id=atividade_id,
                convivente_id=aluno_id,
                ativo=True,
                criado_em=agora_sao_paulo(),
            )
        )
    await db.commit()
    return {"ok": True, "total": len(payload.convivente_ids)}


def _iso(valor: date | None) -> str | None:
    return valor.isoformat() if valor else None


async def _turma_criar(db: AsyncSession, instituicao_id: str, atividade_id: str) -> AtividadeDB:
    atividade = await db.get(AtividadeDB, atividade_id)
    if not atividade or atividade.instituicao_id != instituicao_id:
        raise HTTPException(status_code=404, detail="Turma não encontrada.")
    return atividade


async def _aluno_criar(db: AsyncSession, instituicao_id: str, convivente_id: str) -> ConviventeDB:
    aluno = await db.get(ConviventeDB, convivente_id)
    if not aluno or aluno.instituicao_id != instituicao_id:
        raise HTTPException(status_code=404, detail="Aluno não encontrado.")
    if aluno.status not in {"Ativo", "Em acolhimento"}:
        raise HTTPException(status_code=400, detail="Só aluno ativo pode entrar na turma.")
    return aluno


async def _matricula_ativa(
    db: AsyncSession,
    atividade_id: str,
    convivente_id: str,
) -> AtividadeMatriculaDB | None:
    return (
        await db.execute(
            select(AtividadeMatriculaDB).where(
                AtividadeMatriculaDB.atividade_id == atividade_id,
                AtividadeMatriculaDB.convivente_id == convivente_id,
            )
        )
    ).scalar_one_or_none()


async def _ativar_matricula(
    db: AsyncSession,
    instituicao_id: str,
    atividade_id: str,
    convivente_id: str,
) -> None:
    atual = await _matricula_ativa(db, atividade_id, convivente_id)
    if atual and atual.ativo:
        raise HTTPException(status_code=400, detail="Este aluno já está nesta turma.")
    if atual:
        atual.ativo = True
        return
    db.add(
        AtividadeMatriculaDB(
            instituicao_id=instituicao_id,
            atividade_id=atividade_id,
            convivente_id=convivente_id,
            ativo=True,
            criado_em=agora_sao_paulo(),
        )
    )


@router.get("/mapa-turmas")
async def mapa_turmas(
    periodo: str = "",
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_leitura_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    atividades = (
        await db.execute(
            select(AtividadeDB)
            .where(
                AtividadeDB.instituicao_id == instituicao_id,
                AtividadeDB.ativo.is_(True),
            )
            .order_by(AtividadeDB.nome.asc())
        )
    ).scalars().all()
    periodos = sorted({periodo_da_turma(item.vigencia_inicio, item.vigencia_fim) for item in atividades})
    periodo_escolhido = periodo.strip() or periodo_corrente_turma(_hoje())
    if periodo_escolhido not in periodos and periodos:
        periodo_escolhido = periodo_corrente_turma(_hoje())
        if periodo_escolhido not in periodos:
            periodo_escolhido = periodos[-1]
    turmas_periodo = [
        item for item in atividades
        if periodo_da_turma(item.vigencia_inicio, item.vigencia_fim) == periodo_escolhido
    ]
    ids = [item.id for item in turmas_periodo]
    alunos_por_turma: dict[str, list[dict]] = {item_id: [] for item_id in ids}
    if ids:
        rows = (
            await db.execute(
                select(AtividadeMatriculaDB.atividade_id, ConviventeDB)
                .join(ConviventeDB, ConviventeDB.id == AtividadeMatriculaDB.convivente_id)
                .where(
                    AtividadeMatriculaDB.atividade_id.in_(ids),
                    AtividadeMatriculaDB.ativo.is_(True),
                )
                .order_by(ConviventeDB.nome_completo.asc())
            )
        ).all()
        for atividade_id, aluno in rows:
            alunos_por_turma.setdefault(atividade_id, []).append(
                {"id": aluno.id, "nome": aluno.nome_completo, "status": aluno.status}
            )
    alunos_ativos = (
        await db.execute(
            select(ConviventeDB)
            .where(
                ConviventeDB.instituicao_id == instituicao_id,
                ConviventeDB.status.in_(("Ativo", "Em acolhimento")),
            )
            .order_by(ConviventeDB.nome_completo.asc())
        )
    ).scalars().all()
    return {
        "periodo": periodo_escolhido,
        "periodos": [{"valor": chave, "rotulo": rotulo_periodo_turma(chave)} for chave in periodos],
        "turmas": [
            {
                "id": item.id,
                "nome": item.nome,
                "configuracao_agenda": parse_configuracao_agenda(item.configuracao_agenda),
                "sisa_horario_padrao": item.sisa_horario_padrao or "",
                "vigencia_inicio": _iso(item.vigencia_inicio),
                "vigencia_fim": _iso(item.vigencia_fim),
                "periodo": periodo_da_turma(item.vigencia_inicio, item.vigencia_fim),
                "total_alunos": len(alunos_por_turma.get(item.id) or []),
                "alunos": alunos_por_turma.get(item.id) or [],
            }
            for item in turmas_periodo
        ],
        "alunos": [{"id": item.id, "nome": item.nome_completo} for item in alunos_ativos],
    }


@router.post("/mapa-turmas/incluir")
async def incluir_aluno_turma(
    payload: MatriculaAlunoIn,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_edicao_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    turma = await _turma_criar(db, instituicao_id, payload.atividade_id)
    if not turma.ativo:
        raise HTTPException(status_code=400, detail="Esta turma está inativa.")
    await _aluno_criar(db, instituicao_id, payload.convivente_id)
    await _ativar_matricula(db, instituicao_id, turma.id, payload.convivente_id)
    await db.commit()
    return {"ok": True}


@router.post("/mapa-turmas/retirar")
async def retirar_aluno_turma(
    payload: MatriculaAlunoIn,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_edicao_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    await _turma_criar(db, instituicao_id, payload.atividade_id)
    atual = await _matricula_ativa(db, payload.atividade_id, payload.convivente_id)
    if not atual or not atual.ativo:
        raise HTTPException(status_code=404, detail="Este aluno não está nesta turma.")
    atual.ativo = False
    await db.commit()
    return {"ok": True}


@router.post("/mapa-turmas/remanejar")
async def remanejar_aluno_turma(
    payload: RemanejamentoIn,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_edicao_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    if payload.origem_id == payload.destino_id:
        raise HTTPException(status_code=400, detail="Escolha outra turma para o remanejamento.")
    origem = await _turma_criar(db, instituicao_id, payload.origem_id)
    destino = await _turma_criar(db, instituicao_id, payload.destino_id)
    if not destino.ativo:
        raise HTTPException(status_code=400, detail="A turma de destino está inativa.")
    if periodo_da_turma(origem.vigencia_inicio, origem.vigencia_fim) != periodo_da_turma(
        destino.vigencia_inicio, destino.vigencia_fim
    ):
        raise HTTPException(status_code=400, detail="O remanejamento fica no mesmo semestre.")
    await _aluno_criar(db, instituicao_id, payload.convivente_id)
    atual = await _matricula_ativa(db, origem.id, payload.convivente_id)
    if not atual or not atual.ativo:
        raise HTTPException(status_code=404, detail="Este aluno não está na turma de origem.")
    atual.ativo = False
    destino_atual = await _matricula_ativa(db, destino.id, payload.convivente_id)
    if not destino_atual or not destino_atual.ativo:
        await _ativar_matricula(db, instituicao_id, destino.id, payload.convivente_id)
    await db.commit()
    return {"ok": True}


def _normalizar_componente_boletim(valor: str | None) -> str:
    texto = str(valor or "").strip().lower()
    if texto in {"teorica", "teórica"}:
        return "teoria"
    if texto in COMPONENTES_BOLETIM:
        return texto
    raise HTTPException(status_code=400, detail="Componente inválido.")


def _validar_nota_boletim(nota: Optional[float]) -> Optional[float]:
    if nota is None:
        return None
    try:
        valor = float(nota)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="Informe uma nota numérica.")
    if valor < 0 or valor > 10:
        raise HTTPException(status_code=400, detail="A nota deve ficar entre 0 e 10.")
    return round(valor, 2)


async def _periodos_boletim_instituicao(
    db: AsyncSession,
    instituicao_id: str,
    *,
    ano: int | None = None,
) -> list[dict]:
    query = select(CriarBoletimPeriodoDB).where(
        CriarBoletimPeriodoDB.instituicao_id == instituicao_id,
        CriarBoletimPeriodoDB.ativo.is_(True),
    )
    if ano is not None:
        query = query.where(CriarBoletimPeriodoDB.ano == ano)
    rows = (
        await db.execute(
            query.order_by(
                CriarBoletimPeriodoDB.ano.asc(),
                CriarBoletimPeriodoDB.ordem.asc(),
                CriarBoletimPeriodoDB.codigo.asc(),
            )
        )
    ).scalars().all()
    configurados = [
        {
            "codigo": item.codigo,
            "rotulo": item.rotulo,
            "modo": item.modo,
            "ano": item.ano,
            "ordem": item.ordem,
            "origem": "configurado",
        }
        for item in rows
    ]
    codigos = {item["codigo"] for item in configurados}
    notas_periodos = (
        await db.execute(
            select(AtividadeNotaDB.periodo)
            .where(AtividadeNotaDB.instituicao_id == instituicao_id)
            .distinct()
            .order_by(AtividadeNotaDB.periodo.asc())
        )
    ).scalars().all()
    for codigo in notas_periodos:
        if codigo in codigos:
            continue
        if ano is not None:
            prefixo = f"{ano:04d}"
            if not str(codigo).startswith(prefixo):
                continue
        configurados.append(
            {
                "codigo": codigo,
                "rotulo": codigo,
                "modo": "legado",
                "ano": int(str(codigo)[:4]) if str(codigo)[:4].isdigit() else None,
                "ordem": 999,
                "origem": "nota",
            }
        )
        codigos.add(codigo)
    return configurados


async def _upsert_nota_boletim(
    db: AsyncSession,
    *,
    instituicao_id: str,
    convivente_id: str,
    periodo: str,
    componente: str,
    nota: Optional[float],
    turma_rotulo: Optional[str] = None,
    atividade_id: Optional[str] = None,
) -> AtividadeNotaDB:
    atual = (
        await db.execute(
            select(AtividadeNotaDB).where(
                AtividadeNotaDB.convivente_id == convivente_id,
                AtividadeNotaDB.periodo == periodo,
                AtividadeNotaDB.componente == componente,
            )
        )
    ).scalar_one_or_none()
    if atual is None:
        atual = AtividadeNotaDB(
            instituicao_id=instituicao_id,
            convivente_id=convivente_id,
            periodo=periodo,
            componente=componente,
            criado_em=agora_sao_paulo(),
        )
        db.add(atual)
    atual.nota = nota
    if turma_rotulo is not None:
        atual.turma_rotulo = turma_rotulo
    if atividade_id is not None:
        atual.atividade_id = atividade_id
    atual.atualizado_em = agora_sao_paulo()
    return atual


@router.get("/boletim/periodos")
async def listar_periodos_boletim(
    ano: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_leitura_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    periodos = await _periodos_boletim_instituicao(db, instituicao_id, ano=ano)
    return {
        "modos": list(MODOS_BOLETIM),
        "componentes": list(COMPONENTES_BOLETIM),
        "periodos": periodos,
    }


@router.post("/boletim/periodos")
async def gerar_periodos_boletim_api(
    payload: PeriodosBoletimIn,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_edicao_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    try:
        gerados = gerar_periodos_boletim(payload.ano, payload.modo)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    existentes = {
        item.codigo: item
        for item in (
            await db.execute(
                select(CriarBoletimPeriodoDB).where(
                    CriarBoletimPeriodoDB.instituicao_id == instituicao_id,
                    CriarBoletimPeriodoDB.ano == payload.ano,
                )
            )
        ).scalars().all()
    }
    criados = 0
    reativados = 0
    for item in gerados:
        atual = existentes.get(item["codigo"])
        if atual is None:
            db.add(
                CriarBoletimPeriodoDB(
                    instituicao_id=instituicao_id,
                    codigo=item["codigo"],
                    rotulo=item["rotulo"],
                    modo=item["modo"],
                    ano=item["ano"],
                    ordem=item["ordem"],
                    ativo=True,
                    criado_em=agora_sao_paulo(),
                )
            )
            criados += 1
            continue
        atual.rotulo = item["rotulo"]
        atual.modo = item["modo"]
        atual.ordem = item["ordem"]
        if not atual.ativo:
            atual.ativo = True
            reativados += 1
    await db.commit()
    periodos = await _periodos_boletim_instituicao(db, instituicao_id, ano=payload.ano)
    return {
        "ok": True,
        "criados": criados,
        "reativados": reativados,
        "periodos": periodos,
    }


@router.get("/boletim/turmas")
async def listar_turmas_boletim(
    periodo: str = "",
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_leitura_atividades),
):
    """Lista turmas no mesmo padrão do mapa: nome · dia · horário · semestre."""
    instituicao_id = await _projeto_criar(db, usuario)
    rows = (
        await db.execute(
            select(AtividadeDB)
            .where(AtividadeDB.instituicao_id == instituicao_id, AtividadeDB.ativo.is_(True))
            .order_by(AtividadeDB.nome.asc())
        )
    ).scalars().all()
    periodos = sorted({periodo_da_turma(item.vigencia_inicio, item.vigencia_fim) for item in rows})
    periodo_escolhido = periodo.strip() or periodo_corrente_turma(_hoje())
    if periodo_escolhido not in periodos and periodos:
        periodo_escolhido = periodo_corrente_turma(_hoje())
        if periodo_escolhido not in periodos:
            periodo_escolhido = periodos[-1]
    turmas_periodo = [
        item for item in rows
        if periodo_da_turma(item.vigencia_inicio, item.vigencia_fim) == periodo_escolhido
    ]
    return {
        "periodo": periodo_escolhido,
        "periodos": [{"valor": chave, "rotulo": rotulo_periodo_turma(chave)} for chave in periodos],
        "items": [
            {
                "id": item.id,
                "nome": item.nome,
                "rotulo": _linha_turma(item),
                "configuracao_agenda": parse_configuracao_agenda(item.configuracao_agenda),
                "sisa_horario_padrao": item.sisa_horario_padrao or "",
                "vigencia_inicio": _iso(item.vigencia_inicio),
                "vigencia_fim": _iso(item.vigencia_fim),
                "periodo": periodo_da_turma(item.vigencia_inicio, item.vigencia_fim),
                "componente": classificar_componente_turma(item.nome),
            }
            for item in turmas_periodo
        ],
    }


@router.get("/boletim/lancamento")
async def listar_lancamento_boletim(
    periodo: str,
    atividade_id: str,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_leitura_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    if not periodo.strip():
        raise HTTPException(status_code=400, detail="Informe o período.")
    atividade = await db.get(AtividadeDB, atividade_id)
    if not atividade or atividade.instituicao_id != instituicao_id:
        raise HTTPException(status_code=404, detail="Turma não encontrada.")
    componente = classificar_componente_turma(atividade.nome)
    alunos = (
        await db.execute(
            select(ConviventeDB)
            .join(AtividadeMatriculaDB, AtividadeMatriculaDB.convivente_id == ConviventeDB.id)
            .where(
                AtividadeMatriculaDB.atividade_id == atividade_id,
                AtividadeMatriculaDB.ativo.is_(True),
            )
            .order_by(ConviventeDB.nome_completo.asc())
        )
    ).scalars().all()
    notas = (
        await db.execute(
            select(AtividadeNotaDB).where(
                AtividadeNotaDB.instituicao_id == instituicao_id,
                AtividadeNotaDB.periodo == periodo,
                AtividadeNotaDB.componente == componente,
                AtividadeNotaDB.convivente_id.in_([aluno.id for aluno in alunos] or ["__nenhum__"]),
            )
        )
    ).scalars().all()
    por_aluno = {item.convivente_id: item for item in notas}
    return {
        "periodo": periodo,
        "atividade_id": atividade.id,
        "turma": _linha_turma(atividade),
        "componente": componente,
        "items": [
            {
                "id": aluno.id,
                "nome": aluno.nome_completo,
                "status": aluno.status,
                "nota": por_aluno[aluno.id].nota if aluno.id in por_aluno else None,
                "aprovado": nota_aprovada(por_aluno[aluno.id].nota if aluno.id in por_aluno else None),
            }
            for aluno in alunos
        ],
    }


@router.put("/boletim/lote")
async def salvar_boletim_lote(
    payload: NotaLoteIn,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_edicao_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    periodo = payload.periodo.strip()
    if not periodo:
        raise HTTPException(status_code=400, detail="Informe o período.")
    atividade = await db.get(AtividadeDB, payload.atividade_id)
    if not atividade or atividade.instituicao_id != instituicao_id:
        raise HTTPException(status_code=404, detail="Turma não encontrada.")
    componente = classificar_componente_turma(atividade.nome)
    turma_rotulo = _linha_turma(atividade)
    salvos = 0
    for item in payload.itens:
        aluno = await db.get(ConviventeDB, item.convivente_id)
        if not aluno or aluno.instituicao_id != instituicao_id:
            continue
        await _upsert_nota_boletim(
            db,
            instituicao_id=instituicao_id,
            convivente_id=aluno.id,
            periodo=periodo,
            componente=componente,
            nota=_validar_nota_boletim(item.nota),
            turma_rotulo=turma_rotulo,
            atividade_id=atividade.id,
        )
        salvos += 1
    await db.commit()
    return {"ok": True, "salvos": salvos, "componente": componente}


@router.get("/boletim")
async def listar_boletim(
    periodo: str = "",
    ano: Optional[int] = None,
    atividade_id: str = "",
    busca: str = "",
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_leitura_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    periodos_meta = await _periodos_boletim_instituicao(db, instituicao_id, ano=ano)
    periodos = [item["codigo"] for item in periodos_meta]
    periodo_atual = periodo or (periodos[-1] if periodos else "")
    if not periodo_atual:
        return {
            "periodo": "",
            "periodos": [],
            "periodos_detalhe": [],
            "componentes": list(COMPONENTES_BOLETIM),
            "items": [],
            "grade": [],
            "filtro_turma": None,
        }

    turma_filtro = None
    ids_turma: set[str] | None = None
    if atividade_id.strip():
        atividade = await db.get(AtividadeDB, atividade_id.strip())
        if not atividade or atividade.instituicao_id != instituicao_id:
            raise HTTPException(status_code=404, detail="Turma não encontrada.")
        turma_filtro = {
            "id": atividade.id,
            "nome": atividade.nome,
            "rotulo": _linha_turma(atividade),
            "componente": classificar_componente_turma(atividade.nome),
        }
        ids_turma = {
            aluno.id
            for aluno in (
                await db.execute(
                    select(ConviventeDB)
                    .join(AtividadeMatriculaDB, AtividadeMatriculaDB.convivente_id == ConviventeDB.id)
                    .where(
                        AtividadeMatriculaDB.atividade_id == atividade.id,
                        AtividadeMatriculaDB.ativo.is_(True),
                    )
                    .order_by(ConviventeDB.nome_completo.asc())
                )
            ).scalars().all()
        }

    rows = (
        await db.execute(
            select(AtividadeNotaDB, ConviventeDB)
            .join(ConviventeDB, ConviventeDB.id == AtividadeNotaDB.convivente_id)
            .where(
                AtividadeNotaDB.instituicao_id == instituicao_id,
                AtividadeNotaDB.periodo == periodo_atual,
            )
            .order_by(ConviventeDB.nome_completo.asc(), AtividadeNotaDB.componente.asc())
        )
    ).all()
    agrupado: dict[str, dict] = {}

    def _item_aluno(aluno: ConviventeDB) -> dict:
        return agrupado.setdefault(
            aluno.id,
            {
                "id": aluno.id,
                "nome": aluno.nome_completo,
                "notas": [],
                "por_componente": {chave: None for chave in COMPONENTES_BOLETIM},
                "turmas": {chave: None for chave in COMPONENTES_BOLETIM},
            },
        )

    if ids_turma is not None:
        alunos_turma = (
            await db.execute(
                select(ConviventeDB)
                .where(ConviventeDB.id.in_(ids_turma or ["__nenhum__"]))
                .order_by(ConviventeDB.nome_completo.asc())
            )
        ).scalars().all()
        for aluno in alunos_turma:
            _item_aluno(aluno)

    for nota, aluno in rows:
        if ids_turma is not None and aluno.id not in ids_turma:
            continue
        componente = nota.componente if nota.componente in COMPONENTES_BOLETIM else (
            "teoria" if nota.componente in {"teorica", "teórica"} else nota.componente
        )
        item = _item_aluno(aluno)
        item["notas"].append(
            {
                "componente": componente,
                "turma": nota.turma_rotulo,
                "nota": nota.nota,
                "aprovado": nota_aprovada(nota.nota),
            }
        )
        if componente in item["por_componente"]:
            item["por_componente"][componente] = nota.nota
            item["turmas"][componente] = nota.turma_rotulo

    termo = " ".join(str(busca or "").lower().split())
    items = list(agrupado.values())
    if termo:
        items = [item for item in items if termo in str(item.get("nome") or "").lower()]
    items.sort(key=lambda item: str(item.get("nome") or "").lower())

    periodos_grade = [item for item in periodos_meta if not ano or item.get("ano") == ano]
    if not periodos_grade and periodo_atual:
        periodos_grade = [{"codigo": periodo_atual, "rotulo": periodo_atual}]
    codigos_grade = [item["codigo"] for item in periodos_grade] or [periodo_atual]
    rows_grade = (
        await db.execute(
            select(AtividadeNotaDB, ConviventeDB)
            .join(ConviventeDB, ConviventeDB.id == AtividadeNotaDB.convivente_id)
            .where(
                AtividadeNotaDB.instituicao_id == instituicao_id,
                AtividadeNotaDB.periodo.in_(codigos_grade),
            )
            .order_by(ConviventeDB.nome_completo.asc())
        )
    ).all()
    grade_map: dict[str, dict] = {}
    for nota, aluno in rows_grade:
        if ids_turma is not None and aluno.id not in ids_turma:
            continue
        componente = nota.componente if nota.componente in COMPONENTES_BOLETIM else (
            "teoria" if nota.componente in {"teorica", "teórica"} else nota.componente
        )
        if componente not in COMPONENTES_BOLETIM:
            continue
        item = grade_map.setdefault(
            aluno.id,
            {
                "id": aluno.id,
                "nome": aluno.nome_completo,
                "periodos": {
                    codigo: {chave: None for chave in COMPONENTES_BOLETIM}
                    for codigo in codigos_grade
                },
            },
        )
        if nota.periodo in item["periodos"]:
            item["periodos"][nota.periodo][componente] = nota.nota

    if termo:
        grade_items = [item for item in grade_map.values() if termo in str(item.get("nome") or "").lower()]
    else:
        grade_items = list(grade_map.values())
    grade_items.sort(key=lambda item: str(item.get("nome") or "").lower())

    return {
        "periodo": periodo_atual,
        "periodos": periodos,
        "periodos_detalhe": periodos_meta,
        "componentes": list(COMPONENTES_BOLETIM),
        "items": items,
        "filtro_turma": turma_filtro,
        "grade": {
            "periodos": periodos_grade,
            "componentes": list(COMPONENTES_BOLETIM),
            "items": grade_items,
        },
    }


@router.put("/boletim")
async def salvar_nota(
    payload: NotaIn,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_edicao_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    aluno = await db.get(ConviventeDB, payload.convivente_id)
    if not aluno or aluno.instituicao_id != instituicao_id:
        raise HTTPException(status_code=404, detail="Aluno não encontrado.")
    periodo = payload.periodo.strip()
    if not periodo:
        raise HTTPException(status_code=400, detail="Informe o período.")
    componente = _normalizar_componente_boletim(payload.componente)
    await _upsert_nota_boletim(
        db,
        instituicao_id=instituicao_id,
        convivente_id=payload.convivente_id,
        periodo=periodo,
        componente=componente,
        nota=_validar_nota_boletim(payload.nota),
        turma_rotulo=payload.turma_rotulo,
        atividade_id=payload.atividade_id,
    )
    await db.commit()
    return {"ok": True}


class CalendarioEventoIn(BaseModel):
    data: str
    data_fim: Optional[str] = None
    titulo: str
    cor: Optional[str] = None


TIPOS_CALENDARIO_CRIAR = [
    {"titulo": "Feriados", "cor": "#e53935"},
    {"titulo": "Recesso escolar", "cor": "#fdd835"},
    {"titulo": "Parada pedagógica", "cor": "#f48fb1"},
    {"titulo": "Início das aulas", "cor": "#7e57c2"},
    {"titulo": "Reunião de pais / Rematrícula", "cor": "#d81b60"},
    {"titulo": "Provas Teóricas", "cor": "#aed581"},
    {"titulo": "Provas Prática", "cor": "#2e7d32"},
    {"titulo": "Apresentação das classes", "cor": "#4fc3f7"},
    {"titulo": "Concerto / apresentação", "cor": "#1e88e5"},
    {"titulo": "Formatura", "cor": "#6d4c41"},
    {"titulo": "Matrículas", "cor": "#43a047"},
    {"titulo": "Outro compromisso", "cor": "#db4815"},
]


def _parse_data_calendario(valor: str, rotulo: str = "data") -> date:
    texto = str(valor or "").strip()[:10]
    try:
        return date.fromisoformat(texto)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Informe a {rotulo} no formato AAAA-MM-DD.") from exc


def _serial_evento_calendario(item: ProjetoCalendarioEventoDB) -> dict:
    return {
        "id": item.id,
        "data": item.data.isoformat(),
        "titulo": item.titulo,
        "cor": item.cor,
        "origem": item.origem,
    }


def _datas_intervalo_calendario(inicio: date, fim: date) -> list[date]:
    if fim < inicio:
        raise HTTPException(status_code=400, detail="A data final não pode ser anterior à inicial.")
    dias = (fim - inicio).days
    if dias > 62:
        raise HTTPException(status_code=400, detail="O intervalo máximo é de 62 dias.")
    return [inicio + timedelta(days=offset) for offset in range(dias + 1)]


@router.get("/calendario")
async def listar_calendario(
    ano: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_leitura_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    consulta = select(ProjetoCalendarioEventoDB).where(
        ProjetoCalendarioEventoDB.instituicao_id == instituicao_id
    )
    if ano is not None:
        if ano < 2000 or ano > 2100:
            raise HTTPException(status_code=400, detail="Ano inválido.")
        consulta = consulta.where(
            ProjetoCalendarioEventoDB.data >= date(ano, 1, 1),
            ProjetoCalendarioEventoDB.data <= date(ano, 12, 31),
        )
    rows = (
        await db.execute(
            consulta.order_by(ProjetoCalendarioEventoDB.data.asc(), ProjetoCalendarioEventoDB.titulo.asc())
        )
    ).scalars().all()
    return {
        "tipos": TIPOS_CALENDARIO_CRIAR,
        "items": [_serial_evento_calendario(item) for item in rows],
    }


@router.post("/calendario")
async def criar_evento_calendario(
    payload: CalendarioEventoIn,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_edicao_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    titulo = " ".join(str(payload.titulo or "").split())
    if not titulo:
        raise HTTPException(status_code=400, detail="Informe o título do compromisso.")
    inicio = _parse_data_calendario(payload.data, "data inicial")
    fim = _parse_data_calendario(payload.data_fim, "data final") if payload.data_fim else inicio
    datas = _datas_intervalo_calendario(inicio, fim)
    cor = (payload.cor or "").strip() or None
    criados = []
    agora = agora_sao_paulo()
    for dia in datas:
        item = ProjetoCalendarioEventoDB(
            instituicao_id=instituicao_id,
            data=dia,
            titulo=titulo,
            cor=cor,
            origem="manual",
            criado_em=agora,
        )
        db.add(item)
        criados.append(item)
    await db.commit()
    for item in criados:
        await db.refresh(item)
    return {"ok": True, "items": [_serial_evento_calendario(item) for item in criados]}


@router.put("/calendario/{evento_id}")
async def atualizar_evento_calendario(
    evento_id: str,
    payload: CalendarioEventoIn,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_edicao_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    item = await db.get(ProjetoCalendarioEventoDB, evento_id)
    if not item or item.instituicao_id != instituicao_id:
        raise HTTPException(status_code=404, detail="Evento não encontrado.")
    titulo = " ".join(str(payload.titulo or "").split())
    if not titulo:
        raise HTTPException(status_code=400, detail="Informe o título do compromisso.")
    item.data = _parse_data_calendario(payload.data)
    item.titulo = titulo
    item.cor = (payload.cor or "").strip() or None
    item.origem = item.origem or "manual"
    await db.commit()
    await db.refresh(item)
    return {"ok": True, "item": _serial_evento_calendario(item)}


@router.delete("/calendario/{evento_id}")
async def excluir_evento_calendario(
    evento_id: str,
    db: AsyncSession = Depends(get_db),
    usuario: dict = Depends(exigir_edicao_atividades),
):
    instituicao_id = await _projeto_criar(db, usuario)
    item = await db.get(ProjetoCalendarioEventoDB, evento_id)
    if not item or item.instituicao_id != instituicao_id:
        raise HTTPException(status_code=404, detail="Evento não encontrado.")
    await db.delete(item)
    await db.commit()
    return {"ok": True}
