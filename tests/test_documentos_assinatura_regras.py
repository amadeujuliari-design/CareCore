from email_utils import ResultadoEnvioEmail
from security import caminho_api_permitido_para_adm_compras
from documentos_assinatura_aviso import avisar_documento_enviado
from documentos_assinatura_regras import (
    usuario_eh_infraestrutura_docs,
    usuario_eh_noemi_docs,
    usuario_pode_acessar_modulo_docs,
    usuario_pode_enviar_docs_projeto,
    usuario_ve_fila_sede_docs,
)


def test_projeto_gestor_tecnico_administrativo_enviam():
    for perfil in ("Gestor", "Técnico", "Administrativo"):
        u = {"perfil_acesso": perfil, "email": "x@carecore.com"}
        assert usuario_pode_enviar_docs_projeto(u) is True
        assert usuario_pode_acessar_modulo_docs(u) is True
        assert usuario_ve_fila_sede_docs(u) is False


def test_infraestrutura_ve_fila_sede():
    u = {
        "perfil_acesso": "ADM Global Compras Infraestrutura",
        "email": "infra@aeb-brasil.org.br",
    }
    assert usuario_eh_infraestrutura_docs(u) is True
    assert usuario_ve_fila_sede_docs(u) is True
    assert usuario_pode_enviar_docs_projeto(u) is False


def test_noemi_assina_e_ve_fila():
    u = {
        "perfil_acesso": "Global",
        "is_global": True,
        "email": "noemi@aeb-brasil.org.br",
    }
    assert usuario_eh_noemi_docs(u) is True
    assert usuario_ve_fila_sede_docs(u) is True


def test_infra_passa_no_middleware_de_compras():
    assert caminho_api_permitido_para_adm_compras("/api/documentos-assinatura") is True
    assert caminho_api_permitido_para_adm_compras("/api/documentos-assinatura/resumo") is True
    assert caminho_api_permitido_para_adm_compras("/api/conviventes") is False


def test_aviso_email_vai_para_infra_e_noemi(monkeypatch):
    capturado = {}

    def falso(**kwargs):
        capturado.update(kwargs)
        return ResultadoEnvioEmail(True)

    monkeypatch.setattr("documentos_assinatura_aviso.enviar_email_graph", falso)
    resultado = avisar_documento_enviado(
        projeto="CEI MONTE AZUL",
        titulo="Anexo III",
        precisa_rubrica=False,
    )
    assert resultado.enviado is True
    assert capturado["para"] == "infraestrutura@aeb-brasil.org.br"
    assert "noemi@aeb-brasil.org.br" in capturado["cc"]
    assert "CEI MONTE AZUL" in capturado["corpo"]
    assert "Anexo III" in capturado["corpo"]
    assert "Não." in capturado["corpo"]


def test_global_comum_nao_acessa():
    u = {
        "perfil_acesso": "Global",
        "is_global": True,
        "email": "outro@aeb-brasil.org.br",
    }
    assert usuario_eh_noemi_docs(u) is False
    assert usuario_pode_acessar_modulo_docs(u) is False
