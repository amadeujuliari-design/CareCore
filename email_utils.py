import base64
import json
import os
import smtplib
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from email.message import EmailMessage
from pathlib import Path


# Identidade e SMTP Microsoft 365 da AEB (módulo Compras).
SMTP_COMPRAS_FROM_PADRAO = "suprimentos@aeb-brasil.org.br"
SMTP_COMPRAS_HOST_PADRAO = "smtp.office365.com"
SMTP_COMPRAS_PORTA_PADRAO = "587"
GRAPH_MAILBOX_COMPRAS_PADRAO = SMTP_COMPRAS_FROM_PADRAO


@dataclass
class ResultadoEnvioEmail:
    enviado: bool
    erro: str | None = None


def _env(chave: str) -> str:
    return os.getenv(chave, "").strip()


def _credenciais_smtp(*, perfil: str = "suporte") -> dict[str, str]:
    """Suporte = SMTP CareCore. Compras = conta Microsoft 365 da AEB (sem misturar login)."""
    host = _env("CARECORE_SMTP_HOST")
    porta = _env("CARECORE_SMTP_PORT") or "587"
    usuario = _env("CARECORE_SMTP_USER")
    senha = _env("CARECORE_SMTP_PASSWORD")
    remetente = _env("CARECORE_SMTP_FROM") or usuario
    responder_para = _env("CARECORE_SMTP_REPLY_TO")
    copia = ""

    if perfil == "compras":
        remetente = _env("CARECORE_SMTP_COMPRAS_FROM") or SMTP_COMPRAS_FROM_PADRAO
        host = _env("CARECORE_SMTP_COMPRAS_HOST") or SMTP_COMPRAS_HOST_PADRAO
        porta = _env("CARECORE_SMTP_COMPRAS_PORT") or SMTP_COMPRAS_PORTA_PADRAO
        usuario = _env("CARECORE_SMTP_COMPRAS_USER") or remetente
        senha = _env("CARECORE_SMTP_COMPRAS_PASSWORD")
        responder_para = _env("CARECORE_SMTP_COMPRAS_REPLY_TO") or remetente
        copia = _env("CARECORE_SMTP_COMPRAS_COPIA")

    return {
        "host": host,
        "porta": porta,
        "usuario": usuario,
        "senha": senha,
        "remetente": remetente,
        "responder_para": responder_para,
        "copia": copia,
    }


def _anexar_arquivo(mensagem: EmailMessage, *, nome: str, conteudo: bytes, content_type: str) -> None:
    mensagem.add_attachment(
        conteudo,
        maintype=content_type.split("/", 1)[0] if "/" in content_type else "application",
        subtype=content_type.split("/", 1)[1] if "/" in content_type else "octet-stream",
        filename=nome,
    )


def _carregar_env_email_local() -> None:
    env_path = Path(__file__).resolve().parent / ".env"
    if not env_path.exists():
        return

    for linha in env_path.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue

        chave, valor = linha.split("=", 1)
        chave = chave.strip()
        valor = valor.strip().strip('"').strip("'")

        if (
            chave.startswith("CARECORE_SMTP_")
            or chave.startswith("CARECORE_GRAPH_")
            or chave == "CARECORE_SUPORTE_EMAIL_DESTINO"
        ):
            if not os.getenv(chave):
                os.environ[chave] = valor


def _credenciais_graph_compras() -> dict[str, str]:
    return {
        "tenant_id": _env("CARECORE_GRAPH_TENANT_ID"),
        "client_id": _env("CARECORE_GRAPH_CLIENT_ID"),
        "client_secret": _env("CARECORE_GRAPH_CLIENT_SECRET"),
        "mailbox": _env("CARECORE_GRAPH_MAILBOX") or GRAPH_MAILBOX_COMPRAS_PADRAO,
        "copia": _env("CARECORE_GRAPH_COPIA") or _env("CARECORE_SMTP_COMPRAS_COPIA"),
    }


def mailbox_graph_compras(mailbox: str | None = None) -> str:
    """Caixa From efetiva no Graph (override do projeto ou mailbox padrão Compras)."""
    _carregar_env_email_local()
    override = (mailbox or "").strip()
    if override:
        return override
    return _credenciais_graph_compras()["mailbox"] or GRAPH_MAILBOX_COMPRAS_PADRAO


