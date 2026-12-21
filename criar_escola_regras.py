"""Regras do cadastro escolar do Criar & Tocar."""
from __future__ import annotations

import calendar
from datetime import date

DIA_VENCIMENTO_PADRAO = 10


def projeto_eh_criar(nome: str | None) -> bool:
    texto = (
        str(nome or "")
        .lower()
        .replace("á", "a")
        .replace("é", "e")
        .replace("&", " ")
    )
    return "criar" in texto and "tocar" in texto


def competencias_fechadas(hoje: date, dia_vencimento: int | None) -> list[str]:
    """Competências já vencidas no calendário operacional."""
    vencimento = dia_vencimento or DIA_VENCIMENTO_PADRAO
    ano = hoje.year
    mes = hoje.month
    ultimo_dia = calendar.monthrange(ano, mes)[1]
    if hoje.day < min(vencimento, ultimo_dia):
        mes -= 1
        if mes == 0:
            mes = 12
            ano -= 1
    saida = []
    for _ in range(2):
        saida.append(f"{ano:04d}-{mes:02d}")
        mes -= 1
        if mes == 0:
            mes = 12
            ano -= 1
    return list(reversed(saida))


def competencia_valida(valor: str | None) -> bool:
    texto = str(valor or "").strip()
    if len(texto) != 7 or texto[4] != "-":
        return False
    try:
        ano = int(texto[:4])
        mes = int(texto[5:])
    except ValueError:
        return False
    return 2000 <= ano <= 2100 and 1 <= mes <= 12


def competencias_do_ano(ano: int) -> list[str]:
    return [f"{ano:04d}-{mes:02d}" for mes in range(1, 13)]


def competencias_painel_pagamentos(
    hoje: date,
    origem: str | None,
    existentes: set[str] | list[str] | None = None,
    meses_a_frente: int = 3,
) -> list[str]:
    """Meses do ano de trabalho, lançamentos já gravados e as próximas competências."""
    if origem == "2023":
        meses = set(competencias_do_ano(2023))
    else:
        meses = set(competencias_do_ano(hoje.year))
        ano = hoje.year
        mes = hoje.month
        for _ in range(max(0, meses_a_frente)):
            mes += 1
            if mes == 13:
                mes = 1
                ano += 1
            meses.add(f"{ano:04d}-{mes:02d}")
    for item in existentes or []:
        if competencia_valida(item):
            meses.add(item)
    return sorted(meses)


def competencias_entre(inicio: str, fim: str) -> list[str]:
    if not competencia_valida(inicio) or not competencia_valida(fim) or inicio > fim:
        return []
    ano = int(inicio[:4])
    mes = int(inicio[5:])
    saida = []
    while True:
        atual = f"{ano:04d}-{mes:02d}"
        saida.append(atual)
        if atual == fim or len(saida) >= 36:
            break
        mes += 1
        if mes == 13:
            mes = 1
            ano += 1
    return saida


def data_vencimento_competencia(competencia: str, dia_vencimento: int | None) -> date:
    ano = int(competencia[:4])
    mes = int(competencia[5:])
    ultimo = calendar.monthrange(ano, mes)[1]
    dia = min(dia_vencimento or DIA_VENCIMENTO_PADRAO, ultimo)
    return date(ano, mes, dia)


def situacao_pagamento(
    *,
    hoje: date,
    competencia: str,
    dia_vencimento: int | None,
    pago: bool,
) -> str:
    if pago:
        return "pago"
    if hoje > data_vencimento_competencia(competencia, dia_vencimento):
        return "em_atraso"
    atual = f"{hoje.year:04d}-{hoje.month:02d}"
    if competencia == atual:
        return "do_mes"
    if competencia > atual:
        return "a_vencer"
    return "em_atraso"


def periodo_da_turma(inicio: date | None, fim: date | None) -> str:
    if not inicio:
        return "sem_periodo"
    if inicio.month == 2 and (fim is None or (fim.year == inicio.year and fim.month == 6)):
        return f"{inicio.year}-1"
    if inicio.month == 8 and (fim is None or (fim.year == inicio.year and fim.month == 12)):
        return f"{inicio.year}-2"
    fim_txt = fim.isoformat() if fim else ""
    return f"{inicio.isoformat()}_{fim_txt}"


