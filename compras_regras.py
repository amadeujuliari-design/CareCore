"""Regras do modulo Compras (sem I/O). Fuso operacional = dias de America/Sao_Paulo."""

from __future__ import annotations

from datetime import date, datetime, timedelta
import re
import unicodedata
from typing import Optional

TIPO_CONSUMO = "consumo"
TIPO_IMOBILIZADO = "imobilizado"
TIPO_MANUTENCAO = "manutencao"
TIPO_SERVICO = "servico"
TIPO_HORTIFRUTI = "hortifruti"
TIPO_EMERGENCIA = "emergencia"
TIPOS_PEDIDO = (
    TIPO_CONSUMO,
    TIPO_IMOBILIZADO,
    TIPO_MANUTENCAO,
    TIPO_SERVICO,
    TIPO_HORTIFRUTI,
    TIPO_EMERGENCIA,
)

# Cotação conduzida pelo projeto (ADM Pedidos): bem e prestação de serviço.
TIPOS_COTACAO_PROJETO = frozenset({TIPO_IMOBILIZADO, TIPO_SERVICO})
# Cotação conduzida pela Sede (Suprimentos): consumo, hortifruti e itens de manutenção.
TIPOS_COTACAO_SEDE = frozenset({TIPO_CONSUMO, TIPO_HORTIFRUTI, TIPO_MANUTENCAO})

# Visão por classe de ADM Global Compras na Sede.
TIPOS_VISAO_SUPRIMENTOS = frozenset({TIPO_CONSUMO, TIPO_HORTIFRUTI, TIPO_MANUTENCAO, TIPO_EMERGENCIA})
TIPOS_VISAO_INFRAESTRUTURA = frozenset({TIPO_IMOBILIZADO, TIPO_SERVICO, TIPO_EMERGENCIA})

DESTINO_COMPRAS_SUPRIMENTOS = "suprimentos"
DESTINO_COMPRAS_INFRAESTRUTURA = "infraestrutura"
DESTINOS_COMPRAS = (DESTINO_COMPRAS_SUPRIMENTOS, DESTINO_COMPRAS_INFRAESTRUTURA)

CLASSE_DOC_CONTRATO = "contrato"
CLASSE_DOC_BOLETO = "boleto"
CLASSE_DOC_NOTA = "nota_fiscal"
CLASSE_DOC_RELACIONADO = "relacionado"
CLASSE_DOC_COMPROVANTE = "comprovante"
CLASSE_DOC_DOCUMENTO_PAGAMENTO = "documento_pagamento"
CLASSES_DOCUMENTO_PEDIDO = (
    CLASSE_DOC_CONTRATO,
    CLASSE_DOC_BOLETO,
    CLASSE_DOC_NOTA,
    CLASSE_DOC_RELACIONADO,
    CLASSE_DOC_COMPROVANTE,
    CLASSE_DOC_DOCUMENTO_PAGAMENTO,
)

# Emergência: pagamento antecipado pelo PDF do pedido, ou pela NF na fila A pagar.
EMERGENCIA_PAGAMENTO_PEDIDO = "pedido"
EMERGENCIA_PAGAMENTO_NOTA_FISCAL = "nota_fiscal"
EMERGENCIA_FORMAS_PAGAMENTO = (
    EMERGENCIA_PAGAMENTO_PEDIDO,
    EMERGENCIA_PAGAMENTO_NOTA_FISCAL,
)
# Boleto continua exigindo assinatura na anexação. NF do projeto pode anexar sem assinar.
CLASSES_DOCUMENTO_EXIGEM_ASSINATURA = frozenset({CLASSE_DOC_BOLETO})
ETAPA_CONTRATO_ROBSON = "aguardando_robson"
ETAPA_CONTRATO_NOEMI = "aguardando_noemi"
ETAPA_CONTRATO_ASSINADO = "assinado"

URGENCIA_NORMAL = "normal"
URGENCIA_URGENTE = "urgente"
URGENCIAS_PEDIDO = (URGENCIA_NORMAL, URGENCIA_URGENTE)

MANUTENCAO_CORRETIVA = "corretiva"
MANUTENCAO_PREVENTIVA = "preventiva"
TIPOS_MANUTENCAO = (MANUTENCAO_CORRETIVA, MANUTENCAO_PREVENTIVA)

ROTULO_TIPO_PEDIDO = {
    TIPO_CONSUMO: "Consumo",
    TIPO_IMOBILIZADO: "Bem / imobilizado",
    TIPO_MANUTENCAO: "Itens de manutenção",
    TIPO_SERVICO: "Prestação de serviço",
    TIPO_HORTIFRUTI: "Hortifruti",
    TIPO_EMERGENCIA: "Compras emergência",
}

STATUS_RASCUNHO = "rascunho"
STATUS_AGUARDANDO_COTACAO = "aguardando_cotacao"
STATUS_EM_COTACAO = "em_cotacao"
# Cotação da Sede: anexos suficientes (ou liberação manual) — falta escolher o vencedor.
STATUS_AGUARDANDO_ESCOLHA = "aguardando_escolha_orcamento"
STATUS_AGUARDANDO_UNIDADE = "aguardando_aprovacao_unidade"
STATUS_AGUARDANDO_SEDE = "aguardando_aprovacao_sede"
STATUS_APROVADO = "aprovado"
STATUS_ENVIADO = "enviado_fornecedor"
STATUS_RECEBIDO = "recebido"
STATUS_AGUARDANDO_PAGAMENTO = "aguardando_pagamento"
STATUS_AGUARDANDO_EXTRATO = "aguardando_conferencia_extrato"
STATUS_CANCELADO = "cancelado"
STATUS_REPROVADO = "reprovado"
STATUS_IMPRIMIR_NF = "imprimir_nf"
# Compras emergência: antes da fila A pagar (não usa rascunho).
STATUS_AGUARDANDO_NF = "aguardando_nf"
STATUS_AGUARDANDO_ASSINATURA_NF = "aguardando_assinatura_nf"

# Projeto ainda trata a NF (legado rascunho incluso). Sede não lista esses até A pagar.
STATUS_EMERGENCIA_PROJETO_NF = frozenset(
    {
        STATUS_AGUARDANDO_NF,
        STATUS_AGUARDANDO_ASSINATURA_NF,
        STATUS_RASCUNHO,
    }
)
STATUS_OCULTOS_LISTA_SEDE = frozenset(
    {
        STATUS_RASCUNHO,
        STATUS_AGUARDANDO_NF,
        STATUS_AGUARDANDO_ASSINATURA_NF,
    }
)


def status_emergencia_projeto_nf(status: Optional[str]) -> bool:
    return (status or "").strip() in STATUS_EMERGENCIA_PROJETO_NF

TIPO_ANEXO_ORCAMENTO = "orcamento"
TIPO_ANEXO_ORCAMENTO_ORIGEM = "orcamento_origem"
TIPO_ANEXO_PEDIDO_PDF = "pedido_compra"
TIPO_ANEXO_NF_XML = "nf_xml"
TIPO_ANEXO_NF_PDF = "nf_pdf"
TIPO_ANEXO_RESPOSTA_FORNECEDOR = "resposta_fornecedor"
TIPO_ANEXO_ORCAMENTO_ASSINADO = "orcamento_assinado"
TIPO_ANEXO_ESPELHO = "espelho_compra"
TIPO_ANEXO_AQUISICAO = "aquisicao_bem"
TIPO_ANEXO_TERMO_DOACAO = "termo_doacao"
PREFIXO_ORCAMENTO_UNIFICADO = "orcamento-vencedor-unificado"

TIPOS_ANEXO_PEDIDO = {
    TIPO_ANEXO_ORCAMENTO,
    TIPO_ANEXO_ORCAMENTO_ORIGEM,
    TIPO_ANEXO_PEDIDO_PDF,
    TIPO_ANEXO_NF_XML,
    TIPO_ANEXO_NF_PDF,
    TIPO_ANEXO_RESPOSTA_FORNECEDOR,
    TIPO_ANEXO_ORCAMENTO_ASSINADO,
    TIPO_ANEXO_ESPELHO,
    TIPO_ANEXO_AQUISICAO,
    TIPO_ANEXO_TERMO_DOACAO,
}

def eh_anexo_orcamento_unificado(nome_arquivo: str | None) -> bool:
    return (nome_arquivo or "").startswith(PREFIXO_ORCAMENTO_UNIFICADO)


def fontes_unificacao_orcamento(anexos: list) -> list:
    """Arquivos que entram no PDF único do vencedor, na ordem em que foram anexados."""
    origens = [a for a in anexos if getattr(a, "tipo", None) == TIPO_ANEXO_ORCAMENTO_ORIGEM]
    novos = [
        a
        for a in anexos
        if getattr(a, "ativo", True)
        and getattr(a, "tipo", None) == TIPO_ANEXO_ORCAMENTO
        and not eh_anexo_orcamento_unificado(getattr(a, "nome_arquivo", None))
    ]
    vistos: set = set()
    saida: list = []
    for anexo in origens + novos:
        chave = getattr(anexo, "id", None) or id(anexo)
        if chave in vistos:
            continue
        vistos.add(chave)
        saida.append(anexo)
    saida.sort(key=lambda item: getattr(item, "criado_em", None) or 0)
    return saida


def anexos_orcamento_para_envio(anexos: list) -> list:
    """Pacote que acompanha o pedido de compra no e-mail, assinado ou não.

    Prefere o orçamento assinado; senão o PDF unificado; senão os orçamentos ativos.
    """
    ativos = [a for a in anexos if getattr(a, "ativo", True)]
    assinados = [a for a in ativos if getattr(a, "tipo", None) == TIPO_ANEXO_ORCAMENTO_ASSINADO]
    if assinados:
        assinados.sort(key=lambda item: getattr(item, "criado_em", None) or 0, reverse=True)
        return [assinados[0]]
    unificados = [
        a
        for a in ativos
        if getattr(a, "tipo", None) == TIPO_ANEXO_ORCAMENTO
        and eh_anexo_orcamento_unificado(getattr(a, "nome_arquivo", None))
    ]
    if unificados:
        unificados.sort(key=lambda item: getattr(item, "criado_em", None) or 0, reverse=True)
        return [unificados[0]]
    orcs = [a for a in ativos if getattr(a, "tipo", None) == TIPO_ANEXO_ORCAMENTO]
    orcs.sort(key=lambda item: getattr(item, "criado_em", None) or 0)
    return orcs


