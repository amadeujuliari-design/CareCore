"""Helpers para identificar perfil operacional do projeto."""
from __future__ import annotations

import re
import unicodedata

from models import InstituicaoDB

_MARCADORES_SIAT = ("siat", "armenia")
_MARCADORES_CASA_PORTO = ("casa porto",)
# Mesmo menu e rotina do PARI. Não inclui outros nomes que só contenham "reencontro".
_MARCADORES_REENCONTRO_PARI = (
    "reencontro pari",
    "reencontro anhangabau",
    "reencontro cruzeiro do sul",
    "reencontro jabaquara",
)


def _normalizar_texto_busca(valor: str | None) -> str:
    texto = (valor or "").strip().lower()
    if not texto:
        return ""
    sem_acento = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(ch for ch in sem_acento if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", sem_acento)


def projeto_usa_defaults_siat(projeto: InstituicaoDB | None) -> bool:
    if not projeto:
        return False
    if projeto.historico_legado_ativo:
        return True

    referencias = " ".join(
        filter(
            None,
            [
                projeto.nome_fantasia,
                projeto.relatorio_nome_exibicao,
            ],
        )
    )
    texto = _normalizar_texto_busca(referencias)
    return any(marcador in texto for marcador in _MARCADORES_SIAT)


def projeto_e_casa_porto(projeto: InstituicaoDB | None) -> bool:
    if not projeto:
        return False
    referencias = " ".join(
        filter(
            None,
            [
                projeto.nome_fantasia,
                projeto.relatorio_nome_exibicao,
            ],
        )
    )
    texto = _normalizar_texto_busca(referencias)
    return any(marcador in texto for marcador in _MARCADORES_CASA_PORTO)


def projeto_e_casa_pari(projeto: InstituicaoDB | None) -> bool:
    """A casa PARI. Anhangabaú, Cruzeiro do Sul e Jabaquara não entram aqui."""
    return "reencontro pari" in _referencias_projeto(projeto)


def projeto_e_cruzeiro_do_sul(projeto: InstituicaoDB | None) -> bool:
    return "reencontro cruzeiro do sul" in _referencias_projeto(projeto)


def _referencias_projeto(projeto: InstituicaoDB | None) -> str:
    if not projeto:
        return ""
    return _normalizar_texto_busca(
        " ".join(
            filter(
                None,
                [
                    projeto.nome_fantasia,
                    projeto.relatorio_nome_exibicao,
                ],
            )
        )
    )


def projeto_e_jabaquara(projeto: InstituicaoDB | None) -> bool:
    return "reencontro jabaquara" in _referencias_projeto(projeto)


def projeto_e_cae_i_centro(projeto: InstituicaoDB | None) -> bool:
    return "cae i centro" in _referencias_projeto(projeto)


def projeto_e_cae_f_pauliceia(projeto: InstituicaoDB | None) -> bool:
    return "pauliceia" in _referencias_projeto(projeto)


def projeto_e_cae_f_rivoli(projeto: InstituicaoDB | None) -> bool:
    return "rivoli" in _referencias_projeto(projeto)


def projeto_e_cae_f_victory(projeto: InstituicaoDB | None) -> bool:
    return "victory" in _referencias_projeto(projeto)


def projeto_e_republica_recomecar(projeto: InstituicaoDB | None) -> bool:
    return "recomecar" in _referencias_projeto(projeto)


def projeto_usa_familias(projeto: InstituicaoDB | None) -> bool:
    """Reencontro Pari, Pauliceia, Rivoli, Victory, República Recomeçar e CTA Canindé."""
    return (
        projeto_e_reencontro_pari(projeto)
        or projeto_e_cae_f_pauliceia(projeto)
        or projeto_e_cae_f_rivoli(projeto)
        or projeto_e_cae_f_victory(projeto)
        or projeto_e_republica_recomecar(projeto)
        or projeto_e_cta_caninde(projeto)
    )


def projeto_rotina_so_refeicoes(projeto: InstituicaoDB | None) -> bool:
    """CAE I Centro, Pauliceia, Rivoli, Victory e República Recomeçar: presença por refeição, sem bip."""
    return (
        projeto_e_cae_i_centro(projeto)
        or projeto_e_cae_f_pauliceia(projeto)
        or projeto_e_cae_f_rivoli(projeto)
        or projeto_e_cae_f_victory(projeto)
        or projeto_e_republica_recomecar(projeto)
    )


def projeto_e_criar_e_tocar(projeto: InstituicaoDB | None) -> bool:
    texto = _referencias_projeto(projeto)
    return "criar" in texto and "tocar" in texto


def projeto_presenca_por_refeicao(projeto: InstituicaoDB | None) -> bool:
    """Presença do dia vem da refeição registrada, sem entrada e saída."""
    return projeto_rotina_so_refeicoes(projeto) or projeto_e_criar_e_tocar(projeto)


def projeto_e_cta_caninde(projeto: InstituicaoDB | None) -> bool:
    return "caninde" in _referencias_projeto(projeto)


def projeto_lavanderia_sem_secagem(projeto: InstituicaoDB | None) -> bool:
    return projeto_e_cta_caninde(projeto)


def projeto_usa_agenda_lavanderia(projeto: InstituicaoDB | None) -> bool:
    """Reencontro (lavar + secar) e CTA Canindé (só lavagem)."""
    return projeto_e_reencontro_pari(projeto) or projeto_e_cta_caninde(projeto)


def projeto_sem_fluxo_portaria(projeto: InstituicaoDB | None) -> bool:
    """Pari, Anhangabaú, Cruzeiro, Centro, Pauliceia, Rivoli, Victory, República Recomeçar e CRIAR & TOCAR não bipam. O Jabaquara bipa."""
    if projeto_rotina_so_refeicoes(projeto) or projeto_e_criar_e_tocar(projeto):
        return True
    return projeto_e_reencontro_pari(projeto) and not projeto_e_jabaquara(projeto)


def projeto_e_reencontro_pari(projeto: InstituicaoDB | None) -> bool:
    texto = _referencias_projeto(projeto)
    return any(marcador in texto for marcador in _MARCADORES_REENCONTRO_PARI)


def projeto_descontinuado(projeto: InstituicaoDB | None) -> bool:
    """CTA Liberdade e CAE F Down Town saem da lista. O cadastro permanece no banco."""
    texto = _referencias_projeto(projeto)
    if "cta" in texto and "liberdade" in texto:
        return True
    return "down town" in texto or "downtown" in texto