def rotulo_periodo_turma(chave: str) -> str:
    texto = str(chave or "")
    if len(texto) == 6 and texto[4] == "-" and texto[5] in {"1", "2"}:
        semestre = "1º" if texto[5] == "1" else "2º"
        return f"{semestre} semestre {texto[:4]}"
    if texto == "sem_periodo":
        return "Sem período"
    if "_" in texto:
        inicio, fim = texto.split("_", 1)
        def _br(iso: str) -> str:
            if len(iso) < 10:
                return iso
            return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"
        return f"{_br(inicio)} a {_br(fim)}" if fim else _br(inicio)
    return texto or "Sem período"


def periodo_corrente_turma(hoje: date) -> str:
    if hoje.month <= 6:
        return f"{hoje.year}-1"
    return f"{hoje.year}-2"


def alerta_dois_meses(
    *,
    hoje: date,
    dia_vencimento: int | None,
    bolsa: bool,
    apadrinhamento: bool,
    ativo: bool,
    competencias_pagas: set[str],
) -> bool:
    """Atraso de duas competências vira alerta. Não desliga o aluno."""
    if not ativo or bolsa or apadrinhamento:
        return False
    esperadas = competencias_fechadas(hoje, dia_vencimento)
    return all(item not in competencias_pagas for item in esperadas)


MODOS_BOLETIM = ("mensal", "bimestral", "trimestral", "semestral")
COMPONENTES_BOLETIM = ("instrumento", "teoria", "coral", "orquestra")
MESES_PT = (
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
)


def normalizar_texto_boletim(valor: str | None) -> str:
    texto = (
        str(valor or "")
        .lower()
        .replace("á", "a")
        .replace("à", "a")
        .replace("â", "a")
        .replace("ã", "a")
        .replace("é", "e")
        .replace("ê", "e")
        .replace("í", "i")
        .replace("ó", "o")
        .replace("ô", "o")
        .replace("õ", "o")
        .replace("ú", "u")
        .replace("ç", "c")
    )
    return " ".join(texto.split())


def classificar_componente_turma(nome: str | None) -> str:
    texto = normalizar_texto_boletim(nome)
    if any(chave in texto for chave in ("teoria", "teorica", "iniciacao", "solfejo")):
        return "teoria"
    if any(chave in texto for chave in ("coral", "madrigal", "canto coral")):
        return "coral"
    if "orquestra" in texto:
        return "orquestra"
    return "instrumento"


def gerar_periodos_boletim(ano: int, modo: str) -> list[dict]:
    modo_norm = normalizar_texto_boletim(modo)
    if modo_norm not in MODOS_BOLETIM:
        raise ValueError("Modo de boletim inválido.")
    if ano < 2000 or ano > 2100:
        raise ValueError("Ano inválido.")

    if modo_norm == "mensal":
        return [
            {
                "codigo": f"{ano:04d}-M{mes:02d}",
                "rotulo": f"{MESES_PT[mes - 1]}/{ano}",
                "ordem": mes,
                "modo": modo_norm,
                "ano": ano,
            }
            for mes in range(1, 13)
        ]
    if modo_norm == "bimestral":
        rotulos = ("1º bimestre", "2º bimestre", "3º bimestre", "4º bimestre")
        return [
            {
                "codigo": f"{ano:04d}-B{idx}",
                "rotulo": f"{rotulos[idx - 1]} {ano}",
                "ordem": idx,
                "modo": modo_norm,
                "ano": ano,
            }
            for idx in range(1, 5)
        ]
    if modo_norm == "trimestral":
        rotulos = ("1º trimestre", "2º trimestre", "3º trimestre", "4º trimestre")
        return [
            {
                "codigo": f"{ano:04d}-T{idx}",
                "rotulo": f"{rotulos[idx - 1]} {ano}",
                "ordem": idx,
                "modo": modo_norm,
                "ano": ano,
            }
            for idx in range(1, 5)
        ]
    return [
        {
            "codigo": f"{ano:04d}-S1",
            "rotulo": f"1º semestre {ano}",
            "ordem": 1,
            "modo": modo_norm,
            "ano": ano,
        },
        {
            "codigo": f"{ano:04d}-S2",
            "rotulo": f"2º semestre {ano}",
            "ordem": 2,
            "modo": modo_norm,
            "ano": ano,
        },
    ]


def nota_aprovada(nota: float | None, corte: float = 7.0) -> bool | None:
    if nota is None:
        return None
    return float(nota) >= corte
