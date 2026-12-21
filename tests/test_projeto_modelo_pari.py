"""Projetos que usam o mesmo menu e a mesma rotina do Reencontro Pari."""

from types import SimpleNamespace

from config_operacional_projeto import (
    projeto_descontinuado,
    projeto_e_cae_f_pauliceia,
    projeto_e_cae_f_rivoli,
    projeto_e_cae_f_victory,
    projeto_e_republica_recomecar,
    projeto_e_cae_i_centro,
    projeto_e_cta_caninde,
    projeto_e_reencontro_pari,
    projeto_lavanderia_sem_secagem,
    projeto_rotina_so_refeicoes,
    projeto_e_criar_e_tocar,
    projeto_presenca_por_refeicao,
    projeto_sem_fluxo_portaria,
    projeto_usa_agenda_lavanderia,
    projeto_usa_familias,
)


def _projeto(nome: str):
    return SimpleNamespace(nome_fantasia=nome, relatorio_nome_exibicao=None)


def test_modelo_pari_inclui_os_tres_projetos_novos():
    for nome in (
        "REENCONTRO PARI",
        "REENCONTRO ANHANGABAÚ",
        "REENCONTRO CRUZEIRO DO SUL",
        "REENCONTRO JABAQUARA",
    ):
        assert projeto_e_reencontro_pari(_projeto(nome))


def test_jabaquara_volta_a_ter_entrada_e_saida():
    assert projeto_e_reencontro_pari(_projeto("REENCONTRO JABAQUARA"))
    assert not projeto_sem_fluxo_portaria(_projeto("REENCONTRO JABAQUARA"))
    assert projeto_sem_fluxo_portaria(_projeto("REENCONTRO PARI"))
    assert projeto_sem_fluxo_portaria(_projeto("REENCONTRO ANHANGABAÚ"))
    assert projeto_sem_fluxo_portaria(_projeto("REENCONTRO CRUZEIRO DO SUL"))


def test_cae_i_centro_nao_bipa_entrada_e_saida():
    assert projeto_e_cae_i_centro(_projeto("CAE I CENTRO"))
    assert projeto_sem_fluxo_portaria(_projeto("CAE I CENTRO"))
    assert not projeto_e_reencontro_pari(_projeto("CAE I CENTRO"))


def test_pauliceia_rotina_so_refeicoes():
    pauliceia = _projeto("CAE F PAULICEIA")
    assert projeto_e_cae_f_pauliceia(pauliceia)
    assert projeto_rotina_so_refeicoes(pauliceia)
    assert projeto_sem_fluxo_portaria(pauliceia)
    assert projeto_usa_familias(pauliceia)
    assert not projeto_e_cae_i_centro(pauliceia)
    assert not projeto_e_reencontro_pari(pauliceia)
    assert projeto_usa_familias(_projeto("REENCONTRO PARI"))
    assert not projeto_usa_familias(_projeto("CEI BELÉM"))


def test_rivoli_rotina_so_refeicoes():
    rivoli = _projeto("CAE F RIVOLI")
    assert projeto_e_cae_f_rivoli(rivoli)
    assert projeto_rotina_so_refeicoes(rivoli)
    assert projeto_sem_fluxo_portaria(rivoli)
    assert projeto_usa_familias(rivoli)
    assert not projeto_e_cae_f_pauliceia(rivoli)
    assert not projeto_e_cae_i_centro(rivoli)


def test_victory_mesmo_padrao_rivoli():
    victory = _projeto("CAE F VICTORY")
    assert projeto_e_cae_f_victory(victory)
    assert projeto_rotina_so_refeicoes(victory)
    assert projeto_sem_fluxo_portaria(victory)
    assert projeto_usa_familias(victory)
    assert not projeto_e_cae_f_rivoli(victory)
    assert not projeto_e_cae_f_pauliceia(victory)


def test_republica_recomecar_mesmo_padrao_rivoli():
    projeto = _projeto("REPUBLICA RECOMEÇAR")
    assert projeto_e_republica_recomecar(projeto)
    assert projeto_e_republica_recomecar(_projeto("República Recomeçar"))
    assert projeto_rotina_so_refeicoes(projeto)
    assert projeto_sem_fluxo_portaria(projeto)
    assert projeto_usa_familias(projeto)
    assert not projeto_e_cae_f_victory(projeto)
    assert not projeto_e_cae_f_rivoli(projeto)


def test_criar_e_tocar_rotina_so_lanche_sem_portaria():
    criar = _projeto("CRIAR & TOCAR")
    assert projeto_e_criar_e_tocar(criar)
    assert projeto_e_criar_e_tocar(_projeto("Criar e Tocar"))
    assert projeto_sem_fluxo_portaria(criar)
    assert projeto_presenca_por_refeicao(criar)
    assert not projeto_rotina_so_refeicoes(criar)
    assert not projeto_e_criar_e_tocar(_projeto("CEDESP"))
    assert not projeto_sem_fluxo_portaria(_projeto("CEDESP"))


def test_modelo_pari_nao_pega_outro_projeto():
    assert not projeto_e_reencontro_pari(_projeto("CASA PORTO"))
    assert not projeto_e_reencontro_pari(None)


def test_cta_liberdade_sai_da_lista():
    assert projeto_descontinuado(_projeto("CTA 17 – LIBERDADE"))
    assert projeto_descontinuado(_projeto("CTA Liberdade"))
    assert not projeto_descontinuado(_projeto("CTA 18 – CANINDÉ"))
    assert not projeto_descontinuado(_projeto("SEDE AEB"))
    assert not projeto_descontinuado(None)


def test_cta_caninde_agenda_lavanderia_sem_secagem():
    caninde = _projeto("CTA 18 – CANINDÉ")
    assert projeto_e_cta_caninde(caninde)
    assert projeto_e_cta_caninde(_projeto("Projeto Canindé"))
    assert projeto_usa_agenda_lavanderia(caninde)
    assert projeto_lavanderia_sem_secagem(caninde)
    assert projeto_usa_familias(caninde)
    assert not projeto_e_reencontro_pari(caninde)
    assert not projeto_usa_agenda_lavanderia(_projeto("CEI BELÉM"))


def test_down_town_sai_da_lista():
    assert projeto_descontinuado(_projeto("CAE F DOWN TOWN"))
    assert projeto_descontinuado(_projeto("CAEF - DOWN TOWN"))
    assert projeto_descontinuado(_projeto("DOWNTOWN"))
    assert not projeto_descontinuado(_projeto("CAE I CENTRO"))