TIPOS_ANEXO_NO_BEM = frozenset({
    TIPO_ANEXO_ORCAMENTO,
    TIPO_ANEXO_ORCAMENTO_ASSINADO,
    TIPO_ANEXO_NF_PDF,
    TIPO_ANEXO_NF_XML,
    TIPO_ANEXO_AQUISICAO,
    TIPO_ANEXO_TERMO_DOACAO,
})

TIPO_ARQUIVO_BEM_ORCAMENTO = "orcamento"
TIPO_ARQUIVO_BEM_TERMO = "termo_doacao"
TIPO_ARQUIVO_BEM_NOTA = "nota"
TIPO_ARQUIVO_BEM_AQUISICAO = "aquisicao"
TIPO_ARQUIVO_BEM_OUTRO = "outro"
TIPOS_ARQUIVO_BEM = frozenset({
    TIPO_ARQUIVO_BEM_ORCAMENTO,
    TIPO_ARQUIVO_BEM_TERMO,
    TIPO_ARQUIVO_BEM_NOTA,
    TIPO_ARQUIVO_BEM_AQUISICAO,
    TIPO_ARQUIVO_BEM_OUTRO,
})
ROTULO_ARQUIVO_BEM = {
    TIPO_ARQUIVO_BEM_ORCAMENTO: "Orçamento",
    TIPO_ARQUIVO_BEM_TERMO: "Termo de doação",
    TIPO_ARQUIVO_BEM_NOTA: "Nota",
    TIPO_ARQUIVO_BEM_AQUISICAO: "Aquisição",
    TIPO_ARQUIVO_BEM_OUTRO: "Outro",
}

TIPO_EVENTO_PARECER = "parecer"
TIPO_EVENTO_NEGATIVA = "negativa"
TIPO_EVENTO_OBSERVACAO = "observacao"
TIPO_EVENTO_STATUS = "status"
TIPO_EVENTO_ANEXO = "anexo"
TIPO_EVENTO_EMAIL = "email"
TIPO_EVENTO_ITENS = "itens"
TIPO_EVENTO_ITENS_OK = "itens_ok"
TIPO_EVENTO_OK = "ok"

TIPOS_EVENTO_PEDIDO = {
    TIPO_EVENTO_PARECER,
    TIPO_EVENTO_NEGATIVA,
    TIPO_EVENTO_OBSERVACAO,
    TIPO_EVENTO_STATUS,
    TIPO_EVENTO_ANEXO,
    TIPO_EVENTO_EMAIL,
    TIPO_EVENTO_ITENS,
    TIPO_EVENTO_ITENS_OK,
    TIPO_EVENTO_OK,
}

# Eventos que pedem confirmação (Ok) da outra parte na timeline.
TIPOS_EVENTO_AGUARDAM_OK = frozenset({TIPO_EVENTO_ITENS, TIPO_EVENTO_ANEXO})

# Itens editáveis até o e-mail de pedido de compra ao fornecedor.
STATUS_PEDIDO_ITENS_EDITAVEIS = frozenset(
    {
        STATUS_RASCUNHO,
        STATUS_AGUARDANDO_COTACAO,
        STATUS_EM_COTACAO,
        STATUS_AGUARDANDO_ESCOLHA,
        STATUS_AGUARDANDO_UNIDADE,
        STATUS_AGUARDANDO_SEDE,
        STATUS_APROVADO,
    }
)

# Status em que a Sede ainda coleta/anexa orçamentos (antes de escolher).
STATUS_COTACAO_SEDE_COLETANDO = frozenset(
    {
        STATUS_AGUARDANDO_COTACAO,
        STATUS_EM_COTACAO,
    }
)


def pedido_itens_podem_editar(status: Optional[str]) -> bool:
    return (status or "").strip() in STATUS_PEDIDO_ITENS_EDITAVEIS


def _chave_item_pedido_diff(item: dict) -> str:
    cat = (item.get("catalogo_item_id") or "").strip()
    desc = (item.get("descricao") or "").strip().lower()
    return cat or f"desc:{desc}"


def resumo_alteracao_itens_pedido(antes: list[dict], depois: list[dict]) -> str:
    """Texto de timeline para diff de itens (sem I/O)."""
    mapa_antes = {_chave_item_pedido_diff(i): i for i in antes}
    mapa_depois = {_chave_item_pedido_diff(i): i for i in depois}
    partes: list[str] = []
    for chave in sorted(set(mapa_antes) - set(mapa_depois)):
        partes.append(f"retirou «{mapa_antes[chave].get('descricao') or 'item'}»")
    for chave in sorted(set(mapa_depois) - set(mapa_antes)):
        d = mapa_depois[chave]
        emb = (d.get("embalagem") or "").strip()
        partes.append(
            f"incluiu «{d.get('descricao') or 'item'}» "
            f"({float(d.get('quantidade') or 0):g} {d.get('unidade_medida') or 'un'}"
            + (f", emb. {emb}" if emb else "")
            + ")"
        )
    for chave in sorted(set(mapa_antes) & set(mapa_depois)):
        a = mapa_antes[chave]
        d = mapa_depois[chave]
        mudancas: list[str] = []
        aq, dq = float(a.get("quantidade") or 0), float(d.get("quantidade") or 0)
        au = (a.get("unidade_medida") or "un").strip() or "un"
        du = (d.get("unidade_medida") or "un").strip() or "un"
        if aq != dq or au != du:
            mudancas.append(f"qtd {aq:g} {au} → {dq:g} {du}")
        ae = (a.get("embalagem") or "").strip()
        de = (d.get("embalagem") or "").strip()
        if ae != de:
            mudancas.append(f"embalagem «{ae or '—'}» → «{de or '—'}»")
        am = (a.get("marca_preferencial") or "").strip()
        dm = (d.get("marca_preferencial") or "").strip()
        if am != dm:
            mudancas.append(f"marca «{am or '—'}» → «{dm or '—'}»")
        ad = (a.get("descricao") or "").strip()
        dd = (d.get("descricao") or "").strip()
        if ad != dd:
            mudancas.append(f"descrição «{ad}» → «{dd}»")
        if mudancas:
            partes.append(f"«{dd or ad}»: " + "; ".join(mudancas))
    if not partes:
        return "Itens regravados sem mudança detectada."
    if len(partes) > 8:
        resto = len(partes) - 8
        partes = partes[:8] + [f"… e mais {resto} alteração(ões)"]
    return "Alterou itens: " + "; ".join(partes)


MIN_COTACOES_RECOMENDADAS = 3

STATUS_TERMINAIS_PEDIDO = {
    STATUS_RECEBIDO,
    STATUS_IMPRIMIR_NF,
    STATUS_CANCELADO,
    STATUS_REPROVADO,
}
# Lista de concluídos: Imprimir NF, Encerrado e Reprovado. Cancelado tem lista própria.
STATUS_CONCLUIDOS_LISTA = {STATUS_RECEBIDO, STATUS_IMPRIMIR_NF, STATUS_REPROVADO}

ESCOPO_PROJETO = "projeto"
ESCOPO_SEDE = "sede"
ESCOPOS_UNIDADE = (ESCOPO_PROJETO, ESCOPO_SEDE)

PERFIS_PROJETO_ELEGIVEIS = frozenset({"Gestor", "Técnico", "Administrativo"})


def compras_modulo_ativo_padrao(perfil: str | None) -> bool:
    """Gestor acumula Compras por padrão; Técnico/Administrativo entram opt-in."""
    return (perfil or "").strip() == "Gestor"
PERFIL_ADM_COMPRAS = "ADM Global Compras"  # legado (transição)
PERFIL_ADM_COMPRAS_SUPRIMENTOS = "ADM Global Compras Suprimentos"
PERFIL_ADM_COMPRAS_INFRAESTRUTURA = "ADM Global Compras Infraestrutura"
PERFIL_ADM_PEDIDOS = "ADM Pedidos"

PERFIS_ADM_COMPRAS_SEDE = frozenset({
    PERFIL_ADM_COMPRAS,
    PERFIL_ADM_COMPRAS_SUPRIMENTOS,
    PERFIL_ADM_COMPRAS_INFRAESTRUTURA,
})

CATEGORIAS_PADRAO = (
    "Alimentação",
    "Carne",
    "Peixe",
    "Hortifruti",
    "Higiene",
    "EPI",
    "Pedagógico",
    "Escritório",
    "Cozinha",
    "Manutenção",
    "Cama e banho",
    "Infraestrutura",
    "Outros",
)

SEGMENTO_CONSUMO = "consumo"
SEGMENTO_MANUTENCAO = "manutencao"
SEGMENTO_IMOBILIZADO = "imobilizado"
SEGMENTO_SERVICO = "servico"
SEGMENTO_HORTIFRUTI = "hortifruti"

SEGMENTOS_CATALOGO = (
    SEGMENTO_CONSUMO,
    SEGMENTO_MANUTENCAO,
    SEGMENTO_IMOBILIZADO,
    SEGMENTO_SERVICO,
    SEGMENTO_HORTIFRUTI,
)

ROTULO_SEGMENTO_CATALOGO = {
    SEGMENTO_CONSUMO: "Consumo (janela)",
    SEGMENTO_MANUTENCAO: "Itens de manutenção",
    SEGMENTO_IMOBILIZADO: "Bem / imobilizado",
    SEGMENTO_SERVICO: "Prestação de serviço",
    SEGMENTO_HORTIFRUTI: "Hortifruti (sem janela)",
}


def normalizar_segmento_catalogo(valor: Optional[str]) -> str:
    chave = _norm_tipo_texto(valor).replace(" ", "_")
    if chave == "manutencao" or chave.startswith("manuten"):
        return SEGMENTO_MANUTENCAO
    if chave in {"imobilizado", "bem", "bem_imobilizado"} or "imobil" in chave:
        return SEGMENTO_IMOBILIZADO
    if chave in {"servico", "prestacao_de_servico", "prestacao"} or "servic" in chave:
        return SEGMENTO_SERVICO
    if chave in {"hortifruti", "horti"} or "hortifruti" in chave or chave.startswith("horti"):
        return SEGMENTO_HORTIFRUTI
    return SEGMENTO_CONSUMO


def inferir_segmento_por_nome_categoria(nome: Optional[str]) -> str:
    n = _norm_tipo_texto(nome)
    if "hortifruti" in n or n.startswith("horti"):
        return SEGMENTO_HORTIFRUTI
    # EPI = equipamentos de proteção — pedidos de itens de manutenção (Sede).
    if n == "epi" or n.startswith("epi ") or " epi " in f" {n} " or n.endswith(" epi"):
        return SEGMENTO_MANUTENCAO
    if "manuten" in n or "infraestrutura" in n:
        return SEGMENTO_MANUTENCAO
    if "imobil" in n or "patrimon" in n:
        return SEGMENTO_IMOBILIZADO
    if "servic" in n:
        return SEGMENTO_SERVICO
    return SEGMENTO_CONSUMO