def graph_compras_configurado() -> bool:
    cred = _credenciais_graph_compras()
    return bool(cred["tenant_id"] and cred["client_id"] and cred["client_secret"] and cred["mailbox"])


def _graph_obter_token(tenant_id: str, client_id: str, client_secret: str) -> str:
    token_url = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token"
    corpo = urllib.parse.urlencode(
        {
            "client_id": client_id,
            "client_secret": client_secret,
            "scope": "https://graph.microsoft.com/.default",
            "grant_type": "client_credentials",
        }
    ).encode("utf-8")
    req = urllib.request.Request(token_url, data=corpo, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        dados = json.loads(resp.read().decode("utf-8"))
    token = (dados.get("access_token") or "").strip()
    if not token:
        raise RuntimeError("Token Graph sem access_token.")
    return token


# O sendMail do Graph aceita o arquivo direto só abaixo de 3 MB.
GRAPH_ANEXO_DIRETO_MAX_BYTES = 3 * 1024 * 1024
_GRAPH_UPLOAD_PEDACO = 327680 * 4


def _monta_anexo_graph(
    *,
    nome: str,
    conteudo: bytes,
    content_type: str,
    is_inline: bool = False,
    content_id: str | None = None,
) -> dict:
    anexo = {
        "@odata.type": "#microsoft.graph.fileAttachment",
        "name": nome,
        "contentType": content_type or "application/octet-stream",
        "contentBytes": base64.b64encode(conteudo or b"").decode("ascii"),
    }
    if is_inline and content_id:
        anexo["isInline"] = True
        anexo["contentId"] = content_id
    return anexo


def _corpo_mensagem_graph(*, corpo: str, corpo_html: str | None) -> dict:
    if (corpo_html or "").strip():
        return {"contentType": "HTML", "content": corpo_html}
    return {"contentType": "Text", "content": corpo or ""}


def _aplicar_corpo_email(
    mensagem: EmailMessage,
    *,
    corpo: str,
    corpo_html: str | None = None,
    imagens_inline: list[dict] | None = None,
) -> None:
    mensagem.set_content(corpo or "")
    html = (corpo_html or "").strip()
    if not html:
        return
    mensagem.add_alternative(html, subtype="html")
    if not imagens_inline:
        return
    html_part = mensagem.get_payload()[-1]
    for img in imagens_inline:
        cid = (img.get("cid") or "").strip()
        dados = img.get("bytes")
        if not cid or dados is None:
            continue
        tipo = (img.get("content_type") or "image/jpeg").split("/", 1)
        maintype = tipo[0] if tipo else "image"
        subtype = tipo[1] if len(tipo) > 1 else "jpeg"
        html_part.add_related(
            dados,
            maintype=maintype,
            subtype=subtype,
            cid=cid,
            filename=img.get("nome") or f"{cid}.jpg",
        )


def _graph_requisicao(method: str, url: str, token: str, payload: dict | None, timeout: int) -> tuple[int, bytes]:
    headers = {"Authorization": f"Bearer {token}"}
    if payload is None:
        data = b"" if method in {"POST", "PUT", "PATCH"} else None
    else:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, resp.read()


def _graph_apagar_rascunho(token: str, base: str, mensagem_id: str | None) -> None:
    if not mensagem_id:
        return
    try:
        req = urllib.request.Request(
            f"{base}/messages/{urllib.parse.quote(mensagem_id)}",
            method="DELETE",
            headers={"Authorization": f"Bearer {token}"},
        )
        with urllib.request.urlopen(req, timeout=20):
            return
    except Exception:  # noqa: BLE001
        return


def _graph_anexar_por_sessao(
    *,
    base: str,
    token: str,
    mensagem_id: str,
    nome: str,
    conteudo: bytes,
    content_type: str,
) -> None:
    status, body = _graph_requisicao(
        "POST",
        f"{base}/messages/{urllib.parse.quote(mensagem_id)}/attachments/createUploadSession",
        token,
        {
            "AttachmentItem": {
                "attachmentType": "file",
                "name": nome,
                "size": len(conteudo),
                "contentType": content_type or "application/octet-stream",
            }
        },
        45,
    )
    if status not in (200, 201):
        raise RuntimeError(f"Graph sessão de anexo status {status}.")
    upload_url = (json.loads(body.decode("utf-8")).get("uploadUrl") or "").strip()
    if not upload_url:
        raise RuntimeError("Graph não devolveu a sessão de anexo.")

    total = len(conteudo)
    inicio = 0
    while inicio < total:
        fim = min(inicio + _GRAPH_UPLOAD_PEDACO, total)
        pedaco = conteudo[inicio:fim]
        req = urllib.request.Request(
            upload_url,
            data=pedaco,
            method="PUT",
            headers={
                "Content-Length": str(len(pedaco)),
                "Content-Range": f"bytes {inicio}-{fim - 1}/{total}",
            },
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            if resp.status not in (200, 201, 202):
                raise RuntimeError(f"Graph upload status {resp.status}.")
        inicio = fim


def _enviar_graph_anexo_por_rascunho(
    *,
    assunto: str,
    corpo: str,
    corpo_html: str | None,
    destinatario: str,
    caixa: str,
    cc: str,
    anexos_arquivos: list[tuple[str, bytes, str]],
    imagens_inline: list[dict] | None,
) -> ResultadoEnvioEmail:
    """Anexo a partir de 3 MB sai por rascunho e sessão de upload do Graph."""
    cred = _credenciais_graph_compras()
    try:
        token = _graph_obter_token(cred["tenant_id"], cred["client_id"], cred["client_secret"])
    except Exception as exc:  # noqa: BLE001
        return ResultadoEnvioEmail(False, str(exc)[:1000])

    mensagem: dict = {
        "subject": assunto,
        "body": _corpo_mensagem_graph(corpo=corpo, corpo_html=corpo_html),
        "toRecipients": [{"emailAddress": {"address": destinatario}}],
    }
    if cc and cc.lower() != destinatario.lower():
        mensagem["ccRecipients"] = [{"emailAddress": {"address": cc}}]

    base = f"https://graph.microsoft.com/v1.0/users/{urllib.parse.quote(caixa)}"
    mensagem_id = None
    try:
        status, body = _graph_requisicao("POST", f"{base}/messages", token, mensagem, 45)
        if status not in (200, 201):
            return ResultadoEnvioEmail(False, f"Graph rascunho status {status}.")
        mensagem_id = (json.loads(body.decode("utf-8")).get("id") or "").strip()
        if not mensagem_id:
            return ResultadoEnvioEmail(False, "Graph não devolveu o rascunho.")

        for nome, conteudo, tipo in anexos_arquivos:
            if len(conteudo) >= GRAPH_ANEXO_DIRETO_MAX_BYTES:
                _graph_anexar_por_sessao(
                    base=base,
                    token=token,
                    mensagem_id=mensagem_id,
                    nome=nome,
                    conteudo=conteudo,
                    content_type=tipo,
                )
                continue
            _graph_requisicao(
                "POST",
                f"{base}/messages/{urllib.parse.quote(mensagem_id)}/attachments",
                token,
                _monta_anexo_graph(nome=nome, conteudo=conteudo, content_type=tipo),
                60,
            )
        for img in imagens_inline or []:
            cid = (img.get("cid") or "").strip()
            dados = img.get("bytes")
            if not cid or dados is None:
                continue
            _graph_requisicao(
                "POST",
                f"{base}/messages/{urllib.parse.quote(mensagem_id)}/attachments",
                token,
                _monta_anexo_graph(
                    nome=img.get("nome") or f"{cid}.jpg",
                    conteudo=dados,
                    content_type=img.get("content_type") or "image/jpeg",
                    is_inline=True,
                    content_id=cid,
                ),
                60,
            )
        status, _ = _graph_requisicao(
            "POST",
            f"{base}/messages/{urllib.parse.quote(mensagem_id)}/send",
            token,
            None,
            60,
        )
        if status not in (200, 202):
            _graph_apagar_rascunho(token, base, mensagem_id)
            return ResultadoEnvioEmail(False, f"Graph envio status {status}.")
    except urllib.error.HTTPError as exc:
        detalhe = ""
        try:
            detalhe = exc.read().decode("utf-8", errors="replace")[:800]
        except Exception:  # noqa: BLE001
            detalhe = str(exc)
        _graph_apagar_rascunho(token, base, mensagem_id)
        return ResultadoEnvioEmail(False, f"Graph HTTP {exc.code}: {detalhe}"[:1000])
    except Exception as exc:  # noqa: BLE001
        _graph_apagar_rascunho(token, base, mensagem_id)
        return ResultadoEnvioEmail(False, str(exc)[:1000])

    return ResultadoEnvioEmail(True)


def enviar_email_graph_com_anexo(
    *,
    assunto: str,
    corpo: str,
    para: str,
    anexo_nome: str,
    anexo_bytes: bytes,
    anexo_content_type: str = "application/pdf",
    mailbox: str | None = None,
    anexos_extras: list[tuple[str, bytes, str]] | None = None,
    corpo_html: str | None = None,
    imagens_inline: list[dict] | None = None,
    incluir_copia_padrao: bool = True,
) -> ResultadoEnvioEmail:
    """Envia e-mail via Microsoft Graph (app Entra + Mail.Send), sem SMTP AUTH."""
    _carregar_env_email_local()

    destinatario = (para or "").strip()
    if not destinatario:
        return ResultadoEnvioEmail(False, "Destinatário não informado.")

    cred = _credenciais_graph_compras()
    if not graph_compras_configurado():
        return ResultadoEnvioEmail(
            False,
            "Graph de Compras não configurado. Informe CARECORE_GRAPH_TENANT_ID, "
            "CARECORE_GRAPH_CLIENT_ID e CARECORE_GRAPH_CLIENT_SECRET.",
        )

    caixa = (mailbox or "").strip() or cred["mailbox"]
    cc = (cred["copia"] or "").strip() if incluir_copia_padrao else ""
    anexos_arquivos = [(anexo_nome, anexo_bytes or b"", anexo_content_type or "application/pdf")]
    anexos_arquivos.extend(
        (nome_extra, bytes_extra or b"", tipo_extra or "application/octet-stream")
        for nome_extra, bytes_extra, tipo_extra in (anexos_extras or [])
        if nome_extra and bytes_extra is not None
    )
    if any(len(conteudo) >= GRAPH_ANEXO_DIRETO_MAX_BYTES for _, conteudo, _ in anexos_arquivos):
        return _enviar_graph_anexo_por_rascunho(
            assunto=assunto,
            corpo=corpo,
            corpo_html=corpo_html,
            destinatario=destinatario,
            caixa=caixa,
            cc=cc,
            anexos_arquivos=anexos_arquivos,
            imagens_inline=imagens_inline,
        )
    anexos_payload = [
        _monta_anexo_graph(
            nome=anexo_nome,
            conteudo=anexo_bytes,
            content_type=anexo_content_type or "application/octet-stream",
        )
    ]
    for nome_extra, bytes_extra, tipo_extra in anexos_extras or []:
        if not nome_extra or bytes_extra is None:
            continue
        anexos_payload.append(
            _monta_anexo_graph(
                nome=nome_extra,
                conteudo=bytes_extra,
                content_type=tipo_extra or "application/octet-stream",
            )
        )
    for img in imagens_inline or []:
        cid = (img.get("cid") or "").strip()
        dados = img.get("bytes")
        if not cid or dados is None:
            continue
        anexos_payload.append(
            _monta_anexo_graph(
                nome=img.get("nome") or f"{cid}.jpg",
                conteudo=dados,
                content_type=img.get("content_type") or "image/jpeg",
                is_inline=True,
                content_id=cid,
            )
        )
    payload: dict = {
        "message": {
            "subject": assunto,
            "body": _corpo_mensagem_graph(corpo=corpo, corpo_html=corpo_html),
            "toRecipients": [{"emailAddress": {"address": destinatario}}],
            "attachments": anexos_payload,
        },
        "saveToSentItems": True,
    }
    if cc and cc.lower() != destinatario.lower():
        payload["message"]["ccRecipients"] = [{"emailAddress": {"address": cc}}]
    return _postar_sendmail_graph(caixa=caixa, payload=payload)


def _lista_cc_graph(destinatario: str, extras: list[str] | None) -> list[dict]:
    cred = _credenciais_graph_compras()
    vistos = {destinatario.lower()}
    saida: list[dict] = []
    for bruto in [cred.get("copia") or "", *(extras or [])]:
        endereco = (bruto or "").strip()
        if not endereco or endereco.lower() in vistos:
            continue
        vistos.add(endereco.lower())
        saida.append({"emailAddress": {"address": endereco}})
    return saida


def enviar_email_graph(
    *,
    assunto: str,
    corpo: str,
    para: str,
    cc: list[str] | None = None,
    mailbox: str | None = None,
) -> ResultadoEnvioEmail:
    """E-mail de texto via Graph, sem anexo. A cópia padrão de Compras entra junto com `cc`."""
    _carregar_env_email_local()

    destinatario = (para or "").strip()
    if not destinatario:
        return ResultadoEnvioEmail(False, "Destinatário não informado.")
    if not graph_compras_configurado():
        return ResultadoEnvioEmail(
            False,
            "Graph de Compras não configurado. Informe CARECORE_GRAPH_TENANT_ID, "
            "CARECORE_GRAPH_CLIENT_ID e CARECORE_GRAPH_CLIENT_SECRET.",
        )

    cred = _credenciais_graph_compras()
    caixa = (mailbox or "").strip() or cred["mailbox"]
    payload: dict = {
        "message": {
            "subject": assunto,
            "body": _corpo_mensagem_graph(corpo=corpo, corpo_html=None),
            "toRecipients": [{"emailAddress": {"address": destinatario}}],
        },
        "saveToSentItems": True,
    }
    copias = _lista_cc_graph(destinatario, cc)
    if copias:
        payload["message"]["ccRecipients"] = copias
    return _postar_sendmail_graph(caixa=caixa, payload=payload)


def _postar_sendmail_graph(*, caixa: str, payload: dict) -> ResultadoEnvioEmail:
    cred = _credenciais_graph_compras()
    try:
        token = _graph_obter_token(cred["tenant_id"], cred["client_id"], cred["client_secret"])
        send_url = (
            "https://graph.microsoft.com/v1.0/users/"
            f"{urllib.parse.quote(caixa)}/sendMail"
        )
        req = urllib.request.Request(
            send_url,
            data=json.dumps(payload).encode("utf-8"),
            method="POST",
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=45) as resp:
            if resp.status not in (202, 200):
                return ResultadoEnvioEmail(False, f"Graph sendMail status {resp.status}.")
    except urllib.error.HTTPError as exc:
        detalhe = ""
        try:
            detalhe = exc.read().decode("utf-8", errors="replace")[:800]
        except Exception:  # noqa: BLE001
            detalhe = str(exc)
        return ResultadoEnvioEmail(False, f"Graph HTTP {exc.code}: {detalhe}"[:1000])
    except Exception as exc:  # noqa: BLE001
        return ResultadoEnvioEmail(False, str(exc)[:1000])

    return ResultadoEnvioEmail(True)


def enviar_email_smtp(*, assunto: str, corpo: str, para: str | None = None) -> ResultadoEnvioEmail:
    """
    Envia e-mail por SMTP quando as variáveis de ambiente estiverem configuradas.

    A função é intencionalmente tolerante: se não houver configuração ou se o
    provedor falhar, retorna o erro para registro, mas não deve impedir fluxos
    principais como abertura de chamado.
    """
    _carregar_env_email_local()

    destinatario = (para or _env("CARECORE_SUPORTE_EMAIL_DESTINO")).strip()
    cred = _credenciais_smtp(perfil="suporte")
    host = cred["host"]
    porta = int(cred["porta"] or "587")
    usuario = cred["usuario"]
    senha = cred["senha"]
    remetente = cred["remetente"] or destinatario
    responder_para = cred["responder_para"]

    if not destinatario:
        return ResultadoEnvioEmail(False, "Destinatário de suporte não configurado.")

    if not host or not usuario or not senha:
        return ResultadoEnvioEmail(False, "SMTP não configurado.")

    mensagem = EmailMessage()
    mensagem["Subject"] = assunto
    mensagem["From"] = remetente
    mensagem["To"] = destinatario
    if responder_para:
        mensagem["Reply-To"] = responder_para
    mensagem.set_content(corpo)

    try:
        with smtplib.SMTP(host, porta, timeout=20) as servidor:
            servidor.ehlo()
            servidor.starttls()
            servidor.ehlo()
            servidor.login(usuario, senha)
            servidor.send_message(mensagem)
    except Exception as exc:  # noqa: BLE001 - erro precisa ser registrado no chamado
        return ResultadoEnvioEmail(False, str(exc)[:1000])

    return ResultadoEnvioEmail(True)


def enviar_email_smtp_com_anexo(
    *,
    assunto: str,
    corpo: str,
    para: str,
    anexo_nome: str,
    anexo_bytes: bytes,
    anexo_content_type: str = "application/pdf",
    perfil: str = "compras",
    mailbox: str | None = None,
    anexos_extras: list[tuple[str, bytes, str]] | None = None,
    corpo_html: str | None = None,
    imagens_inline: list[dict] | None = None,
) -> ResultadoEnvioEmail:
    """Envia e-mail com anexo. Compras: Graph (preferencial) ou SMTP M365; suporte permanece no SMTP CareCore."""
    _carregar_env_email_local()

    destinatario = (para or "").strip()
    if not destinatario:
        return ResultadoEnvioEmail(False, "Destinatário não informado.")

    if perfil == "compras" and graph_compras_configurado():
        return enviar_email_graph_com_anexo(
            assunto=assunto,
            corpo=corpo,
            para=destinatario,
            anexo_nome=anexo_nome,
            anexo_bytes=anexo_bytes,
            anexo_content_type=anexo_content_type,
            mailbox=mailbox,
            anexos_extras=anexos_extras,
            corpo_html=corpo_html,
            imagens_inline=imagens_inline,
        )

    cred = _credenciais_smtp(perfil=perfil)
    host = cred["host"]
    porta = int(cred["porta"] or "587")
    usuario = cred["usuario"]
    senha = cred["senha"]
    remetente = cred["remetente"]
    responder_para = cred["responder_para"]
    copia = cred["copia"]

    if not host or not usuario or not senha:
        if perfil == "compras":
            return ResultadoEnvioEmail(
                False,
                "Compras: configure Graph (CARECORE_GRAPH_*) ou SMTP "
                "(CARECORE_SMTP_COMPRAS_PASSWORD).",
            )
        return ResultadoEnvioEmail(False, "SMTP não configurado.")

    mensagem = EmailMessage()
    mensagem["Subject"] = assunto
    mensagem["From"] = remetente
    mensagem["To"] = destinatario
    if copia and copia.lower() != destinatario.lower():
        mensagem["Cc"] = copia
    if responder_para:
        mensagem["Reply-To"] = responder_para
    _aplicar_corpo_email(
        mensagem,
        corpo=corpo,
        corpo_html=corpo_html,
        imagens_inline=imagens_inline,
    )
    _anexar_arquivo(
        mensagem,
        nome=anexo_nome,
        conteudo=anexo_bytes,
        content_type=anexo_content_type,
    )
    for nome_extra, bytes_extra, tipo_extra in anexos_extras or []:
        if not nome_extra or bytes_extra is None:
            continue
        _anexar_arquivo(
            mensagem,
            nome=nome_extra,
            conteudo=bytes_extra,
            content_type=tipo_extra or "application/octet-stream",
        )

    try:
        with smtplib.SMTP(host, porta, timeout=20) as servidor:
            servidor.ehlo()
            servidor.starttls()
            servidor.ehlo()
            servidor.login(usuario, senha)
            servidor.send_message(mensagem)
    except Exception as exc:  # noqa: BLE001
        return ResultadoEnvioEmail(False, str(exc)[:1000])

    return ResultadoEnvioEmail(True)
