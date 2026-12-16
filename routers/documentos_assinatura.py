"""API do módulo Documentos para assinatura."""

from __future__ import annotations

import asyncio
import io
import logging
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from compras_assinatura_pdf import carimbar_assinatura_pdf
from compras_pedido_fluxo import ler_bytes_anexo
from database import get_db
from documentos_assinatura_aviso import avisar_documento_enviado, encaminhar_documento_financeiro
from documentos_assinatura_regras import (
    STATUS_ABERTOS,
    STATUS_AGUARDANDO_GOVBR,
    STATUS_ASSINADO,
    STATUS_CANCELADO,
    STATUS_PENDENTE,
    usuario_pode_acessar_modulo_docs,
    usuario_pode_aplicar_rubrica,
    usuario_pode_enviar_docs_projeto,
    usuario_pode_registrar_govbr,
    usuario_ve_fila_sede_docs,
)
from documentos_assinatura_upload import (
    salvar_bytes_pdf_documento_assinatura,
    salvar_pdf_documento_assinatura,
)
from models import (
    DocumentoAssinaturaDB,
    DocumentoAssinaturaEventoDB,
    InstituicaoDB,
    UsuarioDB,
)
from security import get_usuario_logado
from time_operacional import agora_operacional_naive

router = APIRouter(prefix="/api/documentos-assinatura", tags=["Documentos para assinatura"])
logger = logging.getLogger(__name__)
TIPO_CIENCIA = "ciencia"


def _exige_acesso(usuario: dict) -> None:
    if not usuario_pode_acessar_modulo_docs(usuario):
        raise HTTPException(status_code=403, detail="Sem permissão para Documentos para assinatura.")