def segmento_do_tipo_pedido(tipo: Optional[str]) -> Optional[str]:
    """Segmento de catálogo esperado no pedido. Serviço: None (sem catálogo de produto)."""
    t = (tipo or "").strip().lower()
    if t == TIPO_CONSUMO:
        return SEGMENTO_CONSUMO
    if t == TIPO_MANUTENCAO:
        return SEGMENTO_MANUTENCAO
    if t == TIPO_IMOBILIZADO:
        return SEGMENTO_IMOBILIZADO
    if t == TIPO_HORTIFRUTI:
        return SEGMENTO_HORTIFRUTI
    if t == TIPO_SERVICO or t == TIPO_EMERGENCIA:
        return None
    return SEGMENTO_CONSUMO


def item_catalogo_compativel_com_pedido(
    *,
    tipo_pedido: Optional[str],
    segmento_item: Optional[str],
) -> bool:
    """True se o segmento do item do catálogo pode entrar neste tipo de pedido."""
    alvo = segmento_do_tipo_pedido(tipo_pedido)
    if alvo is None:
        return True
    return normalizar_segmento_catalogo(segmento_item or SEGMENTO_CONSUMO) == alvo


def rotulo_segmento_catalogo(segmento: Optional[str]) -> str:
    chave = normalizar_segmento_catalogo(segmento)
    return ROTULO_SEGMENTO_CATALOGO.get(chave, chave)


COMPETENCIA_SEDE = "sede"
COMPETENCIA_PROJETO = "projeto"

COMPETENCIAS_ORCAMENTO = (COMPETENCIA_SEDE, COMPETENCIA_PROJETO)

ROTULO_COMPETENCIA_ORCAMENTO = {
    COMPETENCIA_SEDE: "Sede (orçado pela Sede)",
    COMPETENCIA_PROJETO: "Projeto (orçado pelo projeto)",
}


def normalizar_competencia_orcamento(valor: Optional[str]) -> str:
    chave = _norm_tipo_texto(valor)
    if chave in {"projeto", "unidade", "projeto_orcado"}:
        return COMPETENCIA_PROJETO
    return COMPETENCIA_SEDE


def competencia_padrao_do_segmento(segmento: Optional[str]) -> str:
    seg = normalizar_segmento_catalogo(segmento)
    if seg in {SEGMENTO_IMOBILIZADO, SEGMENTO_SERVICO}:
        return COMPETENCIA_PROJETO
    return COMPETENCIA_SEDE


def rotulo_competencia_orcamento(valor: Optional[str]) -> str:
    return ROTULO_COMPETENCIA_ORCAMENTO.get(
        normalizar_competencia_orcamento(valor),
        ROTULO_COMPETENCIA_ORCAMENTO[COMPETENCIA_SEDE],
    )

def corrigir_acento_quebrado(valor: Optional[str]) -> Optional[str]:
    """Restaura texto UTF-8 lido como CP850 ou CP437 (Café e Convênio)."""
    if not valor or ("\u251c" not in valor and "\u252c" not in valor):
        return valor
    for codec in ("cp850", "cp437"):
        try:
            corrigido = valor.encode(codec).decode("utf-8")
        except UnicodeError:
            continue
        if "\u251c" in corrigido or "\u252c" in corrigido:
            continue
        return corrigido
    return valor


FONTES_PADRAO = (
    "Convênio",
    "Custo indireto",
)
FONTES_TIPOS_PEDIDO = (
    "convenio",
    "custo_indireto",
)

FONTE_TIPO_CONVENIO = "convenio"
FONTE_TIPO_EMENDA = "emenda"
FONTE_TIPO_CUSTO_INDIRETO = "custo_indireto"
FONTE_TIPO_PROPRIO = "proprio"
FONTE_TIPO_DOACAO = "doacao"
FONTE_TIPO_OUTROS = "outros"
FONTES_TIPOS = (
    FONTE_TIPO_CONVENIO,
    FONTE_TIPO_EMENDA,
    FONTE_TIPO_CUSTO_INDIRETO,
    FONTE_TIPO_PROPRIO,
    FONTE_TIPO_DOACAO,
    FONTE_TIPO_OUTROS,
)
CATEGORIAS_PERECIVEIS = frozenset({"alimentação", "alimentacao", "carne", "peixe"})

PATRIMONIO_PROPRIEDADE_AEB = "aeb"
PATRIMONIO_PROPRIEDADE_PUBLICO = "publico"
PATRIMONIO_PROPRIEDADES = (PATRIMONIO_PROPRIEDADE_AEB, PATRIMONIO_PROPRIEDADE_PUBLICO)

PATRIMONIO_ORIGEM_COMPRA = "compra"
PATRIMONIO_ORIGEM_DOACAO = "doacao"
PATRIMONIO_ORIGEM_INVENTARIO = "inventario"
PATRIMONIO_ORIGEM_OUTROS = "outros"
PATRIMONIO_ORIGENS = (
    PATRIMONIO_ORIGEM_COMPRA,
    PATRIMONIO_ORIGEM_DOACAO,
    PATRIMONIO_ORIGEM_INVENTARIO,
    PATRIMONIO_ORIGEM_OUTROS,
)

PATRIMONIO_SITUACAO_BOM = "bom"
PATRIMONIO_SITUACAO_REGULAR = "regular"
PATRIMONIO_SITUACAO_RUIM = "ruim"
PATRIMONIO_SITUACAO_MANUTENCAO = "manutencao"
PATRIMONIO_SITUACAO_BAIXADO = "baixado"
PATRIMONIO_SITUACOES = (
    PATRIMONIO_SITUACAO_BOM,
    PATRIMONIO_SITUACAO_REGULAR,
    PATRIMONIO_SITUACAO_RUIM,
    PATRIMONIO_SITUACAO_MANUTENCAO,
    PATRIMONIO_SITUACAO_BAIXADO,
)


def normalizar_competencia(valor: str) -> str:
    texto = (valor or "").strip()
    if len(texto) == 7 and texto[4] == "-":
        ano, mes = texto.split("-", 1)
        if ano.isdigit() and mes.isdigit() and 1 <= int(mes) <= 12:
            return f"{int(ano):04d}-{int(mes):02d}"
    raise ValueError("Competência inválida. Use AAAA-MM.")


def competencia_de_data(dia: date) -> str:
    return f"{dia.year:04d}-{dia.month:02d}"


def competencia_mes_seguinte(competencia: str) -> str:
    """Mês operacional seguinte a uma competência AAAA-MM."""
    texto = normalizar_competencia(competencia)
    ano = int(texto[:4])
    mes = int(texto[5:7])
    if mes == 12:
        return f"{ano + 1:04d}-01"
    return f"{ano:04d}-{mes + 1:02d}"


def pedido_segue_infraestrutura(tipo: Optional[str], destino: Optional[str] = None) -> bool:
    """Bem, serviço, emergência (exceto destino Suprimentos) e manutenção da Infraestrutura."""
    chave = (tipo or "").strip().lower()
    if chave in {TIPO_IMOBILIZADO, TIPO_SERVICO}:
        return True
    if chave == TIPO_EMERGENCIA:
        return (destino or "").strip().lower() != DESTINO_COMPRAS_SUPRIMENTOS
    return (
        chave == TIPO_MANUTENCAO
        and (destino or "").strip().lower() == DESTINO_COMPRAS_INFRAESTRUTURA
    )


def pedido_compra_pdf_omite_itens(tipo: Optional[str], destino: Optional[str] = None) -> bool:
    """PDF do pedido de compra de Suprimentos sem lista de itens.

    Vale para consumo e manutenção+Suprimentos. Mantém a lista em hortifruti,
    emergência e em qualquer fluxo que siga Infraestrutura.
    """
    chave = (tipo or "").strip().lower()
    if chave in {TIPO_HORTIFRUTI, TIPO_EMERGENCIA}:
        return False
    if pedido_segue_infraestrutura(tipo, destino):
        return False
    return chave in {TIPO_CONSUMO, TIPO_MANUTENCAO}


PAGAMENTO_PARCELAS_MAX = 36


def normalizar_qtd_parcelas_pagamento(valor) -> int:
    try:
        qtd = int(valor)
    except (TypeError, ValueError) as exc:
        raise ValueError("Informe 1 parcela (à vista) ou a quantidade de parcelas.") from exc
    if qtd < 1 or qtd > PAGAMENTO_PARCELAS_MAX:
        raise ValueError(f"A quantidade de parcelas deve ser entre 1 e {PAGAMENTO_PARCELAS_MAX}.")
    return qtd


def parcela_conta_como_paga(numero: int, docs_por_parcela: dict[int, bool], *, qtd: int) -> bool:
    if numero < 1 or numero > int(qtd or 0):
        return False
    if docs_por_parcela.get(numero):
        return True
    if qtd == 1 and docs_por_parcela.get(0):
        return True
    return False


def pagamento_infra_completo(*, qtd: Optional[int], parcelas_pagas: int, quitado: bool) -> bool:
    if quitado:
        return True
    if not qtd:
        return False
    return int(parcelas_pagas) >= int(qtd)


def _nota_eh_boleto(nota) -> bool:
    return (getattr(nota, "tipo_nf", None) or "") == "boleto"


def boleto_pronto_para_a_pagar(nota) -> bool:
    """Boleto assinado: pagamento antecipado (antes da NF na entrega)."""
    return _nota_eh_boleto(nota) and bool(getattr(nota, "assinada_em", None))


def nota_fiscal_pronta_para_a_pagar(nota) -> bool:
    """NF (não boleto) com assinatura digital e data de pagamento."""
    if _nota_eh_boleto(nota):
        return False
    if not getattr(nota, "assinada_em", None):
        return False
    if not getattr(nota, "data_pagamento", None):
        return False
    return True


def pedido_tem_nf_pronta_para_a_pagar(notas) -> bool:
    """Basta uma NF assinada com data para entrar (ou reentrar) em A pagar."""
    return any(nota_fiscal_pronta_para_a_pagar(n) for n in (notas or []))


def pedido_tem_boleto_pronto_para_a_pagar(notas) -> bool:
    return any(boleto_pronto_para_a_pagar(n) for n in (notas or []))


