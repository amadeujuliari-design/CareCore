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


def test_global_comum_nao_acessa():
    u = {
        "perfil_acesso": "Global",
        "is_global": True,
        "email": "outro@aeb-brasil.org.br",
    }
    assert usuario_eh_noemi_docs(u) is False
    assert usuario_pode_acessar_modulo_docs(u) is False
