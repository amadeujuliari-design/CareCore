from datetime import date

from criar_escola_regras import (
    alerta_dois_meses,
    classificar_componente_turma,
    competencias_entre,
    competencias_do_ano,
    competencias_fechadas,
    competencias_painel_pagamentos,
    gerar_periodos_boletim,
    nota_aprovada,
    periodo_corrente_turma,
    periodo_da_turma,
    projeto_eh_criar,
    rotulo_periodo_turma,
    situacao_pagamento,
)


def test_projeto_criar():
    assert projeto_eh_criar("CRIAR & TOCAR")
    assert not projeto_eh_criar("CEDESP")


def test_periodo_da_turma():
    assert periodo_da_turma(date(2026, 8, 1), date(2026, 12, 31)) == "2026-2"
    assert periodo_da_turma(date(2027, 2, 1), date(2027, 6, 30)) == "2027-1"
    assert rotulo_periodo_turma("2026-2") == "2º semestre 2026"
    assert rotulo_periodo_turma("2027-1") == "1º semestre 2027"
    assert periodo_corrente_turma(date(2026, 12, 21)) == "2026-2"
    assert periodo_corrente_turma(date(2027, 3, 10)) == "2027-1"


def test_alerta_dois_meses_nao_desliga():
    hoje = date(2026, 12, 21)
    assert competencias_fechadas(hoje, 10) == ["2026-11", "2026-12"]
    assert competencias_fechadas(hoje, None) == ["2026-11", "2026-12"]
    assert competencias_fechadas(date(2026, 12, 9), 10) == ["2026-10", "2026-11"]
    assert alerta_dois_meses(
        hoje=hoje,
        dia_vencimento=10,
        bolsa=False,
        apadrinhamento=False,
        ativo=True,
        competencias_pagas=set(),
    )
    assert not alerta_dois_meses(
        hoje=hoje,
        dia_vencimento=10,
        bolsa=True,
        apadrinhamento=False,
        ativo=True,
        competencias_pagas=set(),
    )
    assert not alerta_dois_meses(
        hoje=hoje,
        dia_vencimento=10,
        bolsa=False,
        apadrinhamento=False,
        ativo=True,
        competencias_pagas={"2026-11", "2026-12"},
    )


def test_situacao_pagamento_e_periodo():
    hoje = date(2026, 12, 21)
    assert situacao_pagamento(hoje=hoje, competencia="2026-12", dia_vencimento=10, pago=False) == "em_atraso"
    assert situacao_pagamento(hoje=date(2026, 12, 9), competencia="2026-12", dia_vencimento=10, pago=False) == "do_mes"
    assert situacao_pagamento(hoje=hoje, competencia="2026-12", dia_vencimento=25, pago=False) == "do_mes"
    assert situacao_pagamento(hoje=hoje, competencia="2027-01", dia_vencimento=10, pago=False) == "a_vencer"
    assert situacao_pagamento(hoje=hoje, competencia="2026-11", dia_vencimento=10, pago=True) == "pago"
    assert competencias_entre("2026-11", "2027-01") == ["2026-11", "2026-12", "2027-01"]
    painel = competencias_painel_pagamentos(hoje, "2026", {"2025-12"})
    assert painel[0] == "2025-12"
    assert "2026-12" in painel
    assert "2027-01" in painel
    assert "2027-03" in painel
    assert "2027-04" not in painel
    assert competencias_painel_pagamentos(hoje, "2023") == competencias_do_ano(2023)


def test_boletim_periodos_e_componente():
    assert classificar_componente_turma("Violino 2") == "instrumento"
    assert classificar_componente_turma("Teoria Musical A") == "teoria"
    assert classificar_componente_turma("Iniciação Musical") == "teoria"
    assert classificar_componente_turma("Coral Infantil") == "coral"
    assert classificar_componente_turma("Orquestra Jovem") == "orquestra"
    bimestrais = gerar_periodos_boletim(2026, "bimestral")
    assert len(bimestrais) == 4
    assert bimestrais[2]["codigo"] == "2026-B3"
    assert "3º bimestre" in bimestrais[2]["rotulo"]
    mensais = gerar_periodos_boletim(2026, "mensal")
    assert len(mensais) == 12
    assert mensais[0]["codigo"] == "2026-M01"
    semestrais = gerar_periodos_boletim(2027, "semestral")
    assert [item["codigo"] for item in semestrais] == ["2027-S1", "2027-S2"]
    assert nota_aprovada(7) is True
    assert nota_aprovada(6.9) is False
    assert nota_aprovada(None) is None