def pedido_tem_nota_fiscal_documento(notas) -> bool:
    """Há NF do bem (não boleto) anexada no pedido."""
    return any(
        (not _nota_eh_boleto(n)) and bool(getattr(n, "anexo_id", None))
        for n in (notas or [])
    )


def _parcela_efetiva_documento(nota) -> int:
    """Parcela do documento; sem número trata como 1 (à vista / parcela única)."""
    try:
        n = int(getattr(nota, "parcela_numero", None) or 0)
    except (TypeError, ValueError):
        n = 0
    return n if n > 0 else 1


def parcelas_com_boleto_pronto(notas) -> set[int]:
    return {
        _parcela_efetiva_documento(n)
        for n in (notas or [])
        if boleto_pronto_para_a_pagar(n)
    }


def nf_documenta_parcela_de_boleto_pago(notas) -> bool:
    """Há NF assinada cuja parcela já tem boleto (espelho/entrega do valor já pago)."""
    bol = parcelas_com_boleto_pronto(notas)
    if not bol:
        return False
    for n in notas or []:
        if _nota_eh_boleto(n):
            continue
        if not getattr(n, "anexo_id", None) or not getattr(n, "assinada_em", None):
            continue
        if _parcela_efetiva_documento(n) in bol:
            return True
    return False


def pedido_a_pagar_somente_boleto(notas) -> bool:
    """Fila A pagar aberta só com boleto — ainda sem NF da entrega."""
    return (
        pedido_tem_boleto_pronto_para_a_pagar(notas)
        and not pedido_tem_nota_fiscal_documento(notas)
    )


def pedido_a_pagar_por_boleto_pendente_nf(notas) -> bool:
    """Há boleto pronto cuja parcela ainda não tem NF assinada (aguarda doc da entrega)."""
    bol = parcelas_com_boleto_pronto(notas)
    if not bol:
        return False
    nfs = {
        _parcela_efetiva_documento(n)
        for n in (notas or [])
        if (not _nota_eh_boleto(n))
        and bool(getattr(n, "anexo_id", None))
        and bool(getattr(n, "assinada_em", None))
    }
    return any(p not in nfs for p in bol)


def pedido_documento_pronto_para_a_pagar(notas) -> bool:
    """Entra em A pagar com NF pronta ou com boleto assinado (à vista ou parcela)."""
    if pedido_tem_nf_pronta_para_a_pagar(notas):
        return True
    # Boleto de qualquer parcela abre A pagar (mesmo com NF de parcelas anteriores).
    return pedido_tem_boleto_pronto_para_a_pagar(notas)


def pedido_aguardando_nf_apos_boleto_pago(
    *,
    status: Optional[str],
    nf_impressa_em=None,
    notas=None,
) -> bool:
    """Boleto já impresso/pago: saiu de A pagar e aguarda NF na entrega do bem."""
    if (status or "").strip().lower() != STATUS_ENVIADO:
        return False
    if not nf_impressa_em:
        return False
    if notas is None:
        # Heurística de lista: enviado + já impresso ≡ boleto pago aguardando NF.
        return True
    return pedido_a_pagar_por_boleto_pendente_nf(notas)


def pode_concluir_a_pagar_com_pagamento(*, segue: bool, completo: bool) -> bool:
    """Parcelado Infra: só conclui A pagar quando todas as parcelas têm documento (ou quitado)."""
    if not segue:
        return True
    return bool(completo)


def maior_parcela_com_documento(parcelas) -> int:
    numeros = [int(item.get("numero") or 0) for item in (parcelas or []) if item.get("paga")]
    return max(numeros) if numeros else 0


def lado_timeline_compras(*, perfil: str, is_manutencao: bool = False) -> str:
    """Infraestrutura, Suprimentos ou projeto na timeline."""
    if _perfil_adm_compras(perfil) == PERFIL_ADM_COMPRAS_INFRAESTRUTURA:
        return "infraestrutura"
    if usuario_e_sede_compras(perfil=perfil, is_manutencao=is_manutencao):
        return "suprimentos"
    return "projeto"


def tipo_arquivo_bem_de_anexo_pedido(tipo: Optional[str]) -> Optional[str]:
    chave = (tipo or "").strip().lower()
    if chave in {TIPO_ANEXO_ORCAMENTO, TIPO_ANEXO_ORCAMENTO_ASSINADO}:
        return TIPO_ARQUIVO_BEM_ORCAMENTO
    if chave in {TIPO_ANEXO_NF_PDF, TIPO_ANEXO_NF_XML}:
        return TIPO_ARQUIVO_BEM_NOTA
    if chave == TIPO_ANEXO_AQUISICAO:
        return TIPO_ARQUIVO_BEM_AQUISICAO
    if chave == TIPO_ANEXO_TERMO_DOACAO:
        return TIPO_ARQUIVO_BEM_TERMO
    return None


def normalizar_tipo_arquivo_bem(valor: Optional[str]) -> str:
    chave = (valor or "").strip().lower()
    if chave in TIPOS_ARQUIVO_BEM:
        return chave
    return TIPO_ARQUIVO_BEM_OUTRO


def data_operacional(agora: Optional[datetime] = None) -> date:
    if agora is None:
        from time_operacional import agora_operacional_naive

        agora = agora_operacional_naive()
    return agora.date() if isinstance(agora, datetime) else agora


# Cartaz institucional AEB 2026 (aba CALENDARIO / Período de compras).
PERIODO_COMPRAS_2026: dict[int, tuple[date, date]] = {
    1: (date(2026, 1, 12), date(2026, 1, 16)),
    2: (date(2026, 2, 9), date(2026, 2, 13)),
    3: (date(2026, 3, 16), date(2026, 3, 20)),
    4: (date(2026, 4, 13), date(2026, 4, 17)),
    5: (date(2026, 5, 11), date(2026, 5, 15)),
    6: (date(2026, 6, 15), date(2026, 6, 19)),
    7: (date(2026, 7, 13), date(2026, 7, 17)),
    8: (date(2026, 8, 10), date(2026, 8, 14)),
    9: (date(2026, 9, 14), date(2026, 9, 18)),
    10: (date(2026, 10, 12), date(2026, 10, 16)),
    11: (date(2026, 11, 9), date(2026, 11, 13)),
    12: (date(2026, 12, 7), date(2026, 12, 11)),
}

STATUS_JANELA_FUTURA = "futura"
STATUS_JANELA_ABERTA = "aberta"
STATUS_JANELA_ENCERRADA = "encerrada"


def janela_consumo_aberta(
    *,
    hoje: date,
    data_inicio: Optional[date],
    data_fim: Optional[date],
    liberacao_projeto: bool = False,
) -> bool:
    if liberacao_projeto:
        return True
    if data_inicio is None or data_fim is None:
        return False
    if data_fim < data_inicio:
        return False
    return data_inicio <= hoje <= data_fim


def dias_da_janela(data_inicio: Optional[date], data_fim: Optional[date]) -> list[date]:
    if data_inicio is None or data_fim is None or data_fim < data_inicio:
        return []
    dias: list[date] = []
    atual = data_inicio
    while atual <= data_fim:
        dias.append(atual)
        atual += timedelta(days=1)
    return dias


def dias_liberados_janela(data_inicio: Optional[date], data_fim: Optional[date]) -> list[date]:
    """Dias úteis (seg–sex) entre início e fim — finais de semana não entram no calendário."""
    return [dia for dia in dias_da_janela(data_inicio, data_fim) if dia.weekday() < 5]


def _ultimo_dia_mes(ano: int, mes: int) -> int:
    if mes == 12:
        return 31
    return (date(ano, mes + 1, 1) - timedelta(days=1)).day


def periodo_semana_util_mes(ano: int, mes: int, numero_semana: int) -> tuple[date, date]:
    """1ª–4ª semana civil do mês (1–7, 8–14, 15–21, 22–fim), só dias úteis seg–sex."""
    semana = int(numero_semana)
    if semana not in (1, 2, 3, 4):
        raise ValueError("Semana deve ser 1, 2, 3 ou 4.")
    ultimo = _ultimo_dia_mes(int(ano), int(mes))
    blocos = {1: (1, 7), 2: (8, 14), 3: (15, 21), 4: (22, ultimo)}
    dia_ini, dia_fim = blocos[semana]
    uteis = [
        date(int(ano), int(mes), dia)
        for dia in range(dia_ini, dia_fim + 1)
        if date(int(ano), int(mes), dia).weekday() < 5
    ]
    if not uteis:
        raise ValueError(f"Não há dias úteis na {semana}ª semana de {mes:02d}/{ano}.")
    return uteis[0], uteis[-1]


def detectar_semana_util(competencia: str, data_inicio: date, data_fim: date) -> Optional[int]:
    competencia_n = normalizar_competencia(competencia)
    ano, mes = map(int, competencia_n.split("-"))
    for numero in (1, 2, 3, 4):
        try:
            inicio, fim = periodo_semana_util_mes(ano, mes, numero)
        except ValueError:
            continue
        if inicio == data_inicio and fim == data_fim:
            return numero
    return None


def status_janela(*, hoje: date, data_inicio: Optional[date], data_fim: Optional[date]) -> str:
    if data_inicio is None or data_fim is None:
        return STATUS_JANELA_ENCERRADA
    if hoje < data_inicio:
        return STATUS_JANELA_FUTURA
    if hoje > data_fim:
        return STATUS_JANELA_ENCERRADA
    return STATUS_JANELA_ABERTA


def validar_periodo_janela(*, competencia: str, data_inicio: date, data_fim: date) -> None:
    if data_fim < data_inicio:
        raise ValueError("A data final não pode ser anterior à inicial.")
    competencia_n = normalizar_competencia(competencia)
    if competencia_de_data(data_inicio) != competencia_n or competencia_de_data(data_fim) != competencia_n:
        raise ValueError("Início e fim precisam ser dias do mês da competência selecionada.")


def pode_criar_rascunho_consumo(
    *,
    hoje: date,
    data_inicio: Optional[date],
    data_fim: Optional[date],
    data_prevista: Optional[date],
    liberacao_projeto: bool = False,
) -> tuple[bool, str]:
    """Rascunho pode ser montado a qualquer momento. O envio é que depende da janela."""
    del hoje, data_inicio, data_fim, liberacao_projeto
    if data_prevista is not None and data_prevista.weekday() >= 5:
        return False, "Só é possível preparar rascunho em um dia útil."
    return True, ""


