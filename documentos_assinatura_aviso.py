"""E-mails do módulo Documentos para assinatura.

O envio do projeto não manda e-mail para Infraestrutura nem para a Noemi.
O aviso delas fica na tela e no número do menu. O PDF segue só para o financeiro.
"""

from __future__ import annotations

from email_utils import ResultadoEnvioEmail, enviar_email_graph_com_anexo

EMAIL_FINANCEIRO_SEDE = "sede.adm.fin@aeb-brasil.org.br"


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
