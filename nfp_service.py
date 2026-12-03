"""Servicos do modulo NFP – Creditos."""
from __future__ import annotations

import asyncio
import csv
import io
import sys
import uuid
from collections import defaultdict
from typing import Any, BinaryIO, Iterable, Optional, Sequence, Union

from openpyxl import Workbook, load_workbook
from openpyxl.cell.cell import WriteOnlyCell
from sqlalchemy import delete, func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from models import (
    NfpAgenteCaptadorDB,
    NfpBatimentoDB,
    NfpCnpjCaptacaoCompetenciaDB,
    NfpCnpjLojaDB,
    NfpCpfCaptadoDB,
    NfpDoacaoAutomaticaDB,
    NfpDoadorDB,
    NfpRateioDB,
    NfpSefazCreditoDB,
)
from nfp_utils import (
    AGENTES_CAPTACAO_PADRAO,
    CAPTADORES_PADRAO,
    NOME_GENERICO_CONFERIR,
    achar_coluna,
    centavos_para_float,
    chave_base,
    chave_com_ocorrencia,
    cnpj_valido,
    competencia_referencia_das_datas,
    competencia_valida,
    cpf_valido,
    decidir_origem_rateio_credito,
    formatar_cnpj,
    formatar_cpf,
    limpar_documento,
    limpar_nota,
    nome_eh_generico,
    nome_loja_para_cadastro,
    normalizar_agente_captacao,
    origem_doador_auto_agente,
    origem_eh_rateio_agente,
    origem_rateio_agente,
    percentual_agente_padrao,
    rateio_centavos,
    situacao_credito_bloqueada,
    tipo_eh_doacao_automatica,
    valor_para_centavos,
)
from time_operacional import agora_operacional_naive


# Exportacoes do site podem trazer campos longos; o padrao do csv (128 KB) estoura.
csv.field_size_limit(min(sys.maxsize, 2**31 - 1))

# Insert em lotes evita milhares de INSERT individuais e cede o event loop entre lotes
# (1 worker no Fly: importacao NFP nao pode monopolizar a API / SIAT).
BATCH_INSERT_NFP = 1500


def _novo_id() -> str:
    return str(uuid.uuid4())


async def _bulk_insert_rows(db: AsyncSession, model, rows: list[dict]) -> None:
    """Insere dicionarios via Core insert em lotes, cedendo o event loop entre lotes."""
    if not rows:
        return
    for i in range(0, len(rows), BATCH_INSERT_NFP):
        lote = rows[i : i + BATCH_INSERT_NFP]
        await db.execute(insert(model), lote)
        await asyncio.sleep(0)


CAMPOS_ENDERECO = (
    "cep",
    "logradouro",
    "numero",
    "complemento",
    "bairro",
    "cidade",
    "uf",
)


def _texto_opcional(valor) -> Optional[str]:
    texto = str(valor or "").strip()
    return texto or None


def _bool_payload(valor, default: bool = True) -> bool:
    if valor is None:
        return default
    if isinstance(valor, bool):
        return valor
    texto = str(valor).strip().lower()
    if texto in {"1", "true", "sim", "s", "yes"}:
        return True
    if texto in {"0", "false", "nao", "não", "n", "no"}:
        return False
    return default


def _int_percentual(valor, default: int = 0) -> int:
    try:
        pct = int(valor)
    except (TypeError, ValueError):
        pct = default
    return max(0, min(100, pct))


def serializar_agente(row: NfpAgenteCaptadorDB) -> dict:
    return {
        "id": row.id,
        "numero_cadastro": int(getattr(row, "numero_cadastro", 0) or 0),
        "codigo": row.codigo,
        "tipo": row.tipo,
        "nome": row.nome,
        "nome_fantasia": row.nome_fantasia,
        "cpf": row.cpf,
        "cnpj": row.cnpj,
        "email": row.email,
        "telefone": row.telefone,
        "cep": row.cep,
        "logradouro": row.logradouro,
        "numero": row.numero,
        "complemento": row.complemento,
        "bairro": row.bairro,
        "cidade": row.cidade,
        "uf": row.uf,
        "percentual_agente": int(row.percentual_agente or 0),
        "percentual_aeb": 100 - int(row.percentual_agente or 0),
        "ativo": bool(row.ativo),
        "observacoes": row.observacoes,
        "criado_em": row.criado_em.isoformat() if row.criado_em else None,
        "atualizado_em": row.atualizado_em.isoformat() if row.atualizado_em else None,
    }


def serializar_doador(row: NfpDoadorDB) -> dict:
    return {
        "id": row.id,
        "numero_cadastro": int(getattr(row, "numero_cadastro", 0) or 0),
        "nome": row.nome,
        "email": row.email,
        "telefone": row.telefone,
        "cpf": row.cpf,
        "data_nascimento": row.data_nascimento,
        "unidade_captador": row.unidade_captador,
        "origem_cadastro": getattr(row, "origem_cadastro", None),
        "cep": row.cep,
        "logradouro": row.logradouro,
        "numero": row.numero,
        "complemento": row.complemento,
        "bairro": row.bairro,
        "cidade": row.cidade,
        "uf": row.uf,
        "ativo": bool(getattr(row, "ativo", True)),
        "observacoes": getattr(row, "observacoes", None),
        "criado_em": row.criado_em.isoformat() if row.criado_em else None,
        "atualizado_em": row.atualizado_em.isoformat() if getattr(row, "atualizado_em", None) else None,
    }


def serializar_cnpj(row: NfpCnpjLojaDB) -> dict:
    return {
        "id": row.id,
        "numero_cadastro": int(getattr(row, "numero_cadastro", 0) or 0),
        "cnpj": row.cnpj,
        "loja": row.loja,
        "razao_social": getattr(row, "razao_social", None),
        "inscricao_estadual": getattr(row, "inscricao_estadual", None),
        "captador": row.captador,
        "email": getattr(row, "email", None),
        "telefone": getattr(row, "telefone", None),
        "cep": getattr(row, "cep", None),
        "logradouro": getattr(row, "logradouro", None),
        "numero": getattr(row, "numero", None),
        "complemento": getattr(row, "complemento", None),
        "bairro": getattr(row, "bairro", None),
        "cidade": getattr(row, "cidade", None),
        "uf": getattr(row, "uf", None),
        "cnpj_conferir": bool(row.cnpj_conferir),
        "ativo": bool(getattr(row, "ativo", True)),
        "observacoes": getattr(row, "observacoes", None),
        "criado_em": row.criado_em.isoformat() if row.criado_em else None,
        "atualizado_em": row.atualizado_em.isoformat() if getattr(row, "atualizado_em", None) else None,
    }


def serializar_cpf_captado(row: NfpCpfCaptadoDB) -> dict:
    return {
        "id": row.id,
        "numero_cadastro": int(getattr(row, "numero_cadastro", 0) or 0),
        "cpf": row.cpf,
        "nome": row.nome,
        "captador": row.captador,
        "email": getattr(row, "email", None),
        "telefone": getattr(row, "telefone", None),
        "ativo": bool(getattr(row, "ativo", True)),
        "observacoes": getattr(row, "observacoes", None),
        "criado_em": row.criado_em.isoformat() if row.criado_em else None,
        "atualizado_em": row.atualizado_em.isoformat() if getattr(row, "atualizado_em", None) else None,
    }


def aplicar_endereco(obj, payload: dict) -> None:
    for campo in CAMPOS_ENDERECO:
        if campo not in payload:
            continue
        valor = _texto_opcional(payload.get(campo))
        if campo == "cep" and valor:
            valor = limpar_documento(valor)[:8]
        if campo == "uf" and valor:
            valor = valor.upper()[:2]
        setattr(obj, campo, valor)


async def mapa_percentual_agentes(db: AsyncSession, organizacao_id: str) -> dict[str, int]:
    rows = (
        await db.execute(
            select(NfpAgenteCaptadorDB).where(NfpAgenteCaptadorDB.organizacao_id == organizacao_id)
        )
    ).scalars().all()
    mapa = {normalizar_agente_captacao(r.codigo): int(r.percentual_agente or 0) for r in rows}
    for codigo in CAPTADORES_PADRAO:
        chave = normalizar_agente_captacao(codigo)
        if chave not in mapa:
            mapa[chave] = percentual_agente_padrao(chave)
    return mapa


async def proximo_numero_cadastro_agente(db: AsyncSession, organizacao_id: str) -> int:
    atual = (
        await db.execute(
            select(func.coalesce(func.max(NfpAgenteCaptadorDB.numero_cadastro), 0)).where(
                NfpAgenteCaptadorDB.organizacao_id == organizacao_id
            )
        )
    ).scalar_one()
    return int(atual or 0) + 1


async def garantir_agentes_padrao(db: AsyncSession, organizacao_id: str) -> dict:
    existentes = (
        await db.execute(
            select(NfpAgenteCaptadorDB).where(NfpAgenteCaptadorDB.organizacao_id == organizacao_id)
        )
    ).scalars().all()
    por_codigo = {normalizar_agente_captacao(r.codigo): r for r in existentes}
    proximo = await proximo_numero_cadastro_agente(db, organizacao_id)
    criados = 0
    agora = agora_operacional_naive()
    for codigo in CAPTADORES_PADRAO:
        chave = normalizar_agente_captacao(codigo)
        if chave in por_codigo:
            continue
        db.add(
            NfpAgenteCaptadorDB(
                organizacao_id=organizacao_id,
                numero_cadastro=proximo,
                codigo=chave,
                tipo="PJ",
                nome=codigo.strip(),
                percentual_agente=percentual_agente_padrao(chave),
                ativo=True,
                criado_em=agora,
                atualizado_em=agora,
            )
        )
        proximo += 1
        criados += 1
    if criados:
        await db.commit()
    return {"criados": criados, "total_padrao": len(CAPTADORES_PADRAO)}


def _cel(v) -> str:
    if v is None:
        return ""
    return str(v).strip()


def _bytes_arquivo(arquivo: BinaryIO | bytes) -> bytes:
    if hasattr(arquivo, "read"):
        raw = arquivo.read()
        if hasattr(arquivo, "seek"):
            try:
                arquivo.seek(0)
            except Exception:
                pass
        return raw if isinstance(raw, (bytes, bytearray)) else bytes(raw or b"")
    return arquivo if isinstance(arquivo, (bytes, bytearray)) else bytes(arquivo or b"")


def _decodificar_csv(raw: bytes) -> str:
    """Decodifica CSV do site SEFAZ (UTF-16 com BOM, UTF-8 ou Latin-1/cp1252)."""
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        tentativas = ("utf-16",)
    elif raw[:4000].count(b"\x00") > len(raw[:4000]) // 4:
        # Muitos bytes nulos = UTF-16 sem BOM.
        tentativas = ("utf-16-le", "utf-16-be")
    else:
        tentativas = ("utf-8-sig", "utf-8", "cp1252", "latin-1")

    for enc in tentativas:
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("latin-1", errors="replace")


def _ler_planilha_csv(raw: bytes) -> tuple[list[str], list[dict[str, Any]]]:
    text = _decodificar_csv(raw)
    if not text:
        raise ValueError("Nao foi possivel ler o CSV (encoding).")

    # Remove BOM residual
    if text.startswith("\ufeff"):
        text = text.lstrip("\ufeff")

    first = next((ln for ln in text.splitlines() if ln.strip()), "")
    if not first:
        return [], []
    if first.count("\t") >= first.count(";") and first.count("\t") >= first.count(","):
        delim = "\t"
    elif first.count(";") >= first.count(","):
        delim = ";"
    else:
        delim = ","

    reader = csv.DictReader(io.StringIO(text), delimiter=delim)
    headers = [(_cel(h) or f"col_{i}") for i, h in enumerate(reader.fieldnames or [])]
    # DictReader keys are original fieldnames
    dados: list[dict[str, Any]] = []
    for row in reader:
        if not row or not any(_cel(v) for v in row.values()):
            continue
        item = {}
        for h in reader.fieldnames or []:
            chave = _cel(h) or h
            item[chave] = row.get(h)
        dados.append(item)
    # normalize headers list to match item keys
    if dados:
        headers = list(dados[0].keys())
    return headers, dados