def dia_previsto_rascunho_consumo(
    *,
    hoje: date,
    data_inicio: Optional[date],
    data_fim: Optional[date],
) -> Optional[date]:
    """Primeiro dia liberado ainda disponível nesta janela; None se a janela já passou ou não existe."""
    if data_inicio is None or data_fim is None:
        return None
    candidatos = [d for d in dias_liberados_janela(data_inicio, data_fim) if d >= hoje]
    return candidatos[0] if candidatos else None


def pode_enviar_consumo(
    *,
    hoje: date,
    data_inicio: Optional[date],
    data_fim: Optional[date],
    data_prevista: Optional[date] = None,
    liberacao_projeto: bool = False,
) -> tuple[bool, str]:
    if liberacao_projeto:
        return True, ""
    if data_inicio is None or data_fim is None:
        return False, "A Sede ainda não publicou a janela desta competência."
    situacao = status_janela(hoje=hoje, data_inicio=data_inicio, data_fim=data_fim)
    if situacao == STATUS_JANELA_FUTURA:
        texto = data_inicio.strftime("%d/%m/%Y")
        return False, f"A janela abre em {texto}. Você pode deixar o rascunho pronto para envio automático."
    if situacao == STATUS_JANELA_ENCERRADA:
        return False, "A janela desta competência já encerrou. Peça liberação à Sede se ainda precisar enviar."
    if data_prevista and hoje < data_prevista:
        texto = data_prevista.strftime("%d/%m/%Y")
        return False, f"O envio deste rascunho está previsto para {texto}."
    if hoje.weekday() >= 5:
        return False, "O envio só pode ocorrer em dia útil dentro da janela."
    return True, ""


def _perfil_adm_compras(perfil: str) -> str:
    texto = (perfil or "").strip()
    if texto in {
        "ADM Compras",
        "Adm Compras",
        "ADMCompras",
        PERFIL_ADM_COMPRAS,
    }:
        return PERFIL_ADM_COMPRAS
    if texto in {
        PERFIL_ADM_COMPRAS_SUPRIMENTOS,
        "ADM Compras Suprimentos",
        "Adm Compras Suprimentos",
    }:
        return PERFIL_ADM_COMPRAS_SUPRIMENTOS
    if texto in {
        PERFIL_ADM_COMPRAS_INFRAESTRUTURA,
        "ADM Compras Infraestrutura",
        "Adm Compras Infraestrutura",
        "ADM Global Compras Infra",
    }:
        return PERFIL_ADM_COMPRAS_INFRAESTRUTURA
    return texto


# Global que consulta Compras e também assina o orçamento de bem e serviço.
EMAILS_GLOBAL_ASSINA_ORCAMENTO = frozenset({"noemi@aeb-brasil.org.br"})


def _email_usuario_compras(usuario) -> str:
    if isinstance(usuario, dict):
        bruto = usuario.get("email")
    else:
        bruto = getattr(usuario, "email", None)
    return str(bruto or "").strip().lower()


def usuario_global_consulta_compras(usuario) -> bool:
    """Global da organização enxerga Compras, sem operar o pedido."""
    if not isinstance(usuario, dict) or not usuario:
        return False
    if usuario.get("is_manutencao") or _perfil_eh_manutencao_ops(str(usuario.get("perfil_acesso") or "")):
        return False
    perfil = str(usuario.get("perfil_acesso") or "").strip()
    if usuario.get("is_master") or perfil in {"Gestor", "Gestao", "Gestão", "Gerente"}:
        return False
    return bool(usuario.get("is_global")) or perfil == "Global"


def usuario_global_assina_orcamento(usuario) -> bool:
    """Quem, entre os globais, autoriza e assina orçamento de bem e serviço."""
    return (
        usuario_global_consulta_compras(usuario)
        and _email_usuario_compras(usuario) in EMAILS_GLOBAL_ASSINA_ORCAMENTO
    )


def usuario_ve_modulo_compras(
    *,
    perfil: str,
    compras_modulo_ativo: bool,
    is_manutencao: bool = False,
    org_compras_ativo: bool = True,
) -> bool:
    if is_manutencao:
        return True
    perfil_n = _perfil_adm_compras(perfil)
    # ADM Compras (classes da Sede) entra mesmo com o SaaS desligado — é quem liga o módulo da org.
    if perfil_n in PERFIS_ADM_COMPRAS_SEDE:
        return True
    if not org_compras_ativo:
        return False
    if perfil == PERFIL_ADM_PEDIDOS:
        return True
    return bool(compras_modulo_ativo)


def usuario_pode_pedir(
    *,
    perfil: str,
    compras_modulo_ativo: bool,
    is_manutencao: bool = False,
    org_compras_ativo: bool = True,
) -> bool:
    if not usuario_ve_modulo_compras(
        perfil=perfil,
        compras_modulo_ativo=compras_modulo_ativo,
        is_manutencao=is_manutencao,
        org_compras_ativo=org_compras_ativo,
    ):
        return False
    return (
        perfil in {PERFIL_ADM_PEDIDOS, *PERFIS_PROJETO_ELEGIVEIS}
        or is_manutencao
        or bool(compras_modulo_ativo)
    )


def usuario_pode_aprovar_unidade(
    *,
    perfil: str,
    compras_modulo_ativo: bool,
    is_manutencao: bool = False,
    org_compras_ativo: bool = True,
) -> bool:
    if not usuario_ve_modulo_compras(
        perfil=perfil,
        compras_modulo_ativo=compras_modulo_ativo,
        is_manutencao=is_manutencao,
        org_compras_ativo=org_compras_ativo,
    ):
        return False
    return (
        perfil in {PERFIL_ADM_PEDIDOS, *PERFIS_PROJETO_ELEGIVEIS}
        or is_manutencao
        or bool(compras_modulo_ativo)
    )


def usuario_pode_aprovar_sede(*, perfil: str, is_manutencao: bool = False) -> bool:
    return is_manutencao or _perfil_adm_compras(perfil) in PERFIS_ADM_COMPRAS_SEDE


def perfil_adm_compras_sede(usuario) -> str | None:
    """'infraestrutura' (Robson) ou 'suprimentos' (Isabella); None para projeto/legado."""
    if isinstance(usuario, dict):
        perfil = str(usuario.get("perfil_acesso") or usuario.get("perfil") or "")
    else:
        perfil = str(getattr(usuario, "perfil_acesso", "") or "")
    perfil_n = _perfil_adm_compras(perfil)
    if perfil_n == PERFIL_ADM_COMPRAS_INFRAESTRUTURA:
        return "infraestrutura"
    if perfil_n == PERFIL_ADM_COMPRAS_SUPRIMENTOS:
        return "suprimentos"
    return None


def usuario_ve_alerta_contrato_assinado(usuario) -> bool:
    """Modal de Compras após a Noemi assinar: projeto e Infraestrutura, não Comunicação Interna."""
    if not isinstance(usuario, dict) or not usuario:
        return False
    if usuario.get("is_manutencao") or _perfil_eh_manutencao_ops(str(usuario.get("perfil_acesso") or "")):
        return True
    if usuario_global_consulta_compras(usuario):
        return False
    if perfil_adm_compras_sede(usuario) == "suprimentos":
        return False
    return True


def usuario_pode_enviar_email_compras(*, perfil: str, is_manutencao: bool = False) -> bool:
    """Infraestrutura aprova orçamento na Sede; não dispara e-mail ao fornecedor."""
    if is_manutencao:
        return True
    return _perfil_adm_compras(perfil) != PERFIL_ADM_COMPRAS_INFRAESTRUTURA


def _perfil_eh_manutencao_ops(perfil: str) -> bool:
    """Perfil operacional Manutenção (ops CareCore), independente da flag is_manutencao."""
    bruto = (perfil or "").strip()
    if not bruto:
        return False
    chave = _norm_tipo_texto(bruto)
    return chave in {"manutencao", "manutenção"} or chave.startswith("manutenc")


def usuario_e_sede_compras(*, perfil: str, is_manutencao: bool = False) -> bool:
    if is_manutencao or _perfil_eh_manutencao_ops(perfil):
        return True
    return _perfil_adm_compras(perfil) in PERFIS_ADM_COMPRAS_SEDE


def tipos_visiveis_adm_compras(*, perfil: str, is_manutencao: bool = False) -> Optional[frozenset]:
    """Tipos que a classe da Sede enxerga. None = todos (Manutenção ops ou legado)."""
    if is_manutencao or _perfil_eh_manutencao_ops(perfil):
        return None
    perfil_n = _perfil_adm_compras(perfil)
    if perfil_n == PERFIL_ADM_COMPRAS_SUPRIMENTOS:
        return TIPOS_VISAO_SUPRIMENTOS
    if perfil_n == PERFIL_ADM_COMPRAS_INFRAESTRUTURA:
        return TIPOS_VISAO_INFRAESTRUTURA
    if perfil_n == PERFIL_ADM_COMPRAS:
        return None
    return frozenset()


def usuario_sede_pode_ver_tipo(
    *,
    perfil: str,
    tipo: Optional[str],
    is_manutencao: bool = False,
    destino: Optional[str] = None,
) -> bool:
    """Escopo por classe de ADM Compras — alinhado ao filtro da lista de pedidos.

    Manutenção muda de caixa pelo destino: Infraestrutura só vê destino Infra;
    Suprimentos vê as demais (incl. destino vazio).
    """
    tipos = tipos_visiveis_adm_compras(perfil=perfil, is_manutencao=is_manutencao)
    if tipos is None:
        return True
    chave = (tipo or "").strip().lower()
    perfil_n = _perfil_adm_compras(perfil)
    destino_n = (destino or "").strip().lower()

    # Manutenção não entra em TIPOS_VISAO_INFRAESTRUTURA, mas o destino decide a caixa.
    if chave == TIPO_MANUTENCAO:
        if perfil_n == PERFIL_ADM_COMPRAS_INFRAESTRUTURA:
            return destino_n == DESTINO_COMPRAS_INFRAESTRUTURA
        if perfil_n == PERFIL_ADM_COMPRAS_SUPRIMENTOS:
            return destino_n != DESTINO_COMPRAS_INFRAESTRUTURA
        return chave in tipos

    if chave not in tipos:
        return False
    if chave != TIPO_EMERGENCIA:
        return True
    if perfil_n == PERFIL_ADM_COMPRAS_SUPRIMENTOS:
        return destino_n == DESTINO_COMPRAS_SUPRIMENTOS
    if perfil_n == PERFIL_ADM_COMPRAS_INFRAESTRUTURA:
        return destino_n != DESTINO_COMPRAS_SUPRIMENTOS
    return True