def _exige_org(usuario: dict) -> str:
    org_id = usuario.get("organizacao_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="Organização não identificada.")
    return str(org_id)


async def _registrar_evento(
    db: AsyncSession,
    *,
    documento_id: str,
    tipo: str,
    texto: str,
    usuario_id: Optional[str],
    status_anterior: Optional[str] = None,
    status_novo: Optional[str] = None,
) -> None:
    db.add(
        DocumentoAssinaturaEventoDB(
            documento_id=documento_id,
            tipo=tipo,
            texto=texto,
            usuario_id=usuario_id,
            status_anterior=status_anterior,
            status_novo=status_novo,
        )
    )


async def _avisar_sede(*, projeto: str | None, titulo: str, precisa_rubrica: bool) -> None:
    """Falha de e-mail não desfaz o envio do documento."""
    try:
        resultado = await asyncio.to_thread(
            avisar_documento_enviado,
            projeto=projeto or "Projeto",
            titulo=titulo,
            precisa_rubrica=precisa_rubrica,
        )
    except Exception:  # noqa: BLE001
        logger.exception("Falha ao avisar sede sobre documento para assinatura")
        return
    if not resultado.enviado:
        logger.warning("Aviso de documento para assinatura não enviado: %s", resultado.erro)


async def _encaminhar_financeiro(
    *,
    projeto: str | None,
    titulo: str,
    nome_arquivo: str,
    conteudo: bytes,
    assinado: bool,
) -> None:
    """Falha de e-mail não desfaz o envio nem a assinatura."""
    try:
        resultado = await asyncio.to_thread(
            encaminhar_documento_financeiro,
            projeto=projeto or "Projeto",
            titulo=titulo,
            nome_arquivo=nome_arquivo,
            conteudo=conteudo,
            assinado=assinado,
        )
    except Exception:  # noqa: BLE001
        logger.exception("Falha ao encaminhar documento para o financeiro da sede")
        return
    if not resultado.enviado:
        logger.warning("Documento não encaminhado ao financeiro: %s", resultado.erro)


def _serializar(doc: DocumentoAssinaturaDB, *, projeto: str | None = None, pode_operar_sede: bool = False) -> dict:
    return {
        "id": doc.id,
        "organizacao_id": doc.organizacao_id,
        "instituicao_id": doc.instituicao_id,
        "projeto": projeto,
        "titulo": doc.titulo,
        "descricao": doc.descricao,
        "status": doc.status,
        "precisa_rubrica": bool(doc.precisa_rubrica),
        "rubrica_aplicada": bool(doc.rubrica_aplicada),
        "nome_arquivo": doc.nome_arquivo,
        "nome_arquivo_trabalho": doc.nome_arquivo_trabalho,
        "nome_arquivo_assinado": doc.nome_arquivo_assinado,
        "criado_em": doc.criado_em.isoformat() if doc.criado_em else None,
        "rubricado_em": doc.rubricado_em.isoformat() if doc.rubricado_em else None,
        "assinado_em": doc.assinado_em.isoformat() if doc.assinado_em else None,
        "pode_aplicar_rubrica": pode_operar_sede and bool(doc.precisa_rubrica) and not doc.rubrica_aplicada and doc.status == STATUS_PENDENTE,
        "pode_registrar_govbr": pode_operar_sede and doc.status in {STATUS_PENDENTE, STATUS_AGUARDANDO_GOVBR},
        "pode_cancelar": doc.status in STATUS_ABERTOS,
    }


async def _buscar_doc(db: AsyncSession, doc_id: str, org_id: str) -> DocumentoAssinaturaDB:
    row = (
        await db.execute(
            select(DocumentoAssinaturaDB).where(
                DocumentoAssinaturaDB.id == doc_id,
                DocumentoAssinaturaDB.organizacao_id == org_id,
                DocumentoAssinaturaDB.ativo.is_(True),
            )
        )
    ).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Documento não encontrado.")
    return row


@router.get("/me/acesso")
async def me_acesso(usuario_atual: dict = Depends(get_usuario_logado)):
    return {
        "permitido": usuario_pode_acessar_modulo_docs(usuario_atual),
        "enviar": usuario_pode_enviar_docs_projeto(usuario_atual),
        "fila_sede": usuario_ve_fila_sede_docs(usuario_atual),
        "rubrica": usuario_pode_aplicar_rubrica(usuario_atual),
        "govbr": usuario_pode_registrar_govbr(usuario_atual),
    }


def _consulta_assinados_sem_ciencia(org_id: str, instituicao_id: str, usuario_id: str):
    vistos = (
        select(DocumentoAssinaturaEventoDB.documento_id)
        .where(
            DocumentoAssinaturaEventoDB.tipo == TIPO_CIENCIA,
            DocumentoAssinaturaEventoDB.usuario_id == usuario_id,
        )
    )
    return (
        select(func.count())
        .select_from(DocumentoAssinaturaDB)
        .where(
            DocumentoAssinaturaDB.organizacao_id == org_id,
            DocumentoAssinaturaDB.instituicao_id == instituicao_id,
            DocumentoAssinaturaDB.ativo.is_(True),
            DocumentoAssinaturaDB.status == STATUS_ASSINADO,
            DocumentoAssinaturaDB.id.not_in(vistos),
        )
    )


async def marcar_ciencia_documento(db: AsyncSession, doc: DocumentoAssinaturaDB, usuario_id: str) -> bool:
    """Registra que esta pessoa do projeto abriu ou baixou o PDF assinado."""
    if doc.status != STATUS_ASSINADO or not usuario_id:
        return False
    ja_viu = (
        await db.execute(
            select(DocumentoAssinaturaEventoDB.id)
            .where(
                DocumentoAssinaturaEventoDB.documento_id == doc.id,
                DocumentoAssinaturaEventoDB.tipo == TIPO_CIENCIA,
                DocumentoAssinaturaEventoDB.usuario_id == usuario_id,
            )
            .limit(1)
        )
    ).scalar_one_or_none()
    if ja_viu:
        return False
    await _registrar_evento(
        db,
        documento_id=doc.id,
        tipo=TIPO_CIENCIA,
        texto="Projeto visualizou ou baixou o PDF assinado.",
        usuario_id=usuario_id,
        status_anterior=doc.status,
        status_novo=doc.status,
    )
    return True


@router.get("/resumo")
async def resumo_pendentes(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    """Badge da sede (fila aberta) ou do projeto (assinados ainda não abertos por esta pessoa)."""
    if not usuario_pode_acessar_modulo_docs(usuario_atual):
        return {"pendentes": 0, "motivo": ""}
    org_id = _exige_org(usuario_atual)
    if usuario_ve_fila_sede_docs(usuario_atual):
        total = (
            await db.execute(
                select(func.count())
                .select_from(DocumentoAssinaturaDB)
                .where(
                    DocumentoAssinaturaDB.organizacao_id == org_id,
                    DocumentoAssinaturaDB.ativo.is_(True),
                    DocumentoAssinaturaDB.status.in_(list(STATUS_ABERTOS)),
                )
            )
        ).scalar_one()
        return {"pendentes": int(total or 0), "motivo": "fila"}

    instituicao_id = str(usuario_atual.get("instituicao_id") or "")
    usuario_id = str(usuario_atual.get("id") or usuario_atual.get("sub") or "")
    if not instituicao_id or not usuario_id:
        return {"pendentes": 0, "motivo": "assinado"}
    total = (
        await db.execute(_consulta_assinados_sem_ciencia(org_id, instituicao_id, usuario_id))
    ).scalar_one()
    return {"pendentes": int(total or 0), "motivo": "assinado"}


@router.get("")
async def listar_documentos(
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    _exige_acesso(usuario_atual)
    org_id = _exige_org(usuario_atual)
    sede = usuario_ve_fila_sede_docs(usuario_atual)
    pode_operar = usuario_pode_aplicar_rubrica(usuario_atual)

    q = (
        select(DocumentoAssinaturaDB, InstituicaoDB.nome_fantasia)
        .outerjoin(InstituicaoDB, InstituicaoDB.id == DocumentoAssinaturaDB.instituicao_id)
        .where(
            DocumentoAssinaturaDB.organizacao_id == org_id,
            DocumentoAssinaturaDB.ativo.is_(True),
        )
        .order_by(DocumentoAssinaturaDB.criado_em.desc())
    )
    if not sede:
        inst_id = usuario_atual.get("instituicao_id")
        if not inst_id:
            raise HTTPException(status_code=400, detail="Projeto não identificado.")
        q = q.where(DocumentoAssinaturaDB.instituicao_id == inst_id)
    if status:
        q = q.where(DocumentoAssinaturaDB.status == status.strip().lower())

    rows = (await db.execute(q)).all()
    return {
        "itens": [
            _serializar(doc, projeto=nome, pode_operar_sede=pode_operar)
            for doc, nome in rows
        ],
        "escopo": "sede" if sede else "projeto",
    }


@router.post("")
async def criar_documento(
    titulo: str = Form(...),
    descricao: str = Form(""),
    precisa_rubrica: str = Form("false"),
    arquivo: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    if not usuario_pode_enviar_docs_projeto(usuario_atual):
        raise HTTPException(status_code=403, detail="Somente Gestor, Técnico ou Administrativo do projeto pode enviar.")
    org_id = _exige_org(usuario_atual)
    inst_id = usuario_atual.get("instituicao_id")
    if not inst_id and not usuario_atual.get("is_manutencao"):
        raise HTTPException(status_code=400, detail="Projeto não identificado para envio.")
    if not inst_id:
        raise HTTPException(status_code=400, detail="Informe o projeto (instituicao) para o envio.")

    titulo_limpo = (titulo or "").strip()
    if not titulo_limpo:
        raise HTTPException(status_code=400, detail="Informe o título do documento.")
    precisa = str(precisa_rubrica or "").strip().lower() in {"1", "true", "sim", "yes", "on"}

    conteudo = await arquivo.read()
    if not conteudo:
        raise HTTPException(status_code=400, detail="Arquivo vazio.")

    doc = DocumentoAssinaturaDB(
        organizacao_id=org_id,
        instituicao_id=str(inst_id),
        titulo=titulo_limpo,
        descricao=(descricao or "").strip() or None,
        status=STATUS_PENDENTE,
        precisa_rubrica=precisa,
        nome_arquivo="pendente.pdf",
        caminho_arquivo="pendente",
        criado_por_id=usuario_atual.get("id"),
    )
    db.add(doc)
    await db.flush()

    caminho, nome, tamanho, content_type = await salvar_pdf_documento_assinatura(
        organizacao_id=org_id,
        documento_id=doc.id,
        file=arquivo,
        conteudo=conteudo,
        sufixo="original",
    )
    doc.nome_arquivo = nome
    doc.caminho_arquivo = caminho
    doc.content_type = content_type
    doc.tamanho_bytes = tamanho

    await _registrar_evento(
        db,
        documento_id=doc.id,
        tipo="envio",
        texto=(
            f"Documento enviado pelo projeto para assinatura"
            f"{' com rúbrica' if precisa else ''}."
        ),
        usuario_id=usuario_atual.get("id"),
        status_novo=STATUS_PENDENTE,
    )
    await db.commit()
    await db.refresh(doc)

    projeto = (
        await db.execute(select(InstituicaoDB.nome_fantasia).where(InstituicaoDB.id == doc.instituicao_id))
    ).scalar_one_or_none()
    await _avisar_sede(projeto=projeto, titulo=doc.titulo, precisa_rubrica=bool(doc.precisa_rubrica))
    await _encaminhar_financeiro(
        projeto=projeto,
        titulo=doc.titulo,
        nome_arquivo=doc.nome_arquivo,
        conteudo=conteudo,
        assinado=False,
    )
    return _serializar(doc, projeto=projeto, pode_operar_sede=False)


@router.get("/{documento_id}/arquivo")
async def baixar_arquivo(
    documento_id: str,
    versao: str = "atual",
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    _exige_acesso(usuario_atual)
    org_id = _exige_org(usuario_atual)
    doc = await _buscar_doc(db, documento_id, org_id)
    if not usuario_ve_fila_sede_docs(usuario_atual):
        if doc.instituicao_id != usuario_atual.get("instituicao_id"):
            raise HTTPException(status_code=403, detail="Documento de outro projeto.")

    versao_n = (versao or "atual").strip().lower()
    if versao_n == "assinado" and doc.caminho_arquivo_assinado:
        caminho, nome = doc.caminho_arquivo_assinado, doc.nome_arquivo_assinado or "assinado.pdf"
    elif versao_n == "trabalho" and doc.caminho_arquivo_trabalho:
        caminho, nome = doc.caminho_arquivo_trabalho, doc.nome_arquivo_trabalho or "trabalho.pdf"
    elif versao_n == "original":
        caminho, nome = doc.caminho_arquivo, doc.nome_arquivo
    else:
        if doc.caminho_arquivo_assinado:
            caminho, nome = doc.caminho_arquivo_assinado, doc.nome_arquivo_assinado or "assinado.pdf"
        elif doc.caminho_arquivo_trabalho:
            caminho, nome = doc.caminho_arquivo_trabalho, doc.nome_arquivo_trabalho or "trabalho.pdf"
        else:
            caminho, nome = doc.caminho_arquivo, doc.nome_arquivo

    conteudo, content_type = ler_bytes_anexo(caminho)
    return Response(
        content=conteudo,
        media_type=content_type or "application/pdf",
        headers={"Content-Disposition": f'inline; filename="{nome}"'},
    )


@router.post("/{documento_id}/ciencia")
async def registrar_ciencia(
    documento_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    """O projeto viu ou baixou o PDF assinado: o aviso daquele arquivo para esta pessoa para."""
    _exige_acesso(usuario_atual)
    if usuario_ve_fila_sede_docs(usuario_atual) or not usuario_pode_enviar_docs_projeto(usuario_atual):
        return {"registrada": False}
    org_id = _exige_org(usuario_atual)
    doc = await _buscar_doc(db, documento_id, org_id)
    if doc.instituicao_id != usuario_atual.get("instituicao_id"):
        raise HTTPException(status_code=403, detail="Documento de outro projeto.")
    usuario_id = str(usuario_atual.get("id") or usuario_atual.get("sub") or "")
    registrada = await marcar_ciencia_documento(db, doc, usuario_id)
    if registrada:
        await db.commit()
    return {"registrada": registrada}


@router.post("/{documento_id}/aplicar-rubrica")
async def aplicar_rubrica(
    documento_id: str,
    todas_paginas: str = Form("true"),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    """Aplica a rúbrica digital cadastrada da Noemi (assinatura digital) nas folhas."""
    if not usuario_pode_aplicar_rubrica(usuario_atual):
        raise HTTPException(status_code=403, detail="Somente a representante legal aplica a rúbrica.")
    org_id = _exige_org(usuario_atual)
    doc = await _buscar_doc(db, documento_id, org_id)
    if doc.status not in STATUS_ABERTOS:
        raise HTTPException(status_code=400, detail="Documento não está aberto para rúbrica.")
    if not doc.precisa_rubrica:
        raise HTTPException(status_code=400, detail="Este documento não exige rúbrica.")
    if doc.rubrica_aplicada:
        raise HTTPException(status_code=400, detail="Rúbrica já aplicada.")

    row = (
        await db.execute(select(UsuarioDB).where(UsuarioDB.id == usuario_atual.get("id")))
    ).scalar_one_or_none()
    if not row or not getattr(row, "assinatura_digital_caminho", None):
        raise HTTPException(
            status_code=400,
            detail="Cadastre a rúbrica/assinatura digital em Compras (assinatura digital) antes de aplicar.",
        )

    pdf_base_caminho = doc.caminho_arquivo_trabalho or doc.caminho_arquivo
    pdf_bytes, _ = ler_bytes_anexo(pdf_base_caminho)
    rubrica_bytes, _ = ler_bytes_anexo(row.assinatura_digital_caminho)

    from pypdf import PdfReader

    total = len(PdfReader(io.BytesIO(pdf_bytes)).pages)
    if total < 1:
        raise HTTPException(status_code=400, detail="PDF sem páginas.")

    aplicar_todas = str(todas_paginas or "").strip().lower() in {"1", "true", "sim", "yes", "on"}
    resultado = pdf_bytes
    indices = range(total) if aplicar_todas else [total - 1]
    for idx in indices:
        resultado = carimbar_assinatura_pdf(
            orcamento_bytes=resultado,
            assinatura_bytes=rubrica_bytes,
            page_index=idx,
        )

    caminho, nome, _tam, _ct = salvar_bytes_pdf_documento_assinatura(
        organizacao_id=org_id,
        documento_id=doc.id,
        conteudo=resultado,
        nome_arquivo=f"rubricado_{doc.nome_arquivo}",
        sufixo="rubrica",
    )
    anterior = doc.status
    doc.caminho_arquivo_trabalho = caminho
    doc.nome_arquivo_trabalho = nome
    doc.rubrica_aplicada = True
    doc.rubricado_por_id = usuario_atual.get("id")
    doc.rubricado_em = agora_operacional_naive()
    doc.status = STATUS_AGUARDANDO_GOVBR

    await _registrar_evento(
        db,
        documento_id=doc.id,
        tipo="rubrica",
        texto="Rúbrica digital aplicada. Aguardando assinatura no gov.br.",
        usuario_id=usuario_atual.get("id"),
        status_anterior=anterior,
        status_novo=STATUS_AGUARDANDO_GOVBR,
    )
    await db.commit()
    await db.refresh(doc)
    projeto = (
        await db.execute(select(InstituicaoDB.nome_fantasia).where(InstituicaoDB.id == doc.instituicao_id))
    ).scalar_one_or_none()
    return _serializar(doc, projeto=projeto, pode_operar_sede=True)


@router.post("/{documento_id}/assinado-govbr")
async def registrar_assinado_govbr(
    documento_id: str,
    arquivo: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    """Recebe o PDF já assinado no gov.br (mesmo fluxo dos contratos de Compras)."""
    if not usuario_pode_registrar_govbr(usuario_atual):
        raise HTTPException(status_code=403, detail="Somente a representante legal registra a assinatura gov.br.")
    org_id = _exige_org(usuario_atual)
    doc = await _buscar_doc(db, documento_id, org_id)
    if doc.status not in STATUS_ABERTOS:
        raise HTTPException(status_code=400, detail="Documento não está aberto para assinatura.")
    if doc.precisa_rubrica and not doc.rubrica_aplicada:
        raise HTTPException(status_code=400, detail="Aplique a rúbrica antes de registrar o PDF assinado no gov.br.")

    conteudo = await arquivo.read()
    if not conteudo:
        raise HTTPException(status_code=400, detail="Arquivo vazio.")

    caminho, nome, tamanho, content_type = await salvar_pdf_documento_assinatura(
        organizacao_id=org_id,
        documento_id=doc.id,
        file=arquivo,
        conteudo=conteudo,
        sufixo="govbr",
    )
    anterior = doc.status
    doc.caminho_arquivo_assinado = caminho
    doc.nome_arquivo_assinado = nome
    doc.content_type = content_type
    doc.tamanho_bytes = tamanho
    doc.status = STATUS_ASSINADO
    doc.assinado_por_id = usuario_atual.get("id")
    doc.assinado_em = agora_operacional_naive()

    await _registrar_evento(
        db,
        documento_id=doc.id,
        tipo="govbr",
        texto="PDF assinado no gov.br arquivado.",
        usuario_id=usuario_atual.get("id"),
        status_anterior=anterior,
        status_novo=STATUS_ASSINADO,
    )
    await db.commit()
    await db.refresh(doc)
    projeto = (
        await db.execute(select(InstituicaoDB.nome_fantasia).where(InstituicaoDB.id == doc.instituicao_id))
    ).scalar_one_or_none()
    await _encaminhar_financeiro(
        projeto=projeto,
        titulo=doc.titulo,
        nome_arquivo=nome,
        conteudo=conteudo,
        assinado=True,
    )
    return _serializar(doc, projeto=projeto, pode_operar_sede=True)


@router.post("/{documento_id}/cancelar")
async def cancelar_documento(
    documento_id: str,
    motivo: str = Form(""),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    _exige_acesso(usuario_atual)
    org_id = _exige_org(usuario_atual)
    doc = await _buscar_doc(db, documento_id, org_id)
    if doc.status not in STATUS_ABERTOS:
        raise HTTPException(status_code=400, detail="Documento já finalizado.")

    sede = usuario_ve_fila_sede_docs(usuario_atual)
    if not sede and doc.instituicao_id != usuario_atual.get("instituicao_id"):
        raise HTTPException(status_code=403, detail="Documento de outro projeto.")
    if not sede and not usuario_pode_enviar_docs_projeto(usuario_atual):
        raise HTTPException(status_code=403, detail="Sem permissão para cancelar.")

    anterior = doc.status
    doc.status = STATUS_CANCELADO
    doc.cancelado_por_id = usuario_atual.get("id")
    doc.cancelado_em = agora_operacional_naive()
    texto = "Documento cancelado."
    if (motivo or "").strip():
        texto = f"Documento cancelado: {(motivo or '').strip()}"

    await _registrar_evento(
        db,
        documento_id=doc.id,
        tipo="cancelamento",
        texto=texto,
        usuario_id=usuario_atual.get("id"),
        status_anterior=anterior,
        status_novo=STATUS_CANCELADO,
    )
    await db.commit()
    await db.refresh(doc)
    projeto = (
        await db.execute(select(InstituicaoDB.nome_fantasia).where(InstituicaoDB.id == doc.instituicao_id))
    ).scalar_one_or_none()
    return _serializar(doc, projeto=projeto, pode_operar_sede=sede)
