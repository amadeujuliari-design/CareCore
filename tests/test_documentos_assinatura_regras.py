from email_utils import ResultadoEnvioEmail
from security import caminho_api_permitido_para_adm_compras
from documentos_assinatura_aviso import (
    EMAIL_FINANCEIRO_SEDE,
    avisar_documento_enviado,
    encaminhar_documento_financeiro,
)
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


def test_pdf_do_envio_vai_anexo_para_o_financeiro(monkeypatch):
    capturado = {}

    def falso(**kwargs):
        capturado.update(kwargs)
        return ResultadoEnvioEmail(True)

    monkeypatch.setattr("documentos_assinatura_aviso.enviar_email_graph_com_anexo", falso)
    resultado = encaminhar_documento_financeiro(
        projeto="CEI MONTE AZUL",
        titulo="Anexo III",
        nome_arquivo="anexo-iii.pdf",
        conteudo=b"%PDF-original",
        assinado=False,
    )
    assert resultado.enviado is True
    assert capturado["para"] == EMAIL_FINANCEIRO_SEDE
    assert capturado["anexo_nome"] == "anexo-iii.pdf"
    assert capturado["anexo_bytes"] == b"%PDF-original"
    assert capturado["incluir_copia_padrao"] is False
    assert "enviou um documento" in capturado["corpo"]
    assert "Anexo III" in capturado["corpo"]


def test_pdf_assinado_vai_anexo_para_o_financeiro(monkeypatch):
    capturado = {}

    def falso(**kwargs):
        capturado.update(kwargs)
        return ResultadoEnvioEmail(True)

    monkeypatch.setattr("documentos_assinatura_aviso.enviar_email_graph_com_anexo", falso)
    resultado = encaminhar_documento_financeiro(
        projeto="Casa Porto Seguro",
        titulo="Anexo V",
        nome_arquivo="pasta/anexo-v.pdf",
        conteudo=b"%PDF-assinado",
        assinado=True,
    )
    assert resultado.enviado is True
    assert capturado["para"] == EMAIL_FINANCEIRO_SEDE
    assert capturado["anexo_nome"] == "anexo-v.pdf"
    assert capturado["anexo_bytes"] == b"%PDF-assinado"
    assert "foi assinado" in capturado["corpo"]
    assert "documento assinado" in capturado["assunto"]


def test_ciencia_do_pdf_assinado_e_por_pessoa():
    import asyncio

    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from models import Base, DocumentoAssinaturaDB
    from routers.documentos_assinatura import (
        _consulta_assinados_sem_ciencia,
        marcar_ciencia_documento,
    )

    async def caso():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        fabrica = async_sessionmaker(engine, expire_on_commit=False)
        async with fabrica() as db:
            doc = DocumentoAssinaturaDB(
                id="doc-1",
                organizacao_id="org-1",
                instituicao_id="inst-1",
                titulo="Anexo III",
                status="assinado",
                nome_arquivo="anexo.pdf",
                caminho_arquivo="original",
                nome_arquivo_assinado="anexo-assinado.pdf",
                caminho_arquivo_assinado="assinado",
            )
            outro = DocumentoAssinaturaDB(
                id="doc-2",
                organizacao_id="org-1",
                instituicao_id="inst-1",
                titulo="Ainda aberto",
                status="pendente",
                nome_arquivo="aberto.pdf",
                caminho_arquivo="aberto",
            )
            db.add(doc)
            db.add(outro)
            await db.commit()

            async def contar(usuario_id):
                return int((await db.execute(
                    _consulta_assinados_sem_ciencia("org-1", "inst-1", usuario_id)
                )).scalar_one() or 0)

            assert await contar("gestor") == 1
            assert await marcar_ciencia_documento(db, doc, "gestor") is True
            await db.commit()
            assert await contar("gestor") == 0
            assert await contar("tecnico") == 1
            assert await marcar_ciencia_documento(db, doc, "gestor") is False
            assert await marcar_ciencia_documento(db, outro, "tecnico") is False
            assert await contar("tecnico") == 1
        await engine.dispose()

    asyncio.run(caso())


def test_global_comum_nao_acessa():
    u = {
        "perfil_acesso": "Global",
        "is_global": True,
        "email": "outro@aeb-brasil.org.br",
    }
    assert usuario_eh_noemi_docs(u) is False
    assert usuario_pode_acessar_modulo_docs(u) is False