def usuario_pode_cadastrar_mestre_compras(
    *,
    perfil: str,
    is_manutencao: bool = False,
    compras_modulo_ativo: bool = False,
) -> bool:
    """Sede, ADM Pedidos ou perfil de projeto com Compras marcado cadastram itens/fornecedores."""
    if is_manutencao or _perfil_adm_compras(perfil) in PERFIS_ADM_COMPRAS_SEDE:
        return True
    if (perfil or "").strip() == PERFIL_ADM_PEDIDOS:
        return True
    return bool(compras_modulo_ativo)


def chave_split_categoria_pedido(
    nome_categoria: Optional[str],
    categoria_id: Optional[str] = None,
    descricao_item: Optional[str] = None,
) -> tuple[str, str]:
    """
    Agrupa itens no envio do pedido de consumo.
    Carne e Peixe ficam separados de Alimentação; demais categorias pelo próprio id/nome.

    Observação: a separação Carne/Peixe depende da *categoria* do cadastro
    (nome contendo carne/peixe), não do texto do item — cortes como «Acem»
    só vão ao pedido de Carne se estiverem na categoria Carne.
    """
    del descricao_item  # mantido na assinatura por compatibilidade das chamadas
    n = _norm_tipo_texto(nome_categoria)
    if "carne" in n:
        return "carne", "Carne"
    if "peixe" in n:
        return "peixe", "Peixe"
    if "aliment" in n:
        return "alimentacao", "Alimentação"
    cid = (categoria_id or "").strip()
    rotulo = (nome_categoria or "").strip() or "Sem categoria"
    if cid:
        return f"cat:{cid}", rotulo
    return f"nome:{_norm_tipo_texto(rotulo) or 'sem'}", rotulo


def formatar_grupo_codigo(seq: int, dia) -> str:
    """Código curto do lote/envio: 1-24/08/2026 (1º grupo do projeto naquele dia)."""
    from datetime import date as date_cls

    if not isinstance(dia, date_cls):
        dia = dia.date() if hasattr(dia, "date") else dia
    return f"{int(seq)}-{dia.strftime('%d/%m/%Y')}"


def sequencia_grupo_codigo(codigo: Optional[str], dia_fmt: str) -> Optional[int]:
    """Extrai o N de 'N-DD/MM/YYYY' quando a data bate; senão None."""
    texto = (codigo or "").strip()
    if not texto or "-" not in texto:
        return None
    seq_txt, _, resto = texto.partition("-")
    if resto != dia_fmt:
        return None
    if not seq_txt.isdigit():
        return None
    return int(seq_txt)


def _norm_tipo_texto(valor: Optional[str]) -> str:
    bruto = unicodedata.normalize("NFKD", (valor or "").strip().lower())
    return "".join(ch for ch in bruto if not unicodedata.combining(ch))


def rotulo_custo_fonte(tipo: Optional[str], nome: Optional[str] = None) -> Optional[str]:
    """Convênio é custo direto; o outro tipo do pedido é custo indireto."""
    tipo_n = (tipo or "").strip().lower()
    nome_n = _norm_tipo_texto(nome)
    if tipo_n == FONTE_TIPO_CUSTO_INDIRETO or "indireto" in nome_n:
        return "Custo indireto"
    if tipo_n == FONTE_TIPO_CONVENIO or "convenio" in nome_n:
        return "Custo direto"
    if tipo_n == FONTE_TIPO_EMENDA:
        return "Emenda"
    if tipo_n == FONTE_TIPO_PROPRIO:
        return "Recurso próprio"
    if tipo_n == FONTE_TIPO_DOACAO:
        return "Doação"
    texto = (nome or "").strip()
    return texto or None


def inferir_tipo_fonte(nome: Optional[str]) -> str:
    chave = _norm_tipo_texto(nome)
    if "convenio" in chave:
        return FONTE_TIPO_CONVENIO
    if "emenda" in chave:
        return FONTE_TIPO_EMENDA
    if "indireto" in chave:
        return FONTE_TIPO_CUSTO_INDIRETO
    if "proprio" in chave or "próprio" in chave:
        return FONTE_TIPO_PROPRIO
    if "doacao" in chave or "doação" in chave:
        return FONTE_TIPO_DOACAO
    return FONTE_TIPO_OUTROS


def inferir_fator_embalagem(embalagem: Optional[str]) -> Optional[float]:
    texto = (embalagem or "").strip()
    if not texto:
        return None
    achado = re.search(r"(\d+(?:[.,]\d+)?)", texto)
    if not achado:
        return None
    try:
        numero = float(achado.group(1).replace(",", "."))
    except ValueError:
        return None
    if numero <= 0 or numero > 10_000:
        return None
    return numero


# Unidades contínuas: se o fator da embalagem for diferente de 1, o pedido conta pacotes (un).
_UNIDADES_CONTAGEM_PEDIDO = {
    "un", "und", "uni", "unid", "unidade", "unidades",
    "pct", "pc", "pcte", "pacote", "pacotes",
    "cx", "caixa", "caixas",
    "fd", "fardo", "fardos",
    "sc", "saco", "sacos",
    "rolo", "rolos",
}
_UNIDADES_CONTINUAS_PEDIDO = {
    "kg", "g", "gr", "grama", "gramas",
    "l", "lt", "litro", "litros", "ml",
    "m", "mt", "metro", "metros", "cm", "mm",
}


def _chave_unidade_pedido(valor: Optional[str]) -> str:
    return (valor or "").strip().lower().replace(".", "")


def fator_embalagem_efetivo(
    fator: Optional[float | int | str] = None,
    embalagem: Optional[str] = None,
) -> Optional[float]:
    if fator is not None and str(fator).strip() != "":
        try:
            numero = float(str(fator).replace(",", "."))
        except ValueError:
            numero = None
        if numero is not None and numero > 0:
            return numero
    return inferir_fator_embalagem(embalagem)


def unidade_medida_para_pedido(
    unidade: Optional[str],
    *,
    fator_embalagem: Optional[float | int | str] = None,
    embalagem: Optional[str] = None,
) -> str:
    """No pedido, fator != 1 troca kg/L/m por unidade (conta a embalagem)."""
    original = (unidade or "").strip()
    chave = _chave_unidade_pedido(original)
    if chave in _UNIDADES_CONTAGEM_PEDIDO:
        return original or "un"
    fator = fator_embalagem_efetivo(fator_embalagem, embalagem)
    if chave in _UNIDADES_CONTINUAS_PEDIDO and fator is not None and fator != 1:
        return "un"
    return original or "un"


def inferir_perecivel(*, categoria_nome: Optional[str] = None, descricao: Optional[str] = None) -> bool:
    blob = f"{categoria_nome or ''} {descricao or ''}"
    chave = _norm_tipo_texto(blob)
    return any(token in chave for token in CATEGORIAS_PERECIVEIS)


def normalizar_tipo_fonte(valor: Optional[str], *, nome: Optional[str] = None) -> str:
    texto = (valor or "").strip().lower()
    if texto in FONTES_TIPOS:
        return texto
    return inferir_tipo_fonte(nome or texto)


def exige_tres_cotacoes(tipo: str) -> bool:
    # Hortifruti e consumo: aviso de 3 orçamentos, sem bloqueio (ver aviso_cotacoes_insuficientes).
    return tipo_eh_cotacao_projeto(tipo)


def tipo_eh_cotacao_projeto(tipo: Optional[str]) -> bool:
    return (tipo or "").strip().lower() in TIPOS_COTACAO_PROJETO


def tipo_eh_cotacao_sede(tipo: Optional[str]) -> bool:
    return (tipo or "").strip().lower() in TIPOS_COTACAO_SEDE


def sede_exige_aprovacao_previa_unidade(
    tipo: Optional[str],
    *,
    escopo_sede: bool,
    aprovado_unidade: bool,
) -> bool:
    """Cotação da Sede (consumo/hortifruti/manutenção) não passa pela unidade."""
    if escopo_sede or aprovado_unidade:
        return False
    if tipo_eh_cotacao_sede(tipo):
        return False
    return True


def tipo_exige_janela(tipo: Optional[str]) -> bool:
    return (tipo or "").strip().lower() == TIPO_CONSUMO


def tipo_pula_aprovacao_sede(tipo: Optional[str]) -> bool:
    # Hortifruti não pula a Sede: Suprimentos aprova e envia o pedido de compra.
    return False


def tipo_eh_emergencia(tipo: Optional[str]) -> bool:
    return (tipo or "").strip().lower() == TIPO_EMERGENCIA


def normalizar_emergencia_forma_pagamento(valor: Optional[str]) -> str:
    """Forma de pagamento da emergência. Legado sem valor = pela nota fiscal."""
    bruto = (valor or "").strip().lower()
    if bruto in EMERGENCIA_FORMAS_PAGAMENTO:
        return bruto
    return EMERGENCIA_PAGAMENTO_NOTA_FISCAL


def emergencia_pagamento_pelo_pedido(pedido_ou_forma) -> bool:
    """True quando a emergência paga pelo PDF do pedido (fila A pagar antes da NF)."""
    if pedido_ou_forma is None:
        return False
    if isinstance(pedido_ou_forma, str):
        forma = pedido_ou_forma
    else:
        forma = getattr(pedido_ou_forma, "emergencia_forma_pagamento", None)
    return normalizar_emergencia_forma_pagamento(forma) == EMERGENCIA_PAGAMENTO_PEDIDO


def emergencia_pagamento_pela_nf(pedido_ou_forma) -> bool:
    return not emergencia_pagamento_pelo_pedido(pedido_ou_forma)


def tipo_pula_orcamento(tipo: Optional[str]) -> bool:
    """Compras emergência: o projeto anexa a NF e envia direto para pagamento."""
    return tipo_eh_emergencia(tipo)


def projeto_pode_trocar_orcamento(
    tipo: Optional[str],
    destino: Optional[str],
    status: Optional[str],
    *,
    tem_orcamento_assinado: bool = False,
) -> bool:
    """Projeto troca PDF/orçamento até a Sede assinar (e de novo se a Sede reabrir)."""
    if tipo_pula_orcamento(tipo) or tem_orcamento_assinado:
        return False
    if (status or "") not in {
        STATUS_RASCUNHO,
        STATUS_AGUARDANDO_COTACAO,
        STATUS_EM_COTACAO,
        STATUS_AGUARDANDO_ESCOLHA,
        STATUS_AGUARDANDO_SEDE,
    }:
        return False
    return tipo_eh_cotacao_projeto(tipo) or pedido_segue_infraestrutura(tipo, destino)


