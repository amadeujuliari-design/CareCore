"""Regras de acesso do módulo Documentos para assinatura."""

from __future__ import annotations

from compras_regras import (
    EMAILS_GLOBAL_ASSINA_ORCAMENTO,
    PERFIL_ADM_COMPRAS_INFRAESTRUTURA,
    _email_usuario_compras,
    _perfil_adm_compras,
    usuario_global_assina_orcamento,
)

STATUS_PENDENTE = "pendente"
STATUS_AGUARDANDO_GOVBR = "aguardando_govbr"
STATUS_ASSINADO = "assinado"
STATUS_CANCELADO = "cancelado"

STATUS_ABERTOS = frozenset({STATUS_PENDENTE, STATUS_AGUARDANDO_GOVBR})

PERFIS_PROJETO_ENVIO = frozenset({"Gestor", "Gestao", "Gestão", "Gerente", "Técnico", "Tecnico", "Administrativo"})


def _perfil(usuario) -> str:
    if isinstance(usuario, dict):
        return str(usuario.get("perfil_acesso") or "").strip()
    return str(getattr(usuario, "perfil_acesso", "") or "").strip()


def _eh_manutencao(usuario) -> bool:
    if isinstance(usuario, dict):
        return bool(usuario.get("is_manutencao"))
    return bool(getattr(usuario, "is_manutencao", False))


def usuario_eh_infraestrutura_docs(usuario) -> bool:
    if _eh_manutencao(usuario):
        return True
    return _perfil_adm_compras(_perfil(usuario)) == PERFIL_ADM_COMPRAS_INFRAESTRUTURA


def usuario_eh_noemi_docs(usuario) -> bool:
    return usuario_global_assina_orcamento(usuario)


def usuario_ve_fila_sede_docs(usuario) -> bool:
    """Infraestrutura e Noemi (e Manutenção) veem a fila da sede e o badge."""
    return usuario_eh_infraestrutura_docs(usuario) or usuario_eh_noemi_docs(usuario)


def usuario_pode_enviar_docs_projeto(usuario) -> bool:
    if _eh_manutencao(usuario):
        return True
    return _perfil(usuario) in PERFIS_PROJETO_ENVIO


def usuario_pode_acessar_modulo_docs(usuario) -> bool:
    return usuario_pode_enviar_docs_projeto(usuario) or usuario_ve_fila_sede_docs(usuario)


def usuario_pode_aplicar_rubrica(usuario) -> bool:
    """Rúbrica digital da Noemi (ou Manutenção em homologação)."""
    return usuario_eh_noemi_docs(usuario) or _eh_manutencao(usuario)


def usuario_pode_registrar_govbr(usuario) -> bool:
    return usuario_pode_aplicar_rubrica(usuario)


# Reexport para testes / imports
__all__ = [
    "EMAILS_GLOBAL_ASSINA_ORCAMENTO",
    "STATUS_ABERTOS",
    "STATUS_AGUARDANDO_GOVBR",
    "STATUS_ASSINADO",
    "STATUS_CANCELADO",
    "STATUS_PENDENTE",
    "usuario_eh_infraestrutura_docs",
    "usuario_eh_noemi_docs",
    "usuario_pode_acessar_modulo_docs",
    "usuario_pode_aplicar_rubrica",
    "usuario_pode_enviar_docs_projeto",
    "usuario_pode_registrar_govbr",
    "usuario_ve_fila_sede_docs",
    "_email_usuario_compras",
]
