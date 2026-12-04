"""Emergência: pagamento pelo pedido vs pela nota fiscal."""

from __future__ import annotations

import asyncio
from datetime import datetime
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from compras_pedido_fluxo import (
    confirmar_nf_enviada_pagamento,
    registrar_impressao_nf_e_opcional_encerrar,
)
from compras_regras import (
    CLASSE_DOC_DOCUMENTO_PAGAMENTO,
    EMERGENCIA_FORMAS_PAGAMENTO,
    EMERGENCIA_PAGAMENTO_NOTA_FISCAL,
    EMERGENCIA_PAGAMENTO_PEDIDO,
    PERFIL_ADM_COMPRAS_INFRAESTRUTURA,
    STATUS_AGUARDANDO_EXTRATO,
    STATUS_AGUARDANDO_NF,
    STATUS_AGUARDANDO_PAGAMENTO,
    emergencia_pagamento_pela_nf,
    emergencia_pagamento_pelo_pedido,
    normalizar_emergencia_forma_pagamento,
)


def _pedido(**kwargs):
    base = dict(
        id="p-em",
        tipo="emergencia",
        destino_compras="infraestrutura",
        status=STATUS_AGUARDANDO_PAGAMENTO,
        emergencia_forma_pagamento=EMERGENCIA_PAGAMENTO_NOTA_FISCAL,
        pagamento_qtd_parcelas=None,
        recebido_em=None,
        a_pagar_lida_em=datetime(2026, 12, 4, 8, 0, 0),
        nf_para_pagamento_em=None,
        nf_para_pagamento_por_id=None,
        nf_impressa_em=None,
        nf_impressa_por_id=None,
        atualizado_em=datetime(2026, 12, 4, 8, 0, 0),
    )
    base.update(kwargs)
    return SimpleNamespace(**base)


def _infra():
    return {"perfil_acesso": PERFIL_ADM_COMPRAS_INFRAESTRUTURA, "id": "inf-1"}


class _Db:
    def __init__(self):
        self.added = []

    def add(self, obj):
        self.added.append(obj)


def test_normalizar_forma_pagamento_legado_e_valores():
    assert normalizar_emergencia_forma_pagamento(None) == EMERGENCIA_PAGAMENTO_NOTA_FISCAL
    assert normalizar_emergencia_forma_pagamento("") == EMERGENCIA_PAGAMENTO_NOTA_FISCAL
    assert normalizar_emergencia_forma_pagamento("PEDIDO") == EMERGENCIA_PAGAMENTO_PEDIDO
    assert normalizar_emergencia_forma_pagamento("nota_fiscal") == EMERGENCIA_PAGAMENTO_NOTA_FISCAL
    assert set(EMERGENCIA_FORMAS_PAGAMENTO) == {
        EMERGENCIA_PAGAMENTO_PEDIDO,
        EMERGENCIA_PAGAMENTO_NOTA_FISCAL,
    }
    assert CLASSE_DOC_DOCUMENTO_PAGAMENTO == "documento_pagamento"


def test_helpers_pagamento_pedido_e_nf():
    ped_pedido = _pedido(emergencia_forma_pagamento=EMERGENCIA_PAGAMENTO_PEDIDO)
    ped_nf = _pedido(emergencia_forma_pagamento=EMERGENCIA_PAGAMENTO_NOTA_FISCAL)
    ped_legado = _pedido(emergencia_forma_pagamento=None)
    assert emergencia_pagamento_pelo_pedido(ped_pedido) is True
    assert emergencia_pagamento_pela_nf(ped_pedido) is False
    assert emergencia_pagamento_pelo_pedido(ped_nf) is False
    assert emergencia_pagamento_pela_nf(ped_legado) is True
    assert emergencia_pagamento_pelo_pedido(EMERGENCIA_PAGAMENTO_PEDIDO) is True
    assert emergencia_pagamento_pelo_pedido("servico") is False


def test_impressao_emergencia_pela_nf_vai_para_extrato(monkeypatch):
    import compras_pedido_fluxo as fluxo

    pedido = _pedido(emergencia_forma_pagamento=EMERGENCIA_PAGAMENTO_NOTA_FISCAL)

    async def _notas(_db, _pid):
        return [SimpleNamespace(tipo_nf="produto", anexo_id="nf1", assinada_em=datetime.now())]

    monkeypatch.setattr(fluxo, "_notas_pedido", _notas)
    db = _Db()

    async def caso():
        await registrar_impressao_nf_e_opcional_encerrar(db, _infra(), pedido)

    asyncio.run(caso())
    assert pedido.status == STATUS_AGUARDANDO_EXTRATO
    assert pedido.nf_impressa_em is not None
    assert pedido.nf_para_pagamento_em is not None
    assert any("conferir o extrato" in (item.texto or "") for item in db.added)


