"""E-mails do módulo Documentos para assinatura."""

from __future__ import annotations

from compras_regras import EMAILS_GLOBAL_ASSINA_ORCAMENTO
from email_utils import ResultadoEnvioEmail, enviar_email_graph, enviar_email_graph_com_anexo

EMAIL_INFRAESTRUTURA = "infraestrutura@aeb-brasil.org.br"
EMAIL_FINANCEIRO_SEDE = "sede.adm.fin@aeb-brasil.org.br"


def destinatarios_aviso_documento() -> tuple[str, list[str]]:
    """Para Infraestrutura; cópia para quem assina (Noemi)."""
    copias = sorted(e for e in EMAILS_GLOBAL_ASSINA_ORCAMENTO if e)
    return EMAIL_INFRAESTRUTURA, copias


def texto_aviso_documento(*, projeto: str, titulo: str, precisa_rubrica: bool) -> tuple[str, str]:
    nome_projeto = (projeto or "Projeto").strip()
    nome_titulo = (titulo or "Documento").strip()
    rubrica = "Sim. A rúbrica entra nas folhas antes do gov.br." if precisa_rubrica else "Não."
    assunto = f"CareCore+ — documento para assinatura ({nome_projeto})"
    corpo = (
        "Olá,\n\n"
        f"O projeto {nome_projeto} enviou um documento para assinatura da Noemi.\n\n"
        f"Título: {nome_titulo}\n"
        f"Precisa de rúbrica: {rubrica}\n\n"
        "Abra o CareCore+ e entre em Documentos para assinatura "
        "(menu, logo abaixo de Compras).\n"
    )
    return assunto, corpo


def avisar_documento_enviado(
    *,
    projeto: str,
    titulo: str,
    precisa_rubrica: bool,
) -> ResultadoEnvioEmail:
    assunto, corpo = texto_aviso_documento(
        projeto=projeto,
        titulo=titulo,
        precisa_rubrica=precisa_rubrica,
    )
    para, copias = destinatarios_aviso_documento()
    return enviar_email_graph(assunto=assunto, corpo=corpo, para=para, cc=copias)


def _nome_pdf(nome: str) -> str:
    base = (nome or "documento.pdf").replace("\\", "/").split("/")[-1].strip()
    return base or "documento.pdf"


def texto_anexo_financeiro(*, projeto: str, titulo: str, assinado: bool) -> tuple[str, str]:
    nome_projeto = (projeto or "Projeto").strip()
    nome_titulo = (titulo or "Documento").strip()
    if assinado:
        assunto = f"CareCore+ — documento assinado ({nome_projeto})"
        abertura = (
            f"O documento do projeto {nome_projeto} foi assinado. "
            "O PDF assinado segue em anexo."
        )
    else:
        assunto = f"CareCore+ — documento para assinatura ({nome_projeto})"
        abertura = (
            f"O projeto {nome_projeto} enviou um documento para assinatura da sede. "
            "O PDF segue em anexo."
        )
    corpo = f"Olá,\n\n{abertura}\n\nTítulo: {nome_titulo}\n"
    return assunto, corpo


def encaminhar_documento_financeiro(
    *,
    projeto: str,
    titulo: str,
    nome_arquivo: str,
    conteudo: bytes,
    assinado: bool,
) -> ResultadoEnvioEmail:
    if not conteudo:
        return ResultadoEnvioEmail(False, "Arquivo vazio.")
    assunto, corpo = texto_anexo_financeiro(projeto=projeto, titulo=titulo, assinado=assinado)
    return enviar_email_graph_com_anexo(
        assunto=assunto,
        corpo=corpo,
        para=EMAIL_FINANCEIRO_SEDE,
        anexo_nome=_nome_pdf(nome_arquivo),
        anexo_bytes=conteudo,
        anexo_content_type="application/pdf",
        incluir_copia_padrao=False,
    )
