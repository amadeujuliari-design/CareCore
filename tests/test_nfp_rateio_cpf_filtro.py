"""Filtro de CPF no rateio detalhado NFP."""

from nfp_service import _linha_passa_filtros_rateio, _rotulo_doador_automatico
from nfp_utils import formatar_cpf


def test_filtro_cpf_exige_match_parcial_nos_digitos():
    ok = _linha_passa_filtros_rateio(
        cnpj="11222333000181",
        loja="Loja",
        captador="DIEGO",
        origem="DIEGO",
        agente_sel="",
        origem_sel="",
        busca="",
        cpf_doador="52998224725",
        cpf_sel="52998224725",
    )
    assert ok is True

    parcial = _linha_passa_filtros_rateio(
        cnpj="11222333000181",
        loja="Loja",
        captador="DIEGO",
        origem="DIEGO",
        agente_sel="",
        origem_sel="",
        busca="",
        cpf_doador="52998224725",
        cpf_sel="52998",
    )
    assert parcial is True

    outro = _linha_passa_filtros_rateio(
        cnpj="11222333000181",
        loja="Loja",
        captador="DIEGO",
        origem="DIEGO",
        agente_sel="",
        origem_sel="",
        busca="",
        cpf_doador="52998224725",
        cpf_sel="11111111111",
    )
    assert outro is False

    sem_cpf = _linha_passa_filtros_rateio(
        cnpj="11222333000181",
        loja="Loja",
        captador="DIEGO",
        origem="DIEGO",
        agente_sel="",
        origem_sel="",
        busca="",
        cpf_doador=None,
        cpf_sel="52998224725",
    )
    assert sem_cpf is False


def test_filtro_cpf_combina_com_agente_e_busca():
    ok = _linha_passa_filtros_rateio(
        cnpj="11222333000181",
        loja="Mercado Central",
        captador="DIEGO",
        origem="DIEGO",
        agente_sel="DIEGO",
        origem_sel="",
        busca="mercado",
        cpf_doador="52998224725",
        cpf_sel="52998",
    )
    assert ok is True

    agente_errado = _linha_passa_filtros_rateio(
        cnpj="11222333000181",
        loja="Mercado Central",
        captador="DIEGO",
        origem="DIEGO",
        agente_sel="OUTRO",
        origem_sel="",
        busca="",
        cpf_doador="52998224725",
        cpf_sel="52998",
    )
    assert agente_errado is False


def test_rotulo_e_formatacao_cpf():
    assert _rotulo_doador_automatico(True) == "Sim"
    assert _rotulo_doador_automatico(False) == "Não"
    assert formatar_cpf("52998224725") == "529.982.247-25"
