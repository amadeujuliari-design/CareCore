"""Upload local/storage para o módulo Documentos para assinatura."""

from __future__ import annotations

import os
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

from storage_uploads import (
    StorageErro,
    storage_supabase_configurado,
    upload_supabase_storage,
)

_ROOT = Path(__file__).resolve().parent
UPLOAD_DIR = str(_ROOT / "uploads" / "documentos_assinatura")
os.makedirs(UPLOAD_DIR, exist_ok=True)
TAMANHO_MAXIMO_BYTES = 20 * 1024 * 1024
_AMBIENTES_LOCAL = {"local", "development", "dev", "test", "testing"}


def upload_local_permitido() -> bool:
    return os.getenv("APP_ENV", "local").strip().lower() in _AMBIENTES_LOCAL


def validar_pdf(file: UploadFile) -> str:
    nome = os.path.basename(file.filename or "documento.pdf")
    ext = os.path.splitext(nome)[1].lower()
    if ext != ".pdf":
        raise HTTPException(status_code=400, detail="Envie um arquivo PDF.")
    return nome


async def salvar_pdf_documento_assinatura(
    *,
    organizacao_id: str,
    documento_id: str,
    file: UploadFile,
    conteudo: bytes,
    sufixo: str = "original",
) -> tuple[str, str, int, str]:
    if len(conteudo) > TAMANHO_MAXIMO_BYTES:
        raise HTTPException(status_code=400, detail="Arquivo excede 20 MB.")
    nome_original = validar_pdf(file)
    content_type = "application/pdf"
    nome_unico = f"{sufixo}_{uuid.uuid4().hex}.pdf"
    relativo = f"documentos_assinatura/{organizacao_id}/{documento_id}/{nome_unico}"

    if storage_supabase_configurado():
        try:
            caminho = upload_supabase_storage(
                relativo,
                conteudo,
                content_type=content_type,
            )
            return caminho, nome_original, len(conteudo), content_type
        except StorageErro as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    if not upload_local_permitido():
        raise HTTPException(status_code=503, detail="Armazenamento de arquivos indisponível.")

    destino_dir = os.path.join(UPLOAD_DIR, organizacao_id, documento_id)
    os.makedirs(destino_dir, exist_ok=True)
    destino = os.path.join(destino_dir, nome_unico)
    with open(destino, "wb") as handle:
        handle.write(conteudo)
    caminho = f"/uploads/{relativo.replace(os.sep, '/')}"
    return caminho, nome_original, len(conteudo), content_type


def salvar_bytes_pdf_documento_assinatura(
    *,
    organizacao_id: str,
    documento_id: str,
    conteudo: bytes,
    nome_arquivo: str,
    sufixo: str = "trabalho",
) -> tuple[str, str, int, str]:
    if len(conteudo) > TAMANHO_MAXIMO_BYTES:
        raise HTTPException(status_code=400, detail="Arquivo excede 20 MB.")
    nome_unico = f"{sufixo}_{uuid.uuid4().hex}.pdf"
    relativo = f"documentos_assinatura/{organizacao_id}/{documento_id}/{nome_unico}"
    content_type = "application/pdf"
    nome = os.path.basename(nome_arquivo or "documento.pdf")
    if not nome.lower().endswith(".pdf"):
        nome = f"{nome}.pdf"

    if storage_supabase_configurado():
        try:
            caminho = upload_supabase_storage(
                relativo,
                conteudo,
                content_type=content_type,
            )
            return caminho, nome, len(conteudo), content_type
        except StorageErro as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    if not upload_local_permitido():
        raise HTTPException(status_code=503, detail="Armazenamento de arquivos indisponível.")

    destino_dir = os.path.join(UPLOAD_DIR, organizacao_id, documento_id)
    os.makedirs(destino_dir, exist_ok=True)
    destino = os.path.join(destino_dir, nome_unico)
    with open(destino, "wb") as handle:
        handle.write(conteudo)
    caminho = f"/uploads/{relativo.replace(os.sep, '/')}"
    return caminho, nome, len(conteudo), content_type