def test_impressao_emergencia_pelo_pedido_volta_aguardando_nf(monkeypatch):
    import compras_pedido_fluxo as fluxo

    pedido = _pedido(emergencia_forma_pagamento=EMERGENCIA_PAGAMENTO_PEDIDO)

    async def _notas(_db, _pid):
        return []

    monkeypatch.setattr(fluxo, "_notas_pedido", _notas)
    db = _Db()

    async def caso():
        await registrar_impressao_nf_e_opcional_encerrar(db, _infra(), pedido)

    asyncio.run(caso())
    assert pedido.status == STATUS_AGUARDANDO_NF
    assert pedido.nf_impressa_em is None
    assert pedido.a_pagar_lida_em is None
    assert any("pedido de compra" in (item.texto or "").lower() for item in db.added)
    assert any("notas pendentes" in (item.texto or "").lower() for item in db.added)


def test_confirmar_pagamento_pelo_pedido_volta_aguardando_nf():
    pedido = _pedido(emergencia_forma_pagamento=EMERGENCIA_PAGAMENTO_PEDIDO)
    db = _Db()

    async def caso():
        return await confirmar_nf_enviada_pagamento(db, _infra(), pedido)

    asyncio.run(caso())
    assert pedido.status == STATUS_AGUARDANDO_NF
    assert pedido.nf_para_pagamento_em is None
    assert any("pagamento pelo pedido" in (item.texto or "").lower() for item in db.added)


def test_confirmar_pagamento_pela_nf_vai_extrato():
    pedido = _pedido(emergencia_forma_pagamento=EMERGENCIA_PAGAMENTO_NOTA_FISCAL)
    db = _Db()

    async def caso():
        return await confirmar_nf_enviada_pagamento(db, _infra(), pedido)

    asyncio.run(caso())
    assert pedido.status == STATUS_AGUARDANDO_EXTRATO
    assert pedido.nf_para_pagamento_em is not None


def test_apos_nf_pagamento_pedido_envia_email_e_extrato(monkeypatch):
    import compras_pedido_fluxo as fluxo

    pedido = _pedido(
        status=STATUS_AGUARDANDO_NF,
        emergencia_forma_pagamento=EMERGENCIA_PAGAMENTO_PEDIDO,
    )
    db = _Db()
    chamado = {"email": 0}

    async def _email(_db, _usuario, _pedido, **_kw):
        chamado["email"] += 1
        return {"ok": True}

    monkeypatch.setattr(fluxo, "enviar_nfs_notas_pendentes", _email)

    async def caso():
        await fluxo._apos_nf_emergencia_pagamento_pedido(db, _infra(), pedido)

    asyncio.run(caso())
    assert chamado["email"] == 1
    assert pedido.status == STATUS_AGUARDANDO_EXTRATO
    assert any("notas pendentes" in (item.texto or "").lower() for item in db.added)


def test_apos_nf_pagamento_pedido_smtp_falha_ainda_libera_extrato(monkeypatch):
    import compras_pedido_fluxo as fluxo

    pedido = _pedido(
        status=STATUS_AGUARDANDO_NF,
        emergencia_forma_pagamento=EMERGENCIA_PAGAMENTO_PEDIDO,
    )
    db = _Db()

    async def _email(_db, _usuario, _pedido, **_kw):
        raise HTTPException(status_code=502, detail="SMTP indisponível")

    monkeypatch.setattr(fluxo, "enviar_nfs_notas_pendentes", _email)

    async def caso():
        await fluxo._apos_nf_emergencia_pagamento_pedido(db, _infra(), pedido)

    asyncio.run(caso())
    assert pedido.status == STATUS_AGUARDANDO_EXTRATO
    assert any("falhou" in (item.texto or "").lower() or "falha" in (item.texto or "").lower() for item in db.added)


def test_email_notas_pendentes_permite_emergencia_pelo_pedido():
    import compras_pedido_fluxo as fluxo

    ped_ok = _pedido(emergencia_forma_pagamento=EMERGENCIA_PAGAMENTO_PEDIDO, tipo="emergencia")
    ped_nf = _pedido(emergencia_forma_pagamento=EMERGENCIA_PAGAMENTO_NOTA_FISCAL, tipo="emergencia")
    ped_imo = _pedido(tipo="imobilizado", emergencia_forma_pagamento=None)
    assert fluxo._pedido_pode_email_notas_pendentes(ped_ok) is True
    assert fluxo._pedido_pode_email_notas_pendentes(ped_nf) is False
    assert fluxo._pedido_pode_email_notas_pendentes(ped_imo) is True


def test_enviar_nfs_notas_pendentes_recusa_emergencia_pela_nf(monkeypatch):
    import compras_pedido_fluxo as fluxo

    pedido = _pedido(emergencia_forma_pagamento=EMERGENCIA_PAGAMENTO_NOTA_FISCAL)
    db = _Db()

    async def caso():
        with pytest.raises(HTTPException) as exc:
            await fluxo.enviar_nfs_notas_pendentes(db, _infra(), pedido)
        assert exc.value.status_code == 400

    asyncio.run(caso())