def pedido_pode_corrigir_nf(
    *,
    status: Optional[str],
    nf_impressa_em=None,
    tipo: Optional[str] = None,
) -> bool:
    """NF pode ser excluída/reanexada enquanto a Sede ainda não imprimiu o doc de pagamento definitivo.

    Exceção: após imprimir só o boleto (pagamento antecipado), o pedido volta a
    enviado_fornecedor com nf_impressa — aí ainda é possível anexar/trocar a NF do bem.
    """
    st = (status or "").strip().lower()
    if st in {STATUS_RECEBIDO, STATUS_IMPRIMIR_NF, STATUS_CANCELADO, STATUS_REPROVADO}:
        return False
    if nf_impressa_em:
        if tipo_eh_emergencia(tipo):
            return False
        return st == STATUS_ENVIADO
    if tipo_eh_emergencia(tipo):
        return st in {
            STATUS_AGUARDANDO_NF,
            STATUS_AGUARDANDO_ASSINATURA_NF,
            STATUS_RASCUNHO,
            STATUS_AGUARDANDO_PAGAMENTO,
            STATUS_AGUARDANDO_EXTRATO,
        }
    return st in {STATUS_ENVIADO, STATUS_AGUARDANDO_PAGAMENTO}


# Fases para "Reabrir processo" (Sede escolhe até onde voltar).
FASE_REABERTURA_AGUARDANDO_NF = STATUS_AGUARDANDO_NF
FASE_REABERTURA_ASSINATURA_NF = STATUS_AGUARDANDO_ASSINATURA_NF
FASE_REABERTURA_ENVIADO = STATUS_ENVIADO
FASE_REABERTURA_A_PAGAR = STATUS_AGUARDANDO_PAGAMENTO
FASE_REABERTURA_EXTRATO = STATUS_AGUARDANDO_EXTRATO

STATUS_ORIGEM_REABERTURA_PROCESSO = frozenset(
    {
        STATUS_RECEBIDO,
        STATUS_IMPRIMIR_NF,
        STATUS_AGUARDANDO_EXTRATO,
        STATUS_AGUARDANDO_PAGAMENTO,
    }
)

_FASES_REABERTURA_META = {
    FASE_REABERTURA_AGUARDANDO_NF: {
        "id": FASE_REABERTURA_AGUARDANDO_NF,
        "rotulo": "Aguardando NF",
        "ajuda": "Volta para anexar ou trocar a nota fiscal (projeto exclui a errada e sobe a certa).",
    },
    FASE_REABERTURA_ASSINATURA_NF: {
        "id": FASE_REABERTURA_ASSINATURA_NF,
        "rotulo": "Aguardando assinatura da NF",
        "ajuda": "Mantém a NF anexada e pede assinatura digital de novo.",
    },
    FASE_REABERTURA_ENVIADO: {
        "id": FASE_REABERTURA_ENVIADO,
        "rotulo": "Documentos / NF (após compra)",
        "ajuda": "Volta à etapa de documentos da compra para corrigir ou anexar NF, boleto ou relacionados.",
    },
    FASE_REABERTURA_A_PAGAR: {
        "id": FASE_REABERTURA_A_PAGAR,
        "rotulo": "A pagar",
        "ajuda": "Devolve o pedido à fila A pagar da Sede (impressão / envio ao pagamento).",
    },
    FASE_REABERTURA_EXTRATO: {
        "id": FASE_REABERTURA_EXTRATO,
        "rotulo": "Conferência do extrato",
        "ajuda": "Projeto confere o extrato e encerra de novo.",
    },
}


def pedido_status_permite_reabrir_processo(status: Optional[str]) -> bool:
    return (status or "").strip().lower() in STATUS_ORIGEM_REABERTURA_PROCESSO


def fases_reabertura_processo(
    tipo: Optional[str],
    destino: Optional[str] = None,
    status_atual: Optional[str] = None,
) -> list[dict]:
    """Fases disponíveis para a Sede reabrir o fluxo, filtradas pelo tipo e pelo status atual."""
    st = (status_atual or "").strip().lower()
    if tipo_eh_emergencia(tipo):
        ordem = [
            FASE_REABERTURA_AGUARDANDO_NF,
            FASE_REABERTURA_ASSINATURA_NF,
            FASE_REABERTURA_A_PAGAR,
            FASE_REABERTURA_EXTRATO,
        ]
    else:
        # Demais tipos: documentos pós-compra e fila A pagar (sem fase de extrato da emergência).
        ordem = [FASE_REABERTURA_ENVIADO, FASE_REABERTURA_A_PAGAR]

    # Não oferecer a própria fase atual (exceto concluídos, que não estão na lista de fases).
    fases: list[dict] = []
    for fase_id in ordem:
        if fase_id == st:
            continue
        # De A pagar só faz sentido voltar para etapas anteriores (não "avançar" para extrato sem imprimir).
        if st == STATUS_AGUARDANDO_PAGAMENTO and fase_id in {
            FASE_REABERTURA_EXTRATO,
        }:
            continue
        meta = _FASES_REABERTURA_META.get(fase_id)
        if meta:
            fases.append(dict(meta))
    return fases


def fase_reabertura_valida(
    tipo: Optional[str],
    fase: Optional[str],
    *,
    destino: Optional[str] = None,
    status_atual: Optional[str] = None,
) -> bool:
    alvo = (fase or "").strip().lower()
    if not alvo:
        return False
    return any(item["id"] == alvo for item in fases_reabertura_processo(tipo, destino, status_atual))


EMAIL_NOTAS_PENDENTES = "notaspendentes@aeb-brasil.org.br"


def texto_cadastro_caixa_alta(valor: Optional[str]) -> str:
    return re.sub(r"\s+", " ", (valor or "").strip()).upper()


def formatar_data_br_compras(dia: date | None) -> str:
    if dia is None:
        return ""
    return f"{dia.day:02d}/{dia.month:02d}/{dia.year:04d}"


def formatar_competencia_br(competencia: Optional[str]) -> str:
    texto = (competencia or "").strip()
    if re.match(r"^\d{4}-\d{2}$", texto):
        return f"{texto[5:7]}/{texto[:4]}"
    return texto


def categoria_email_cotacao(pedido) -> str:
    nome = (getattr(pedido, "categoria_split_nome", None) or "").strip()
    if nome:
        return nome.upper()
    return rotulo_tipo_pedido(getattr(pedido, "tipo", None)).upper()


def assunto_solicitacao_cotacao(*, projeto: str, categoria: str, dia: date | None = None) -> str:
    data = formatar_data_br_compras(dia or data_operacional())
    cat = (categoria or "").strip().upper() or "COMPRAS"
    return f"Solicitação de cotação CareCore · {projeto} · {cat} · {data}"


def pedido_na_fila_nf_pagamento(
    tipo: Optional[str],
    status: Optional[str],
    destino: Optional[str] = None,
) -> bool:
    """A pagar Infraestrutura: NF assinada de qualquer tipo que segue a Infra."""
    return (
        (status or "") == STATUS_AGUARDANDO_PAGAMENTO
        and pedido_segue_infraestrutura(tipo, destino)
    )


def pedido_na_fila_nf_pagamento_suprimentos(
    tipo: Optional[str],
    status: Optional[str],
    destino: Optional[str] = None,
) -> bool:
    """A pagar Suprimentos: NF assinada de pedidos que não seguem a Infra."""
    return (
        (status or "") == STATUS_AGUARDANDO_PAGAMENTO
        and not pedido_segue_infraestrutura(tipo, destino)
    )


def pedido_pode_enviar_nf_para_a_pagar(
    tipo: Optional[str],
    status: Optional[str],
) -> bool:
    """Status em que a NF assinada dispara (ou reenvia) a fila A pagar."""
    st = (status or "").strip().lower()
    if st == STATUS_ENVIADO:
        return True
    # Já em A pagar: nova parcela/NF reentra na fila (negrito / não lida).
    if st == STATUS_AGUARDANDO_PAGAMENTO:
        return True
    if tipo_eh_emergencia(tipo) and status_emergencia_projeto_nf(st):
        return True
    return False


def tipo_suprimentos_aprova_e_envia(tipo: Optional[str]) -> bool:
    """Projeto só monta o pedido; Suprimentos aprova e envia ao fornecedor."""
    return (tipo or "").strip().lower() == TIPO_HORTIFRUTI


# Hortifruti pronto pelo projeto: Suprimentos envia com ou sem orçamento anexado.
STATUS_HORTIFRUTI_ENVIO_SUPRIMENTOS = frozenset({
    STATUS_AGUARDANDO_COTACAO,
    STATUS_EM_COTACAO,
    STATUS_AGUARDANDO_ESCOLHA,
    STATUS_AGUARDANDO_SEDE,
})


def pode_reabrir_orcamento_aprovado(*, status: Optional[str], pedido_compra_enviado: bool) -> bool:
    """Pedido aprovado que ainda não foi enviado ao fornecedor."""
    return (status or "") == STATUS_APROVADO and not pedido_compra_enviado


def perfil_compras_da_sessao(usuario: Optional[dict]) -> str:
    """O login grava o perfil em perfil_acesso."""
    if not isinstance(usuario, dict):
        return ""
    return str(usuario.get("perfil_acesso") or usuario.get("perfil") or "").strip()


def sede_pode_reabrir_aprovado(usuario: Optional[dict], tipo: Optional[str]) -> bool:
    perfil = perfil_compras_da_sessao(usuario)
    manutencao = bool((usuario or {}).get("is_manutencao")) if isinstance(usuario, dict) else False
    return usuario_pode_aprovar_sede(
        perfil=perfil,
        is_manutencao=manutencao,
    ) and usuario_sede_pode_ver_tipo(
        perfil=perfil,
        tipo=tipo,
        is_manutencao=manutencao,
    )


def hortifruti_aguardando_envio_suprimentos(tipo: Optional[str], status: Optional[str]) -> bool:
    return tipo_suprimentos_aprova_e_envia(tipo) and (status or "") in STATUS_HORTIFRUTI_ENVIO_SUPRIMENTOS


def rotulo_tipo_pedido(tipo: Optional[str]) -> str:
    chave = (tipo or "").strip().lower()
    return ROTULO_TIPO_PEDIDO.get(chave, chave or "Pedido")


def pedido_pronto_para_aprovacao_unidade(tipo: str, qtd_cotacoes: int, tem_escolhida: bool) -> bool:
    if not tem_escolhida or qtd_cotacoes < 1:
        return False
    return True


