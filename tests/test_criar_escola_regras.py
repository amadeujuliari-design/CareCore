from datetime import date

from criar_escola_regras import (
    alerta_dois_meses,
    competencias_entre,
    competencias_do_ano,
    competencias_fechadas,
    competencias_painel_pagamentos,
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
