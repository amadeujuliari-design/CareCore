from datetime import datetime
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from routers.rotina_operacional import (
    STATUS_BAIXA_ADMIN_LAVANDERIA,
    aplicar_baixa_administrativa_lavanderia,
)
from schemas import LavanderiaBaixaAdministrativaLote


def _registro(**kwargs):
    dados = {
        "status": "Em lavanderia",
        "quantidade_retirada": 1,
        "usuario_retirada_id": None,
        "retirado_em": None,
        "observacao_retirada": "saiu 1 peça",
    }
    dados.update(kwargs)
    return SimpleNamespace(**dados)


def test_baixa_administrativa_encerra_sem_alterar_quantidade():
    registro = _registro()
    agora = datetime(2026, 12, 18, 14, 40)
    aplicar_baixa_administrativa_lavanderia(
        registro,
        usuario_id="user-1",
        motivo="Convivente inativado e não retirou as peças.",
        agora=agora,
    )
    assert registro.status == STATUS_BAIXA_ADMIN_LAVANDERIA
    assert registro.quantidade_retirada == 1
    assert registro.usuario_retirada_id == "user-1"
    assert registro.retirado_em == agora
    assert "Baixa administrativa: Convivente inativado" in registro.observacao_retirada
    assert "saiu 1 peça" in registro.observacao_retirada


def test_baixa_administrativa_exige_pendencia_e_motivo():
    with pytest.raises(HTTPException) as fechado:
        aplicar_baixa_administrativa_lavanderia(
            _registro(status="Retirado"),
            usuario_id="user-1",
            motivo="Já encerrado",
            agora=datetime(2026, 12, 18, 14, 40),
        )
    assert fechado.value.status_code == 400

    with pytest.raises(HTTPException) as sem_motivo:
        aplicar_baixa_administrativa_lavanderia(
            _registro(),
            usuario_id="user-1",
            motivo="   ",
            agora=datetime(2026, 12, 18, 14, 40),
        )
    assert sem_motivo.value.status_code == 400


def test_lote_remove_duplicados_e_exige_motivo():
    payload = LavanderiaBaixaAdministrativaLote(
        registro_ids=["a", "a", "b"],
        motivo="  Saída do projeto  ",
    )
    assert payload.registro_ids == ["a", "b"]
    assert payload.motivo == "Saída do projeto"

    with pytest.raises(ValidationError):
        LavanderiaBaixaAdministrativaLote(registro_ids=[], motivo="Motivo")

    with pytest.raises(ValidationError):
        LavanderiaBaixaAdministrativaLote(registro_ids=["a"], motivo="  ")