def _ler_planilha(arquivo: BinaryIO | bytes) -> tuple[list[str], list[dict[str, Any]]]:
    raw = _bytes_arquivo(arquivo)
    if not raw:
        return [], []
    # XLSX/OLE signature
    if raw[:2] == b"PK" or raw[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        wb = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        ws = wb[wb.sheetnames[0]]
        rows_iter = ws.iter_rows(values_only=True)
        header_row = next(rows_iter, None)
        if not header_row:
            wb.close()
            return [], []
        headers = [_cel(h) or f"col_{i}" for i, h in enumerate(header_row)]
        dados = []
        for row in rows_iter:
            if not row or not any(_cel(c) for c in row):
                continue
            item = {}
            for i, h in enumerate(headers):
                item[h] = row[i] if i < len(row) else None
            dados.append(item)
        wb.close()
        return headers, dados
    return _ler_planilha_csv(raw)


def _ler_varios_arquivos(arquivos: Sequence[BinaryIO | bytes]) -> tuple[list[str], list[dict[str, Any]]]:
    headers_ref: list[str] = []
    dados: list[dict[str, Any]] = []
    for arq in arquivos:
        headers, parte = _ler_planilha(arq)
        if not parte:
            continue
        if not headers_ref:
            headers_ref = headers
        dados.extend(parte)
    return headers_ref, dados


def _adicionar_ocorrencias(linhas: list[dict], grupo_keys: list[str]) -> list[dict]:
    contadores: dict[tuple, int] = defaultdict(int)
    out = []
    for linha in linhas:
        chave = tuple(linha.get(k) for k in grupo_keys)
        contadores[chave] += 1
        nova = dict(linha)
        nova["ocorrencia"] = contadores[chave]
        out.append(nova)
    return out


def _montar_registros_batimento(
    doacoes: Sequence[dict[str, Any]],
    sefaz: Sequence[dict[str, Any]],
    organizacao_id: str,
    competencia: str,
) -> list[dict[str, Any]]:
    """Monta linhas de batimento (CPU-bound). Roda em thread para nao travar o event loop."""
    mapa_sefaz: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for s in sefaz:
        chave = (limpar_documento(s.get("cnpj_emitente")), limpar_nota(s.get("numero_nota")))
        mapa_sefaz[chave].append(s)

    rows: list[dict[str, Any]] = []
    for d in doacoes:
        chave = (
            limpar_documento(d.get("cnpj_estabelecimento")),
            limpar_nota(d.get("numero_nota")),
        )
        matches = mapa_sefaz.get(chave) or []
        for idx, s in enumerate(matches, start=1):
            rows.append(
                {
                    "id": _novo_id(),
                    "organizacao_id": organizacao_id,
                    "competencia": competencia,
                    "id_doacao": d.get("id"),
                    "id_sefaz": s.get("id"),
                    "cpf_doador_cadastrador": d.get("cpf_doador_cadastrador"),
                    "cnpj_estabelecimento": d.get("cnpj_estabelecimento"),
                    "emitente": s.get("emitente"),
                    "numero_nota": d.get("numero_nota"),
                    "data_emissao": s.get("data_emissao"),
                    "data_nota": d.get("data_nota"),
                    "ocorrencia": idx,
                    "valor_nota_centavos": int(d.get("valor_nota_centavos") or 0),
                    "valor_nf_centavos": int(s.get("valor_nf_centavos") or 0),
                    "creditos_centavos": int(s.get("creditos_centavos") or 0),
                }
            )
    return rows


def _preparar_linhas_doacoes(
    headers: list[str],
    dados: list[dict[str, Any]],
    organizacao_id: str,
    competencia: Optional[str],
) -> tuple[list[dict[str, Any]], str, int, int]:
    """Parse CPU-bound de Pedidos (doacao automatica)."""
    col_numero = achar_coluna(headers, ["número da nota", "numero da nota", "no.", "nota"])
    col_valor = achar_coluna(headers, ["valor da nota", "valor nota"])
    col_data = achar_coluna(headers, ["data da nota", "data nota"])
    col_entidade = achar_coluna(headers, ["cnpj entidade social"])
    col_cpf = achar_coluna(headers, ["cpf doador/cadastrador", "cpf doador", "cpf cadastrador"])
    col_pedido = achar_coluna(headers, ["data do pedido"])
    col_status = achar_coluna(headers, ["status do pedido", "status"])
    col_tipo = achar_coluna(headers, ["tipo da doação", "tipo da doacao", "tipo"])
    col_estab = achar_coluna(headers, ["cnpj estabelecimento", "cnpj do estabelecimento"])
    if not col_numero or not col_estab:
        raise ValueError("Planilha de doacao automatica sem colunas obrigatorias.")

    linhas_brutas = 0
    ignorados_tipo = 0
    linhas: list[dict[str, Any]] = []
    datas_ref: list[str] = []
    for row in dados:
        linhas_brutas += 1
        tipo = _cel(row.get(col_tipo)) if col_tipo else ""
        if not tipo_eh_doacao_automatica(tipo):
            ignorados_tipo += 1
            continue
        numero = limpar_nota(row.get(col_numero))
        cnpj_estab = limpar_documento(row.get(col_estab))
        if not numero and not cnpj_estab:
            continue
        data_nota = _cel(row.get(col_data)) if col_data else ""
        if " " in data_nota:
            data_nota = data_nota.split(" ")[0]
        if data_nota:
            datas_ref.append(data_nota)
        base = chave_base(cnpj_estab, numero, data_nota)
        linhas.append(
            {
                "numero_nota": numero,
                "valor_nota_cent": valor_para_centavos(row.get(col_valor)) if col_valor else 0,
                "data_nota": data_nota,
                "cnpj_entidade_social": limpar_documento(row.get(col_entidade)) if col_entidade else "",
                "cpf_doador": limpar_documento(row.get(col_cpf)) if col_cpf else "",
                "data_pedido": _cel(row.get(col_pedido)) if col_pedido else "",
                "status_pedido": _cel(row.get(col_status)) if col_status else "",
                "tipo_doacao": tipo,
                "cnpj_estabelecimento": cnpj_estab,
                "chave_base": base,
            }
        )

    if competencia and competencia_valida(competencia):
        competencia_final = competencia
    else:
        competencia_final = competencia_referencia_das_datas(datas_ref)

    for linha in linhas:
        linha["competencia"] = competencia_final

    linhas = _adicionar_ocorrencias(linhas, ["competencia", "chave_base"])
    registros: list[dict[str, Any]] = []
    for linha in linhas:
        cent = int(linha["valor_nota_cent"] or 0)
        registros.append(
            {
                "id": _novo_id(),
                "organizacao_id": organizacao_id,
                "numero_nota": linha["numero_nota"],
                "valor_nota": centavos_para_float(cent),
                "valor_nota_centavos": cent,
                "data_nota": linha["data_nota"],
                "cnpj_entidade_social": linha["cnpj_entidade_social"],
                "cpf_doador_cadastrador": linha["cpf_doador"],
                "data_pedido": linha["data_pedido"],
                "status_pedido": linha["status_pedido"],
                "tipo_doacao": linha["tipo_doacao"],
                "cnpj_estabelecimento": linha["cnpj_estabelecimento"],
                "chave": chave_com_ocorrencia(linha["chave_base"], linha["ocorrencia"]),
                "competencia": competencia_final,
            }
        )
    return registros, competencia_final, linhas_brutas, ignorados_tipo


def _preparar_linhas_sefaz(
    headers: list[str],
    dados: list[dict[str, Any]],
    organizacao_id: str,
    competencia: Optional[str],
) -> tuple[list[dict[str, Any]], list[tuple[str, str]], str, int, int]:
    """Parse CPU-bound de Creditos SEFAZ (ConsultaNFP). Exclui situacao Bloqueado."""
    col_cnpj = achar_coluna(headers, ["cnpj emit.", "cnpj emitente", "cnpj do emitente", "cnpj estabelecimento", "cnpj"])
    col_emitente = achar_coluna(headers, ["emitente", "nome emitente", "estabelecimento", "loja"])
    col_numero = achar_coluna(headers, ["número da nota", "numero da nota", "número nf", "numero nf", "nota", "no."])
    col_emissao = achar_coluna(headers, ["data emissão", "data emissao", "data da emissão", "data da emissao", "data"])
    col_valor = achar_coluna(headers, ["valor nf", "valor da nf", "valor nota", "valor da nota", "valor total"])
    col_registro = achar_coluna(headers, ["data registro", "data do registro", "registro"])
    col_creditos = achar_coluna(headers, ["créditos", "creditos", "valor do crédito", "valor do credito", "crédito", "credito"])
    col_situacao = achar_coluna(headers, ["situação do crédito", "situacao do credito", "situação", "situacao", "status"])
    if not col_cnpj or not col_numero:
        raise ValueError("Planilha SEFAZ sem colunas obrigatorias (CNPJ emitente e numero da nota).")

    linhas: list[dict[str, Any]] = []
    pares_nome: list[tuple[str, str]] = []
    datas_ref: list[str] = []
    linhas_arquivo = 0
    ignorados_bloqueados = 0
    for row in dados:
        cnpj = limpar_documento(row.get(col_cnpj))
        numero = limpar_nota(row.get(col_numero))
        if not cnpj and not numero:
            continue
        linhas_arquivo += 1
        situacao = _cel(row.get(col_situacao)) if col_situacao else ""
        if situacao_credito_bloqueada(situacao):
            ignorados_bloqueados += 1
            continue
        emitente = _cel(row.get(col_emitente)) if col_emitente else ""
        data_emissao = _cel(row.get(col_emissao)) if col_emissao else ""
        if " " in data_emissao:
            data_emissao = data_emissao.split(" ")[0]
        if data_emissao:
            datas_ref.append(data_emissao)
        pares_nome.append((cnpj, emitente))
        base = chave_base(cnpj, numero, data_emissao)
        linhas.append(
            {
                "cnpj_emitente": cnpj,
                "emitente": emitente,
                "numero_nota": numero,
                "data_emissao": data_emissao,
                "valor_nf_cent": valor_para_centavos(row.get(col_valor)) if col_valor else 0,
                "data_registro": _cel(row.get(col_registro)) if col_registro else "",
                "creditos_cent": valor_para_centavos(row.get(col_creditos)) if col_creditos else 0,
                "situacao_credito": situacao,
                "chave_base": base,
            }
        )

    if competencia and competencia_valida(competencia):
        competencia_final = competencia
    else:
        competencia_final = competencia_referencia_das_datas(datas_ref)

    for linha in linhas:
        linha["competencia"] = competencia_final

    linhas = _adicionar_ocorrencias(linhas, ["competencia", "chave_base"])
    registros: list[dict[str, Any]] = []
    for linha in linhas:
        vcent = int(linha["valor_nf_cent"] or 0)
        ccent = int(linha["creditos_cent"] or 0)
        registros.append(
            {
                "id": _novo_id(),
                "organizacao_id": organizacao_id,
                "cnpj_emitente": linha["cnpj_emitente"],
                "emitente": linha["emitente"],
                "numero_nota": linha["numero_nota"],
                "data_emissao": linha["data_emissao"],
                "valor_nf": centavos_para_float(vcent),
                "valor_nf_centavos": vcent,
                "data_registro": linha["data_registro"],
                "creditos": centavos_para_float(ccent),
                "creditos_centavos": ccent,
                "situacao_credito": linha["situacao_credito"],
                "chave": chave_com_ocorrencia(linha["chave_base"], linha["ocorrencia"]),
                "competencia": competencia_final,
            }
        )
    return registros, pares_nome, competencia_final, ignorados_bloqueados, linhas_arquivo


async def enriquecer_nomes_cnpjs_genericos(
    db: AsyncSession,
    organizacao_id: str,
    pares_cnpj_nome: Iterable[tuple[str, str]],
) -> int:
    """Substitui nome generico no cadastro quando a SEFAZ traz nome real."""
    atualizados = 0
    mapa: dict[str, str] = {}
    for cnpj, nome in pares_cnpj_nome:
        c = limpar_documento(cnpj)
        n = (nome or "").strip()
        if c and n and not nome_eh_generico(n):
            mapa[c] = n
    if not mapa:
        return 0

    resultado = await db.execute(
        select(NfpCnpjLojaDB).where(NfpCnpjLojaDB.organizacao_id == organizacao_id)
    )
    for loja in resultado.scalars().all():
        if not nome_eh_generico(loja.loja):
            continue
        novo = mapa.get(limpar_documento(loja.cnpj))
        if not novo:
            continue
        loja.loja = novo
        if cnpj_valido(loja.cnpj):
            loja.cnpj_conferir = False
        atualizados += 1
    return atualizados


ORIGEM_DOADOR_MANUAL = "MANUAL"
ORIGEM_DOADOR_PLANILHA = "PLANILHA"
ORIGEM_DOADOR_DOACAO = "DOACAO_AUTOMATICA"
UNIDADE_DOADOR_DIRETO_AEB = "AEB"


async def proximo_numero_cadastro_doador(db: AsyncSession, organizacao_id: str) -> int:
    atual = (
        await db.execute(
            select(func.coalesce(func.max(NfpDoadorDB.numero_cadastro), 0)).where(
                NfpDoadorDB.organizacao_id == organizacao_id
            )
        )
    ).scalar_one()
    return int(atual or 0) + 1


async def proximo_numero_cadastro_cnpj(db: AsyncSession, organizacao_id: str) -> int:
    atual = (
        await db.execute(
            select(func.coalesce(func.max(NfpCnpjLojaDB.numero_cadastro), 0)).where(
                NfpCnpjLojaDB.organizacao_id == organizacao_id
            )
        )
    ).scalar_one()
    return int(atual or 0) + 1


async def proximo_numero_cadastro_cpf_captado(db: AsyncSession, organizacao_id: str) -> int:
    atual = (
        await db.execute(
            select(func.coalesce(func.max(NfpCpfCaptadoDB.numero_cadastro), 0)).where(
                NfpCpfCaptadoDB.organizacao_id == organizacao_id
            )
        )
    ).scalar_one()
    return int(atual or 0) + 1


async def mapa_cpfs_captados_agente(
    db: AsyncSession,
    organizacao_id: str,
) -> dict[str, str]:
    """CPF limpo -> captador (somente ativos)."""
    rows = (
        await db.execute(
            select(NfpCpfCaptadoDB).where(
                NfpCpfCaptadoDB.organizacao_id == organizacao_id,
                NfpCpfCaptadoDB.ativo.is_(True),
            )
        )
    ).scalars().all()
    out: dict[str, str] = {}
    for row in rows:
        cpf = limpar_documento(row.cpf)
        captador = normalizar_agente_captacao(row.captador)
        if cpf and captador and captador != "AEB":
            out[cpf] = captador
    return out


def nome_placeholder_doador(cpf: str) -> str:
    digitos = limpar_documento(cpf)
    if len(digitos) == 11:
        return f"Doador {digitos[:3]}.***.***-{digitos[-2:]}"
    return f"Doador CPF {digitos or 'pendente'}"


async def garantir_doador_por_cpf(
    db: AsyncSession,
    organizacao_id: str,
    cpf: str,
    *,
    nome: Optional[str] = None,
    unidade_captador: Optional[str] = UNIDADE_DOADOR_DIRETO_AEB,
    origem_cadastro: str = ORIGEM_DOADOR_DOACAO,
    existentes: Optional[dict[str, NfpDoadorDB]] = None,
    contador_numero: Optional[list[int]] = None,
) -> tuple[Optional[NfpDoadorDB], bool]:
    """Garante ficha de doador. Retorna (row, criado)."""
    cpf_limpo = limpar_documento(cpf)
    if not cpf_limpo or not cpf_valido(cpf_limpo):
        return None, False

    row = None
    if existentes is not None:
        row = existentes.get(cpf_limpo)
    else:
        row = (
            await db.execute(
                select(NfpDoadorDB).where(
                    NfpDoadorDB.organizacao_id == organizacao_id,
                    NfpDoadorDB.cpf == cpf_limpo,
                )
            )
        ).scalar_one_or_none()

    if row:
        return row, False

    if contador_numero is not None:
        numero = int(contador_numero[0])
        contador_numero[0] = numero + 1
    else:
        numero = await proximo_numero_cadastro_doador(db, organizacao_id)

    agora = agora_operacional_naive()
    nome_final = (nome or "").strip() or nome_placeholder_doador(cpf_limpo)
    row = NfpDoadorDB(
        organizacao_id=organizacao_id,
        numero_cadastro=numero,
        nome=nome_final,
        cpf=cpf_limpo,
        unidade_captador=normalizar_agente_captacao(unidade_captador) if unidade_captador else UNIDADE_DOADOR_DIRETO_AEB,
        origem_cadastro=origem_cadastro,
        ativo=True,
        criado_em=agora,
        atualizado_em=agora,
    )
    db.add(row)
    if existentes is not None:
        existentes[cpf_limpo] = row
    return row, True


async def sincronizar_doadores_de_doacoes(
    db: AsyncSession,
    organizacao_id: str,
    competencia: Optional[str] = None,
) -> dict:
    """Inclui no cadastro CPFs de doacao automatica (doadores diretos AEB)."""
    q = (
        select(NfpDoacaoAutomaticaDB.cpf_doador_cadastrador)
        .where(NfpDoacaoAutomaticaDB.organizacao_id == organizacao_id)
        .distinct()
    )
    if competencia and competencia_valida(competencia):
        q = q.where(NfpDoacaoAutomaticaDB.competencia == competencia)

    cpfs_raw = (await db.execute(q)).scalars().all()
    cpfs = sorted({limpar_documento(c) for c in cpfs_raw if limpar_documento(c)})

    existentes_rows = (
        await db.execute(
            select(NfpDoadorDB).where(NfpDoadorDB.organizacao_id == organizacao_id)
        )
    ).scalars().all()
    existentes = {limpar_documento(r.cpf): r for r in existentes_rows if limpar_documento(r.cpf)}
    contador_numero = [await proximo_numero_cadastro_doador(db, organizacao_id)]
    mapa_cpf_agente = await mapa_cpfs_captados_agente(db, organizacao_id)

    criados = 0
    ja_existiam = 0
    invalidos = 0
    alinhados = 0
    for cpf in cpfs:
        if not cpf_valido(cpf):
            invalidos += 1
            continue
        unidade = mapa_cpf_agente.get(cpf) or UNIDADE_DOADOR_DIRETO_AEB
        _, criado = await garantir_doador_por_cpf(
            db,
            organizacao_id,
            cpf,
            unidade_captador=unidade,
            origem_cadastro=ORIGEM_DOADOR_DOACAO,
            existentes=existentes,
            contador_numero=contador_numero,
        )
        if criado:
            criados += 1
        else:
            ja_existiam += 1
            # Se o CPF ja existe como AEB mas agora esta captado por agente, alinha unidade.
            row = existentes.get(cpf)
            if row and unidade != UNIDADE_DOADOR_DIRETO_AEB:
                atual = normalizar_agente_captacao(row.unidade_captador)
                if atual in {"", "AEB"}:
                    row.unidade_captador = unidade
                    row.atualizado_em = agora_operacional_naive()
                    alinhados += 1

    if criados or alinhados:
        await db.commit()

    return {
        "cpfs_analisados": len(cpfs),
        "criados": criados,
        "ja_existiam": ja_existiam,
        "invalidos": invalidos,
        "total_cadastro": len(existentes),
    }


async def importar_doadores(
    db: AsyncSession,
    organizacao_id: str,
    arquivo: BinaryIO,
) -> dict:
    headers, dados = _ler_planilha(arquivo)
    col_nome = achar_coluna(headers, ["nome"])
    col_cpf = achar_coluna(headers, ["cpf"])
    col_email = achar_coluna(headers, ["email", "e-mail"])
    col_telefone = achar_coluna(headers, ["telefone", "fone", "celular"])
    col_unidade = achar_coluna(headers, ["unidade_captador", "unidade / captador", "unidade", "captador"])
    if not col_nome or not col_cpf:
        raise ValueError("Nao encontrei as colunas obrigatorias: nome e cpf.")

    inseridos = 0
    ignorados = 0
    proximo = await proximo_numero_cadastro_doador(db, organizacao_id)
    for row in dados:
        nome = _cel(row.get(col_nome))
        cpf = limpar_documento(row.get(col_cpf))
        if not nome or not cpf:
            continue
        existe = await db.execute(
            select(NfpDoadorDB.id).where(
                NfpDoadorDB.organizacao_id == organizacao_id,
                NfpDoadorDB.cpf == cpf,
            )
        )
        if existe.scalar_one_or_none():
            ignorados += 1
            continue
        db.add(
            NfpDoadorDB(
                organizacao_id=organizacao_id,
                numero_cadastro=proximo,
                nome=nome,
                email=_cel(row.get(col_email)) if col_email else None,
                telefone=_cel(row.get(col_telefone)) if col_telefone else None,
                cpf=cpf,
                unidade_captador=_cel(row.get(col_unidade)) if col_unidade else None,
                origem_cadastro=ORIGEM_DOADOR_PLANILHA,
                ativo=True,
                criado_em=agora_operacional_naive(),
                atualizado_em=agora_operacional_naive(),
            )
        )
        proximo += 1
        inseridos += 1
    await db.commit()
    return {"inseridos": inseridos, "ignorados": ignorados}


async def importar_cnpjs(
    db: AsyncSession,
    organizacao_id: str,
    arquivo: BinaryIO,
    captador_padrao: str = "DIEGO",
    competencia: Optional[str] = None,
) -> dict:
    """Importa CNPJs do agente.

    Cadastro mestre: so acrescenta CNPJs novos (nao apaga historico de cadastro).

    Com competencia: a planilha vira o conjunto vigente do captador naquele mes
    (substitui os vinculos anteriores da mesma competencia). Esse conjunto vale
    nos fechamentos seguintes ate uma nova importacao do agente.
    """
    headers, dados = _ler_planilha(arquivo)
    col_cnpj = achar_coluna(headers, ["cnpj"])
    col_loja = achar_coluna(headers, ["nome da loja", "loja", "estabelecimento", "emitente"])
    col_captador = achar_coluna(headers, ["captador", "unidade/captador", "unidade"])
    if not col_cnpj:
        raise ValueError("Nao encontrei a coluna obrigatoria: CNPJ.")

    if competencia and not competencia_valida(competencia):
        raise ValueError("Competencia invalida. Use YYYY-MM.")

    inseridos = 0
    ignorados = 0
    conferir = 0
    vinculos = 0
    vinculos_substituidos = 0
    saidas = 0
    entradas = 0
    competencia_anterior: Optional[str] = None
    linhas_arquivo = 0
    proximo = await proximo_numero_cadastro_cnpj(db, organizacao_id)
    captador_padrao_n = normalizar_agente_captacao(captador_padrao) or "DIEGO"

    # Normaliza linhas da planilha (um CNPJ pode repetir: fica a ultima ocorrencia).
    planilha: dict[str, dict[str, str]] = {}
    for row in dados:
        cnpj = limpar_documento(row.get(col_cnpj))
        if not cnpj:
            continue
        linhas_arquivo += 1
        loja_raw = _cel(row.get(col_loja)) if col_loja else ""
        captador = normalizar_agente_captacao(
            _cel(row.get(col_captador)) if col_captador else captador_padrao_n
        ) or captador_padrao_n
        loja = nome_loja_para_cadastro(cnpj, loja_raw)
        planilha[cnpj] = {"loja": loja, "captador": captador, "loja_raw": loja_raw}

    for cnpj, info in planilha.items():
        loja = info["loja"]
        captador = info["captador"]
        precisa_conferir = loja == NOME_GENERICO_CONFERIR or not cnpj_valido(cnpj)

        atual = (
            await db.execute(
                select(NfpCnpjLojaDB).where(
                    NfpCnpjLojaDB.organizacao_id == organizacao_id,
                    NfpCnpjLojaDB.cnpj == cnpj,
                )
            )
        ).scalar_one_or_none()
        if atual:
            if nome_eh_generico(atual.loja) and not nome_eh_generico(loja) and loja != NOME_GENERICO_CONFERIR:
                atual.loja = loja
                atual.cnpj_conferir = False
            # Cadastro mestre nao remove quem saiu da planilha — o rateio usa o historico.
            ignorados += 1
        else:
            db.add(
                NfpCnpjLojaDB(
                    organizacao_id=organizacao_id,
                    numero_cadastro=proximo,
                    cnpj=cnpj,
                    loja=loja,
                    captador=captador,
                    cnpj_conferir=precisa_conferir,
                    ativo=True,
                    criado_em=agora_operacional_naive(),
                    atualizado_em=agora_operacional_naive(),
                )
            )
            proximo += 1
            inseridos += 1
            if precisa_conferir:
                conferir += 1

    if competencia:
        captadores_planilha = {info["captador"] for info in planilha.values()} or {captador_padrao_n}
        anterior_comp, anterior_cnpjs = await _lista_captacao_anterior(
            db, organizacao_id, competencia, captadores_planilha
        )
        competencia_anterior = anterior_comp
        saidas = len(anterior_cnpjs - set(planilha))
        entradas = len(set(planilha) - anterior_cnpjs)

        # Substitui o conjunto do(s) captador(es) nesta competencia.
        result = await db.execute(
            delete(NfpCnpjCaptacaoCompetenciaDB).where(
                NfpCnpjCaptacaoCompetenciaDB.organizacao_id == organizacao_id,
                NfpCnpjCaptacaoCompetenciaDB.competencia == competencia,
                NfpCnpjCaptacaoCompetenciaDB.captador.in_(sorted(captadores_planilha)),
            )
        )
        vinculos_substituidos = int(result.rowcount or 0)

        agora = agora_operacional_naive()
        for cnpj, info in planilha.items():
            db.add(
                NfpCnpjCaptacaoCompetenciaDB(
                    organizacao_id=organizacao_id,
                    competencia=competencia,
                    cnpj=cnpj,
                    captador=info["captador"],
                    loja=info["loja"],
                    criado_em=agora,
                    atualizado_em=agora,
                )
            )
            vinculos += 1

    await db.commit()
    return {
        "inseridos": inseridos,
        "ignorados": ignorados,
        "cnpj_conferir": conferir,
        "competencia": competencia,
        "linhas_arquivo": linhas_arquivo,
        "vinculos_competencia": vinculos,
        "competencia_anterior": competencia_anterior,
        "saidas": saidas,
        "entradas": entradas,
        "vinculos_substituidos": vinculos_substituidos,
    }


async def _lista_captacao_anterior(
    db: AsyncSession,
    organizacao_id: str,
    competencia: str,
    captadores: Iterable[str],
) -> tuple[Optional[str], set[str]]:
    """Ultima lista do(s) captador(es) antes da competencia informada."""
    alvo = sorted({c for c in captadores if c})
    if not alvo:
        return None, set()

    rows = (
        await db.execute(
            select(
                NfpCnpjCaptacaoCompetenciaDB.competencia,
                NfpCnpjCaptacaoCompetenciaDB.cnpj,
            ).where(
                NfpCnpjCaptacaoCompetenciaDB.organizacao_id == organizacao_id,
                NfpCnpjCaptacaoCompetenciaDB.competencia < competencia,
                NfpCnpjCaptacaoCompetenciaDB.captador.in_(alvo),
            )
        )
    ).all()
    if not rows:
        return None, set()

    ultima = max(r[0] for r in rows)
    return ultima, {limpar_documento(r[1]) for r in rows if r[0] == ultima and limpar_documento(r[1])}


async def mapa_cnpjs_captacao_vigente(
    db: AsyncSession,
    organizacao_id: str,
    competencia: str,
) -> dict[str, dict[str, str]]:
    """Retorna CNPJ -> {captador, loja} pela ultima planilha vigente de cada captador.

    Vigencia: maior competencia <= competencia do fechamento com vinculos daquele captador.
    """
    if not competencia_valida(competencia):
        return {}

    rows = (
        await db.execute(
            select(NfpCnpjCaptacaoCompetenciaDB).where(
                NfpCnpjCaptacaoCompetenciaDB.organizacao_id == organizacao_id,
                NfpCnpjCaptacaoCompetenciaDB.competencia <= competencia,
            )
        )
    ).scalars().all()
    if not rows:
        return {}

    # Ultima competencia com importacao por captador.
    ultima_por_captador: dict[str, str] = {}
    for v in rows:
        captador = normalizar_agente_captacao(v.captador)
        comp = (v.competencia or "").strip()
        if not captador or not competencia_valida(comp):
            continue
        atual = ultima_por_captador.get(captador)
        if not atual or comp > atual:
            ultima_por_captador[captador] = comp

    mapa: dict[str, dict[str, str]] = {}
    for v in rows:
        captador = normalizar_agente_captacao(v.captador)
        if not captador:
            continue
        if v.competencia != ultima_por_captador.get(captador):
            continue
        cnpj = limpar_documento(v.cnpj)
        if not cnpj:
            continue
        mapa[cnpj] = {
            "captador": captador,
            "loja": v.loja or "",
            "competencia_vigencia": v.competencia,
        }
    return mapa


async def importar_doacoes_sefaz(
    db: AsyncSession,
    organizacao_id: str,
    arquivo: BinaryIO,
    competencia: Optional[str] = None,
) -> dict:
    raw = _bytes_arquivo(arquivo)

    def _parse() -> tuple[list[dict[str, Any]], str, int, int]:
        headers, dados = _ler_planilha(raw)
        return _preparar_linhas_doacoes(headers, dados, organizacao_id, competencia)

    registros, competencia_final, linhas_brutas, ignorados_tipo = await asyncio.to_thread(_parse)

    await db.execute(
        delete(NfpDoacaoAutomaticaDB).where(
            NfpDoacaoAutomaticaDB.organizacao_id == organizacao_id,
            NfpDoacaoAutomaticaDB.competencia == competencia_final,
        )
    )
    await db.execute(
        delete(NfpBatimentoDB).where(
            NfpBatimentoDB.organizacao_id == organizacao_id,
            NfpBatimentoDB.competencia == competencia_final,
        )
    )
    await _bulk_insert_rows(db, NfpDoacaoAutomaticaDB, registros)
    await db.commit()
    batidos = await gerar_batimento(db, organizacao_id, competencia_final)
    sync = await sincronizar_doadores_de_doacoes(db, organizacao_id, competencia=competencia_final)
    return {
        "inseridos": len(registros),
        "linhas_arquivo": linhas_brutas,
        "ignorados_tipo": ignorados_tipo,
        "competencia": competencia_final,
        "batimentos": batidos,
        "cruzamentos": batidos,
        "doadores_sincronizados": sync,
    }


async def importar_sefaz_creditos(
    db: AsyncSession,
    organizacao_id: str,
    arquivo: Union[BinaryIO, Sequence[BinaryIO | bytes], None] = None,
    competencia: Optional[str] = None,
    arquivos: Optional[Sequence[BinaryIO | bytes]] = None,
) -> dict:
    lista: list[BinaryIO | bytes] = []
    if arquivos:
        lista.extend(list(arquivos))
    if arquivo is not None and not isinstance(arquivo, (list, tuple)):
        lista.append(arquivo)
    if not lista:
        raise ValueError("Nenhum arquivo de creditos informado.")

    payloads = [_bytes_arquivo(arq) for arq in lista]

    def _parse() -> tuple[list[dict[str, Any]], list[tuple[str, str]], str, int, int]:
        headers, dados = _ler_varios_arquivos(payloads)
        return _preparar_linhas_sefaz(headers, dados, organizacao_id, competencia)

    (
        registros,
        pares_nome,
        competencia_final,
        ignorados_bloqueados,
        linhas_arquivo,
    ) = await asyncio.to_thread(_parse)

    await db.execute(
        delete(NfpSefazCreditoDB).where(
            NfpSefazCreditoDB.organizacao_id == organizacao_id,
            NfpSefazCreditoDB.competencia == competencia_final,
        )
    )
    await db.execute(
        delete(NfpBatimentoDB).where(
            NfpBatimentoDB.organizacao_id == organizacao_id,
            NfpBatimentoDB.competencia == competencia_final,
        )
    )
    await _bulk_insert_rows(db, NfpSefazCreditoDB, registros)
    nomes_ok = await enriquecer_nomes_cnpjs_genericos(db, organizacao_id, pares_nome)
    await db.commit()
    batidos = await gerar_batimento(db, organizacao_id, competencia_final)
    sync = await sincronizar_doadores_de_doacoes(db, organizacao_id, competencia=competencia_final)
    return {
        "inseridos": len(registros),
        "arquivos": len(lista),
        "linhas_arquivo": linhas_arquivo,
        "ignorados_bloqueados": ignorados_bloqueados,
        "competencia": competencia_final,
        "nomes_enriquecidos": nomes_ok,
        "batimentos": batidos,
        "cruzamentos": batidos,
        "doadores_sincronizados": sync,
    }


async def gerar_batimento(db: AsyncSession, organizacao_id: str, competencia: str) -> int:
    await db.execute(
        delete(NfpBatimentoDB).where(
            NfpBatimentoDB.organizacao_id == organizacao_id,
            NfpBatimentoDB.competencia == competencia,
        )
    )
    doacoes = (
        await db.execute(
            select(
                NfpDoacaoAutomaticaDB.id,
                NfpDoacaoAutomaticaDB.cpf_doador_cadastrador,
                NfpDoacaoAutomaticaDB.cnpj_estabelecimento,
                NfpDoacaoAutomaticaDB.numero_nota,
                NfpDoacaoAutomaticaDB.data_nota,
                NfpDoacaoAutomaticaDB.valor_nota_centavos,
            ).where(
                NfpDoacaoAutomaticaDB.organizacao_id == organizacao_id,
                NfpDoacaoAutomaticaDB.competencia == competencia,
            )
        )
    ).mappings().all()
    sefaz = (
        await db.execute(
            select(
                NfpSefazCreditoDB.id,
                NfpSefazCreditoDB.cnpj_emitente,
                NfpSefazCreditoDB.emitente,
                NfpSefazCreditoDB.numero_nota,
                NfpSefazCreditoDB.data_emissao,
                NfpSefazCreditoDB.valor_nf_centavos,
                NfpSefazCreditoDB.creditos_centavos,
            ).where(
                NfpSefazCreditoDB.organizacao_id == organizacao_id,
                NfpSefazCreditoDB.competencia == competencia,
            )
        )
    ).mappings().all()

    # Matching de dezenas/centenas de milhares de linhas nao pode ficar no event loop.
    rows = await asyncio.to_thread(
        _montar_registros_batimento,
        doacoes,
        sefaz,
        organizacao_id,
        competencia,
    )
    await _bulk_insert_rows(db, NfpBatimentoDB, rows)
    await db.commit()
    return len(rows)


async def listar_agentes_captacao(db: AsyncSession, organizacao_id: str) -> list[str]:
    """Codigos de agentes: cadastro oficial, captadores em CNPJs e padroes."""
    await garantir_agentes_padrao(db, organizacao_id)
    rows_cadastro = (
        await db.execute(
            select(NfpAgenteCaptadorDB.codigo)
            .where(
                NfpAgenteCaptadorDB.organizacao_id == organizacao_id,
                NfpAgenteCaptadorDB.ativo.is_(True),
            )
        )
    ).scalars().all()
    rows_cnpj = (
        await db.execute(
            select(NfpCnpjLojaDB.captador)
            .where(
                NfpCnpjLojaDB.organizacao_id == organizacao_id,
                NfpCnpjLojaDB.captador.is_not(None),
                NfpCnpjLojaDB.captador != "",
            )
            .distinct()
        )
    ).scalars().all()
    agentes = {
        normalizar_agente_captacao(r)
        for r in list(rows_cadastro) + list(rows_cnpj)
        if normalizar_agente_captacao(r)
    }
    for padrao in AGENTES_CAPTACAO_PADRAO:
        agentes.add(padrao)
    return sorted(agentes)


async def percentual_do_agente(
    db: AsyncSession,
    organizacao_id: str,
    codigo: str,
    mapa: Optional[dict[str, int]] = None,
) -> int:
    chave = normalizar_agente_captacao(codigo)
    if not chave:
        return 0
    if mapa is not None:
        if chave in mapa:
            return int(mapa[chave])
        return percentual_agente_padrao(chave)
    mapa_local = await mapa_percentual_agentes(db, organizacao_id)
    return int(mapa_local.get(chave, percentual_agente_padrao(chave)))


async def calcular_rateio(db: AsyncSession, organizacao_id: str, competencia: str) -> dict:
    if not competencia_valida(competencia):
        raise ValueError("Competencia invalida.")

    await garantir_agentes_padrao(db, organizacao_id)
    mapa_pct = await mapa_percentual_agentes(db, organizacao_id)

    cnpjs = (
        await db.execute(
            select(NfpCnpjLojaDB).where(NfpCnpjLojaDB.organizacao_id == organizacao_id)
        )
    ).scalars().all()
    mapa_cnpjs = {}
    for item in cnpjs:
        c = limpar_documento(item.cnpj)
        if not c:
            continue
        captador = normalizar_agente_captacao(item.captador)
        mapa_cnpjs[c] = {"loja": item.loja or "", "captador": captador}

    # Lista vigente por captador: ultima planilha com competencia <= fechamento.
    cnpjs_agente: dict[str, str] = {}
    vigentes = await mapa_cnpjs_captacao_vigente(db, organizacao_id, competencia)
    if vigentes:
        for c, info in vigentes.items():
            captador = normalizar_agente_captacao(info.get("captador"))
            if not c or not captador:
                continue
            cnpjs_agente[c] = captador
            base = mapa_cnpjs.get(c, {"loja": "", "captador": captador})
            if info.get("loja") and not nome_eh_generico(info.get("loja")):
                base["loja"] = info["loja"]
            base["captador"] = captador
            mapa_cnpjs[c] = base
    else:
        # Compatibilidade: bases antigas sem historico por competencia.
        for c, info in mapa_cnpjs.items():
            captador = normalizar_agente_captacao(info.get("captador"))
            if captador:
                cnpjs_agente[c] = captador

    doacoes = (
        await db.execute(
            select(NfpDoacaoAutomaticaDB).where(
                NfpDoacaoAutomaticaDB.organizacao_id == organizacao_id,
                NfpDoacaoAutomaticaDB.competencia == competencia,
            )
        )
    ).scalars().all()
    chaves_auto = {
        (limpar_documento(d.cnpj_estabelecimento), limpar_nota(d.numero_nota))
        for d in doacoes
    }
    cpf_por_chave_auto: dict[tuple[str, str], str] = {}
    for d in doacoes:
        chave = (limpar_documento(d.cnpj_estabelecimento), limpar_nota(d.numero_nota))
        cpf = limpar_documento(d.cpf_doador_cadastrador)
        if chave[0] and chave[1] and cpf and chave not in cpf_por_chave_auto:
            cpf_por_chave_auto[chave] = cpf

    mapa_cpf_agente = await mapa_cpfs_captados_agente(db, organizacao_id)

    sefaz = (
        await db.execute(
            select(NfpSefazCreditoDB).where(
                NfpSefazCreditoDB.organizacao_id == organizacao_id,
                NfpSefazCreditoDB.competencia == competencia,
            )
        )
    ).scalars().all()

    await db.execute(
        delete(NfpRateioDB).where(
            NfpRateioDB.organizacao_id == organizacao_id,
            NfpRateioDB.competencia == competencia,
        )
    )

    grupos: dict[tuple, dict] = {}
    for s in sefaz:
        cnpj = limpar_documento(s.cnpj_emitente)
        numero = limpar_nota(s.numero_nota)
        cred = int(s.creditos_centavos or 0)
        info = mapa_cnpjs.get(cnpj, {})
        loja = info.get("loja") or s.emitente or ""
        captador_loja = normalizar_agente_captacao(info.get("captador"))
        eh_agente = cnpj in cnpjs_agente
        agente = cnpjs_agente.get(cnpj) or captador_loja
        eh_auto = (cnpj, numero) in chaves_auto
        cpf_doador = cpf_por_chave_auto.get((cnpj, numero))
        captador_cpf = mapa_cpf_agente.get(cpf_doador) if cpf_doador else None
        origem, captador_efetivo = decidir_origem_rateio_credito(
            captador_cnpj=agente,
            eh_loja_agente=eh_agente,
            eh_doacao_automatica=eh_auto,
            captador_cpf=captador_cpf,
        )
        captador = captador_efetivo or agente or captador_loja
        chave = (cnpj, loja, captador or "", origem)
        if chave not in grupos:
            grupos[chave] = {"retorno_centavos": 0, "qtd": 0}
        grupos[chave]["retorno_centavos"] += cred
        grupos[chave]["qtd"] += 1

    for (cnpj, loja, captador, origem), dados in grupos.items():
        retorno = int(dados["retorno_centavos"] or 0)
        qtd = int(dados["qtd"] or 0)
        if origem_eh_rateio_agente(origem):
            pct = mapa_pct.get(normalizar_agente_captacao(captador or origem), percentual_agente_padrao(origem))
            valor_agente, valor_aeb = rateio_centavos(retorno, pct)
        else:
            valor_agente = 0
            valor_aeb = retorno
        db.add(
            NfpRateioDB(
                organizacao_id=organizacao_id,
                cnpj=cnpj,
                loja=loja,
                captador=captador or None,
                origem=origem,
                retorno=centavos_para_float(retorno),
                retorno_centavos=retorno,
                qtd=qtd,
                aeb=centavos_para_float(valor_aeb),
                aeb_centavos=valor_aeb,
                credito_liquido=centavos_para_float(retorno),
                credito_liquido_centavos=retorno,
                # Coluna historica valor_diego_* = parte do agente de captacao.
                valor_diego=centavos_para_float(valor_agente),
                valor_diego_centavos=valor_agente,
                valor_aeb=centavos_para_float(valor_aeb),
                valor_aeb_centavos=valor_aeb,
                final=centavos_para_float(retorno),
                final_centavos=retorno,
                competencia=competencia,
            )
        )
    await db.commit()
    return {"grupos": len(grupos), "competencia": competencia}


def montar_totais_bruto_lojas_cpf(
    bruto_rateio_agente_centavos: int,
    doador_aeb_loja_agente_centavos: int,
    bruto_cpf_agente_centavos: int,
) -> dict[str, int]:
    """
    Brutos "cheios" (ainda sem separar doador AEB das lojas):
    - bruto_lojas_cpfs = rateio agente (lojas+CPF) + doador AEB nas lojas
    - bruto_cpf = creditos via CPF captado (ja entram no rateio agente)
    - bruto_lojas = bruto_lojas_cpfs - bruto_cpf
    """
    rateio = max(0, int(bruto_rateio_agente_centavos or 0))
    doador = max(0, int(doador_aeb_loja_agente_centavos or 0))
    bruto_cpf = max(0, int(bruto_cpf_agente_centavos or 0))
    if bruto_cpf > rateio:
        bruto_cpf = rateio
    bruto_lojas_cpfs = rateio + doador
    return {
        "bruto_lojas_cpfs_centavos": bruto_lojas_cpfs,
        "bruto_lojas_centavos": max(0, bruto_lojas_cpfs - bruto_cpf),
        "bruto_cpf_centavos": bruto_cpf,
    }


async def _mapa_creditos_cpf_por_cnpj(
    db: AsyncSession,
    organizacao_id: str,
    competencia: str,
    agente_sel: str,
) -> dict[str, int]:
    """CNPJ -> creditos SEFAZ (centavos) atribuidos via CPF captado."""
    mapa_cpf_agente = await mapa_cpfs_captados_agente(db, organizacao_id)
    if agente_sel:
        cpfs_ok = {cpf for cpf, ag in mapa_cpf_agente.items() if ag == agente_sel}
    else:
        cpfs_ok = set(mapa_cpf_agente.keys())
    if not cpfs_ok:
        return {}

    doacoes = (
        await db.execute(
            select(NfpDoacaoAutomaticaDB).where(
                NfpDoacaoAutomaticaDB.organizacao_id == organizacao_id,
                NfpDoacaoAutomaticaDB.competencia == competencia,
            )
        )
    ).scalars().all()
    chaves_cpf: set[tuple[str, str]] = set()
    for d in doacoes:
        cpf = limpar_documento(d.cpf_doador_cadastrador)
        if cpf not in cpfs_ok:
            continue
        cnpj = limpar_documento(d.cnpj_estabelecimento)
        numero = limpar_nota(d.numero_nota)
        if cnpj and numero:
            chaves_cpf.add((cnpj, numero))
    if not chaves_cpf:
        return {}

    sefaz = (
        await db.execute(
            select(
                NfpSefazCreditoDB.cnpj_emitente,
                NfpSefazCreditoDB.numero_nota,
                NfpSefazCreditoDB.creditos_centavos,
            ).where(
                NfpSefazCreditoDB.organizacao_id == organizacao_id,
                NfpSefazCreditoDB.competencia == competencia,
            )
        )
    ).all()
    por_cnpj: dict[str, int] = {}
    for cnpj_emitente, numero_nota, creditos_centavos in sefaz:
        cnpj = limpar_documento(cnpj_emitente)
        chave = (cnpj, limpar_nota(numero_nota))
        if chave not in chaves_cpf:
            continue
        por_cnpj[cnpj] = int(por_cnpj.get(cnpj, 0)) + int(creditos_centavos or 0)
    return por_cnpj


async def _bruto_cpf_agente_centavos(
    db: AsyncSession,
    organizacao_id: str,
    competencia: str,
    agente_sel: str,
) -> int:
    """Soma creditos SEFAZ atribuidos via CPF captado (mesma regra do rateio)."""
    mapa = await _mapa_creditos_cpf_por_cnpj(db, organizacao_id, competencia, agente_sel)
    return int(sum(mapa.values()))


def atribuir_retorno_loja_cpf(
    *,
    origem: Optional[str],
    retorno_centavos: int,
    cpf_restante_por_cnpj: dict[str, int],
    cnpj: Optional[str],
) -> dict[str, object]:
    """
    Parte o retorno da linha em loja vs CPF (centavos) e define fonte.
    Consome o saldo de CPF por CNPJ para nao duplicar em linhas irmas.
    """
    origem_n = normalizar_agente_captacao(origem)
    retorno_c = max(0, int(retorno_centavos or 0))
    cnpj_limpo = limpar_documento(cnpj)

    if origem_n.startswith("DOADOR_AUTOMATICO"):
        if origem_n == "DOADOR_AUTOMATICO_AEB":
            return {
                "retorno_loja_centavos": 0,
                "retorno_cpf_centavos": 0,
                "fonte": "Doador automático AEB",
            }
        return {
            "retorno_loja_centavos": retorno_c,
            "retorno_cpf_centavos": 0,
            "fonte": "Doador AEB",
        }

    if not origem_eh_rateio_agente(origem_n):
        fonte = "Direto AEB" if origem_n == "DIRETO_AEB" else "Outros"
        return {
            "retorno_loja_centavos": 0,
            "retorno_cpf_centavos": 0,
            "fonte": fonte,
        }

    saldo_cpf = max(0, int(cpf_restante_por_cnpj.get(cnpj_limpo, 0) or 0))
    cpf_c = min(saldo_cpf, retorno_c)
    if cnpj_limpo:
        cpf_restante_por_cnpj[cnpj_limpo] = saldo_cpf - cpf_c
    loja_c = retorno_c - cpf_c
    if cpf_c > 0 and loja_c > 0:
        fonte = "Misto"
    elif cpf_c > 0:
        fonte = "CPF"
    else:
        fonte = "Loja"
    return {
        "retorno_loja_centavos": loja_c,
        "retorno_cpf_centavos": cpf_c,
        "fonte": fonte,
    }


async def resumo_dashboard(
    db: AsyncSession,
    organizacao_id: str,
    competencia: Optional[str] = None,
    agente: Optional[str] = None,
) -> dict:
    async def count(model, **filtros):
        q = select(func.count()).select_from(model).where(model.organizacao_id == organizacao_id)
        for k, v in filtros.items():
            q = q.where(getattr(model, k) == v)
        return int((await db.execute(q)).scalar_one() or 0)

    comps = (
        await db.execute(
            select(NfpSefazCreditoDB.competencia)
            .where(NfpSefazCreditoDB.organizacao_id == organizacao_id)
            .distinct()
            .order_by(NfpSefazCreditoDB.competencia.desc())
        )
    ).scalars().all()
    competencia_atual = competencia if competencia_valida(competencia or "") else (comps[0] if comps else None)

    agentes = await listar_agentes_captacao(db, organizacao_id)
    agente_in = (agente or "").strip()
    visao_todos = (not agente_in) or agente_in.upper() in {"TODOS", "TODO", "ALL", "*"}
    if visao_todos:
        agente_sel = ""
    else:
        agente_sel = normalizar_agente_captacao(agente_in)
        if agente_sel not in agentes:
            agente_sel = "DIEGO" if "DIEGO" in agentes else (agentes[0] if agentes else "")

    percentual_agente = await percentual_do_agente(db, organizacao_id, agente_sel) if agente_sel else 0

    total_creditos = 0
    parte_agente = 0
    parte_aeb = 0
    bruto_lojas_agente = 0
    doador_aeb_em_loja_agente = 0
    doador_automatico_total = 0
    direto_aeb = 0
    cnpjs_agente = 0

    if agente_sel:
        cnpjs_agente = await count(NfpCnpjLojaDB, captador=agente_sel)
    else:
        cnpjs_agente = await count(NfpCnpjLojaDB)

    origem_agente = origem_rateio_agente(agente_sel) if agente_sel else ""
    origem_auto_agente = origem_doador_auto_agente(agente_sel) if agente_sel else ""

    if competencia_atual:
        rows = (
            await db.execute(
                select(
                    NfpRateioDB.origem,
                    func.coalesce(func.sum(NfpRateioDB.retorno_centavos), 0),
                    func.coalesce(func.sum(NfpRateioDB.valor_diego_centavos), 0),
                    func.coalesce(func.sum(NfpRateioDB.valor_aeb_centavos), 0),
                )
                .where(
                    NfpRateioDB.organizacao_id == organizacao_id,
                    NfpRateioDB.competencia == competencia_atual,
                )
                .group_by(NfpRateioDB.origem)
            )
        ).all()

        for origem, retorno_c, agente_c, aeb_c in rows:
            origem_n = normalizar_agente_captacao(origem)
            retorno_c = int(retorno_c or 0)
            agente_c = int(agente_c or 0)
            aeb_c = int(aeb_c or 0)
            total_creditos += retorno_c
            parte_aeb += aeb_c

            if agente_sel:
                if origem_n == origem_agente:
                    bruto_lojas_agente += retorno_c
                    parte_agente += agente_c
                elif origem_n == origem_auto_agente:
                    doador_aeb_em_loja_agente += retorno_c
                    doador_automatico_total += retorno_c
                elif origem_n.startswith("DOADOR_AUTOMATICO"):
                    doador_automatico_total += retorno_c
                elif origem_n == "DIRETO_AEB":
                    direto_aeb += retorno_c
            else:
                if origem_eh_rateio_agente(origem_n):
                    bruto_lojas_agente += retorno_c
                    parte_agente += agente_c
                elif origem_n.startswith("DOADOR_AUTOMATICO") and origem_n != "DOADOR_AUTOMATICO_AEB":
                    doador_aeb_em_loja_agente += retorno_c
                    doador_automatico_total += retorno_c
                elif origem_n.startswith("DOADOR_AUTOMATICO"):
                    doador_automatico_total += retorno_c
                elif origem_n == "DIRETO_AEB":
                    direto_aeb += retorno_c

    bruto_cpf_agente = 0
    if competencia_atual:
        bruto_cpf_agente = await _bruto_cpf_agente_centavos(
            db, organizacao_id, competencia_atual, agente_sel
        )
    brutos_lojas_cpf = montar_totais_bruto_lojas_cpf(
        bruto_lojas_agente, doador_aeb_em_loja_agente, bruto_cpf_agente
    )

    return {
        "competencia": competencia_atual,
        "competencias": list(comps),
        "agentes_captacao": agentes,
        "agente_captacao": agente_sel or None,
        "visao_todos": not bool(agente_sel),
        "percentual_agente": percentual_agente,
        "percentual_aeb": 100 - int(percentual_agente or 0) if agente_sel else None,
        "doadores": await count(NfpDoadorDB),
        "doadores_diretos_aeb": await count(NfpDoadorDB),
        "cnpjs": await count(NfpCnpjLojaDB),
        "cnpjs_agente": cnpjs_agente,
        "cnpjs_conferir": await count(NfpCnpjLojaDB, cnpj_conferir=True),
        "sefaz_creditos": await count(NfpSefazCreditoDB, competencia=competencia_atual) if competencia_atual else 0,
        "doacoes_automaticas": await count(NfpDoacaoAutomaticaDB, competencia=competencia_atual) if competencia_atual else 0,
        "batimentos": await count(NfpBatimentoDB, competencia=competencia_atual) if competencia_atual else 0,
        "rateio_grupos": await count(NfpRateioDB, competencia=competencia_atual) if competencia_atual else 0,
        "total_creditos_centavos": total_creditos,
        "total_diego_centavos": parte_agente,
        "total_aeb_centavos": parte_aeb,
        "total_creditos": centavos_para_float(total_creditos),
        "total_diego": centavos_para_float(parte_agente),
        "total_aeb": centavos_para_float(parte_aeb),
        "bruto_lojas_agente_centavos": bruto_lojas_agente,
        "bruto_lojas_agente": centavos_para_float(bruto_lojas_agente),
        "bruto_lojas_cpfs_agente_centavos": brutos_lojas_cpf["bruto_lojas_cpfs_centavos"],
        "bruto_lojas_cpfs_agente": centavos_para_float(brutos_lojas_cpf["bruto_lojas_cpfs_centavos"]),
        "bruto_lojas_somente_centavos": brutos_lojas_cpf["bruto_lojas_centavos"],
        "bruto_lojas_somente": centavos_para_float(brutos_lojas_cpf["bruto_lojas_centavos"]),
        "bruto_cpf_agente_centavos": brutos_lojas_cpf["bruto_cpf_centavos"],
        "bruto_cpf_agente": centavos_para_float(brutos_lojas_cpf["bruto_cpf_centavos"]),
        "parte_agente_centavos": parte_agente,
        "parte_agente": centavos_para_float(parte_agente),
        "parte_agente_50_centavos": parte_agente,
        "parte_agente_50": centavos_para_float(parte_agente),
        "parte_aeb_lojas_agente_centavos": max(0, bruto_lojas_agente - parte_agente),
        "parte_aeb_lojas_agente": centavos_para_float(max(0, bruto_lojas_agente - parte_agente)),
        "parte_aeb_50": centavos_para_float(max(0, bruto_lojas_agente - parte_agente)),
        "doador_aeb_loja_agente_centavos": doador_aeb_em_loja_agente,
        "doador_aeb_loja_agente": centavos_para_float(doador_aeb_em_loja_agente),
        "doador_automatico_total_centavos": doador_automatico_total,
        "doador_automatico_total": centavos_para_float(doador_automatico_total),
        "doador_automatico_aeb_centavos": max(0, doador_automatico_total - doador_aeb_em_loja_agente),
        "doador_automatico_aeb": centavos_para_float(max(0, doador_automatico_total - doador_aeb_em_loja_agente)),
        "direto_aeb_centavos": direto_aeb,
        "direto_aeb": centavos_para_float(direto_aeb),
        "aeb_no_rateio_agente_centavos": max(0, bruto_lojas_agente - parte_agente),
        "aeb_no_rateio_agente": centavos_para_float(max(0, bruto_lojas_agente - parte_agente)),
        "aeb_fora_rateio_centavos": doador_automatico_total + direto_aeb,
        "aeb_fora_rateio": centavos_para_float(doador_automatico_total + direto_aeb),
        "aeb_total_competencia_centavos": parte_aeb,
        "aeb_total_competencia": centavos_para_float(parte_aeb),
        "parte_aeb_consolidada_agente_centavos": max(0, bruto_lojas_agente - parte_agente) + doador_aeb_em_loja_agente,
        "parte_aeb_consolidada_agente": centavos_para_float(
            max(0, bruto_lojas_agente - parte_agente) + doador_aeb_em_loja_agente
        ),
        # Compatibilidade com cards anteriores
        "bruto_lojas_diego": centavos_para_float(bruto_lojas_agente),
        "parte_diego_50": centavos_para_float(parte_agente),
        "doador_aeb_loja_diego": centavos_para_float(doador_aeb_em_loja_agente),
    }


def _celula_texto_xlsx(ws, valor: Any) -> WriteOnlyCell:
    """Texto explícito no Excel (evita CNPJ virar número/notação científica)."""
    cell = WriteOnlyCell(ws, value="" if valor is None else str(valor))
    cell.number_format = "@"
    return cell


def exportar_rateio_xlsx(linhas: list[NfpRateioDB]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "rateio"
    ws.append(
        [
            "cnpj", "loja", "captador", "origem", "qtd",
            "retorno", "valor_diego", "valor_aeb", "final", "competencia",
        ]
    )
    for idx, r in enumerate(linhas, start=2):
        ws.cell(row=idx, column=1, value=formatar_cnpj(r.cnpj) or "").number_format = "@"
        ws.cell(row=idx, column=2, value=r.loja)
        ws.cell(row=idx, column=3, value=r.captador)
        ws.cell(row=idx, column=4, value=r.origem)
        ws.cell(row=idx, column=5, value=r.qtd)
        ws.cell(row=idx, column=6, value=r.retorno)
        ws.cell(row=idx, column=7, value=r.valor_diego)
        ws.cell(row=idx, column=8, value=r.valor_aeb)
        ws.cell(row=idx, column=9, value=r.final)
        ws.cell(row=idx, column=10, value=r.competencia)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _bucket_origem_rateio(origem: Optional[str], agente_filtro: str = "") -> str:
    o = normalizar_agente_captacao(origem)
    ag = normalizar_agente_captacao(agente_filtro)
    if not o:
        return "outros"
    if o == "DIRETO_AEB":
        return "direto_aeb"
    if o.startswith("DOADOR_AUTOMATICO"):
        if ag and o == origem_doador_auto_agente(ag):
            return "doador_auto_agente"
        if o == "DOADOR_AUTOMATICO_AEB" or o.startswith("DOADOR_AUTOMATICO"):
            return "doador_auto"
        return "doador_auto"
    if origem_eh_rateio_agente(o):
        if ag and o != ag:
            return "outros_agentes"
        return "rateio_agente"
    return "outros"


async def relatorio_rateio_consolidado(
    db: AsyncSession,
    organizacao_id: str,
    competencia_inicio: Optional[str] = None,
    competencia_fim: Optional[str] = None,
    agente: Optional[str] = None,
) -> dict:
    agente_sel = normalizar_agente_captacao(agente)
    q = select(NfpRateioDB).where(NfpRateioDB.organizacao_id == organizacao_id)
    if competencia_inicio and competencia_valida(competencia_inicio):
        q = q.where(NfpRateioDB.competencia >= competencia_inicio)
    if competencia_fim and competencia_valida(competencia_fim):
        q = q.where(NfpRateioDB.competencia <= competencia_fim)
    rows = (await db.execute(q.order_by(NfpRateioDB.competencia, NfpRateioDB.captador))).scalars().all()

    por_comp: dict[str, dict] = {}
    por_agente: dict[str, dict] = {}
    totais = {
        "total_creditos": 0.0,
        "parte_agente": 0.0,
        "parte_aeb": 0.0,
        "doador_auto": 0.0,
        "direto_aeb": 0.0,
        "qtd_linhas": 0,
    }

    def _acc(destino: dict, bucket: str, retorno: float, parte_ag: float, parte_aeb: float) -> None:
        destino["total_creditos"] = float(destino.get("total_creditos") or 0) + retorno
        destino["parte_agente"] = float(destino.get("parte_agente") or 0) + parte_ag
        destino["parte_aeb"] = float(destino.get("parte_aeb") or 0) + parte_aeb
        if bucket in {"doador_auto", "doador_auto_agente"}:
            destino["doador_auto"] = float(destino.get("doador_auto") or 0) + retorno
        if bucket == "direto_aeb":
            destino["direto_aeb"] = float(destino.get("direto_aeb") or 0) + retorno
        destino["qtd_linhas"] = int(destino.get("qtd_linhas") or 0) + 1

    for r in rows:
        origem_n = normalizar_agente_captacao(r.origem)
        captador_n = normalizar_agente_captacao(r.captador) or origem_n
        if agente_sel:
            # Inclui linhas do agente (rateio e doador auto na loja dele) + opcionalmente ignora outros.
            if origem_n not in {agente_sel, origem_doador_auto_agente(agente_sel)} and captador_n != agente_sel:
                continue

        bucket = _bucket_origem_rateio(r.origem, agente_sel)
        retorno = float(r.retorno or 0)
        parte_ag = float(r.valor_diego or 0)
        parte_aeb = float(r.valor_aeb or 0)
        competencia = r.competencia or ""

        if competencia not in por_comp:
            por_comp[competencia] = {
                "competencia": competencia,
                "total_creditos": 0.0,
                "parte_agente": 0.0,
                "parte_aeb": 0.0,
                "doador_auto": 0.0,
                "direto_aeb": 0.0,
                "qtd_linhas": 0,
            }
        _acc(por_comp[competencia], bucket, retorno, parte_ag, parte_aeb)
        _acc(totais, bucket, retorno, parte_ag, parte_aeb)

        chave_ag = captador_n or "SEM_CAPTADOR"
        if chave_ag not in por_agente:
            por_agente[chave_ag] = {
                "agente": chave_ag,
                "total_creditos": 0.0,
                "parte_agente": 0.0,
                "parte_aeb": 0.0,
                "doador_auto": 0.0,
                "direto_aeb": 0.0,
                "qtd_linhas": 0,
            }
        _acc(por_agente[chave_ag], bucket, retorno, parte_ag, parte_aeb)

    return {
        "competencia_inicio": competencia_inicio,
        "competencia_fim": competencia_fim,
        "agente": agente_sel or None,
        "totais": totais,
        "por_competencia": [por_comp[k] for k in sorted(por_comp.keys())],
        "por_agente": sorted(por_agente.values(), key=lambda x: (-float(x["total_creditos"]), x["agente"])),
    }


async def _mapas_classificacao_rateio(
    db: AsyncSession,
    organizacao_id: str,
    competencia: str,
) -> dict:
    """Mapas usados para classificar cada credito SEFAZ (mesma regra do calcular_rateio)."""
    await garantir_agentes_padrao(db, organizacao_id)
    mapa_pct = await mapa_percentual_agentes(db, organizacao_id)

    cnpjs = (
        await db.execute(
            select(NfpCnpjLojaDB).where(NfpCnpjLojaDB.organizacao_id == organizacao_id)
        )
    ).scalars().all()
    mapa_cnpjs: dict[str, dict] = {}
    for item in cnpjs:
        c = limpar_documento(item.cnpj)
        if not c:
            continue
        mapa_cnpjs[c] = {
            "loja": item.loja or "",
            "captador": normalizar_agente_captacao(item.captador),
        }

    cnpjs_agente: dict[str, str] = {}
    vigentes = await mapa_cnpjs_captacao_vigente(db, organizacao_id, competencia)
    if vigentes:
        for c, info in vigentes.items():
            captador = normalizar_agente_captacao(info.get("captador"))
            if not c or not captador:
                continue
            cnpjs_agente[c] = captador
            base = mapa_cnpjs.get(c, {"loja": "", "captador": captador})
            if info.get("loja") and not nome_eh_generico(info.get("loja")):
                base["loja"] = info["loja"]
            base["captador"] = captador
            mapa_cnpjs[c] = base
    else:
        for c, info in mapa_cnpjs.items():
            captador = normalizar_agente_captacao(info.get("captador"))
            if captador:
                cnpjs_agente[c] = captador

    doacoes = (
        await db.execute(
            select(NfpDoacaoAutomaticaDB).where(
                NfpDoacaoAutomaticaDB.organizacao_id == organizacao_id,
                NfpDoacaoAutomaticaDB.competencia == competencia,
            )
        )
    ).scalars().all()
    chaves_auto = {
        (limpar_documento(d.cnpj_estabelecimento), limpar_nota(d.numero_nota))
        for d in doacoes
    }
    cpf_por_chave_auto: dict[tuple[str, str], str] = {}
    for d in doacoes:
        chave = (limpar_documento(d.cnpj_estabelecimento), limpar_nota(d.numero_nota))
        cpf = limpar_documento(d.cpf_doador_cadastrador)
        if chave[0] and chave[1] and cpf and chave not in cpf_por_chave_auto:
            cpf_por_chave_auto[chave] = cpf

    mapa_cpf_agente = await mapa_cpfs_captados_agente(db, organizacao_id)
    return {
        "mapa_pct": mapa_pct,
        "mapa_cnpjs": mapa_cnpjs,
        "cnpjs_agente": cnpjs_agente,
        "chaves_auto": chaves_auto,
        "cpf_por_chave_auto": cpf_por_chave_auto,
        "mapa_cpf_agente": mapa_cpf_agente,
    }


def _classificar_credito_sefaz(
    *,
    cnpj: str,
    numero: str,
    emitente: str,
    creditos_centavos: int,
    mapas: dict,
) -> dict:
    mapa_cnpjs = mapas["mapa_cnpjs"]
    cnpjs_agente = mapas["cnpjs_agente"]
    chaves_auto = mapas["chaves_auto"]
    cpf_por_chave_auto = mapas["cpf_por_chave_auto"]
    mapa_cpf_agente = mapas["mapa_cpf_agente"]
    mapa_pct = mapas["mapa_pct"]

    info = mapa_cnpjs.get(cnpj, {})
    loja = info.get("loja") or emitente or ""
    captador_loja = normalizar_agente_captacao(info.get("captador"))
    eh_agente = cnpj in cnpjs_agente
    agente = cnpjs_agente.get(cnpj) or captador_loja
    eh_auto = (cnpj, numero) in chaves_auto
    cpf_doador = cpf_por_chave_auto.get((cnpj, numero))
    captador_cpf = mapa_cpf_agente.get(cpf_doador) if cpf_doador else None
    origem, captador_efetivo = decidir_origem_rateio_credito(
        captador_cnpj=agente,
        eh_loja_agente=eh_agente,
        eh_doacao_automatica=eh_auto,
        captador_cpf=captador_cpf,
    )
    captador = captador_efetivo or agente or captador_loja
    retorno_c = max(0, int(creditos_centavos or 0))
    if origem_eh_rateio_agente(origem):
        pct = mapa_pct.get(
            normalizar_agente_captacao(captador or origem),
            percentual_agente_padrao(origem),
        )
        valor_agente, valor_aeb = rateio_centavos(retorno_c, pct)
    else:
        valor_agente, valor_aeb = 0, retorno_c

    origem_n = normalizar_agente_captacao(origem)
    if captador_cpf:
        fonte = "CPF"
        retorno_loja_c, retorno_cpf_c = 0, retorno_c
    elif origem_n.startswith("DOADOR_AUTOMATICO"):
        if origem_n == "DOADOR_AUTOMATICO_AEB":
            fonte = "Doador automático AEB"
            retorno_loja_c, retorno_cpf_c = 0, 0
        else:
            fonte = "Doador AEB"
            retorno_loja_c, retorno_cpf_c = retorno_c, 0
    elif origem_eh_rateio_agente(origem_n):
        fonte = "Loja"
        retorno_loja_c, retorno_cpf_c = retorno_c, 0
    else:
        fonte = "Direto AEB" if origem_n == "DIRETO_AEB" else "Outros"
        retorno_loja_c, retorno_cpf_c = 0, 0

    return {
        "cnpj": cnpj,
        "loja": loja,
        "captador": captador or None,
        "origem": origem,
        "numero_nota": numero or None,
        "cpf_doador": cpf_doador or None,
        "doador_automatico": bool(eh_auto),
        "captador_vinculado": captador_cpf or None,
        "fonte": fonte,
        "retorno_centavos": retorno_c,
        "retorno_loja_centavos": retorno_loja_c,
        "retorno_cpf_centavos": retorno_cpf_c,
        "valor_agente_centavos": int(valor_agente or 0),
        "valor_aeb_centavos": int(valor_aeb or 0),
    }


def _linha_passa_filtros_rateio(
    *,
    cnpj: str,
    loja: str,
    captador: Optional[str],
    origem: str,
    agente_sel: str,
    origem_sel: str,
    busca: str,
    cpf_doador: Optional[str] = None,
    cpf_sel: str = "",
) -> bool:
    origem_n = normalizar_agente_captacao(origem)
    captador_n = normalizar_agente_captacao(captador)
    if agente_sel:
        auto = origem_doador_auto_agente(agente_sel)
        if origem_n not in {agente_sel, auto} and captador_n != agente_sel:
            return False
    if origem_sel and origem_n != origem_sel:
        return False
    if cpf_sel:
        cpf_linha = limpar_documento(cpf_doador)
        if not cpf_linha or cpf_sel not in cpf_linha:
            return False
    if busca:
        termo = busca.strip().lower()
        digitos = limpar_documento(termo)
        cnpj_limpo = limpar_documento(cnpj)
        if digitos and digitos in cnpj_limpo:
            return True
        if termo in (loja or "").lower():
            return True
        if termo in (cnpj or "").lower():
            return True
        return False
    return True


def _normalizar_modo_rateio_detalhado(modo: Optional[str]) -> str:
    modo_n = (modo or "agrupado").strip().lower()
    if modo_n in {"nota", "por_nota", "detalhado", "lancamento", "lancamentos"}:
        return "por_nota"
    return "agrupado"


def _rotulo_origem_rateio(origem: Optional[str]) -> str:
    valor = normalizar_agente_captacao(origem)
    if not valor:
        return "—"
    if valor == "DIRETO_AEB":
        return "Direto AEB"
    if valor == "DOADOR_AUTOMATICO_AEB":
        return "Doador automático AEB"
    if valor.startswith("DOADOR_AUTOMATICO_"):
        return f"Doador automático {valor.replace('DOADOR_AUTOMATICO_', '', 1)}"
    return valor


def _csv_celula(valor: Any) -> str:
    texto = "" if valor is None else str(valor)
    if any(ch in texto for ch in (";", '"', "\n", "\r")):
        return '"' + texto.replace('"', '""') + '"'
    return texto


def _rotulo_doador_automatico(valor) -> str:
    return "Sim" if bool(valor) else "Não"


async def _iter_linhas_rateio_detalhado(
    db: AsyncSession,
    organizacao_id: str,
    competencia: str,
    agente_sel: str,
    origem_sel: str,
    busca_txt: str,
    modo_n: str,
    cpf_sel: str = "",
):
    """Gera linhas filtradas sem materializar a lista inteira na memoria."""
    # Consulta por CPF exige classificação por nota (CPF vem da doação automática).
    usar_por_nota = modo_n == "por_nota" or bool(cpf_sel)
    if usar_por_nota:
        mapas = await _mapas_classificacao_rateio(db, organizacao_id, competencia)
        sefaz = (
            await db.execute(
                select(NfpSefazCreditoDB).where(
                    NfpSefazCreditoDB.organizacao_id == organizacao_id,
                    NfpSefazCreditoDB.competencia == competencia,
                ).order_by(NfpSefazCreditoDB.cnpj_emitente, NfpSefazCreditoDB.numero_nota)
            )
        ).scalars().all()

        for s in sefaz:
            cnpj = limpar_documento(s.cnpj_emitente)
            numero = limpar_nota(s.numero_nota)
            classif = _classificar_credito_sefaz(
                cnpj=cnpj,
                numero=numero,
                emitente=s.emitente or "",
                creditos_centavos=int(s.creditos_centavos or 0),
                mapas=mapas,
            )
            if not _linha_passa_filtros_rateio(
                cnpj=classif["cnpj"],
                loja=classif["loja"] or "",
                captador=classif["captador"],
                origem=classif["origem"],
                agente_sel=agente_sel,
                origem_sel=origem_sel,
                busca=busca_txt,
                cpf_doador=classif.get("cpf_doador"),
                cpf_sel=cpf_sel,
            ):
                continue

            retorno = centavos_para_float(classif["retorno_centavos"])
            parte_ag = centavos_para_float(classif["valor_agente_centavos"])
            parte_aeb = centavos_para_float(classif["valor_aeb_centavos"])
            yield {
                "id": s.id,
                "cnpj": classif["cnpj"],
                "loja": classif["loja"],
                "captador": classif["captador"],
                "origem": classif["origem"],
                "numero_nota": classif["numero_nota"],
                "cpf_doador": classif["cpf_doador"],
                "doador_automatico": bool(classif.get("doador_automatico")),
                "captador_vinculado": classif.get("captador_vinculado"),
                "qtd": 1,
                "retorno": retorno,
                "retorno_loja": centavos_para_float(classif["retorno_loja_centavos"]),
                "retorno_cpf": centavos_para_float(classif["retorno_cpf_centavos"]),
                "fonte": classif["fonte"],
                "valor_agente": parte_ag,
                "valor_diego": parte_ag,
                "valor_aeb": parte_aeb,
                "final": retorno,
                "competencia": competencia,
            }
        return

    q = select(NfpRateioDB).where(
        NfpRateioDB.organizacao_id == organizacao_id,
        NfpRateioDB.competencia == competencia,
    )
    if agente_sel:
        q = q.where(
            (NfpRateioDB.captador == agente_sel)
            | (NfpRateioDB.origem == agente_sel)
            | (NfpRateioDB.origem == origem_doador_auto_agente(agente_sel))
        )
    if origem_sel:
        q = q.where(NfpRateioDB.origem == origem_sel)
    if busca_txt:
        termo = f"%{busca_txt}%"
        q = q.where((NfpRateioDB.loja.ilike(termo)) | (NfpRateioDB.cnpj.ilike(termo)))

    rows = (
        await db.execute(
            q.order_by(NfpRateioDB.origem, NfpRateioDB.loja)
        )
    ).scalars().all()

    cpf_por_cnpj = await _mapa_creditos_cpf_por_cnpj(
        db, organizacao_id, competencia, agente_sel
    )
    cpf_restante = dict(cpf_por_cnpj)

    for r in rows:
        retorno = float(r.retorno or 0)
        parte_ag = float(r.valor_diego or 0)
        parte_aeb = float(r.valor_aeb or 0)
        qtd = int(r.qtd or 0)
        retorno_c = int(r.retorno_centavos or valor_para_centavos(retorno) or 0)
        partes = atribuir_retorno_loja_cpf(
            origem=r.origem,
            retorno_centavos=retorno_c,
            cpf_restante_por_cnpj=cpf_restante,
            cnpj=r.cnpj,
        )
        origem_n = normalizar_agente_captacao(r.origem)
        yield {
            "id": r.id,
            "cnpj": r.cnpj,
            "loja": r.loja,
            "captador": r.captador,
            "origem": r.origem,
            "numero_nota": None,
            "cpf_doador": None,
            "doador_automatico": bool(origem_n.startswith("DOADOR_AUTOMATICO")),
            "captador_vinculado": None,
            "qtd": qtd,
            "retorno": retorno,
            "retorno_loja": centavos_para_float(int(partes["retorno_loja_centavos"])),
            "retorno_cpf": centavos_para_float(int(partes["retorno_cpf_centavos"])),
            "fonte": partes["fonte"],
            "valor_agente": parte_ag,
            "valor_diego": parte_ag,
            "valor_aeb": parte_aeb,
            "final": float(r.final or 0),
            "competencia": r.competencia,
        }


async def relatorio_rateio_detalhado(
    db: AsyncSession,
    organizacao_id: str,
    competencia: str,
    agente: Optional[str] = None,
    origem: Optional[str] = None,
    busca: Optional[str] = None,
    cpf: Optional[str] = None,
    limite: int = 100,
    offset: int = 0,
    modo: str = "agrupado",
    exportacao: bool = False,
) -> dict:
    if not competencia_valida(competencia):
        raise ValueError("Competencia invalida. Use YYYY-MM.")

    modo_n = _normalizar_modo_rateio_detalhado(modo)
    agente_sel = normalizar_agente_captacao(agente)
    origem_sel = normalizar_agente_captacao(origem)
    busca_txt = (busca or "").strip()
    cpf_sel = limpar_documento(cpf)
    if cpf_sel:
        # CPF só existe por lançamento; força visão sem agrupar.
        modo_n = "por_nota"
    offset_n = max(0, int(offset or 0))
    # UI: ate 5k/pagina; exportacao: ate 50k por lote (legado; preferir endpoint /exportar).
    limite_cap = 50000 if exportacao else 5000
    limite_n = max(1, min(int(limite or 100), limite_cap))

    linhas: list[dict] = []
    total_encontrado = 0
    # Com CPF: soma o filtro inteiro (não só a página). Sem CPF: só a página
    # (os cards de cima vêm do dashboard da competência).
    totais_filtro = {
        "total_creditos": 0.0,
        "parte_agente": 0.0,
        "parte_aeb": 0.0,
        "retorno_loja": 0.0,
        "retorno_cpf": 0.0,
        "qtd_linhas_pagina": 0,
        "qtd_notas": 0,
        "qtd_doador_automatico": 0,
    }
    async for item in _iter_linhas_rateio_detalhado(
        db,
        organizacao_id,
        competencia,
        agente_sel=agente_sel,
        origem_sel=origem_sel,
        busca_txt=busca_txt,
        modo_n=modo_n,
        cpf_sel=cpf_sel,
    ):
        if offset_n <= total_encontrado < offset_n + limite_n:
            linhas.append(item)
            totais_filtro["qtd_linhas_pagina"] += 1
            if not cpf_sel:
                totais_filtro["total_creditos"] += float(item.get("retorno") or 0)
                totais_filtro["parte_agente"] += float(item.get("valor_agente") or 0)
                totais_filtro["parte_aeb"] += float(item.get("valor_aeb") or 0)
                totais_filtro["qtd_notas"] += int(item.get("qtd") or 0)
        if cpf_sel:
            totais_filtro["total_creditos"] += float(item.get("retorno") or 0)
            totais_filtro["parte_agente"] += float(item.get("valor_agente") or 0)
            totais_filtro["parte_aeb"] += float(item.get("valor_aeb") or 0)
            totais_filtro["retorno_loja"] += float(item.get("retorno_loja") or 0)
            totais_filtro["retorno_cpf"] += float(item.get("retorno_cpf") or 0)
            totais_filtro["qtd_notas"] += int(item.get("qtd") or 0)
            if item.get("doador_automatico"):
                totais_filtro["qtd_doador_automatico"] += 1
        total_encontrado += 1

    truncado = (offset_n + len(linhas)) < total_encontrado or offset_n > 0
    total_paginas = max(1, (total_encontrado + limite_n - 1) // limite_n) if limite_n else 1
    rotulo_parte = agente_sel if agente_sel else "agentes"

    if cpf_sel:
        totais = {
            **totais_filtro,
            "escopo": "cpf",
            "qtd_linhas": totais_filtro["qtd_linhas_pagina"],
            "rotulo_parte_agente": rotulo_parte,
            "visao_todos": not bool(agente_sel),
            "total_encontrado": total_encontrado,
            "truncado": truncado and total_encontrado > len(linhas),
        }
    else:
        # Mesmos totais de retirada do dashboard (competencia + agente),
        # independente de pagina/filtros de origem/busca na tabela.
        dash = await resumo_dashboard(
            db,
            organizacao_id,
            competencia=competencia,
            agente=agente_sel or "TODOS",
        )
        totais = {
            **totais_filtro,
            "escopo": "dashboard",
            "qtd_linhas": totais_filtro["qtd_linhas_pagina"],
            "bruto_lojas_cpfs_agente": float(dash.get("bruto_lojas_cpfs_agente") or 0),
            "bruto_lojas_somente": float(dash.get("bruto_lojas_somente") or 0),
            "bruto_cpf_agente": float(dash.get("bruto_cpf_agente") or 0),
            "doador_aeb_loja_agente": float(dash.get("doador_aeb_loja_agente") or 0),
            "parte_agente": float(dash.get("parte_agente") or 0),
            "parte_aeb": float(dash.get("parte_aeb_consolidada_agente") or 0),
            "parte_aeb_consolidada_agente": float(dash.get("parte_aeb_consolidada_agente") or 0),
            "bruto_lojas_agente": float(dash.get("bruto_lojas_agente") or 0),
            "rotulo_parte_agente": rotulo_parte,
            "visao_todos": bool(dash.get("visao_todos")),
            "total_encontrado": total_encontrado,
            "truncado": truncado and total_encontrado > len(linhas),
        }

    return {
        "competencia": competencia,
        "agente": agente_sel or None,
        "origem": origem_sel or None,
        "busca": busca_txt or None,
        "cpf": cpf_sel or None,
        "modo": modo_n,
        "totais": totais,
        "linhas": linhas,
        "paginacao": {
            "total": total_encontrado,
            "limite": limite_n,
            "offset": offset_n,
            "total_paginas": total_paginas,
            "pagina": (offset_n // limite_n) + 1 if limite_n else 1,
        },
    }


async def exportar_relatorio_rateio_detalhado_xlsx(
    db: AsyncSession,
    organizacao_id: str,
    competencia: str,
    agente: Optional[str] = None,
    origem: Optional[str] = None,
    busca: Optional[str] = None,
    cpf: Optional[str] = None,
    modo: str = "agrupado",
) -> tuple[str, bytes]:
    """
    Monta XLSX completo com a sessao do banco aberta (volumes grandes).
    CNPJ vai como texto formatado para o Excel nao corromper.
    """
    if not competencia_valida(competencia):
        raise ValueError("Competencia invalida. Use YYYY-MM.")

    modo_n = _normalizar_modo_rateio_detalhado(modo)
    agente_sel = normalizar_agente_captacao(agente)
    origem_sel = normalizar_agente_captacao(origem)
    busca_txt = (busca or "").strip()
    cpf_sel = limpar_documento(cpf)
    if cpf_sel:
        modo_n = "por_nota"

    modo_rotulo = "Sem agrupar (cada lancamento)" if modo_n == "por_nota" else "Agrupado por CNPJ"
    nome = (
        f"nfp_rateio_detalhado_{competencia}_"
        f"{'por_nota' if modo_n == 'por_nota' else 'agrupado'}.xlsx"
    )

    wb = Workbook(write_only=True)
    ws = wb.create_sheet("Rateio detalhado")
    ws.append(["NFP - Rateio detalhado"])
    ws.append(["Competencia", competencia])
    ws.append(["Agente", agente_sel or "Todos"])
    ws.append(["Origem", _rotulo_origem_rateio(origem_sel) if origem_sel else "Todas"])
    ws.append(["CPF", formatar_cpf(cpf_sel) if cpf_sel else "—"])
    ws.append(["Busca", busca_txt or "—"])
    ws.append(["Exibicao", modo_rotulo])
    ws.append([])

    # Cabecalho de totais: com CPF usa soma do filtro; sem CPF, dashboard.
    resumo_total_creditos = 0.0
    resumo_parte_agente = 0.0
    resumo_parte_aeb = 0.0
    if not cpf_sel:
        dash = await resumo_dashboard(
            db,
            organizacao_id,
            competencia=competencia,
            agente=agente_sel or "TODOS",
        )
        visao_todos = bool(dash.get("visao_todos")) or not agente_sel
        rotulo_agente = "agentes" if visao_todos else (agente_sel or "agente")
        rotulo_parte = "Parte agentes" if visao_todos else f"Parte {rotulo_agente}"
        rotulo_doador = (
            "Doador AEB em lojas agentes"
            if visao_todos
            else f"Doador AEB em lojas {rotulo_agente}"
        )
        ws.append(["Totais de retirada (dashboard)"])
        ws.append(["Bruto Lojas/CPFs", float(dash.get("bruto_lojas_cpfs_agente") or 0)])
        ws.append(["Bruto Lojas", float(dash.get("bruto_lojas_somente") or 0)])
        ws.append(["Bruto CPF", float(dash.get("bruto_cpf_agente") or 0)])
        ws.append([rotulo_doador, float(dash.get("doador_aeb_loja_agente") or 0)])
        ws.append([rotulo_parte, float(dash.get("parte_agente") or 0)])
        ws.append(["Parte AEB", float(dash.get("parte_aeb_consolidada_agente") or 0)])
        ws.append([])

    ws.append(
        [
            "CNPJ",
            "Loja",
            "Captador",
            "CPF doador",
            "Doador automático",
            "Captador vinculado",
            "Origem",
            "Fonte",
            "Numero nota",
            "Qtd",
            "Retorno",
            "Retorno loja",
            "Retorno CPF",
            "Parte agente",
            "Parte AEB",
            "Final",
            "Competencia",
        ]
    )

    total = 0
    async for item in _iter_linhas_rateio_detalhado(
        db,
        organizacao_id,
        competencia,
        agente_sel=agente_sel,
        origem_sel=origem_sel,
        busca_txt=busca_txt,
        modo_n=modo_n,
        cpf_sel=cpf_sel,
    ):
        total += 1
        retorno = float(item.get("retorno") or 0)
        retorno_loja = item.get("retorno_loja")
        if retorno_loja is None:
            retorno_loja = retorno
        valor_agente = item.get("valor_agente")
        if valor_agente is None:
            valor_agente = item.get("valor_diego")
        valor_aeb = float(item.get("valor_aeb") or 0)
        if cpf_sel:
            resumo_total_creditos += retorno
            resumo_parte_agente += float(valor_agente or 0)
            resumo_parte_aeb += valor_aeb
        ws.append(
            [
                _celula_texto_xlsx(ws, formatar_cnpj(item.get("cnpj"))),
                item.get("loja") or "",
                item.get("captador") or "",
                _celula_texto_xlsx(ws, formatar_cpf(item.get("cpf_doador"))),
                _rotulo_doador_automatico(item.get("doador_automatico")),
                item.get("captador_vinculado") or "",
                _rotulo_origem_rateio(item.get("origem")),
                item.get("fonte") or "",
                _celula_texto_xlsx(ws, item.get("numero_nota") or ""),
                int(item.get("qtd") or 0),
                round(retorno, 2),
                round(float(retorno_loja or 0), 2),
                round(float(item.get("retorno_cpf") or 0), 2),
                round(float(valor_agente or 0), 2),
                round(valor_aeb, 2),
                round(float(item.get("final") or 0), 2),
                item.get("competencia") or competencia,
            ]
        )
        if total % 5000 == 0:
            await asyncio.sleep(0)

    ws.append([])
    if cpf_sel:
        ws.append(["Totais do CPF filtrado"])
        ws.append(["Total doações (retorno)", round(resumo_total_creditos, 2)])
        ws.append(["Para a AEB", round(resumo_parte_aeb, 2)])
        ws.append(["Para o captador", round(resumo_parte_agente, 2)])
        ws.append(["Total de linhas", total])
    else:
        ws.append(["Total de linhas", total])

    buf = io.BytesIO()
    wb.save(buf)
    return nome, buf.getvalue()


# Compatibilidade com imports antigos (CSV corrompia CNPJ no Excel).
async def exportar_relatorio_rateio_detalhado_csv(*args, **kwargs):
    return await exportar_relatorio_rateio_detalhado_xlsx(*args, **kwargs)


async def listar_origens_rateio(
    db: AsyncSession,
    organizacao_id: str,
    competencia: str,
    agente: Optional[str] = None,
) -> dict:
    if not competencia_valida(competencia):
        raise ValueError("Competencia invalida. Use YYYY-MM.")

    agente_sel = normalizar_agente_captacao(agente)
    q = (
        select(NfpRateioDB.origem)
        .where(
            NfpRateioDB.organizacao_id == organizacao_id,
            NfpRateioDB.competencia == competencia,
            NfpRateioDB.origem.is_not(None),
            NfpRateioDB.origem != "",
        )
        .distinct()
        .order_by(NfpRateioDB.origem)
    )
    if agente_sel:
        q = q.where(
            (NfpRateioDB.captador == agente_sel)
            | (NfpRateioDB.origem == agente_sel)
            | (NfpRateioDB.origem == origem_doador_auto_agente(agente_sel))
        )

    rows = (await db.execute(q)).scalars().all()
    origens = [normalizar_agente_captacao(o) for o in rows if normalizar_agente_captacao(o)]
    return {
        "competencia": competencia,
        "agente": agente_sel or None,
        "origens": origens,
    }