def pedido_projeto_escolhe_orcamento(
    tipo: Optional[str],
    destino: Optional[str] = None,
) -> bool:
    """Quem marca o vencedor é o projeto (não a Sede).

    Vale para consumo e para itens de manutenção com destino Suprimentos.
    Manutenção da Infraestrutura continua com a Sede Infra escolhendo.
    """
    chave = (tipo or "").strip().lower()
    if chave == TIPO_CONSUMO:
        return True
    if chave == TIPO_MANUTENCAO:
        return not pedido_segue_infraestrutura(chave, destino)
    return False


def status_depois_de_escolher_cotacao(
    tipo: Optional[str],
    *,
    projeto_escolheu: bool,
    status_atual: Optional[str],
    destino: Optional[str] = None,
) -> Optional[str]:
    """Próximo status ao marcar o orçamento vencedor.

    Em consumo e manutenção+Suprimentos, a escolha do projeto já vale como
    aprovação da unidade: Suprimentos pode enviar ao fornecedor. Se a Sede
    escolhe nesses tipos, o pedido continua aguardando o ok do projeto.

    Em bem/serviço/infra, após reabertura (`aguardando_escolha_orcamento`),
    a escolha da Sede volta para assinatura (`aguardando_aprovacao_sede`).
    """
    if projeto_escolheu and pedido_projeto_escolhe_orcamento(tipo, destino):
        return STATUS_APROVADO
    if not tipo_eh_cotacao_sede(tipo):
        if (status_atual or "") == STATUS_AGUARDANDO_ESCOLHA and (
            tipo_eh_cotacao_projeto(tipo) or pedido_segue_infraestrutura(tipo, destino)
        ):
            return STATUS_AGUARDANDO_SEDE
        return None
    if (status_atual or "") not in {
        STATUS_AGUARDANDO_COTACAO,
        STATUS_EM_COTACAO,
        STATUS_AGUARDANDO_ESCOLHA,
    }:
        return None
    if pedido_projeto_escolhe_orcamento(tipo, destino) or tipo_pula_aprovacao_sede(tipo):
        return STATUS_AGUARDANDO_UNIDADE
    return STATUS_AGUARDANDO_SEDE


def pedido_pode_corrigir_contrato(
    *,
    status: Optional[str],
    compra_executada: bool = False,
    etapa_contrato: Optional[str] = None,
) -> bool:
    """Contrato não assinado pode ser excluído/reanexado enquanto a compra não rodou."""
    if compra_executada:
        return False
    if (etapa_contrato or "") == ETAPA_CONTRATO_ASSINADO:
        return False
    st = (status or "").strip().lower()
    if st in {STATUS_RECEBIDO, STATUS_IMPRIMIR_NF, STATUS_CANCELADO, STATUS_REPROVADO}:
        return False
    return True


def consumo_escolha_libera_envio_suprimentos(
    tipo: Optional[str],
    status: Optional[str],
    *,
    tem_escolhida: bool,
    destino: Optional[str] = None,
) -> bool:
    """Pedido em que o projeto escolhe, já com vencedor, ainda em aguardando unidade."""
    return (
        pedido_projeto_escolhe_orcamento(tipo, destino)
        and (status or "") == STATUS_AGUARDANDO_UNIDADE
        and bool(tem_escolhida)
    )


_RE_QUEM_ESCOLHEU = re.compile(r"^(Projeto|Sede)\b", re.IGNORECASE)


def quem_registrou_escolha_vigente(textos: list[Optional[str]]) -> Optional[str]:
    """'projeto' ou 'sede' no registro mais recente que descreve a escolha.

    textos: do mais recente para o mais antigo. None se nenhum texto registrar a escolha.
    """
    for texto in textos:
        bruto = (texto or "").strip()
        if "escolheu" not in bruto.lower():
            continue
        achou = _RE_QUEM_ESCOLHEU.match(bruto)
        if not achou:
            continue
        return achou.group(1).lower()
    return None


def aviso_cotacoes_insuficientes(qtd_cotacoes: int, tipo: Optional[str] = None) -> Optional[str]:
    if tipo_pula_orcamento(tipo):
        return None
    if qtd_cotacoes >= MIN_COTACOES_RECOMENDADAS:
        return None
    faltam = MIN_COTACOES_RECOMENDADAS - qtd_cotacoes
    return f"Ainda faltam {faltam} orçamento(s). O ideal são {MIN_COTACOES_RECOMENDADAS} cotações, mas o processo pode continuar."


def mensagem_confirmacao_envio_sem_tres(qtd_com_anexo: int) -> str:
    return (
        f"Você ainda não anexou os {MIN_COTACOES_RECOMENDADAS} orçamentos "
        f"(há {qtd_com_anexo}). É importante que {MIN_COTACOES_RECOMENDADAS} orçamentos "
        "sejam anexados antes do envio para o parecer da Sede. Deseja enviar mesmo assim?"
    )


def aviso_pedido_sem_tres_orcamentos_para_sede(qtd_com_anexo: int) -> Optional[str]:
    if qtd_com_anexo >= MIN_COTACOES_RECOMENDADAS:
        return None
    return (
        f"Atenção: este pedido chegou à Sede com apenas {qtd_com_anexo} orçamento(s) "
        f"anexado(s). O recomendado são {MIN_COTACOES_RECOMENDADAS}."
    )


def pedido_escopo_sede(escopo_unidade: Optional[str]) -> bool:
    return (escopo_unidade or ESCOPO_PROJETO).strip().lower() == ESCOPO_SEDE


def pedido_pronto_para_assinatura_sede_orcamento(
    *,
    escopo_unidade: Optional[str],
    aprovado_unidade_em: Optional[datetime] = None,
    submetido_em: Optional[datetime] = None,
    status: Optional[str] = None,
    tem_orcamento_escolhido: bool = False,
    tipo: Optional[str] = None,
    destino: Optional[str] = None,
) -> bool:
    """Projeto já encaminhou à Sede, ou a fila de assinatura já está aberta.

    Após reabertura do orçamento aprovado, versões antigas zeravam
    ``aprovado_unidade_em``. O pedido segue assinável se ainda houver
    ``submetido_em`` ou se a Sede/Infra já recolocou o status em
    ``aguardando_aprovacao_sede`` com orçamento escolhido.
    """
    if pedido_escopo_sede(escopo_unidade):
        return True
    if aprovado_unidade_em or submetido_em:
        return True
    if (
        (status or "") == STATUS_AGUARDANDO_SEDE
        and tem_orcamento_escolhido
        and (
            tipo_eh_cotacao_projeto(tipo)
            or pedido_segue_infraestrutura(tipo, destino)
        )
    ):
        return True
    return False


def normalizar_escopo_unidade(valor: Optional[str]) -> str:
    escopo = (valor or ESCOPO_PROJETO).strip().lower()
    if escopo not in ESCOPOS_UNIDADE:
        raise ValueError("Escopo inválido. Use projeto ou sede.")
    return escopo


def rotulo_sede_relatorio(organizacao_nome: Optional[str]) -> str:
    org = (organizacao_nome or "").strip()
    return f"Sede – {org}" if org else "Sede"


def rotulo_unidade_relatorio(
    *,
    escopo_unidade: Optional[str],
    instituicao_nome: Optional[str],
    organizacao_nome: Optional[str],
) -> str:
    if pedido_escopo_sede(escopo_unidade):
        return rotulo_sede_relatorio(organizacao_nome)
    return (instituicao_nome or "").strip() or "Projeto"


def ambos_aprovados(aprovado_unidade: bool, aprovado_sede: bool) -> bool:
    return bool(aprovado_unidade) and bool(aprovado_sede)


def sugerir_segunda_semana_util(ano: int, mes: int) -> tuple[date, date]:
    """Segunda-feira da 2ª semana do mês até sexta (calendário operacional AEB)."""
    primeiro = date(int(ano), int(mes), 1)
    offset = (0 - primeiro.weekday()) % 7
    primeira_segunda = primeiro + timedelta(days=offset)
    inicio = primeira_segunda + timedelta(days=7)
    fim = inicio + timedelta(days=4)
    return inicio, fim


def sugerir_janela_competencia(ano: int, mes: int) -> tuple[date, date]:
    if int(ano) == 2026 and int(mes) in PERIODO_COMPRAS_2026:
        return PERIODO_COMPRAS_2026[int(mes)]
    return sugerir_segunda_semana_util(ano, mes)


def economia_centavos(valores: list[int], escolhida_centavos: Optional[int]) -> dict:
    limpos = [int(v) for v in valores if v is not None]
    if not limpos or escolhida_centavos is None:
        return {
            "valor_cheio_centavos": 0,
            "valor_medio_centavos": 0,
            "economia_vs_maior_centavos": 0,
            "economia_vs_media_centavos": 0,
        }
    maior = max(limpos)
    media = int(round(sum(limpos) / len(limpos)))
    escolhida = int(escolhida_centavos)
    return {
        "valor_cheio_centavos": maior,
        "valor_medio_centavos": media,
        "economia_vs_maior_centavos": max(0, maior - escolhida),
        "economia_vs_media_centavos": max(0, media - escolhida),
    }


def data_referencia_economia(pedido) -> Optional[date]:
    """Dia em que a economia ficou definida: aprovação da Sede, da unidade, envio ou criação."""
    for campo in ("aprovado_sede_em", "aprovado_unidade_em", "submetido_em", "criado_em"):
        valor = getattr(pedido, campo, None)
        if isinstance(valor, datetime):
            return valor.date()
        if isinstance(valor, date):
            return valor
    return None


def pedido_no_periodo_economia(
    dia: Optional[date],
    data_inicio: Optional[date],
    data_fim: Optional[date],
) -> bool:
    if dia is None:
        return data_inicio is None and data_fim is None
    if data_inicio and dia < data_inicio:
        return False
    if data_fim and dia > data_fim:
        return False
    return True


def pedido_rascunho_pode_excluir(
    *,
    status: str,
    qtd_cotacoes: int,
    qtd_anexos: int,
    qtd_eventos: int,
    qtd_notas: int,
) -> bool:
    """Rascunho / emergência sem NF: some da lista, sem cancelar com motivo."""
    status_ok = status in {STATUS_RASCUNHO, STATUS_AGUARDANDO_NF}
    return (
        status_ok
        and int(qtd_cotacoes or 0) == 0
        and int(qtd_anexos or 0) == 0
        and int(qtd_eventos or 0) == 0
        and int(qtd_notas or 0) == 0
    )
