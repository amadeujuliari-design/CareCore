"""Servico do modulo Compras (janela, pedidos, cotacoes, recebimento, patrimonio)."""

from __future__ import annotations

import re
from datetime import date, datetime
from collections import defaultdict
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import and_, delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from compras_categoria_utils import (
    mensagem_nome_semelhante,
    nome_cadastro_exato,
    nomes_cadastro_semelhantes,
    resolver_nome_cadastro,
)
from compras_itens_consumo_utils import chave_item_consumo, embalagem_efetiva_pedido, limpar_item_consumo, sanitizar_unidade_medida
from compras_fornecedor_projetos_utils import montar_rotulo_projetos
from compras_fornecedor_contato_utils import (
    cep_fornecedor_valido,
    email_fornecedor_valido,
    sanitizar_campos_contato_fornecedor,
)
from compras_telefone_utils import formatar_telefone_compras, sanitizar_telefone_compras
from compras_patrimonio_utils import (
    normalizar_origem,
    normalizar_propriedade,
    normalizar_situacao,
    parse_data_aquisicao,
    reais_para_centavos,
    valor_atual_depreciado_centavos,
)
from compras_regras import (
    CATEGORIAS_PADRAO,
    ESCOPO_PROJETO,
    ESCOPO_SEDE,
    FONTES_PADRAO,
    MIN_COTACOES_RECOMENDADAS,
    PATRIMONIO_ORIGEM_COMPRA,
    PATRIMONIO_SITUACAO_BOM,
    SEGMENTO_CONSUMO,
    SEGMENTO_IMOBILIZADO,
    STATUS_AGUARDANDO_COTACAO,
    STATUS_AGUARDANDO_ESCOLHA,
    STATUS_AGUARDANDO_SEDE,
    STATUS_AGUARDANDO_UNIDADE,
    STATUS_APROVADO,
    STATUS_CANCELADO,
    STATUS_COTACAO_SEDE_COLETANDO,
    STATUS_EM_COTACAO,
    STATUS_ENVIADO,
    STATUS_RASCUNHO,
    STATUS_AGUARDANDO_NF,
    STATUS_AGUARDANDO_ASSINATURA_NF,
    STATUS_AGUARDANDO_PAGAMENTO,
    STATUS_OCULTOS_LISTA_SEDE,
    EMERGENCIA_FORMAS_PAGAMENTO,
    EMERGENCIA_PAGAMENTO_PEDIDO,
    normalizar_emergencia_forma_pagamento,
    emergencia_pagamento_pelo_pedido,
    STATUS_RECEBIDO,
    STATUS_IMPRIMIR_NF,
    STATUS_REPROVADO,
    STATUS_CONCLUIDOS_LISTA,
    STATUS_TERMINAIS_PEDIDO,
    TIPO_CONSUMO,
    TIPO_EMERGENCIA,
    TIPOS_COTACAO_PROJETO,
    TIPO_EVENTO_ITENS,
    TIPO_EVENTO_OBSERVACAO,
    TIPO_EVENTO_STATUS,
    TIPO_HORTIFRUTI,
    TIPO_IMOBILIZADO,
    TIPO_MANUTENCAO,
    TIPO_SERVICO,
    TIPOS_ANEXO_NO_BEM,
    TIPOS_PEDIDO,
    TIPOS_MANUTENCAO,
    URGENCIAS_PEDIDO,
    URGENCIA_NORMAL,
    chave_split_categoria_pedido,
    normalizar_tipo_arquivo_bem,
    tipo_arquivo_bem_de_anexo_pedido,
    competencia_de_data,
    dia_previsto_rascunho_consumo,
    competencia_mes_seguinte,
    data_operacional,
    dias_liberados_janela,
    data_referencia_economia,
    economia_centavos,
    pedido_no_periodo_economia,
    exige_tres_cotacoes,
    hortifruti_aguardando_envio_suprimentos,
    formatar_grupo_codigo,
    competencia_padrao_do_segmento,
    inferir_fator_embalagem,
    inferir_perecivel,
    inferir_segmento_por_nome_categoria,
    inferir_tipo_fonte,
    item_catalogo_compativel_com_pedido,
    janela_consumo_aberta,
    normalizar_competencia,
    normalizar_competencia_orcamento,
    normalizar_escopo_unidade,
    normalizar_segmento_catalogo,
    normalizar_tipo_fonte,
    pedido_escopo_sede,
    pedido_itens_podem_editar,
    consumo_escolha_libera_envio_suprimentos,
    pedido_pronto_para_aprovacao_unidade,
    pedido_projeto_escolhe_orcamento,
    quem_registrou_escolha_vigente,
    status_depois_de_escolher_cotacao,
    pedido_rascunho_pode_excluir,
    perfil_adm_compras_sede,
    periodo_semana_util_mes,
    pode_criar_rascunho_consumo,
    pode_enviar_consumo,
    resumo_alteracao_itens_pedido,
    rotulo_custo_fonte,
    rotulo_segmento_catalogo,
    rotulo_tipo_pedido,
    rotulo_unidade_relatorio,
    segmento_do_tipo_pedido,
    sequencia_grupo_codigo,
    status_janela,
    sugerir_janela_competencia,
    DESTINO_COMPRAS_INFRAESTRUTURA,
    DESTINO_COMPRAS_SUPRIMENTOS,
    pedido_segue_infraestrutura,
    pedido_na_fila_nf_pagamento,
    corrigir_acento_quebrado,
    texto_cadastro_caixa_alta,
    tipo_eh_cotacao_projeto,
    tipo_eh_emergencia,
    projeto_pode_trocar_orcamento,
    TIPO_ANEXO_ORCAMENTO_ASSINADO,
    sede_exige_aprovacao_previa_unidade,
    tipo_eh_cotacao_sede,
    tipo_exige_janela,
    tipo_pula_aprovacao_sede,
    unidade_medida_para_pedido,
    usuario_e_sede_compras,
    usuario_global_assina_orcamento,
    usuario_global_consulta_compras,
    usuario_pode_aprovar_sede,
    usuario_pode_aprovar_unidade,
    usuario_pode_cadastrar_mestre_compras,
    usuario_pode_pedir,
    usuario_sede_pode_ver_tipo,
    usuario_ve_modulo_compras,
    tipos_visiveis_adm_compras,
    validar_periodo_janela,
)
from compras_pedido_fluxo import (
    desativar_cotacao,
    encerrar_pedido,
    enviar_cotacao_projeto_para_sede,
    enviar_email_fornecedor,
    extras_serializacao_pedido,
    exigir_compra_liberada_infra,
    gerar_pedido_compra,
    ler_bytes_anexo,
    registrar_comunicacao_pedido,
    registrar_evento_pedido,
    registrar_nota_fiscal,
    reabrir_pedido,
    reprovar_pedido,
    resgatar_pedidos_nf_pronta_a_pagar,
    resgatar_patrimonios_imobilizado_pendentes,
    restaurar_orcamentos_originais_cotacao,
    unificar_orcamentos_vencedor,
    upload_anexo_pedido,
)
from models import (
    ComprasCategoriaDB,
    ComprasCotacaoDB,
    ComprasItemConsumoDB,
    ComprasFonteRecursoDB,
    ComprasFornecedorDB,
    ComprasFornecedorCategoriaDB,
    ComprasFornecedorProjetoDB,
    ComprasJanelaDB,
    ComprasJanelaLiberacaoDB,
    ComprasPatrimonioAnexoDB,
    ComprasPatrimonioDB,
    ComprasPedidoDB,
    ComprasPedidoAnexoDB,
    ComprasPedidoEventoDB,
    ComprasPedidoEventoRevisaoDB,
    ComprasPedidoItemDB,
    ComprasPedidoNotaFiscalDB,
    InstituicaoDB,
    OrganizacaoDB,
    get_uuid,
)
from time_operacional import agora_operacional_naive


def _perfil(usuario: dict) -> str:
    return (usuario.get("perfil_acesso") or "").strip()


def _org_id(usuario: dict) -> str:
    org = usuario.get("organizacao_id")
    if not org:
        raise HTTPException(status_code=400, detail="Usuário sem organização vinculada.")
    return org


def _uid(usuario: dict) -> str:
    return usuario.get("id") or usuario.get("sub") or usuario.get("usuario_id") or ""


async def org_compras_ativo(db: AsyncSession, organizacao_id: str) -> bool:
    org = (
        await db.execute(select(OrganizacaoDB).where(OrganizacaoDB.id == organizacao_id))
    ).scalar_one_or_none()
    if not org:
        return False
    return bool(getattr(org, "compras_ativo", False))


async def exigir_modulo(db: AsyncSession, usuario: dict, *, operacao: bool = True) -> None:
    org_id = usuario.get("organizacao_id")
    if not org_id and not usuario.get("is_manutencao"):
        raise HTTPException(status_code=400, detail="Usuário sem organização vinculada.")
    ativo = await org_compras_ativo(db, org_id) if org_id else False
    if usuario_global_consulta_compras(usuario):
        if not ativo:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Módulo Compras ainda não foi ativado nesta organização.",
            )
        return
    if not usuario_ve_modulo_compras(
        perfil=_perfil(usuario),
        compras_modulo_ativo=bool(usuario.get("compras_modulo_ativo")),
        is_manutencao=bool(usuario.get("is_manutencao")),
        org_compras_ativo=ativo,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sem permissão para o módulo Compras.",
        )
    if operacao and not ativo and not usuario.get("is_manutencao"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Módulo Compras ainda não foi ativado nesta organização. Use Ativar módulo Compras.",
        )


def _sede(usuario: dict) -> bool:
    from security import usuario_eh_manutencao

    if usuario_global_consulta_compras(usuario):
        return True
    return usuario_e_sede_compras(
        perfil=_perfil(usuario),
        is_manutencao=usuario_eh_manutencao(usuario),
    )


def _aplicar_cabecalho_cotacao_projeto(
    pedido: ComprasPedidoDB,
    payload: dict,
    *,
    obrigatorio: bool = False,
) -> None:
    """Aplica campos de bem/manutenção/serviço. Consumo ignora (não grava)."""
    if (
        not tipo_eh_cotacao_projeto(pedido.tipo)
        and pedido.tipo != TIPO_MANUTENCAO
        and not tipo_eh_emergencia(pedido.tipo)
    ):
        return

    if "titulo" in payload:
        pedido.titulo = texto_cadastro_caixa_alta(payload.get("titulo")) or None
    if "justificativa" in payload:
        pedido.justificativa = texto_cadastro_caixa_alta(payload.get("justificativa")) or None
    if "urgencia" in payload:
        urg = (payload.get("urgencia") or URGENCIA_NORMAL).strip().lower()
        if urg not in URGENCIAS_PEDIDO:
            raise HTTPException(status_code=400, detail="Urgência inválida.")
        pedido.urgencia = urg
    if "data_desejada" in payload:
        raw = payload.get("data_desejada")
        if raw:
            try:
                pedido.data_desejada = date.fromisoformat(str(raw)[:10])
            except ValueError as exc:
                raise HTTPException(status_code=400, detail="Data desejada inválida.") from exc
        else:
            pedido.data_desejada = None
    if "local_texto" in payload:
        pedido.local_texto = texto_cadastro_caixa_alta(payload.get("local_texto")) or None
    if "patrimonio_id" in payload:
        pedido.patrimonio_id = (payload.get("patrimonio_id") or "").strip() or None
    if "defeito" in payload:
        pedido.defeito = texto_cadastro_caixa_alta(payload.get("defeito")) or None
    if "tipo_manutencao" in payload:
        tm = (payload.get("tipo_manutencao") or "").strip().lower() or None
        if tm and tm not in TIPOS_MANUTENCAO:
            raise HTTPException(status_code=400, detail="Tipo de manutenção inválido.")
        pedido.tipo_manutencao = tm
    if "escopo_servico" in payload:
        pedido.escopo_servico = texto_cadastro_caixa_alta(payload.get("escopo_servico")) or None
    ve = payload.get("valor_estimado_centavos")
    if ve is not None and str(ve).strip() != "":
        pedido.valor_estimado_centavos = int(ve)
    elif payload.get("valor_estimado_reais") is not None:
        pedido.valor_estimado_centavos = int(round(float(payload["valor_estimado_reais"]) * 100))
    if "fonte_recurso_id" in payload:
        pedido.fonte_recurso_id = payload.get("fonte_recurso_id") or None
    if "observacao" in payload:
        pedido.observacao = (payload.get("observacao") or "").strip() or None

    if obrigatorio:
        if not (pedido.titulo or "").strip():
            raise HTTPException(status_code=400, detail="Informe o título / objeto do pedido.")
        if not (pedido.justificativa or "").strip():
            raise HTTPException(status_code=400, detail="Informe a justificativa.")
        if not pedido.data_desejada:
            raise HTTPException(status_code=400, detail="Informe a data desejada.")
        if pedido.tipo == TIPO_MANUTENCAO and not (pedido.defeito or "").strip():
            raise HTTPException(status_code=400, detail="Descreva o defeito ou sintoma.")
        if pedido.tipo == TIPO_SERVICO and not (pedido.escopo_servico or "").strip():
            raise HTTPException(status_code=400, detail="Descreva o escopo do serviço.")


def exigir_sede(usuario: dict) -> None:
    if not _sede(usuario):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Ação restrita à Sede (ADM Compras).",
        )


def exigir_cadastro_mestre_compras(usuario: dict) -> None:
    if usuario_pode_cadastrar_mestre_compras(
        perfil=_perfil(usuario),
        is_manutencao=bool(usuario.get("is_manutencao")),
        compras_modulo_ativo=bool(usuario.get("compras_modulo_ativo")),
    ):
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Cadastro de categorias/itens/fornecedores restrito à Sede ou ADM Pedidos.",
    )


async def _sanear_acentos_cadastro_compras(db: AsyncSession, organizacao_id: str) -> None:
    """Corrige acento quebrado e some com a cópia duplicada de fonte ou categoria."""
    fontes = list(
        (
            await db.execute(
                select(ComprasFonteRecursoDB).where(
                    ComprasFonteRecursoDB.organizacao_id == organizacao_id
                )
            )
        ).scalars().all()
    )
    categorias = list(
        (
            await db.execute(
                select(ComprasCategoriaDB).where(
                    ComprasCategoriaDB.organizacao_id == organizacao_id
                )
            )
        ).scalars().all()
    )
    mudou = False
    uso_fonte = {
        row[0]: int(row[1])
        for row in (
            await db.execute(
                select(ComprasPedidoDB.fonte_recurso_id, func.count())
                .where(
                    ComprasPedidoDB.organizacao_id == organizacao_id,
                    ComprasPedidoDB.fonte_recurso_id.is_not(None),
                )
                .group_by(ComprasPedidoDB.fonte_recurso_id)
            )
        ).all()
    }
    grupos_fonte: dict[str, list] = {}
    for row in fontes:
        nome = corrigir_acento_quebrado(row.nome) or row.nome
        grupos_fonte.setdefault((nome or "").strip().lower(), []).append(row)
    for grupo in grupos_fonte.values():
        if len(grupo) < 2:
            nome_certo = corrigir_acento_quebrado(grupo[0].nome) or grupo[0].nome
            if nome_certo and nome_certo != grupo[0].nome:
                grupo[0].nome = nome_certo
                mudou = True
            continue
        grupo.sort(key=lambda item: (-uso_fonte.get(item.id, 0), 0 if item.ativo else 1, item.id))
        keeper = grupo[0]
        for extra in grupo[1:]:
            await db.execute(
                ComprasPedidoDB.__table__.update()
                .where(ComprasPedidoDB.fonte_recurso_id == extra.id)
                .values(fonte_recurso_id=keeper.id)
            )
            await db.delete(extra)
            mudou = True
        await db.flush()
        nome_certo = corrigir_acento_quebrado(keeper.nome) or keeper.nome
        if nome_certo and nome_certo != keeper.nome:
            keeper.nome = nome_certo
            mudou = True

    refs_categoria = (
        (ComprasItemConsumoDB, "categoria_id"),
        (ComprasFornecedorDB, "categoria_id"),
        (ComprasFornecedorCategoriaDB, "categoria_id"),
        (ComprasPedidoItemDB, "categoria_id"),
        (ComprasPatrimonioDB, "categoria_id"),
    )
    grupos_cat: dict[str, list] = {}
    for row in categorias:
        nome = corrigir_acento_quebrado(row.nome) or row.nome
        grupos_cat.setdefault((nome or "").strip().lower(), []).append(row)
    for grupo in grupos_cat.values():
        if len(grupo) < 2:
            nome_certo = corrigir_acento_quebrado(grupo[0].nome) or grupo[0].nome
            if nome_certo and nome_certo != grupo[0].nome:
                grupo[0].nome = nome_certo
                mudou = True
            continue
        grupo.sort(key=lambda item: (0 if item.ativo else 1, item.id))
        keeper = grupo[0]
        for extra in grupo[1:]:
            for modelo, coluna in refs_categoria:
                campo = getattr(modelo, coluna)
                if modelo is ComprasFornecedorCategoriaDB:
                    ja_ligados = {
                        row[0]
                        for row in (
                            await db.execute(
                                select(ComprasFornecedorCategoriaDB.fornecedor_id).where(
                                    ComprasFornecedorCategoriaDB.categoria_id == keeper.id
                                )
                            )
                        ).all()
                    }
                    ligacoes = (
                        await db.execute(
                            select(ComprasFornecedorCategoriaDB).where(
                                ComprasFornecedorCategoriaDB.categoria_id == extra.id
                            )
                        )
                    ).scalars().all()
                    for ligacao in ligacoes:
                        if ligacao.fornecedor_id in ja_ligados:
                            await db.delete(ligacao)
                        else:
                            ligacao.categoria_id = keeper.id
                    continue
                await db.execute(
                    modelo.__table__.update().where(campo == extra.id).values(**{coluna: keeper.id})
                )
            await db.execute(
                ComprasPedidoDB.__table__.update()
                .where(ComprasPedidoDB.categoria_split_id == extra.id)
                .values(categoria_split_id=keeper.id)
            )
            await db.delete(extra)
            mudou = True
        await db.flush()
        nome_certo = corrigir_acento_quebrado(keeper.nome) or keeper.nome
        if nome_certo and nome_certo != keeper.nome:
            keeper.nome = nome_certo
            mudou = True
    await db.flush()
    if mudou:
        await db.commit()


async def garantir_cadastros_padrao(db: AsyncSession, organizacao_id: str) -> None:
    """Sanea acentos e só semeia padrão na 1ª vez (org sem categorias/fontes).

    Rodar o seed a cada request recriava nomes padrão após a Sede renomear ou excluir
    (ex.: «Cama e banho» → outro nome e a lista voltava a ter as duas).
    """
    await _sanear_acentos_cadastro_compras(db, organizacao_id)

    qtd_cat = int(
        (
            await db.execute(
                select(func.count())
                .select_from(ComprasCategoriaDB)
                .where(ComprasCategoriaDB.organizacao_id == organizacao_id)
            )
        ).scalar_one()
        or 0
    )
    if qtd_cat == 0:
        for nome in CATEGORIAS_PADRAO:
            db.add(
                ComprasCategoriaDB(
                    organizacao_id=organizacao_id,
                    nome=nome,
                    segmento=inferir_segmento_por_nome_categoria(nome),
                    ativo=True,
                )
            )

    qtd_fonte = int(
        (
            await db.execute(
                select(func.count())
                .select_from(ComprasFonteRecursoDB)
                .where(ComprasFonteRecursoDB.organizacao_id == organizacao_id)
            )
        ).scalar_one()
        or 0
    )
    if qtd_fonte == 0:
        for nome in FONTES_PADRAO:
            db.add(
                ComprasFonteRecursoDB(
                    organizacao_id=organizacao_id,
                    nome=nome,
                    tipo=inferir_tipo_fonte(nome),
                    ativo=True,
                )
            )


def _iso(valor: Optional[datetime | date]) -> Optional[str]:
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor.isoformat(sep=" ", timespec="minutes")
    return valor.isoformat()


async def _nomes_instituicao(db: AsyncSession, ids: list[str]) -> dict[str, str]:
    limpos = [item for item in ids if item]
    if not limpos:
        return {}
    rows = (
        await db.execute(
            select(InstituicaoDB.id, InstituicaoDB.nome_fantasia).where(InstituicaoDB.id.in_(limpos))
        )
    ).all()
    return {row[0]: row[1] for row in rows}


async def _nome_organizacao(db: AsyncSession, organizacao_id: str) -> Optional[str]:
    row = (
        await db.execute(
            select(OrganizacaoDB.nome).where(OrganizacaoDB.id == organizacao_id)
        )
    ).scalar_one_or_none()
    return row


def _pedido_escopo_sede(pedido: ComprasPedidoDB) -> bool:
    return pedido_escopo_sede(getattr(pedido, "escopo_unidade", ESCOPO_PROJETO))


async def _rotulo_unidade_pedido(db: AsyncSession, pedido: ComprasPedidoDB) -> str:
    inst_nome = None
    if pedido.instituicao_id:
        nomes = await _nomes_instituicao(db, [pedido.instituicao_id])
        inst_nome = nomes.get(pedido.instituicao_id)
    org_nome = await _nome_organizacao(db, pedido.organizacao_id)
    return rotulo_unidade_relatorio(
        escopo_unidade=getattr(pedido, "escopo_unidade", ESCOPO_PROJETO),
        instituicao_nome=inst_nome,
        organizacao_nome=org_nome,
    )


async def serializar_pedido(
    db: AsyncSession,
    pedido: ComprasPedidoDB,
    *,
    incluir_detalhe: bool = False,
    usuario: Optional[dict] = None,
) -> dict:
    instituicao_nome = await _rotulo_unidade_pedido(db, pedido)
    email_adm_compras = None
    if pedido.instituicao_id:
        email_adm_compras = (
            await db.execute(
                select(InstituicaoDB.email_adm_compras).where(
                    InstituicaoDB.id == pedido.instituicao_id
                )
            )
        ).scalar_one_or_none()
        email_adm_compras = (email_adm_compras or "").strip() or None
    payload = {
        "id": pedido.id,
        "organizacao_id": pedido.organizacao_id,
        "instituicao_id": pedido.instituicao_id,
        "escopo_unidade": getattr(pedido, "escopo_unidade", ESCOPO_PROJETO) or ESCOPO_PROJETO,
        "instituicao_nome": instituicao_nome,
        "email_adm_compras": email_adm_compras,
        "tipo": pedido.tipo,
        "tipo_rotulo": rotulo_tipo_pedido(pedido.tipo),
        "cotacao_projeto": pedido_segue_infraestrutura(
            pedido.tipo,
            getattr(pedido, "destino_compras", None),
        ) or tipo_eh_cotacao_projeto(pedido.tipo),
        "cotacao_sede": tipo_eh_cotacao_sede(pedido.tipo),
        "pula_aprovacao_sede": tipo_pula_aprovacao_sede(pedido.tipo),
        "competencia": pedido.competencia,
        "status": pedido.status,
        "fonte_recurso_id": pedido.fonte_recurso_id,
        "fonte_recurso_nome": None,
        "fonte_recurso_tipo": None,
        "fonte_custo_rotulo": None,
        "observacao": pedido.observacao,
        "info_pedido": getattr(pedido, "info_pedido", None),
        "fornecedor_pedido_nome": getattr(pedido, "fornecedor_pedido_nome", None),
        "fornecedor_pedido_info": getattr(pedido, "fornecedor_pedido_info", None),
        "destino_compras": getattr(pedido, "destino_compras", None),
        "emergencia_forma_pagamento": (
            normalizar_emergencia_forma_pagamento(
                getattr(pedido, "emergencia_forma_pagamento", None)
            )
            if tipo_eh_emergencia(pedido.tipo)
            else None
        ),
        "emergencia_pagamento_pelo_pedido": (
            tipo_eh_emergencia(pedido.tipo) and emergencia_pagamento_pelo_pedido(pedido)
        ),
        "segue_infraestrutura": pedido_segue_infraestrutura(
            pedido.tipo,
            getattr(pedido, "destino_compras", None),
        ),
        "titulo": getattr(pedido, "titulo", None),
        "justificativa": getattr(pedido, "justificativa", None),
        "urgencia": getattr(pedido, "urgencia", None) or URGENCIA_NORMAL,
        "data_desejada": pedido.data_desejada.isoformat() if getattr(pedido, "data_desejada", None) else None,
        "local_texto": getattr(pedido, "local_texto", None),
        "patrimonio_id": getattr(pedido, "patrimonio_id", None),
        "defeito": getattr(pedido, "defeito", None),
        "tipo_manutencao": getattr(pedido, "tipo_manutencao", None),
        "escopo_servico": getattr(pedido, "escopo_servico", None),
        "valor_estimado_centavos": getattr(pedido, "valor_estimado_centavos", None),
        "data_envio_prevista": pedido.data_envio_prevista.isoformat() if getattr(pedido, "data_envio_prevista", None) else None,
        "envio_automatico": bool(getattr(pedido, "envio_automatico", False)),
        "submetido_em": _iso(getattr(pedido, "submetido_em", None)),
        "aprovado_unidade_em": _iso(pedido.aprovado_unidade_em),
        "aprovado_sede_em": _iso(pedido.aprovado_sede_em),
        "enviado_em": _iso(pedido.enviado_em),
        "recebido_em": _iso(pedido.recebido_em),
        "suprimentos_lida_em": _iso(getattr(pedido, "suprimentos_lida_em", None)),
        "suprimentos_lida": bool(getattr(pedido, "suprimentos_lida_em", None)),
        "nf_impressa_em": _iso(getattr(pedido, "nf_impressa_em", None)),
        "nf_impressa": bool(getattr(pedido, "nf_impressa_em", None)),
        # Heurística de lista; no detalhe o front usa também parcelas/boleto.
        "aguardando_nf_apos_boleto_pago": (
            (pedido.status or "") == "enviado_fornecedor"
            and bool(getattr(pedido, "nf_impressa_em", None))
            and int(getattr(pedido, "pagamento_qtd_parcelas", 0) or 0) <= 1
        ),
        "aguardando_proxima_parcela": (
            (pedido.status or "") == "enviado_fornecedor"
            and bool(getattr(pedido, "nf_impressa_em", None))
            and int(getattr(pedido, "pagamento_qtd_parcelas", 0) or 0) > 1
        ),
        "a_pagar_lida_em": _iso(getattr(pedido, "a_pagar_lida_em", None)),
        "a_pagar_lida": bool(getattr(pedido, "a_pagar_lida_em", None)),
        "infraestrutura_ok_final_em": _iso(getattr(pedido, "infraestrutura_ok_final_em", None)),
        "infraestrutura_ok_final": bool(getattr(pedido, "infraestrutura_ok_final_em", None)),
        "nf_para_pagamento_em": _iso(getattr(pedido, "nf_para_pagamento_em", None)),
        "na_fila_concluidos_infra": False,
        "na_fila_nf_pagamento": pedido_na_fila_nf_pagamento(
            pedido.tipo, pedido.status, getattr(pedido, "destino_compras", None)
        ),
        "na_fila_a_pagar": (pedido.status or "") == "aguardando_pagamento",
        "pula_orcamento": tipo_eh_emergencia(pedido.tipo),
        "recebimento_observacao": pedido.recebimento_observacao,
        "recebimento_divergencia": bool(pedido.recebimento_divergencia),
        "pedido_origem_id": getattr(pedido, "pedido_origem_id", None),
        "grupo_split_id": getattr(pedido, "grupo_split_id", None),
        "grupo_codigo": getattr(pedido, "grupo_codigo", None),
        "categoria_split_id": getattr(pedido, "categoria_split_id", None),
        "categoria_split_nome": getattr(pedido, "categoria_split_nome", None),
        "criado_em": _iso(pedido.criado_em),
        "atualizado_em": _iso(pedido.atualizado_em),
    }
    if pedido.fonte_recurso_id:
        fonte = (
            await db.execute(
                select(ComprasFonteRecursoDB).where(ComprasFonteRecursoDB.id == pedido.fonte_recurso_id)
            )
        ).scalar_one_or_none()
        if fonte:
            payload["fonte_recurso_nome"] = fonte.nome
            payload["fonte_recurso_tipo"] = fonte.tipo
            payload["fonte_custo_rotulo"] = rotulo_custo_fonte(fonte.tipo, fonte.nome)
    qtd_orc = (
        await db.execute(
            select(func.count())
            .select_from(ComprasCotacaoDB)
            .where(
                ComprasCotacaoDB.pedido_id == pedido.id,
                ComprasCotacaoDB.ativa.is_(True),
            )
        )
    ).scalar_one()
    payload["qtd_orcamentos"] = int(qtd_orc or 0)
    from compras_pedido_fluxo import contar_orcamentos_com_anexo

    payload["orcamentos_com_anexo"] = await contar_orcamentos_com_anexo(db, pedido.id)
    payload["min_orcamentos_recomendados"] = MIN_COTACOES_RECOMENDADAS
    if not incluir_detalhe:
        return payload

    itens = (
        await db.execute(
            select(ComprasPedidoItemDB)
            .where(ComprasPedidoItemDB.pedido_id == pedido.id)
            .order_by(ComprasPedidoItemDB.descricao.asc())
        )
    ).scalars().all()
    ids_catalogo = [getattr(item, "catalogo_item_id", None) for item in itens]
    ids_catalogo = [item_id for item_id in ids_catalogo if item_id]
    catalogo_campos: dict[str, dict] = {}
    if ids_catalogo:
        catalogo_campos = {
            row[0]: {"embalagem": row[1], "marca": row[2], "fator_embalagem": row[3]}
            for row in (
                await db.execute(
                    select(
                        ComprasItemConsumoDB.id,
                        ComprasItemConsumoDB.embalagem,
                        ComprasItemConsumoDB.marca_preferencial,
                        ComprasItemConsumoDB.fator_embalagem,
                    ).where(ComprasItemConsumoDB.id.in_(ids_catalogo))
                )
            ).all()
        }
    cotacoes = (
        await db.execute(
            select(ComprasCotacaoDB)
            .where(ComprasCotacaoDB.pedido_id == pedido.id)
            .order_by(ComprasCotacaoDB.valor_centavos.asc())
        )
    ).scalars().all()
    payload["itens"] = []
    for item in itens:
        cat = catalogo_campos.get(getattr(item, "catalogo_item_id", None) or "") or {}
        embalagem = embalagem_efetiva_pedido(
            getattr(item, "embalagem", None),
            cat.get("embalagem"),
        )
        payload["itens"].append(
            {
                "id": item.id,
                "categoria_id": item.categoria_id,
                "descricao": item.descricao,
                "quantidade": item.quantidade,
                "unidade_medida": unidade_medida_para_pedido(
                    item.unidade_medida,
                    fator_embalagem=cat.get("fator_embalagem"),
                    embalagem=embalagem,
                ),
                "embalagem": embalagem,
                "embalagem_cadastro": cat.get("embalagem") or None,
                "marca_preferencial": embalagem_efetiva_pedido(
                    item.marca_preferencial,
                    cat.get("marca"),
                ),
                "marca_cadastro": cat.get("marca") or None,
                "observacao": item.observacao,
                "catalogo_item_id": getattr(item, "catalogo_item_id", None),
                "quantidade_recebida": item.quantidade_recebida,
                "validade_lote": _iso(item.validade_lote),
            }
        )
    payload["cotacoes"] = [
        {
            "id": cotacao.id,
            "fornecedor_id": cotacao.fornecedor_id,
            "fornecedor_nome": cotacao.fornecedor_nome,
            "fornecedor_contato": getattr(cotacao, "fornecedor_contato", None),
            "valor_centavos": cotacao.valor_centavos,
            "escolhida": bool(cotacao.escolhida),
            "ativa": bool(getattr(cotacao, "ativa", True)),
            "observacao": cotacao.observacao,
            "criado_em": _iso(cotacao.criado_em),
        }
        for cotacao in cotacoes
        if getattr(cotacao, "ativa", True)
    ]
    escolhida = next((c for c in cotacoes if c.escolhida and getattr(c, "ativa", True)), None)
    payload["economia"] = economia_centavos(
        [c.valor_centavos for c in cotacoes if getattr(c, "ativa", True)],
        escolhida.valor_centavos if escolhida else None,
    )
    payload.update(await extras_serializacao_pedido(db, pedido))
    pode_itens = bool(payload.get("pode_editar_itens"))
    # Projeto: fora da janela não edita itens (exceto rascunho). Sede pode editar mesmo fora.
    if (
        pode_itens
        and pedido.tipo == TIPO_CONSUMO
        and pedido.status != STATUS_RASCUNHO
        and not (usuario and _sede(usuario))
        and not await _janela_aberta_para_pedido(db, pedido)
    ):
        pode_itens = False
    payload["pode_editar_itens"] = pode_itens
    # Sede: pode trocar orçamentos até aprovação; após envio ao fornecedor, trava.
    # Projeto (bem/serviço/infra): também troca enquanto a Sede não assinou.
    statuses_sede_ok = {
        STATUS_RASCUNHO,
        STATUS_AGUARDANDO_COTACAO,
        STATUS_EM_COTACAO,
        STATUS_AGUARDANDO_ESCOLHA,
        STATUS_AGUARDANDO_UNIDADE,
        STATUS_AGUARDANDO_SEDE,
        STATUS_APROVADO,
    }
    pode_substituir = bool(usuario and _sede(usuario) and pedido.status in statuses_sede_ok)
    tem_orcamento_assinado = any(
        (a.get("tipo") if isinstance(a, dict) else None) == TIPO_ANEXO_ORCAMENTO_ASSINADO
        for a in (payload.get("anexos") or [])
    )
    if not pode_substituir and usuario and projeto_pode_trocar_orcamento(
        pedido.tipo,
        getattr(pedido, "destino_compras", None),
        pedido.status,
        tem_orcamento_assinado=tem_orcamento_assinado,
    ):
        pode_substituir = True
    payload["pode_substituir_orcamento"] = pode_substituir
    if usuario and usuario_global_consulta_compras(usuario):
        payload["pode_editar_itens"] = False
        payload["pode_substituir_orcamento"] = False
        payload["pode_excluir"] = False
        payload["pode_reabrir"] = False
        payload["pode_reabrir_aprovado"] = False
        payload["pode_reabrir_processo_fase"] = False
    elif usuario and payload.get("pode_reabrir_processo_fase"):
        perfil = str(usuario.get("perfil_acesso") or usuario.get("perfil") or "")
        if not usuario_e_sede_compras(
            perfil=perfil,
            is_manutencao=bool(usuario.get("is_manutencao")),
        ):
            payload["pode_reabrir_processo_fase"] = False
    return payload


async def listar_unidades(db: AsyncSession, organizacao_id: str) -> list[dict]:
    rows = (
        await db.execute(
            select(InstituicaoDB)
            .where(InstituicaoDB.organizacao_id == organizacao_id)
            .order_by(InstituicaoDB.nome_fantasia.asc())
        )
    ).scalars().all()
    return [
        {
            "id": inst.id,
            "nome": inst.nome_fantasia,
            "cnpj": getattr(inst, "cnpj", None),
            "cidade": getattr(inst, "cidade", None),
            "logradouro": getattr(inst, "logradouro", None),
        }
        for inst in rows
    ]


async def _janela_da_competencia(
    db: AsyncSession,
    organizacao_id: str,
    competencia: str,
) -> Optional[ComprasJanelaDB]:
    return (
        await db.execute(
            select(ComprasJanelaDB).where(
                ComprasJanelaDB.organizacao_id == organizacao_id,
                ComprasJanelaDB.competencia == competencia,
            )
        )
    ).scalar_one_or_none()


async def _liberacao_projeto(
    db: AsyncSession,
    janela: Optional[ComprasJanelaDB],
    instituicao_id: str,
) -> bool:
    if not janela:
        return False
    row = (
        await db.execute(
            select(ComprasJanelaLiberacaoDB.id).where(
                ComprasJanelaLiberacaoDB.janela_id == janela.id,
                ComprasJanelaLiberacaoDB.instituicao_id == instituicao_id,
            )
        )
    ).scalar_one_or_none()
    return bool(row)


async def _janela_aberta_para_pedido(db: AsyncSession, pedido: ComprasPedidoDB) -> bool:
    """Consumo: janela (ou liberação) aberta para a competência do pedido."""
    if (pedido.tipo or "").strip().lower() != TIPO_CONSUMO:
        return True
    janela = await _janela_da_competencia(db, pedido.organizacao_id, pedido.competencia)
    liberacao = False
    if not _pedido_escopo_sede(pedido) and pedido.instituicao_id:
        liberacao = await _liberacao_projeto(db, janela, pedido.instituicao_id)
    return janela_consumo_aberta(
        hoje=data_operacional(),
        data_inicio=janela.data_inicio if janela else None,
        data_fim=janela.data_fim if janela else None,
        liberacao_projeto=liberacao,
    )


async def exigir_janela_consumo(
    db: AsyncSession,
    *,
    organizacao_id: str,
    instituicao_id: Optional[str],
    competencia: str,
    tipo: str,
    escopo_unidade: str = ESCOPO_PROJETO,
    data_prevista: Optional[date] = None,
    para_rascunho: bool = False,
) -> None:
    if not tipo_exige_janela(tipo):
        return
    janela = await _janela_da_competencia(db, organizacao_id, competencia)
    liberacao = False
    if not pedido_escopo_sede(escopo_unidade):
        if not instituicao_id:
            raise HTTPException(status_code=400, detail="Unidade do pedido não informada.")
        liberacao = await _liberacao_projeto(db, janela, instituicao_id)
    inicio = janela.data_inicio if janela else None
    fim = janela.data_fim if janela else None
    if para_rascunho:
        ok, detalhe = pode_criar_rascunho_consumo(
            hoje=data_operacional(),
            data_inicio=inicio,
            data_fim=fim,
            data_prevista=data_prevista,
            liberacao_projeto=liberacao,
        )
    else:
        ok, detalhe = pode_enviar_consumo(
            hoje=data_operacional(),
            data_inicio=inicio,
            data_fim=fim,
            data_prevista=data_prevista,
            liberacao_projeto=liberacao,
        )
    if not ok:
        raise HTTPException(status_code=400, detail=detalhe)


async def _registros_escolha_por_pedido(
    db: AsyncSession,
    pedido_ids: list[str],
) -> dict[str, list[tuple[str, Optional[str]]]]:
    """Observações de cada pedido, da mais recente para a mais antiga: (texto, usuario_id)."""
    if not pedido_ids:
        return {}
    eventos = (
        await db.execute(
            select(ComprasPedidoEventoDB)
            .where(
                ComprasPedidoEventoDB.pedido_id.in_(pedido_ids),
                ComprasPedidoEventoDB.tipo == TIPO_EVENTO_OBSERVACAO,
            )
            .order_by(ComprasPedidoEventoDB.criado_em.desc())
        )
    ).scalars().all()
    por_pedido: dict[str, list[tuple[str, Optional[str]]]] = defaultdict(list)
    for evento in eventos:
        por_pedido[evento.pedido_id].append((evento.texto or "", evento.usuario_id))
    return por_pedido


async def alinhar_status_consumo_escolhido_pelo_projeto(
    db: AsyncSession,
    pedidos: list[ComprasPedidoDB],
) -> bool:
    """Consumo em que o projeto já escolheu o vencedor sai de aguardando unidade para aprovado.

    A escolha da Sede continua aguardando o ok do projeto.
    """
    candidatos = [
        pedido
        for pedido in pedidos
        if (pedido.tipo or "").strip().lower() == TIPO_CONSUMO
        and pedido.status == STATUS_AGUARDANDO_UNIDADE
    ]
    if not candidatos:
        return False
    ids = [pedido.id for pedido in candidatos]
    cotacoes = (
        await db.execute(
            select(ComprasCotacaoDB).where(ComprasCotacaoDB.pedido_id.in_(ids))
        )
    ).scalars().all()
    with_escolhida = {
        cotacao.pedido_id
        for cotacao in cotacoes
        if getattr(cotacao, "ativa", True) and cotacao.escolhida
    }
    candidatos = [pedido for pedido in candidatos if pedido.id in with_escolhida]
    if not candidatos:
        return False
    registros = await _registros_escolha_por_pedido(db, [pedido.id for pedido in candidatos])
    agora = agora_operacional_naive()
    mudou = False
    for pedido in candidatos:
        pares = registros.get(pedido.id) or []
        if quem_registrou_escolha_vigente([texto for texto, _uid_ev in pares]) != "projeto":
            continue
        status_antes = pedido.status
        autor = next(
            (
                uid_ev
                for texto, uid_ev in pares
                if quem_registrou_escolha_vigente([texto]) == "projeto"
            ),
            None,
        )
        if not pedido.aprovado_unidade_em:
            pedido.aprovado_unidade_em = agora
        if not pedido.aprovado_unidade_por_id and autor:
            pedido.aprovado_unidade_por_id = autor
        pedido.status = STATUS_APROVADO
        pedido.atualizado_em = agora
        await registrar_evento_pedido(
            db,
            pedido_id=pedido.id,
            tipo=TIPO_EVENTO_STATUS,
            texto=(
                "Projeto já tinha escolhido o orçamento. "
                "Status ajustado para aprovado. Suprimentos pode enviar o pedido ao fornecedor."
            ),
            usuario_id=autor,
            status_anterior=status_antes,
            status_novo=STATUS_APROVADO,
        )
        mudou = True
    if mudou:
        await db.commit()
    return mudou


async def obter_pedido(
    db: AsyncSession,
    usuario: dict,
    pedido_id: str,
) -> ComprasPedidoDB:
    pedido = (
        await db.execute(select(ComprasPedidoDB).where(ComprasPedidoDB.id == pedido_id))
    ).scalar_one_or_none()
    if not pedido or pedido.organizacao_id != _org_id(usuario):
        raise HTTPException(status_code=404, detail="Pedido não encontrado.")
    if not _sede(usuario):
        if _pedido_escopo_sede(pedido):
            raise HTTPException(status_code=403, detail="Pedido da Sede (organização).")
        if pedido.instituicao_id != usuario.get("instituicao_id"):
            raise HTTPException(status_code=403, detail="Pedido de outra unidade.")
    elif not usuario_global_consulta_compras(usuario) and not usuario_sede_pode_ver_tipo(
        perfil=_perfil(usuario),
        tipo=pedido.tipo,
        is_manutencao=bool(usuario.get("is_manutencao")),
        destino=getattr(pedido, "destino_compras", None),
    ):
        raise HTTPException(status_code=403, detail="Pedido fora do escopo da sua classe de Compras.")
    return pedido


async def listar_pedidos(
    db: AsyncSession,
    usuario: dict,
    *,
    competencia: Optional[str] = None,
    status_filtro: Optional[str] = None,
    status_grupo: Optional[str] = None,
    tipo: Optional[str] = None,
) -> list[dict]:
    filtros = [ComprasPedidoDB.organizacao_id == _org_id(usuario)]
    classe_sede = None
    if not _sede(usuario):
        filtros.append(ComprasPedidoDB.instituicao_id == usuario.get("instituicao_id"))
    else:
        # Sede: esconde rascunho / emergência ainda no projeto (só após A pagar).
        # Manutenção vê todos; quem criou o rascunho na Sede também vê o próprio.
        from security import usuario_eh_manutencao

        eh_manut = usuario_eh_manutencao(usuario)
        if not status_filtro and not eh_manut:
            filtros.append(
                or_(
                    ComprasPedidoDB.status.notin_(tuple(STATUS_OCULTOS_LISTA_SEDE)),
                    ComprasPedidoDB.criado_por_id == _uid(usuario),
                )
            )
        tipos_visao = None if usuario_global_consulta_compras(usuario) else tipos_visiveis_adm_compras(
            perfil=_perfil(usuario),
            is_manutencao=eh_manut,
        )
        classe_sede = perfil_adm_compras_sede(usuario)
        if classe_sede == "infraestrutura":
            filtros.append(
                or_(
                    ComprasPedidoDB.tipo.in_((TIPO_IMOBILIZADO, TIPO_SERVICO)),
                    and_(
                        ComprasPedidoDB.tipo == TIPO_EMERGENCIA,
                        or_(
                            ComprasPedidoDB.destino_compras.is_(None),
                            ComprasPedidoDB.destino_compras != DESTINO_COMPRAS_SUPRIMENTOS,
                        ),
                    ),
                    and_(
                        ComprasPedidoDB.tipo == TIPO_MANUTENCAO,
                        ComprasPedidoDB.destino_compras == DESTINO_COMPRAS_INFRAESTRUTURA,
                    ),
                )
            )
        elif classe_sede == "suprimentos":
            filtros.append(
                or_(
                    ComprasPedidoDB.tipo.in_((TIPO_CONSUMO, TIPO_HORTIFRUTI)),
                    and_(
                        ComprasPedidoDB.tipo == TIPO_EMERGENCIA,
                        ComprasPedidoDB.destino_compras == DESTINO_COMPRAS_SUPRIMENTOS,
                    ),
                    and_(
                        ComprasPedidoDB.tipo == TIPO_MANUTENCAO,
                        or_(
                            ComprasPedidoDB.destino_compras.is_(None),
                            ComprasPedidoDB.destino_compras != DESTINO_COMPRAS_INFRAESTRUTURA,
                        ),
                    ),
                )
            )
        elif tipos_visao is not None:
            filtros.append(ComprasPedidoDB.tipo.in_(tuple(tipos_visao)))
    if competencia:
        filtros.append(ComprasPedidoDB.competencia == normalizar_competencia(competencia))
    if status_filtro:
        filtros.append(ComprasPedidoDB.status == status_filtro)
    else:
        grupo = (status_grupo or "").strip().lower()
        if grupo in {"terminais", "concluidos", "encerrados"}:
            filtros.append(ComprasPedidoDB.status.in_(tuple(STATUS_CONCLUIDOS_LISTA)))
        elif grupo in {"cancelados"}:
            filtros.append(ComprasPedidoDB.status == STATUS_CANCELADO)
        elif grupo in {"abertos", "andamento", "em_andamento"}:
            filtros.append(ComprasPedidoDB.status.notin_(tuple(STATUS_TERMINAIS_PEDIDO)))
    if tipo:
        filtros.append(ComprasPedidoDB.tipo == tipo.strip().lower())

    rows = (
        await db.execute(
            select(ComprasPedidoDB)
            .where(*filtros)
            .order_by(ComprasPedidoDB.atualizado_em.desc())
        )
    ).scalars().all()
    lista = list(rows)
    await alinhar_status_consumo_escolhido_pelo_projeto(db, lista)
    await resgatar_pedidos_nf_pronta_a_pagar(db, usuario, lista)
    return [await serializar_pedido(db, pedido) for pedido in lista]


async def criar_pedido(
    db: AsyncSession,
    usuario: dict,
    payload: dict,
) -> ComprasPedidoDB:
    if not usuario_pode_pedir(
        perfil=_perfil(usuario),
        compras_modulo_ativo=bool(usuario.get("compras_modulo_ativo")),
        is_manutencao=bool(usuario.get("is_manutencao")),
        org_compras_ativo=True,
    ) and not _sede(usuario):
        raise HTTPException(status_code=403, detail="Sem permissão para criar pedido.")

    tipo = (payload.get("tipo") or TIPO_CONSUMO).strip().lower()
    if tipo not in TIPOS_PEDIDO:
        raise HTTPException(
            status_code=400,
            detail="Tipo inválido. Use consumo, hortifruti, imobilizado, manutencao, servico ou emergencia.",
        )

    try:
        escopo = normalizar_escopo_unidade(payload.get("escopo_unidade"))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    instituicao_id = payload.get("instituicao_id") or usuario.get("instituicao_id")

    if _sede(usuario):
        if escopo == ESCOPO_SEDE:
            instituicao_id = None
        elif payload.get("instituicao_id"):
            instituicao_id = payload["instituicao_id"]
            escopo = ESCOPO_PROJETO
        elif escopo == ESCOPO_PROJETO and not instituicao_id:
            raise HTTPException(
                status_code=400,
                detail="Informe a unidade do pedido ou use escopo Sede (matriz).",
            )
    else:
        escopo = ESCOPO_PROJETO
        instituicao_id = usuario.get("instituicao_id")

    if escopo == ESCOPO_SEDE:
        if not _sede(usuario):
            raise HTTPException(status_code=403, detail="Somente a Sede cria pedidos da matriz.")
        instituicao_id = None
    else:
        if not instituicao_id:
            raise HTTPException(status_code=400, detail="Unidade do pedido não informada.")
        inst = (
            await db.execute(
                select(InstituicaoDB).where(
                    InstituicaoDB.id == instituicao_id,
                    InstituicaoDB.organizacao_id == _org_id(usuario),
                )
            )
        ).scalar_one_or_none()
        if not inst:
            raise HTTPException(status_code=400, detail="Unidade inválida para esta organização.")

    competencia = payload.get("competencia")
    data_prevista = None
    if payload.get("data_envio_prevista"):
        try:
            data_prevista = date.fromisoformat(str(payload.get("data_envio_prevista"))[:10])
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Data prevista de envio inválida.") from exc
        competencia = competencia or competencia_de_data(data_prevista)
    competencia = normalizar_competencia(competencia or competencia_de_data(data_operacional()))
    if tipo == TIPO_CONSUMO and data_prevista is None:
        hoje = data_operacional()
        janela_comp = await _janela_da_competencia(db, _org_id(usuario), competencia)
        data_prevista = dia_previsto_rascunho_consumo(
            hoje=hoje,
            data_inicio=janela_comp.data_inicio if janela_comp else None,
            data_fim=janela_comp.data_fim if janela_comp else None,
        )
        if data_prevista is None:
            competencia = competencia_mes_seguinte(competencia)
            janela_prox = await _janela_da_competencia(db, _org_id(usuario), competencia)
            data_prevista = dia_previsto_rascunho_consumo(
                hoje=hoje,
                data_inicio=janela_prox.data_inicio if janela_prox else None,
                data_fim=janela_prox.data_fim if janela_prox else None,
            )
    await exigir_janela_consumo(
        db,
        organizacao_id=_org_id(usuario),
        instituicao_id=instituicao_id,
        competencia=competencia,
        tipo=tipo,
        escopo_unidade=escopo,
        data_prevista=data_prevista,
        para_rascunho=True,
    )

    forma_emergencia = None
    if tipo_eh_emergencia(tipo):
        bruto_forma = (payload.get("emergencia_forma_pagamento") or "").strip().lower()
        if bruto_forma not in EMERGENCIA_FORMAS_PAGAMENTO:
            raise HTTPException(
                status_code=400,
                detail="Escolha se o pagamento será pelo pedido ou pela nota fiscal.",
            )
        forma_emergencia = normalizar_emergencia_forma_pagamento(bruto_forma)
        if forma_emergencia == EMERGENCIA_PAGAMENTO_PEDIDO:
            status_inicial = STATUS_AGUARDANDO_PAGAMENTO
        else:
            status_inicial = STATUS_AGUARDANDO_NF
    else:
        status_inicial = STATUS_RASCUNHO
    pedido = ComprasPedidoDB(
        organizacao_id=_org_id(usuario),
        instituicao_id=instituicao_id,
        escopo_unidade=escopo,
        tipo=tipo,
        competencia=competencia,
        status=status_inicial,
        fonte_recurso_id=payload.get("fonte_recurso_id") or None,
        observacao=texto_cadastro_caixa_alta(payload.get("observacao")) or None,
        criado_por_id=_uid(usuario),
        data_envio_prevista=data_prevista if tipo == TIPO_CONSUMO else None,
        envio_automatico=bool(payload.get("envio_automatico")) if tipo == TIPO_CONSUMO else False,
        emergencia_forma_pagamento=forma_emergencia,
    )
    _aplicar_cabecalho_cotacao_projeto(pedido, payload, obrigatorio=tipo_eh_cotacao_projeto(tipo))
    segue_infra = pedido_segue_infraestrutura(tipo, payload.get("destino_compras"))
    formulario_descricao = segue_infra or tipo_eh_emergencia(tipo)
    if formulario_descricao:
        info = texto_cadastro_caixa_alta(payload.get("info_pedido"))
        nome_fornecedor = texto_cadastro_caixa_alta(payload.get("fornecedor_pedido_nome"))
        if not info:
            raise HTTPException(status_code=400, detail="Informe as informações do pedido.")
        if not nome_fornecedor:
            raise HTTPException(status_code=400, detail="Informe o nome do fornecedor.")
        pedido.info_pedido = info
        pedido.fornecedor_pedido_nome = nome_fornecedor
        pedido.fornecedor_pedido_info = texto_cadastro_caixa_alta(payload.get("fornecedor_pedido_info")) or None
        if tipo_eh_emergencia(tipo):
            destino_escolhido = (payload.get("destino_compras") or DESTINO_COMPRAS_INFRAESTRUTURA).strip().lower()
            pedido.destino_compras = (
                DESTINO_COMPRAS_SUPRIMENTOS
                if destino_escolhido == DESTINO_COMPRAS_SUPRIMENTOS
                else DESTINO_COMPRAS_INFRAESTRUTURA
            )
        else:
            pedido.destino_compras = DESTINO_COMPRAS_INFRAESTRUTURA
        pedido.observacao = None
        if tipo_eh_emergencia(tipo) and not pedido.valor_estimado_centavos:
            raise HTTPException(status_code=400, detail="Informe o valor total da compra.")
    elif tipo == TIPO_MANUTENCAO:
        pedido.destino_compras = DESTINO_COMPRAS_SUPRIMENTOS
    db.add(pedido)
    await db.flush()

    linhas = [] if formulario_descricao else [
        item for item in (payload.get("itens") or []) if (item.get("descricao") or "").strip()
    ]
    if any(not (item.get("catalogo_item_id") or "").strip() for item in linhas):
        raise HTTPException(
            status_code=400,
            detail="Inclua o item no catálogo antes de colocá-lo no pedido.",
        )
    await _exigir_itens_catalogo_do_segmento_pedido(db, tipo_pedido=tipo, linhas=linhas)
    catalogo = await _fator_catalogo_por_ids(
        db,
        [item.get("catalogo_item_id") for item in linhas],
    )
    for item in linhas:
        cat = catalogo.get(item.get("catalogo_item_id") or "") or {}
        db.add(
            ComprasPedidoItemDB(
                pedido_id=pedido.id,
                categoria_id=item.get("categoria_id") or None,
                descricao=texto_cadastro_caixa_alta(item.get("descricao")),
                quantidade=float(item.get("quantidade") or 1),
                unidade_medida=_unidade_linha_pedido(item, cat),
                embalagem=texto_cadastro_caixa_alta(item.get("embalagem")) or None,
                marca_preferencial=texto_cadastro_caixa_alta(item.get("marca_preferencial")) or None,
                observacao=texto_cadastro_caixa_alta(item.get("observacao")) or None,
                catalogo_item_id=item.get("catalogo_item_id") or None,
            )
        )
    if tipo_eh_emergencia(tipo):
        if forma_emergencia == EMERGENCIA_PAGAMENTO_PEDIDO:
            from compras_pedido_fluxo import gerar_pedido_compra

            await gerar_pedido_compra(
                db,
                usuario,
                pedido,
                fornecedor_nome=pedido.fornecedor_pedido_nome,
            )
            destino = getattr(pedido, "destino_compras", None)
            fila = (
                "Suprimentos"
                if not pedido_segue_infraestrutura(tipo, destino)
                else "Infraestrutura"
            )
            texto_criacao = (
                f"Emergência com pagamento pelo pedido. PDF gerado e enviado à fila A pagar ({fila}). "
                "Anexe o documento de pagamento (boleto, PIX ou instrução) se houver."
            )
        else:
            texto_criacao = (
                "Emergência com pagamento pela nota fiscal. Aguardando nota fiscal."
            )
    else:
        texto_criacao = "Rascunho criado."
    await registrar_evento_pedido(
        db,
        pedido_id=pedido.id,
        tipo=TIPO_EVENTO_STATUS,
        texto=texto_criacao,
        usuario_id=_uid(usuario),
        status_novo=status_inicial,
        aguardando_confirmacao=False,
    )
    return pedido


async def copiar_pedido_concluido(
    db: AsyncSession,
    usuario: dict,
    pedido_id: str,
    modo: str,
) -> ComprasPedidoDB:
    """Copia um pedido recebido como rascunho do mês operacional de hoje.

    O pedido antigo só empresta itens e estrutura. A competência é a do dia
    da cópia, não o mês seguinte ao da origem.

    inteiro junta os pedidos do mesmo envio (carne, peixe, alimentação).
    dividido copia só o pedido escolhido.
    """
    origem = await obter_pedido(db, usuario, pedido_id)
    if origem.status != STATUS_RECEBIDO:
        raise HTTPException(status_code=400, detail="Só um pedido concluído pode ser copiado como rascunho.")
    modo_norm = (modo or "inteiro").strip().lower()
    if modo_norm not in {"inteiro", "dividido"}:
        raise HTTPException(status_code=400, detail="Escolha copiar o pedido inteiro ou dividido.")

    fontes = [origem]
    if modo_norm == "inteiro" and origem.grupo_split_id:
        fontes = list(
            (
                await db.execute(
                    select(ComprasPedidoDB).where(
                        ComprasPedidoDB.grupo_split_id == origem.grupo_split_id,
                        ComprasPedidoDB.organizacao_id == origem.organizacao_id,
                        ComprasPedidoDB.status == STATUS_RECEBIDO,
                    )
                )
            ).scalars().all()
        ) or [origem]

    competencia = competencia_de_data(data_operacional())

    novo = ComprasPedidoDB(
        organizacao_id=origem.organizacao_id,
        instituicao_id=origem.instituicao_id,
        escopo_unidade=getattr(origem, "escopo_unidade", ESCOPO_PROJETO) or ESCOPO_PROJETO,
        tipo=origem.tipo,
        competencia=competencia,
        status=STATUS_RASCUNHO,
        fonte_recurso_id=origem.fonte_recurso_id,
        observacao=origem.observacao,
        criado_por_id=_uid(usuario),
        pedido_origem_id=origem.id,
    )
    if tipo_eh_cotacao_projeto(origem.tipo):
        novo.titulo = origem.titulo
        novo.justificativa = origem.justificativa
        novo.urgencia = origem.urgencia
        novo.data_desejada = origem.data_desejada
        novo.local_texto = origem.local_texto
        novo.patrimonio_id = origem.patrimonio_id
        novo.defeito = origem.defeito
        novo.tipo_manutencao = origem.tipo_manutencao
        novo.escopo_servico = origem.escopo_servico
        novo.valor_estimado_centavos = origem.valor_estimado_centavos
    db.add(novo)
    await db.flush()

    ids_fonte = [p.id for p in fontes]
    itens = (
        await db.execute(
            select(ComprasPedidoItemDB)
            .where(ComprasPedidoItemDB.pedido_id.in_(ids_fonte))
            .order_by(ComprasPedidoItemDB.descricao.asc())
        )
    ).scalars().all()
    for item in itens:
        db.add(
            ComprasPedidoItemDB(
                pedido_id=novo.id,
                categoria_id=item.categoria_id,
                descricao=item.descricao,
                quantidade=item.quantidade,
                unidade_medida=item.unidade_medida,
                embalagem=item.embalagem,
                marca_preferencial=item.marca_preferencial,
                observacao=item.observacao,
                catalogo_item_id=item.catalogo_item_id,
            )
        )
    rotulo_modo = "inteiro" if modo_norm == "inteiro" else "dividido"
    await registrar_evento_pedido(
        db,
        pedido_id=novo.id,
        tipo=TIPO_EVENTO_STATUS,
        texto=f"Rascunho do mês {competencia} copiado de um pedido concluído ({rotulo_modo}).",
        usuario_id=_uid(usuario),
        status_novo=STATUS_RASCUNHO,
        aguardando_confirmacao=False,
    )
    return novo


async def _fator_catalogo_por_ids(db: AsyncSession, ids: list[str]) -> dict[str, dict]:
    ids_ok = [item_id for item_id in ids if item_id]
    if not ids_ok:
        return {}
    return {
        row[0]: {"fator_embalagem": row[1], "embalagem": row[2]}
        for row in (
            await db.execute(
                select(
                    ComprasItemConsumoDB.id,
                    ComprasItemConsumoDB.fator_embalagem,
                    ComprasItemConsumoDB.embalagem,
                ).where(ComprasItemConsumoDB.id.in_(ids_ok))
            )
        ).all()
    }


async def _meta_catalogo_por_ids(db: AsyncSession, ids: list[str]) -> dict[str, dict]:
    """Mapa catalogo_item_id → {segmento, tem_categoria}."""
    ids_ok = [item_id for item_id in ids if item_id]
    if not ids_ok:
        return {}
    rows = (
        await db.execute(
            select(
                ComprasItemConsumoDB.id,
                ComprasItemConsumoDB.categoria_id,
                ComprasCategoriaDB.segmento,
            )
            .select_from(ComprasItemConsumoDB)
            .outerjoin(
                ComprasCategoriaDB,
                ComprasCategoriaDB.id == ComprasItemConsumoDB.categoria_id,
            )
            .where(ComprasItemConsumoDB.id.in_(ids_ok))
        )
    ).all()
    out: dict[str, dict] = {}
    for row in rows:
        # Sem categoria_id ou categoria apagada → não entra em pedido.
        cat_ok = bool(row[1]) and row[2] is not None
        out[row[0]] = {
            "tem_categoria": cat_ok,
            "segmento": normalizar_segmento_catalogo(row[2] or SEGMENTO_CONSUMO),
        }
    return out


async def _exigir_itens_catalogo_do_segmento_pedido(
    db: AsyncSession,
    *,
    tipo_pedido: str,
    linhas: list[dict],
    exigir_segmento_do_tipo: bool = True,
) -> None:
    """Impede item sem categoria ou de outro segmento no pedido.

    Com pedido já fatiado por categoria (grupo_split), a checagem de segmento
    pelo tipo fica desligada: a fatia (ex.: Consumo · Manutenção) já restringe
    a categoria; itens de manutenção podem entrar nessa fatia.
    """
    ids = [item.get("catalogo_item_id") for item in linhas if item.get("catalogo_item_id")]
    metas = await _meta_catalogo_por_ids(db, ids)
    alvo = segmento_do_tipo_pedido(tipo_pedido)
    for item in linhas:
        cid = (item.get("catalogo_item_id") or "").strip()
        if not cid:
            continue
        meta = metas.get(cid) or {}
        desc = (item.get("descricao") or "").strip() or "item"
        if not meta.get("tem_categoria"):
            raise HTTPException(
                status_code=400,
                detail=(
                    f"O item «{desc}» está sem categoria no catálogo. "
                    "Classifique-o antes de incluir no pedido."
                ),
            )
        if not exigir_segmento_do_tipo or alvo is None:
            continue
        seg = meta.get("segmento") or SEGMENTO_CONSUMO
        if item_catalogo_compativel_com_pedido(tipo_pedido=tipo_pedido, segmento_item=seg):
            continue
        raise HTTPException(
            status_code=400,
            detail=(
                f"O item «{desc}» é de {rotulo_segmento_catalogo(seg)}, "
                f"mas este pedido é de {rotulo_segmento_catalogo(alvo)}. "
                "Cadastre ou escolha um item do mesmo tipo do pedido."
            ),
        )


def _unidade_linha_pedido(item: dict, catalogo: dict | None = None) -> str:
    cat = catalogo or {}
    embalagem = (item.get("embalagem") or cat.get("embalagem") or "").strip() or None
    return unidade_medida_para_pedido(
        item.get("unidade_medida"),
        fator_embalagem=item.get("fator_embalagem", cat.get("fator_embalagem")),
        embalagem=embalagem,
    )


def _chave_item_pedido_diff(item: dict | object) -> str:
    if isinstance(item, dict):
        cat = (item.get("catalogo_item_id") or "").strip()
        desc = (item.get("descricao") or "").strip().lower()
        return cat or f"desc:{desc}"
    cat = (getattr(item, "catalogo_item_id", None) or "").strip()
    desc = (getattr(item, "descricao", None) or "").strip().lower()
    return cat or f"desc:{desc}"


def _snapshot_item_pedido(item: dict | object) -> dict:
    if isinstance(item, dict):
        return {
            "descricao": (item.get("descricao") or "").strip(),
            "quantidade": float(item.get("quantidade") or 0),
            "unidade_medida": (item.get("unidade_medida") or "").strip() or "un",
            "embalagem": (item.get("embalagem") or "").strip(),
            "marca_preferencial": (item.get("marca_preferencial") or "").strip(),
            "catalogo_item_id": (item.get("catalogo_item_id") or "").strip() or None,
        }
    return {
        "descricao": (getattr(item, "descricao", None) or "").strip(),
        "quantidade": float(getattr(item, "quantidade", None) or 0),
        "unidade_medida": (getattr(item, "unidade_medida", None) or "").strip() or "un",
        "embalagem": (getattr(item, "embalagem", None) or "").strip(),
        "marca_preferencial": (getattr(item, "marca_preferencial", None) or "").strip(),
        "catalogo_item_id": (getattr(item, "catalogo_item_id", None) or "").strip() or None,
    }


async def substituir_itens(
    db: AsyncSession,
    usuario: dict,
    pedido: ComprasPedidoDB,
    itens: list[dict],
) -> None:
    if not pedido_itens_podem_editar(pedido.status):
        raise HTTPException(
            status_code=400,
            detail="Só é possível editar itens até o pedido de compra ser enviado ao fornecedor.",
        )
    if (
        pedido.tipo == TIPO_CONSUMO
        and pedido.status != STATUS_RASCUNHO
        and not _sede(usuario)
        and not await _janela_aberta_para_pedido(db, pedido)
    ):
        raise HTTPException(
            status_code=400,
            detail="Janela mensal encerrada: não é mais possível editar itens. Use parecer, observação ou aprovação.",
        )

    linhas = [item for item in (itens or []) if (item.get("descricao") or "").strip()]
    if any(not (item.get("catalogo_item_id") or "").strip() for item in linhas):
        raise HTTPException(
            status_code=400,
            detail="Inclua o item no catálogo antes de colocá-lo no pedido.",
        )
    if getattr(pedido, "grupo_split_id", None):
        chave_pedido, rotulo_pedido = chave_split_categoria_pedido(
            getattr(pedido, "categoria_split_nome", None),
            getattr(pedido, "categoria_split_id", None),
        )
        cat_ids = {i.get("categoria_id") for i in linhas if i.get("categoria_id")}
        nomes_cat: dict[str, str] = {}
        if cat_ids:
            nomes_cat = {
                row[0]: row[1]
                for row in (
                    await db.execute(
                        select(ComprasCategoriaDB.id, ComprasCategoriaDB.nome).where(
                            ComprasCategoriaDB.id.in_(list(cat_ids))
                        )
                    )
                ).all()
            }
        for item in linhas:
            nome = nomes_cat.get(item.get("categoria_id") or "", "") if item.get("categoria_id") else ""
            chave, _ = chave_split_categoria_pedido(
                nome,
                item.get("categoria_id"),
                item.get("descricao"),
            )
            if chave != chave_pedido:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Este pedido é só da categoria «{rotulo_pedido}». "
                        "Inclua itens de outra categoria no pedido correspondente do mesmo grupo."
                    ),
                )

    # Duas gravações ao mesmo tempo (duplo clique, outra aba, blur da embalagem)
    # apagavam só as linhas antigas e as duas inseriam de novo. A trava espera
    # a primeira terminar e aí relê o que está no banco.
    conn = await db.connection()
    if conn.dialect.name == "postgresql":
        await db.execute(
            select(ComprasPedidoDB.id)
            .where(ComprasPedidoDB.id == pedido.id)
            .with_for_update()
        )
    atuais = (
        await db.execute(select(ComprasPedidoItemDB).where(ComprasPedidoItemDB.pedido_id == pedido.id))
    ).scalars().all()
    snapshot_antes = [_snapshot_item_pedido(item) for item in atuais]
    await _exigir_itens_catalogo_do_segmento_pedido(
        db,
        tipo_pedido=pedido.tipo or "",
        linhas=linhas,
        exigir_segmento_do_tipo=not bool(getattr(pedido, "grupo_split_id", None)),
    )
    catalogo = await _fator_catalogo_por_ids(
        db,
        [item.get("catalogo_item_id") for item in linhas],
    )
    for item in atuais:
        await db.delete(item)
    for item in linhas:
        cat = catalogo.get(item.get("catalogo_item_id") or "") or {}
        db.add(
            ComprasPedidoItemDB(
                pedido_id=pedido.id,
                categoria_id=item.get("categoria_id") or None,
                descricao=texto_cadastro_caixa_alta(item.get("descricao")),
                quantidade=float(item.get("quantidade") or 1),
                unidade_medida=_unidade_linha_pedido(item, cat),
                embalagem=texto_cadastro_caixa_alta(item.get("embalagem")) or None,
                marca_preferencial=texto_cadastro_caixa_alta(item.get("marca_preferencial")) or None,
                observacao=texto_cadastro_caixa_alta(item.get("observacao")) or None,
                catalogo_item_id=item.get("catalogo_item_id") or None,
            )
        )
    pedido.atualizado_em = agora_operacional_naive()

    snapshot_depois = []
    for item in linhas:
        cat = catalogo.get(item.get("catalogo_item_id") or "") or {}
        snap = _snapshot_item_pedido(item)
        snap["unidade_medida"] = _unidade_linha_pedido(item, cat)
        snapshot_depois.append(snap)
    resumo = resumo_alteracao_itens_pedido(snapshot_antes, snapshot_depois)
    if resumo.startswith("Itens regravados sem mudança"):
        return

    # No rascunho: salva sem poluir a timeline (só "Rascunho criado" / "Pedido enviado").
    if pedido.status == STATUS_RASCUNHO:
        return

    nome = (
        (usuario.get("nome") or usuario.get("nome_completo") or usuario.get("email") or "Usuário")
    ).strip()
    texto = f"{nome}: {resumo}"
    texto += (
        " Confira se é necessário reenviar a cotação aos fornecedores"
        " e anexar novo orçamento, se o PDF anterior ficou desatualizado."
    )
    await registrar_evento_pedido(
        db,
        pedido_id=pedido.id,
        tipo=TIPO_EVENTO_ITENS,
        texto=texto,
        usuario_id=_uid(usuario),
    )

async def _cotacoes_do_pedido(db: AsyncSession, pedido_id: str) -> list[ComprasCotacaoDB]:
    return list(
        (
            await db.execute(
                select(ComprasCotacaoDB).where(ComprasCotacaoDB.pedido_id == pedido_id)
            )
        ).scalars().all()
    )


async def _proximo_grupo_codigo(
    db: AsyncSession,
    *,
    instituicao_id: Optional[str],
    agora: datetime,
) -> str:
    """Próximo N-DD/MM/AAAA do projeto no dia operacional (lote de envio)."""
    dia = agora.date() if hasattr(agora, "date") else data_operacional()
    dia_fmt = dia.strftime("%d/%m/%Y")
    q = select(ComprasPedidoDB.grupo_codigo).where(
        ComprasPedidoDB.grupo_codigo.is_not(None),
        ComprasPedidoDB.grupo_codigo != "",
    )
    if instituicao_id:
        q = q.where(ComprasPedidoDB.instituicao_id == instituicao_id)
    else:
        q = q.where(ComprasPedidoDB.instituicao_id.is_(None))
    rows = (await db.execute(q)).scalars().all()
    max_seq = 0
    for codigo in rows:
        seq = sequencia_grupo_codigo(codigo, dia_fmt)
        if seq is not None and seq > max_seq:
            max_seq = seq
    return formatar_grupo_codigo(max_seq + 1, dia)


async def submeter_pedido(
    db: AsyncSession,
    usuario: dict,
    pedido: ComprasPedidoDB,
    *,
    confirmar_sem_tres_orcamentos: bool = False,
) -> list[ComprasPedidoDB]:
    """Envia o rascunho. Em consumo, parte por categoria (Carne/Alimentação separados)."""
    if tipo_eh_cotacao_projeto(pedido.tipo):
        await enviar_cotacao_projeto_para_sede(
            db,
            usuario,
            pedido,
            automatico=False,
            confirmar_sem_tres_orcamentos=confirmar_sem_tres_orcamentos,
        )
        return [pedido]

    if pedido.status != STATUS_RASCUNHO:
        raise HTTPException(status_code=400, detail="Somente rascunho pode ser enviado.")
    itens = list(
        (
            await db.execute(
                select(ComprasPedidoItemDB).where(ComprasPedidoItemDB.pedido_id == pedido.id)
            )
        ).scalars().all()
    )
    if not itens:
        raise HTTPException(status_code=400, detail="Inclua ao menos um item antes de enviar.")

    await exigir_janela_consumo(
        db,
        organizacao_id=pedido.organizacao_id,
        instituicao_id=pedido.instituicao_id,
        competencia=pedido.competencia,
        tipo=pedido.tipo,
        escopo_unidade=getattr(pedido, "escopo_unidade", ESCOPO_PROJETO),
        data_prevista=getattr(pedido, "data_envio_prevista", None),
    )

    # Consumo: agrupar por categoria (Carne / Alimentação / demais).
    cat_ids = {i.categoria_id for i in itens if i.categoria_id}
    nomes_cat: dict[str, str] = {}
    if cat_ids:
        nomes_cat = {
            row[0]: row[1]
            for row in (
                await db.execute(
                    select(ComprasCategoriaDB.id, ComprasCategoriaDB.nome).where(
                        ComprasCategoriaDB.id.in_(list(cat_ids))
                    )
                )
            ).all()
        }

    grupos: dict[str, list[ComprasPedidoItemDB]] = defaultdict(list)
    rotulos: dict[str, str] = {}
    cat_ids_grupo: dict[str, Optional[str]] = {}
    for item in itens:
        nome = nomes_cat.get(item.categoria_id or "", "") if item.categoria_id else ""
        chave, rotulo = chave_split_categoria_pedido(nome, item.categoria_id, item.descricao)
        grupos[chave].append(item)
        rotulos[chave] = rotulo
        cat_ids_grupo[chave] = item.categoria_id

    chaves = list(grupos.keys())
    grupo_split_id = pedido.id
    agora = agora_operacional_naive()
    grupo_codigo = await _proximo_grupo_codigo(
        db,
        instituicao_id=pedido.instituicao_id,
        agora=agora,
    )
    pedidos_resultado: list[ComprasPedidoDB] = []

    async def _aplicar_envio(p: ComprasPedidoDB, chave: str, itens_grupo: list[ComprasPedidoItemDB]) -> None:
        p.grupo_split_id = grupo_split_id
        p.grupo_codigo = grupo_codigo
        p.categoria_split_nome = rotulos[chave]
        p.categoria_split_id = cat_ids_grupo.get(chave)
        status_envio = (
            STATUS_AGUARDANDO_SEDE
            if (p.tipo or "").strip().lower() == TIPO_HORTIFRUTI
            else STATUS_AGUARDANDO_COTACAO
        )
        p.status = status_envio
        p.submetido_em = agora
        p.atualizado_em = agora
        for item in itens_grupo:
            item.pedido_id = p.id
        texto_envio = (
            f"Pedido enviado — categoria {rotulos[chave]} (grupo {grupo_codigo})."
            if len(chaves) > 1
            else f"Pedido enviado (grupo {grupo_codigo})."
        )
        if status_envio == STATUS_AGUARDANDO_SEDE:
            texto_envio = (
                "Pedido de hortifruti enviado. Suprimentos aprova e envia ao fornecedor."
            )
        await registrar_evento_pedido(
            db,
            pedido_id=p.id,
            tipo=TIPO_EVENTO_STATUS,
            texto=texto_envio,
            usuario_id=_uid(usuario),
            status_anterior=STATUS_RASCUNHO,
            status_novo=status_envio,
        )

    if len(chaves) == 1:
        chave = chaves[0]
        await _aplicar_envio(pedido, chave, grupos[chave])
        pedidos_resultado.append(pedido)
        return pedidos_resultado

    # Primeiro grupo fica no pedido original; demais viram irmãos.
    primeira = chaves[0]
    await _aplicar_envio(pedido, primeira, grupos[primeira])
    pedido.pedido_origem_id = None
    pedidos_resultado.append(pedido)

    for chave in chaves[1:]:
        irmao = ComprasPedidoDB(
            id=get_uuid(),
            organizacao_id=pedido.organizacao_id,
            instituicao_id=pedido.instituicao_id,
            escopo_unidade=getattr(pedido, "escopo_unidade", ESCOPO_PROJETO),
            tipo=pedido.tipo,
            competencia=pedido.competencia,
            status=STATUS_RASCUNHO,
            fonte_recurso_id=pedido.fonte_recurso_id,
            observacao=pedido.observacao,
            criado_por_id=pedido.criado_por_id,
            data_envio_prevista=getattr(pedido, "data_envio_prevista", None),
            envio_automatico=bool(getattr(pedido, "envio_automatico", False)),
            pedido_origem_id=grupo_split_id,
            grupo_split_id=grupo_split_id,
            grupo_codigo=grupo_codigo,
            criado_em=agora,
            atualizado_em=agora,
        )
        db.add(irmao)
        await db.flush()
        await _aplicar_envio(irmao, chave, grupos[chave])
        await registrar_evento_pedido(
            db,
            pedido_id=irmao.id,
            tipo=TIPO_EVENTO_STATUS,
            texto=f"Separado do grupo {grupo_codigo} ({rotulos[chave]}).",
            usuario_id=_uid(usuario),
        )
        pedidos_resultado.append(irmao)

    await registrar_evento_pedido(
        db,
        pedido_id=pedido.id,
        tipo=TIPO_EVENTO_STATUS,
        texto=(
            f"Pedido dividido em {len(chaves)} por categoria "
            f"({', '.join(rotulos[c] for c in chaves)}). Grupo {grupo_codigo}."
        ),
        usuario_id=_uid(usuario),
    )
    return pedidos_resultado


async def atualizar_rascunho(
    db: AsyncSession,
    usuario: dict,
    pedido: ComprasPedidoDB,
    payload: dict,
) -> ComprasPedidoDB:
    if pedido.status != STATUS_RASCUNHO:
        raise HTTPException(status_code=400, detail="Só o rascunho pode ser ajustado aqui.")

    if "observacao" in payload and not pedido_segue_infraestrutura(
        pedido.tipo, getattr(pedido, "destino_compras", None)
    ):
        pedido.observacao = (payload.get("observacao") or "").strip() or None
    if "info_pedido" in payload:
        pedido.info_pedido = (payload.get("info_pedido") or "").strip() or None
    if "fornecedor_pedido_nome" in payload:
        pedido.fornecedor_pedido_nome = (payload.get("fornecedor_pedido_nome") or "").strip() or None
    if "fornecedor_pedido_info" in payload:
        pedido.fornecedor_pedido_info = (payload.get("fornecedor_pedido_info") or "").strip() or None

    if tipo_eh_cotacao_projeto(pedido.tipo) or pedido.tipo == TIPO_MANUTENCAO:
        _aplicar_cabecalho_cotacao_projeto(pedido, payload, obrigatorio=False)
        pedido.atualizado_em = agora_operacional_naive()
        return pedido

    if pedido.tipo != TIPO_CONSUMO:
        extras = [chave for chave in payload if chave != "observacao"]
        if extras:
            raise HTTPException(
                status_code=400,
                detail="Envio automático vale só para pedido de consumo.",
            )
        pedido.atualizado_em = agora_operacional_naive()
        return pedido

    if "data_envio_prevista" in payload and payload.get("data_envio_prevista"):
        try:
            prevista = date.fromisoformat(str(payload.get("data_envio_prevista"))[:10])
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Data prevista de envio inválida.") from exc
        await exigir_janela_consumo(
            db,
            organizacao_id=pedido.organizacao_id,
            instituicao_id=pedido.instituicao_id,
            competencia=pedido.competencia,
            tipo=pedido.tipo,
            escopo_unidade=getattr(pedido, "escopo_unidade", ESCOPO_PROJETO),
            data_prevista=prevista,
            para_rascunho=True,
        )
        pedido.data_envio_prevista = prevista
        pedido.competencia = competencia_de_data(prevista)

    if "envio_automatico" in payload:
        pedido.envio_automatico = bool(payload.get("envio_automatico"))
        if pedido.envio_automatico and pedido.tipo == TIPO_CONSUMO and not pedido.data_envio_prevista:
            raise HTTPException(
                status_code=400,
                detail="Escolha no calendário o dia liberado antes de marcar o envio automático.",
            )
    pedido.atualizado_em = agora_operacional_naive()
    return pedido


async def registrar_cotacao(
    db: AsyncSession,
    usuario: dict,
    pedido: ComprasPedidoDB,
    payload: dict,
) -> ComprasCotacaoDB:
    unidade_cotacao_projeto = (
        pedido_segue_infraestrutura(pedido.tipo, getattr(pedido, "destino_compras", None))
        and pedido.status in {
            STATUS_RASCUNHO,
            STATUS_AGUARDANDO_COTACAO,
            STATUS_EM_COTACAO,
            STATUS_AGUARDANDO_ESCOLHA,
            STATUS_AGUARDANDO_UNIDADE,
            STATUS_AGUARDANDO_SEDE,
        }
        and not _sede(usuario)
    )
    unidade_hortifruti = (
        (pedido.tipo or "").strip().lower() == TIPO_HORTIFRUTI
        and not _sede(usuario)
        and pedido.status in {
            STATUS_RASCUNHO,
            STATUS_AGUARDANDO_COTACAO,
            STATUS_EM_COTACAO,
            STATUS_AGUARDANDO_ESCOLHA,
            STATUS_AGUARDANDO_UNIDADE,
            STATUS_AGUARDANDO_SEDE,
            STATUS_APROVADO,
        }
    )
    if not _sede(usuario) and not unidade_cotacao_projeto and not unidade_hortifruti:
        raise HTTPException(status_code=403, detail="Cotações de consumo são lançadas pela Sede.")
    if pedido.status not in {
        STATUS_RASCUNHO,
        STATUS_AGUARDANDO_COTACAO,
        STATUS_EM_COTACAO,
        STATUS_AGUARDANDO_ESCOLHA,
        STATUS_AGUARDANDO_UNIDADE,
        STATUS_AGUARDANDO_SEDE,
        STATUS_APROVADO,
        STATUS_ENVIADO,
    }:
        raise HTTPException(status_code=400, detail="Este pedido não aceita novas cotações.")

    nome = (payload.get("fornecedor_nome") or "").strip()
    fornecedor_id = payload.get("fornecedor_id")
    if fornecedor_id:
        fornecedor = (
            await db.execute(
                select(ComprasFornecedorDB).where(
                    ComprasFornecedorDB.id == fornecedor_id,
                    ComprasFornecedorDB.organizacao_id == pedido.organizacao_id,
                )
            )
        ).scalar_one_or_none()
        if not fornecedor or fornecedor.bloqueado or not fornecedor.ativo:
            raise HTTPException(status_code=400, detail="Fornecedor inválido ou bloqueado.")
        nome = nome or fornecedor.nome

    if not nome:
        raise HTTPException(status_code=400, detail="Informe o fornecedor.")

    valor = payload.get("valor_centavos")
    if valor is None and payload.get("valor_reais") is not None:
        valor = int(round(float(payload["valor_reais"]) * 100))
    valor = int(valor or 0)
    if valor < 0:
        raise HTTPException(status_code=400, detail="Valor da cotação inválido.")

    cotacao = ComprasCotacaoDB(
        pedido_id=pedido.id,
        fornecedor_id=fornecedor_id or None,
        fornecedor_nome=nome,
        fornecedor_contato=(payload.get("fornecedor_contato") or "").strip() or None,
        valor_centavos=valor,
        observacao=payload.get("observacao") or None,
        criado_por_id=_uid(usuario),
        ativa=True,
    )
    db.add(cotacao)
    if pedido.status == STATUS_AGUARDANDO_COTACAO:
        pedido.status = STATUS_EM_COTACAO
    pedido.atualizado_em = agora_operacional_naive()
    return cotacao


async def escolher_cotacao(
    db: AsyncSession,
    usuario: dict,
    pedido: ComprasPedidoDB,
    cotacao_id: str,
) -> ComprasPedidoDB:
    """Sede escolhe o vencedor. Em consumo e manutenção+Suprimentos, o projeto escolhe."""
    destino = getattr(pedido, "destino_compras", None)
    projeto_escolhe = pedido_projeto_escolhe_orcamento(pedido.tipo, destino) and not _sede(usuario)
    if projeto_escolhe:
        if not usuario_pode_aprovar_unidade(
            perfil=_perfil(usuario),
            compras_modulo_ativo=bool(usuario.get("compras_modulo_ativo")),
            is_manutencao=bool(usuario.get("is_manutencao")),
            org_compras_ativo=True,
        ):
            raise HTTPException(status_code=403, detail="Sem permissão para escolher o orçamento neste projeto.")
        if pedido.instituicao_id != usuario.get("instituicao_id") and not usuario.get("is_manutencao"):
            raise HTTPException(status_code=403, detail="A escolha do orçamento é do próprio projeto.")
    elif usuario_global_assina_orcamento(usuario):
        if (
            (pedido.tipo or "").strip().lower() not in TIPOS_COTACAO_PROJETO
            and not pedido_segue_infraestrutura(pedido.tipo, destino)
        ):
            raise HTTPException(
                status_code=403,
                detail="Esta autorização cobre bem/imobilizado, prestação de serviço e pedidos da Infraestrutura.",
            )
    elif not usuario_pode_aprovar_sede(
        perfil=_perfil(usuario),
        is_manutencao=bool(usuario.get("is_manutencao")),
    ):
        raise HTTPException(
            status_code=403,
            detail="Somente a Sede (ADM Compras) escolhe o orçamento vencedor.",
        )
    infra_deste = pedido_segue_infraestrutura(pedido.tipo, destino)
    classe_sede = perfil_adm_compras_sede(usuario)
    if not projeto_escolhe and not usuario_global_assina_orcamento(usuario) and not usuario_sede_pode_ver_tipo(
        perfil=_perfil(usuario),
        tipo=pedido.tipo,
        is_manutencao=bool(usuario.get("is_manutencao")),
        destino=destino,
    ) and not (infra_deste and classe_sede == "infraestrutura"):
        raise HTTPException(status_code=403, detail="Pedido fora do escopo da sua classe de Compras.")
    if pedido.status not in {
        STATUS_AGUARDANDO_SEDE,
        STATUS_EM_COTACAO,
        STATUS_AGUARDANDO_COTACAO,
        STATUS_AGUARDANDO_ESCOLHA,
        STATUS_AGUARDANDO_UNIDADE,
    }:
        raise HTTPException(
            status_code=400,
            detail="Não é possível escolher orçamento neste status do pedido.",
        )

    cotacoes = [c for c in await _cotacoes_do_pedido(db, pedido.id) if getattr(c, "ativa", True)]
    alvo = next((c for c in cotacoes if c.id == cotacao_id), None)
    if not alvo:
        raise HTTPException(status_code=404, detail="Cotação não encontrada.")

    anterior = next((c for c in cotacoes if c.escolhida), None)
    for cotacao in cotacoes:
        cotacao.escolhida = cotacao.id == cotacao_id

    quem = "Projeto" if projeto_escolhe else ("Infraestrutura" if infra_deste else "Sede")
    if anterior and anterior.id != alvo.id:
        texto = (
            f"{quem} revogou a escolha de {anterior.fornecedor_nome} e escolheu "
            f"{alvo.fornecedor_nome} (R$ {alvo.valor_centavos / 100:.2f}) como orçamento vencedor."
        )
    else:
        texto = (
            f"{quem} escolheu o orçamento vencedor: {alvo.fornecedor_nome} "
            f"(R$ {alvo.valor_centavos / 100:.2f})."
        )
    await registrar_evento_pedido(
        db,
        pedido_id=pedido.id,
        tipo=TIPO_EVENTO_OBSERVACAO,
        texto=texto,
        usuario_id=_uid(usuario),
        cotacao_id=alvo.id,
    )
    if anterior and anterior.id != alvo.id:
        await restaurar_orcamentos_originais_cotacao(db, anterior.id)
    await unificar_orcamentos_vencedor(db, usuario, pedido, alvo)

    status_antes = pedido.status
    status_novo = status_depois_de_escolher_cotacao(
        pedido.tipo,
        projeto_escolheu=projeto_escolhe,
        status_atual=status_antes,
        destino=destino,
    )
    if status_novo and status_novo != status_antes:
        if status_novo == STATUS_APROVADO and projeto_escolhe:
            agora_escolha = agora_operacional_naive()
            pedido.aprovado_unidade_por_id = _uid(usuario)
            pedido.aprovado_unidade_em = agora_escolha
        # Pós-reabertura (ou flag zerada): ao voltar para assinatura da Sede,
        # restaura o encaminhamento da unidade sem exigir novo "Enviar à Sede".
        if (
            status_novo == STATUS_AGUARDANDO_SEDE
            and not pedido.aprovado_unidade_em
            and not _pedido_escopo_sede(pedido)
        ):
            pedido.aprovado_unidade_em = pedido.submetido_em or agora_operacional_naive()
        pedido.status = status_novo
        if status_novo == STATUS_APROVADO:
            await registrar_evento_pedido(
                db,
                pedido_id=pedido.id,
                tipo=TIPO_EVENTO_STATUS,
                texto=(
                    f"{quem} escolheu o orçamento. "
                    + (
                        "A Infraestrutura pode enviar o pedido ao fornecedor."
                        if infra_deste
                        else "Suprimentos pode enviar o pedido ao fornecedor."
                    )
                ),
                usuario_id=_uid(usuario),
                cotacao_id=alvo.id,
                status_anterior=status_antes,
                status_novo=status_novo,
            )
        elif status_novo == STATUS_AGUARDANDO_SEDE:
            await registrar_evento_pedido(
                db,
                pedido_id=pedido.id,
                tipo=TIPO_EVENTO_STATUS,
                texto=f"{quem} escolheu o orçamento. Aguardando assinatura da Sede.",
                usuario_id=_uid(usuario),
                cotacao_id=alvo.id,
                status_anterior=status_antes,
                status_novo=status_novo,
            )
    pedido.atualizado_em = agora_operacional_naive()
    return pedido


async def revogar_escolha_cotacao(
    db: AsyncSession,
    usuario: dict,
    pedido: ComprasPedidoDB,
) -> ComprasPedidoDB:
    destino = getattr(pedido, "destino_compras", None)
    projeto_escolhe = pedido_projeto_escolhe_orcamento(pedido.tipo, destino) and not _sede(usuario)
    if projeto_escolhe:
        if not usuario_pode_aprovar_unidade(
            perfil=_perfil(usuario),
            compras_modulo_ativo=bool(usuario.get("compras_modulo_ativo")),
            is_manutencao=bool(usuario.get("is_manutencao")),
            org_compras_ativo=True,
        ):
            raise HTTPException(status_code=403, detail="Sem permissão para revogar a escolha neste projeto.")
    elif usuario_global_assina_orcamento(usuario):
        if (
            (pedido.tipo or "").strip().lower() not in TIPOS_COTACAO_PROJETO
            and not pedido_segue_infraestrutura(pedido.tipo, destino)
        ):
            raise HTTPException(
                status_code=403,
                detail="Esta autorização cobre bem/imobilizado, prestação de serviço e pedidos da Infraestrutura.",
            )
    elif not usuario_pode_aprovar_sede(
        perfil=_perfil(usuario),
        is_manutencao=bool(usuario.get("is_manutencao")),
    ):
        raise HTTPException(status_code=403, detail="Somente a Sede pode revogar a escolha.")
    if pedido.status not in {
        STATUS_AGUARDANDO_SEDE,
        STATUS_AGUARDANDO_UNIDADE,
        STATUS_AGUARDANDO_ESCOLHA,
    }:
        raise HTTPException(
            status_code=400,
            detail="Só é possível revogar enquanto o pedido aguarda escolha ou aprovação após a escolha.",
        )
    if (
        pedido.status == STATUS_AGUARDANDO_UNIDADE
        and not tipo_pula_aprovacao_sede(pedido.tipo)
        and not pedido_projeto_escolhe_orcamento(pedido.tipo, destino)
    ):
        raise HTTPException(
            status_code=400,
            detail="Neste tipo de pedido a revogação só ocorre enquanto aguarda a Sede.",
        )
    cotacoes = [c for c in await _cotacoes_do_pedido(db, pedido.id) if getattr(c, "ativa", True)]
    anterior = next((c for c in cotacoes if c.escolhida), None)
    if not anterior:
        raise HTTPException(status_code=400, detail="Não há orçamento escolhido para revogar.")
    for cotacao in cotacoes:
        cotacao.escolhida = False
    await restaurar_orcamentos_originais_cotacao(db, anterior.id)
    await registrar_evento_pedido(
        db,
        pedido_id=pedido.id,
        tipo=TIPO_EVENTO_OBSERVACAO,
        texto=(
            f"{'Projeto' if projeto_escolhe else 'Sede'} revogou a escolha do orçamento "
            f"({anterior.fornecedor_nome}). Escolha outro para seguir o fluxo."
        ),
        usuario_id=_uid(usuario),
        cotacao_id=anterior.id,
    )
    # Volta à escolha: consumo/hortifruti e também bem/serviço após reabertura.
    if tipo_eh_cotacao_sede(pedido.tipo) or pedido.status == STATUS_AGUARDANDO_SEDE:
        pedido.status = STATUS_AGUARDANDO_ESCOLHA
    pedido.atualizado_em = agora_operacional_naive()
    return pedido


async def aprovar_unidade(db: AsyncSession, usuario: dict, pedido: ComprasPedidoDB) -> ComprasPedidoDB:
    if _pedido_escopo_sede(pedido):
        raise HTTPException(status_code=400, detail="Pedido da Sede não passa por aprovação de unidade.")
    if not usuario_pode_aprovar_unidade(
        perfil=_perfil(usuario),
        compras_modulo_ativo=bool(usuario.get("compras_modulo_ativo")),
        is_manutencao=bool(usuario.get("is_manutencao")),
        org_compras_ativo=True,
    ):
        raise HTTPException(status_code=403, detail="Sem permissão para aprovar na unidade.")
    if pedido.instituicao_id != usuario.get("instituicao_id") and not usuario.get("is_manutencao"):
        raise HTTPException(status_code=403, detail="Aprovação da unidade só no próprio projeto.")
    if pedido.status != STATUS_AGUARDANDO_UNIDADE:
        raise HTTPException(status_code=400, detail="Pedido não está aguardando aprovação da unidade.")
    cotacoes = [c for c in await _cotacoes_do_pedido(db, pedido.id) if getattr(c, "ativa", True)]
    if not pedido_pronto_para_aprovacao_unidade(
        pedido.tipo,
        len(cotacoes),
        any(c.escolhida for c in cotacoes),
    ):
        raise HTTPException(status_code=400, detail="Cotação escolhida ainda não está completa.")
    pedido.aprovado_unidade_por_id = _uid(usuario)
    pedido.aprovado_unidade_em = agora_operacional_naive()
    if tipo_pula_aprovacao_sede(pedido.tipo) or (pedido.tipo or "").strip().lower() == TIPO_CONSUMO:
        pedido.status = STATUS_APROVADO
    else:
        pedido.status = STATUS_AGUARDANDO_SEDE
    pedido.atualizado_em = agora_operacional_naive()
    return pedido


async def aprovar_sede(db: AsyncSession, usuario: dict, pedido: ComprasPedidoDB) -> ComprasPedidoDB:
    if not usuario_pode_aprovar_sede(
        perfil=_perfil(usuario),
        is_manutencao=bool(usuario.get("is_manutencao")),
    ):
        raise HTTPException(status_code=403, detail="Somente ADM Compras aprova na Sede.")
    if pedido.status != STATUS_AGUARDANDO_SEDE and not hortifruti_aguardando_envio_suprimentos(
        pedido.tipo, pedido.status,
    ):
        raise HTTPException(status_code=400, detail="Pedido não está aguardando aprovação da Sede.")
    if sede_exige_aprovacao_previa_unidade(
        pedido.tipo,
        escopo_sede=_pedido_escopo_sede(pedido),
        aprovado_unidade=bool(pedido.aprovado_unidade_em),
    ):
        raise HTTPException(status_code=400, detail="A unidade precisa aprovar antes da Sede.")
    pedido.aprovado_sede_por_id = _uid(usuario)
    pedido.aprovado_sede_em = agora_operacional_naive()
    pedido.status = STATUS_APROVADO
    pedido.atualizado_em = agora_operacional_naive()
    return pedido


async def enviar_fornecedor(db: AsyncSession, usuario: dict, pedido: ComprasPedidoDB) -> ComprasPedidoDB:
    await exigir_compra_liberada_infra(db, pedido)
    if tipo_eh_cotacao_projeto(pedido.tipo):
        if not _sede(usuario):
            if not usuario_pode_pedir(
                perfil=_perfil(usuario),
                compras_modulo_ativo=bool(usuario.get("compras_modulo_ativo")),
                is_manutencao=bool(usuario.get("is_manutencao")),
                org_compras_ativo=True,
            ):
                raise HTTPException(status_code=403, detail="Sem permissão para enviar ao fornecedor.")
            if pedido.instituicao_id != usuario.get("instituicao_id") and not usuario.get("is_manutencao"):
                raise HTTPException(status_code=403, detail="Envio ao fornecedor só no próprio projeto.")
    else:
        exigir_sede(usuario)
    if pedido.status != STATUS_APROVADO:
        cotacoes_ativas = [
            c for c in await _cotacoes_do_pedido(db, pedido.id) if getattr(c, "ativa", True)
        ]
        pares_escolha = (await _registros_escolha_por_pedido(db, [pedido.id])).get(pedido.id) or []
        if consumo_escolha_libera_envio_suprimentos(
            pedido.tipo,
            pedido.status,
            tem_escolhida=any(c.escolhida for c in cotacoes_ativas),
            destino=getattr(pedido, "destino_compras", None),
        ) and quem_registrou_escolha_vigente([texto for texto, _uid_ev in pares_escolha]) == "projeto":
            # Pedidos em que o projeto já escolheu e o status ficou em aguardando unidade.
            status_antes = pedido.status
            if not pedido.aprovado_unidade_em:
                pedido.aprovado_unidade_em = agora_operacional_naive()
            pedido.status = STATUS_APROVADO
            await registrar_evento_pedido(
                db,
                pedido_id=pedido.id,
                tipo=TIPO_EVENTO_STATUS,
                texto=(
                    "Escolha do projeto liberou o envio. "
                    "Suprimentos segue com o pedido ao fornecedor."
                ),
                usuario_id=_uid(usuario),
                status_anterior=status_antes,
                status_novo=STATUS_APROVADO,
            )
        else:
            if tipo_eh_cotacao_projeto(pedido.tipo):
                detalhe = "Envio ao fornecedor só após assinatura/aprovação da Sede."
            elif tipo_pula_aprovacao_sede(pedido.tipo):
                detalhe = "Envio ao fornecedor só após a aprovação da unidade."
            elif pedido_projeto_escolhe_orcamento(
                pedido.tipo, getattr(pedido, "destino_compras", None)
            ):
                detalhe = "Envio ao fornecedor só depois que o projeto escolher o orçamento."
            else:
                detalhe = "Envio ao fornecedor só após as duas aprovações."
            raise HTTPException(status_code=400, detail=detalhe)
    await gerar_pedido_compra(db, usuario, pedido)
    pedido.status = STATUS_ENVIADO
    pedido.enviado_em = agora_operacional_naive()
    pedido.enviado_por_id = _uid(usuario)
    pedido.atualizado_em = agora_operacional_naive()
    await registrar_evento_pedido(
        db,
        pedido_id=pedido.id,
        tipo=TIPO_EVENTO_STATUS,
        texto="Pedido enviado ao fornecedor.",
        usuario_id=_uid(usuario),
        status_anterior=STATUS_APROVADO,
        status_novo=STATUS_ENVIADO,
    )
    return pedido


TEXTO_COMPRA_DIRETA = "Compra direta sem envio de e-mail."


async def registrar_compra_direta(
    db: AsyncSession,
    usuario: dict,
    pedido: ComprasPedidoDB,
) -> ComprasPedidoDB:
    """Bem, serviço ou manutenção de infraestrutura seguem sem e-mail ao fornecedor."""
    if not pedido_segue_infraestrutura(pedido.tipo, getattr(pedido, "destino_compras", None)):
        raise HTTPException(
            status_code=400,
            detail="Compra direta sem e-mail vale para bem, serviço e manutenção de infraestrutura.",
        )
    if not _sede(usuario):
        if not usuario_pode_pedir(
            perfil=_perfil(usuario),
            compras_modulo_ativo=bool(usuario.get("compras_modulo_ativo")),
            is_manutencao=bool(usuario.get("is_manutencao")),
            org_compras_ativo=True,
        ):
            raise HTTPException(status_code=403, detail="Sem permissão para registrar a compra direta.")
        if pedido.instituicao_id != usuario.get("instituicao_id") and not usuario.get("is_manutencao"):
            raise HTTPException(status_code=403, detail="Compra direta só no próprio projeto.")
    if pedido.status not in {STATUS_APROVADO, STATUS_ENVIADO}:
        raise HTTPException(
            status_code=400,
            detail="A compra direta fica disponível depois da assinatura da Sede.",
        )
    await exigir_compra_liberada_infra(db, pedido)
    ja_registrou = (
        await db.execute(
            select(ComprasPedidoEventoDB.id).where(
                ComprasPedidoEventoDB.pedido_id == pedido.id,
                ComprasPedidoEventoDB.texto.like(f"{TEXTO_COMPRA_DIRETA}%"),
            )
        )
    ).first()
    if ja_registrou:
        return pedido
    status_antes = pedido.status
    if pedido.status == STATUS_APROVADO:
        await gerar_pedido_compra(db, usuario, pedido)
        pedido.status = STATUS_ENVIADO
        pedido.enviado_em = agora_operacional_naive()
        pedido.enviado_por_id = _uid(usuario)
    pedido.atualizado_em = agora_operacional_naive()
    await registrar_evento_pedido(
        db,
        pedido_id=pedido.id,
        tipo=TIPO_EVENTO_STATUS,
        texto=(
            f"{TEXTO_COMPRA_DIRETA} "
            "A compra segue sem mensagem ao fornecedor e o processo fica pronto para a nota fiscal."
        ),
        usuario_id=_uid(usuario),
        status_anterior=status_antes,
        status_novo=pedido.status,
    )
    return pedido


async def receber_pedido(
    db: AsyncSession,
    usuario: dict,
    pedido: ComprasPedidoDB,
    payload: dict,
) -> ComprasPedidoDB:
    if not usuario_pode_aprovar_unidade(
        perfil=_perfil(usuario),
        compras_modulo_ativo=bool(usuario.get("compras_modulo_ativo")),
        is_manutencao=bool(usuario.get("is_manutencao")),
        org_compras_ativo=True,
    ) and not _sede(usuario):
        raise HTTPException(status_code=403, detail="Sem permissão para conferir o recebimento.")
    if not _sede(usuario):
        if _pedido_escopo_sede(pedido):
            raise HTTPException(status_code=403, detail="Recebimento da Sede só pela matriz.")
        if pedido.instituicao_id != usuario.get("instituicao_id"):
            raise HTTPException(status_code=403, detail="Recebimento só na unidade do pedido.")
    return await encerrar_pedido(db, usuario, pedido, payload)


async def cancelar_pedido(
    db: AsyncSession,
    usuario: dict,
    pedido: ComprasPedidoDB,
    motivo: Optional[str],
) -> ComprasPedidoDB:
    if pedido.status in {STATUS_RECEBIDO, STATUS_IMPRIMIR_NF, STATUS_CANCELADO, STATUS_REPROVADO}:
        raise HTTPException(status_code=400, detail="Este pedido não pode ser cancelado.")
    if not _sede(usuario):
        if _pedido_escopo_sede(pedido):
            raise HTTPException(status_code=403, detail="Sem permissão para cancelar.")
        if pedido.instituicao_id != usuario.get("instituicao_id"):
            raise HTTPException(status_code=403, detail="Sem permissão para cancelar.")
    if not _sede(usuario) and pedido.status not in {
        STATUS_RASCUNHO,
        STATUS_AGUARDANDO_NF,
        STATUS_AGUARDANDO_ASSINATURA_NF,
        STATUS_AGUARDANDO_COTACAO,
    }:
        raise HTTPException(
            status_code=403,
            detail="A unidade só cancela rascunho, emergência antes do pagamento ou pedido ainda sem cotação.",
        )
    texto = (motivo or "").strip()
    if not texto:
        raise HTTPException(status_code=400, detail="Informe o motivo do cancelamento.")
    anterior = pedido.status
    pedido.status_anterior = anterior
    pedido.status = STATUS_CANCELADO
    pedido.cancelado_em = agora_operacional_naive()
    pedido.cancelado_por_id = _uid(usuario)
    pedido.motivo_cancelamento = texto
    pedido.atualizado_em = agora_operacional_naive()
    await registrar_evento_pedido(
        db,
        pedido_id=pedido.id,
        tipo=TIPO_EVENTO_STATUS,
        texto=texto,
        usuario_id=_uid(usuario),
        status_anterior=anterior,
        status_novo=STATUS_CANCELADO,
    )
    return pedido


async def excluir_rascunho_pedido(db: AsyncSession, usuario: dict, pedido: ComprasPedidoDB) -> None:
    if not _sede(usuario):
        if _pedido_escopo_sede(pedido):
            raise HTTPException(status_code=403, detail="Sem permissão para excluir.")
        if pedido.instituicao_id != usuario.get("instituicao_id"):
            raise HTTPException(status_code=403, detail="Sem permissão para excluir.")
    qtd_cotacoes = len(
        (
            await db.execute(
                select(ComprasCotacaoDB.id).where(ComprasCotacaoDB.pedido_id == pedido.id)
            )
        ).scalars().all()
    )
    qtd_anexos = len(
        (
            await db.execute(
                select(ComprasPedidoAnexoDB.id).where(ComprasPedidoAnexoDB.pedido_id == pedido.id)
            )
        ).scalars().all()
    )
    qtd_eventos = len(
        (
            await db.execute(
                select(ComprasPedidoEventoDB.id).where(ComprasPedidoEventoDB.pedido_id == pedido.id)
            )
        ).scalars().all()
    )
    qtd_notas = len(
        (
            await db.execute(
                select(ComprasPedidoNotaFiscalDB.id).where(
                    ComprasPedidoNotaFiscalDB.pedido_id == pedido.id
                )
            )
        ).scalars().all()
    )
    if not pedido_rascunho_pode_excluir(
        status=pedido.status,
        qtd_cotacoes=qtd_cotacoes,
        qtd_anexos=qtd_anexos,
        qtd_eventos=qtd_eventos,
        qtd_notas=qtd_notas,
    ):
        raise HTTPException(
            status_code=400,
            detail="Este pedido já tem tramitação. Use Cancelar e informe o motivo.",
        )
    await db.execute(delete(ComprasPedidoItemDB).where(ComprasPedidoItemDB.pedido_id == pedido.id))
    await db.flush()
    await db.delete(pedido)


async def excluir_pedido_cancelado(db: AsyncSession, usuario: dict, pedido: ComprasPedidoDB) -> None:
    """Infraestrutura e Suprimentos excluem pedidos cancelados da própria lista."""
    if pedido.status != STATUS_CANCELADO:
        raise HTTPException(status_code=400, detail="Só é possível excluir pedido cancelado.")
    classe = perfil_adm_compras_sede(usuario)
    manutencao = bool(usuario.get("is_manutencao"))
    infra = pedido_segue_infraestrutura(pedido.tipo, getattr(pedido, "destino_compras", None))
    if infra:
        if classe != "infraestrutura" and not manutencao:
            raise HTTPException(status_code=403, detail="Somente a Infraestrutura exclui cancelados desta lista.")
    else:
        if classe != "suprimentos" and not manutencao:
            raise HTTPException(status_code=403, detail="Somente Suprimentos exclui cancelados desta lista.")
    await _apagar_pedido_compras_e_filhos(db, pedido)


async def _apagar_pedido_compras_e_filhos(db: AsyncSession, pedido: ComprasPedidoDB) -> None:
    """Remove pedido e registros ligados. Usado para cancelados de Infraestrutura."""
    evento_ids = list(
        (
            await db.execute(
                select(ComprasPedidoEventoDB.id).where(ComprasPedidoEventoDB.pedido_id == pedido.id)
            )
        ).scalars().all()
    )
    if evento_ids:
        await db.execute(
            delete(ComprasPedidoEventoRevisaoDB).where(
                ComprasPedidoEventoRevisaoDB.evento_id.in_(evento_ids)
            )
        )
    await db.execute(
        update(ComprasPatrimonioDB)
        .where(ComprasPatrimonioDB.pedido_id == pedido.id)
        .values(pedido_id=None)
    )
    await db.execute(
        delete(ComprasPedidoNotaFiscalDB).where(ComprasPedidoNotaFiscalDB.pedido_id == pedido.id)
    )
    await db.execute(
        delete(ComprasPedidoEventoDB).where(ComprasPedidoEventoDB.pedido_id == pedido.id)
    )
    await db.execute(
        delete(ComprasPedidoAnexoDB).where(ComprasPedidoAnexoDB.pedido_id == pedido.id)
    )
    await db.execute(delete(ComprasCotacaoDB).where(ComprasCotacaoDB.pedido_id == pedido.id))
    await db.execute(delete(ComprasPedidoItemDB).where(ComprasPedidoItemDB.pedido_id == pedido.id))
    await db.flush()
    await db.delete(pedido)


async def apagar_pedidos_cancelados_infra(db: AsyncSession, *, organizacao_id: Optional[str] = None) -> dict:
    """Apaga de verdade os pedidos cancelados que seguem Infraestrutura."""
    filtros = [ComprasPedidoDB.status == STATUS_CANCELADO]
    if organizacao_id:
        filtros.append(ComprasPedidoDB.organizacao_id == organizacao_id)
    rows = list((await db.execute(select(ComprasPedidoDB).where(*filtros))).scalars().all())
    apagados = []
    for pedido in rows:
        if not pedido_segue_infraestrutura(pedido.tipo, getattr(pedido, "destino_compras", None)):
            continue
        apagados.append({
            "id": pedido.id,
            "tipo": pedido.tipo,
            "instituicao_id": pedido.instituicao_id,
            "titulo": getattr(pedido, "titulo", None) or getattr(pedido, "info_pedido", None),
        })
        await _apagar_pedido_compras_e_filhos(db, pedido)
    return {"apagados": len(apagados), "itens": apagados}


def _aplicar_caixa_alta_campo(obj, campo: str) -> bool:
    atual = getattr(obj, campo, None)
    if not atual:
        return False
    nova = texto_cadastro_caixa_alta(atual)
    if nova and nova != atual:
        setattr(obj, campo, nova)
        return True
    return False


async def sanitizar_cadastros_compras_caixa_alta(db: AsyncSession, *, organizacao_id: Optional[str] = None) -> dict:
    """Força cadastros e textos de pedidos em caixa alta."""
    filtros_org = []
    if organizacao_id:
        filtros_org.append(organizacao_id)

    def _where(modelo, campo_org="organizacao_id"):
        if organizacao_id:
            return select(modelo).where(getattr(modelo, campo_org) == organizacao_id)
        return select(modelo)

    n_itens = n_forn = n_cat = n_fontes = n_pedidos = n_linhas = n_cotacoes = n_patrimonio = 0
    for item in (await db.execute(_where(ComprasItemConsumoDB))).scalars().all():
        mudou = _aplicar_caixa_alta_campo(item, "descricao")
        mudou = _aplicar_caixa_alta_campo(item, "marca_preferencial") or mudou
        mudou = _aplicar_caixa_alta_campo(item, "embalagem") or mudou
        mudou = _aplicar_caixa_alta_campo(item, "sinonimos") or mudou
        mudou = _aplicar_caixa_alta_campo(item, "observacao") or mudou
        if mudou:
            n_itens += 1
    for forn in (await db.execute(_where(ComprasFornecedorDB))).scalars().all():
        mudou = False
        for campo in (
            "nome",
            "segmento",
            "contato",
            "logradouro",
            "complemento",
            "bairro",
            "cidade",
            "observacao",
        ):
            mudou = _aplicar_caixa_alta_campo(forn, campo) or mudou
        if mudou:
            n_forn += 1
    for cat in (await db.execute(_where(ComprasCategoriaDB))).scalars().all():
        if _aplicar_caixa_alta_campo(cat, "nome"):
            n_cat += 1
    for fonte in (await db.execute(_where(ComprasFonteRecursoDB))).scalars().all():
        if _aplicar_caixa_alta_campo(fonte, "nome"):
            n_fontes += 1
    pedidos = list((await db.execute(_where(ComprasPedidoDB))).scalars().all())
    ids = [p.id for p in pedidos]
    for pedido in pedidos:
        mudou = False
        for campo in (
            "titulo",
            "info_pedido",
            "observacao",
            "justificativa",
            "local_texto",
            "defeito",
            "escopo_servico",
            "fornecedor_pedido_nome",
            "fornecedor_pedido_info",
        ):
            mudou = _aplicar_caixa_alta_campo(pedido, campo) or mudou
        if mudou:
            n_pedidos += 1
    if ids:
        for linha in (
            await db.execute(select(ComprasPedidoItemDB).where(ComprasPedidoItemDB.pedido_id.in_(ids)))
        ).scalars().all():
            mudou = _aplicar_caixa_alta_campo(linha, "descricao")
            mudou = _aplicar_caixa_alta_campo(linha, "marca_preferencial") or mudou
            mudou = _aplicar_caixa_alta_campo(linha, "embalagem") or mudou
            mudou = _aplicar_caixa_alta_campo(linha, "observacao") or mudou
            if mudou:
                n_linhas += 1
        for cotacao in (
            await db.execute(select(ComprasCotacaoDB).where(ComprasCotacaoDB.pedido_id.in_(ids)))
        ).scalars().all():
            if _aplicar_caixa_alta_campo(cotacao, "fornecedor_nome"):
                n_cotacoes += 1
    for bem in (await db.execute(_where(ComprasPatrimonioDB))).scalars().all():
        mudou = False
        for campo in (
            "descricao",
            "localizacao",
            "documento_nf",
            "departamento",
            "observacao",
            "motivo_baixa",
        ):
            mudou = _aplicar_caixa_alta_campo(bem, campo) or mudou
        if mudou:
            n_patrimonio += 1
    return {
        "itens": n_itens,
        "fornecedores": n_forn,
        "categorias": n_cat,
        "fontes": n_fontes,
        "pedidos": n_pedidos,
        "itens_pedido": n_linhas,
        "cotacoes": n_cotacoes,
        "patrimonio": n_patrimonio,
    }


async def salvar_janela(
    db: AsyncSession,
    usuario: dict,
    payload: dict,
) -> ComprasJanelaDB:
    exigir_sede(usuario)
    competencia = normalizar_competencia(payload.get("competencia") or "")
    data_inicio = date.fromisoformat(str(payload["data_inicio"]))
    data_fim = date.fromisoformat(str(payload["data_fim"]))
    try:
        validar_periodo_janela(competencia=competencia, data_inicio=data_inicio, data_fim=data_fim)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    janela = await _janela_da_competencia(db, _org_id(usuario), competencia)
    if not janela:
        janela = ComprasJanelaDB(
            organizacao_id=_org_id(usuario),
            competencia=competencia,
            data_inicio=data_inicio,
            data_fim=data_fim,
            criado_por_id=_uid(usuario),
        )
        db.add(janela)
    else:
        janela.data_inicio = data_inicio
        janela.data_fim = data_fim
        janela.atualizado_em = agora_operacional_naive()
    return janela


async def excluir_janela(db: AsyncSession, usuario: dict, janela_id: str) -> None:
    exigir_sede(usuario)
    janela = (
        await db.execute(
            select(ComprasJanelaDB).where(
                ComprasJanelaDB.id == janela_id,
                ComprasJanelaDB.organizacao_id == _org_id(usuario),
            )
        )
    ).scalar_one_or_none()
    if not janela:
        raise HTTPException(status_code=404, detail="Janela não encontrada.")
    await db.execute(
        delete(ComprasJanelaLiberacaoDB).where(ComprasJanelaLiberacaoDB.janela_id == janela.id)
    )
    await db.delete(janela)


async def listar_janelas(db: AsyncSession, usuario: dict) -> dict:
    hoje = data_operacional()
    rows = (
        await db.execute(
            select(ComprasJanelaDB)
            .where(ComprasJanelaDB.organizacao_id == _org_id(usuario))
            .order_by(ComprasJanelaDB.competencia.asc())
        )
    ).scalars().all()
    sede = _sede(usuario)
    inst_id = usuario.get("instituicao_id")
    saida = []
    for janela in rows:
        libs = (
            await db.execute(
                select(ComprasJanelaLiberacaoDB).where(
                    ComprasJanelaLiberacaoDB.janela_id == janela.id
                )
            )
        ).scalars().all()
        liberado_projeto = bool(inst_id and any(lib.instituicao_id == inst_id for lib in libs))
        situacao = status_janela(hoje=hoje, data_inicio=janela.data_inicio, data_fim=janela.data_fim)
        saida.append({
            "id": janela.id,
            "competencia": janela.competencia,
            "data_inicio": janela.data_inicio.isoformat(),
            "data_fim": janela.data_fim.isoformat(),
            "dias_liberados": [d.isoformat() for d in dias_liberados_janela(janela.data_inicio, janela.data_fim)],
            "status": situacao,
            "aberta_hoje": janela_consumo_aberta(
                hoje=hoje,
                data_inicio=janela.data_inicio,
                data_fim=janela.data_fim,
                liberacao_projeto=liberado_projeto,
            ),
            "liberado_projeto": liberado_projeto,
            "liberacoes": [
                {
                    "id": lib.id,
                    "instituicao_id": lib.instituicao_id,
                    "motivo": lib.motivo,
                }
                for lib in libs
            ] if sede else [],
        })
    return {"hoje": hoje.isoformat(), "itens": saida}


async def publicar_janelas_ano(
    db: AsyncSession,
    usuario: dict,
    ano: int,
    *,
    semana: int = 2,
) -> dict:
    exigir_sede(usuario)
    if ano < 2020 or ano > 2100:
        raise HTTPException(status_code=400, detail="Ano inválido.")
    if semana not in (1, 2, 3, 4):
        raise HTTPException(status_code=400, detail="Semana deve ser 1, 2, 3 ou 4.")
    criadas = existentes = 0
    for mes in range(1, 13):
        competencia = f"{ano:04d}-{mes:02d}"
        if await _janela_da_competencia(db, _org_id(usuario), competencia):
            existentes += 1
            continue
        try:
            inicio, fim = periodo_semana_util_mes(ano, mes, semana)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        await salvar_janela(
            db,
            usuario,
            {
                "competencia": competencia,
                "data_inicio": inicio.isoformat(),
                "data_fim": fim.isoformat(),
            },
        )
        criadas += 1
    return {"ano": ano, "semana": semana, "criadas": criadas, "existentes": existentes}


async def processar_envios_automaticos(db: AsyncSession) -> dict:
    hoje = data_operacional()
    pedidos = (
        await db.execute(
            select(ComprasPedidoDB).where(
                ComprasPedidoDB.status == STATUS_RASCUNHO,
                ComprasPedidoDB.envio_automatico == True,
                ComprasPedidoDB.tipo == TIPO_CONSUMO,
            )
        )
    ).scalars().all()
    enviados = ignorados = 0
    for pedido in pedidos:
        try:
            await submeter_pedido(db, {"organizacao_id": pedido.organizacao_id}, pedido)
            enviados += 1
        except HTTPException:
            ignorados += 1
        except Exception:
            ignorados += 1
    if enviados:
        await db.commit()
    return {"hoje": hoje.isoformat(), "enviados": enviados, "ignorados": ignorados}


async def liberar_unidade_janela(
    db: AsyncSession,
    usuario: dict,
    janela_id: str,
    instituicao_id: str,
    motivo: Optional[str],
) -> ComprasJanelaLiberacaoDB:
    exigir_sede(usuario)
    janela = (
        await db.execute(
            select(ComprasJanelaDB).where(
                ComprasJanelaDB.id == janela_id,
                ComprasJanelaDB.organizacao_id == _org_id(usuario),
            )
        )
    ).scalar_one_or_none()
    if not janela:
        raise HTTPException(status_code=404, detail="Janela não encontrada.")
    existente = (
        await db.execute(
            select(ComprasJanelaLiberacaoDB).where(
                ComprasJanelaLiberacaoDB.janela_id == janela.id,
                ComprasJanelaLiberacaoDB.instituicao_id == instituicao_id,
            )
        )
    ).scalar_one_or_none()
    if existente:
        existente.motivo = motivo or existente.motivo
        return existente
    lib = ComprasJanelaLiberacaoDB(
        janela_id=janela.id,
        instituicao_id=instituicao_id,
        motivo=motivo,
        liberado_por_id=_uid(usuario),
    )
    db.add(lib)
    return lib


async def _mapa_projetos_fornecedores(
    db: AsyncSession,
    fornecedor_ids: list[str],
) -> dict[str, list[dict]]:
    if not fornecedor_ids:
        return {}
    vinculos = (
        await db.execute(
            select(
                ComprasFornecedorProjetoDB.fornecedor_id,
                ComprasFornecedorProjetoDB.instituicao_id,
                InstituicaoDB.nome_fantasia,
            )
            .join(InstituicaoDB, InstituicaoDB.id == ComprasFornecedorProjetoDB.instituicao_id)
            .where(ComprasFornecedorProjetoDB.fornecedor_id.in_(fornecedor_ids))
            .order_by(InstituicaoDB.nome_fantasia.asc())
        )
    ).all()
    mapa: dict[str, list[dict]] = {}
    for fornecedor_id, instituicao_id, nome in vinculos:
        mapa.setdefault(fornecedor_id, []).append({"id": instituicao_id, "nome": nome})
    return mapa


def _serializar_fornecedor(
    f: ComprasFornecedorDB,
    projetos: Optional[list[dict]] = None,
    categoria_ids: Optional[list[str]] = None,
) -> dict:
    lista_projetos = projetos if projetos is not None else []
    ids_cat = list(categoria_ids or [])
    if f.categoria_id and f.categoria_id not in ids_cat:
        ids_cat.insert(0, f.categoria_id)
    atende_geral = bool(getattr(f, "atende_geral", True))
    rotulo = montar_rotulo_projetos(
        atende_geral=atende_geral,
        nomes=[p["nome"] for p in lista_projetos],
    )
    return {
        "id": f.id,
        "categoria_id": f.categoria_id or (ids_cat[0] if ids_cat else None),
        "categoria_ids": ids_cat,
        "nome": f.nome,
        "cnpj": f.cnpj,
        "segmento": f.segmento,
        "contato": f.contato,
        "telefone": f.telefone,
        "email": f.email,
        "email_empresa": f.email_empresa,
        "cep": f.cep,
        "logradouro": f.logradouro,
        "numero": f.numero,
        "complemento": f.complemento,
        "bairro": f.bairro,
        "cidade": f.cidade,
        "uf": f.uf,
        "atende_geral": atende_geral,
        "prazo_entrega_dias": getattr(f, "prazo_entrega_dias", None),
        "projeto_ids": [p["id"] for p in lista_projetos],
        "projetos": lista_projetos,
        "projetos_atendidos": rotulo or f.projetos_atendidos,
        "ativo": bool(f.ativo),
        "bloqueado": bool(f.bloqueado),
        "observacao": f.observacao,
    }


async def listar_fornecedores(db: AsyncSession, usuario: dict, ativos: Optional[bool] = None) -> list[dict]:
    filtros = [ComprasFornecedorDB.organizacao_id == _org_id(usuario)]
    if ativos is True:
        filtros.append(ComprasFornecedorDB.ativo.is_(True))
        filtros.append(ComprasFornecedorDB.bloqueado.is_(False))
    rows = (
        await db.execute(
            select(ComprasFornecedorDB)
            .where(*filtros)
            .order_by(ComprasFornecedorDB.nome.asc())
        )
    ).scalars().all()
    mapa_projetos = await _mapa_projetos_fornecedores(db, [f.id for f in rows])
    mapa_cats = await _mapa_categorias_fornecedores(db, [f.id for f in rows])
    return [
        _serializar_fornecedor(f, mapa_projetos.get(f.id, []), mapa_cats.get(f.id, []))
        for f in rows
    ]


async def _mapa_categorias_fornecedores(db: AsyncSession, fornecedor_ids: list[str]) -> dict[str, list[str]]:
    if not fornecedor_ids:
        return {}
    vinculos = (
        await db.execute(
            select(
                ComprasFornecedorCategoriaDB.fornecedor_id,
                ComprasFornecedorCategoriaDB.categoria_id,
            ).where(ComprasFornecedorCategoriaDB.fornecedor_id.in_(fornecedor_ids))
        )
    ).all()
    mapa: dict[str, list[str]] = defaultdict(list)
    for fornecedor_id, categoria_id in vinculos:
        if categoria_id and categoria_id not in mapa[fornecedor_id]:
            mapa[fornecedor_id].append(categoria_id)
    return mapa


async def _sync_categorias_fornecedor(
    db: AsyncSession,
    fornecedor: ComprasFornecedorDB,
    categoria_ids: list[str],
    org_id: str,
) -> None:
    """Substitui os vínculos de categoria pelo conjunto informado (já filtrado pelo caller)."""
    limpos: list[str] = []
    visto: set[str] = set()
    for cid in categoria_ids:
        token = (cid or "").strip()
        if not token or token in visto:
            continue
        visto.add(token)
        limpos.append(token)
    if limpos:
        validos = {
            row[0]
            for row in (
                await db.execute(
                    select(ComprasCategoriaDB.id).where(
                        ComprasCategoriaDB.organizacao_id == org_id,
                        ComprasCategoriaDB.id.in_(limpos),
                    )
                )
            ).all()
        }
        limpos = [cid for cid in limpos if cid in validos]
    await db.execute(
        delete(ComprasFornecedorCategoriaDB).where(
            ComprasFornecedorCategoriaDB.fornecedor_id == fornecedor.id
        )
    )
    for cid in limpos:
        db.add(ComprasFornecedorCategoriaDB(fornecedor_id=fornecedor.id, categoria_id=cid))
    fornecedor.categoria_id = limpos[0] if limpos else None


async def _sync_projetos_fornecedor(
    db: AsyncSession,
    fornecedor: ComprasFornecedorDB,
    *,
    atende_geral: bool,
    projeto_ids: list[str],
    org_id: str,
) -> list[dict]:
    limpos = []
    visto: set[str] = set()
    for inst_id in projeto_ids:
        token = (inst_id or "").strip()
        if not token or token in visto:
            continue
        visto.add(token)
        limpos.append(token)

    if not atende_geral and limpos:
        validos = (
            await db.execute(
                select(InstituicaoDB.id, InstituicaoDB.nome_fantasia).where(
                    InstituicaoDB.organizacao_id == org_id,
                    InstituicaoDB.id.in_(limpos),
                )
            )
        ).all()
        if len(validos) != len(limpos):
            raise HTTPException(status_code=400, detail="Projeto inválido para esta organização.")
        limpos = [inst_id for inst_id, _ in validos]
    elif not atende_geral and not limpos:
        raise HTTPException(
            status_code=400,
            detail="Selecione ao menos um projeto ou marque GERAL (toda organização).",
        )
    else:
        limpos = []

    await db.execute(
        delete(ComprasFornecedorProjetoDB).where(
            ComprasFornecedorProjetoDB.fornecedor_id == fornecedor.id
        )
    )
    projetos: list[dict] = []
    if not atende_geral:
        nomes_map = dict(
            (
                await db.execute(
                    select(InstituicaoDB.id, InstituicaoDB.nome_fantasia).where(
                        InstituicaoDB.id.in_(limpos)
                    )
                )
            ).all()
        )
        for inst_id in limpos:
            db.add(
                ComprasFornecedorProjetoDB(
                    fornecedor_id=fornecedor.id,
                    instituicao_id=inst_id,
                    criado_em=agora_operacional_naive(),
                )
            )
            projetos.append({"id": inst_id, "nome": nomes_map.get(inst_id) or inst_id})

    fornecedor.atende_geral = atende_geral
    fornecedor.projetos_atendidos = montar_rotulo_projetos(
        atende_geral=atende_geral,
        nomes=[p["nome"] for p in projetos],
    ) or None
    return projetos


async def salvar_fornecedor(db: AsyncSession, usuario: dict, payload: dict, fornecedor_id: Optional[str] = None):
    exigir_cadastro_mestre_compras(usuario)
    nome = texto_cadastro_caixa_alta(payload.get("nome"))
    if not nome:
        raise HTTPException(status_code=400, detail="Nome do fornecedor obrigatório.")
    if fornecedor_id:
        fornecedor = (
            await db.execute(
                select(ComprasFornecedorDB).where(
                    ComprasFornecedorDB.id == fornecedor_id,
                    ComprasFornecedorDB.organizacao_id == _org_id(usuario),
                )
            )
        ).scalar_one_or_none()
        if not fornecedor:
            raise HTTPException(status_code=404, detail="Fornecedor não encontrado.")
    else:
        # UUID antecipado: vínculos projeto/categoria precisam do id antes do flush.
        fornecedor = ComprasFornecedorDB(id=get_uuid(), organizacao_id=_org_id(usuario))
        db.add(fornecedor)
    fornecedor.nome = nome
    ids_cat = payload.get("categoria_ids")
    if isinstance(ids_cat, str):
        ids_cat = [p.strip() for p in ids_cat.split(",") if p.strip()]
    if ids_cat is None:
        ids_cat = [payload.get("categoria_id")] if payload.get("categoria_id") else []
    # categoria_id só após validar na sync (evita FK inválida no flush intermediário)
    prazo = payload.get("prazo_entrega_dias")
    if prazo in (None, ""):
        fornecedor.prazo_entrega_dias = None
    else:
        try:
            dias = int(prazo)
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail="Prazo de entrega inválido.")
        if dias < 0 or dias > 365:
            raise HTTPException(status_code=400, detail="Prazo de entrega deve ser entre 0 e 365 dias.")
        fornecedor.prazo_entrega_dias = dias
    fornecedor.cnpj = payload.get("cnpj") or None
    fornecedor.segmento = payload.get("segmento") or None
    contato_sanitizado, _ = sanitizar_campos_contato_fornecedor({
        "contato": payload.get("contato"),
        "telefone": payload.get("telefone"),
        "email": payload.get("email"),
        "email_empresa": payload.get("email_empresa"),
        "cep": payload.get("cep"),
        "logradouro": payload.get("logradouro"),
        "numero": payload.get("numero"),
        "bairro": payload.get("bairro"),
        "cidade": payload.get("cidade"),
        "observacao": payload.get("observacao") or fornecedor.observacao,
    })
    if contato_sanitizado.get("email") and not email_fornecedor_valido(contato_sanitizado["email"]):
        raise HTTPException(status_code=400, detail="E-mail do representante inválido.")
    if contato_sanitizado.get("email_empresa") and not email_fornecedor_valido(contato_sanitizado["email_empresa"]):
        raise HTTPException(status_code=400, detail="E-mail da empresa inválido.")
    if contato_sanitizado.get("cep") and not cep_fornecedor_valido(contato_sanitizado["cep"]):
        raise HTTPException(status_code=400, detail="CEP inválido.")
    fornecedor.contato = contato_sanitizado.get("contato") or None
    telefone_bruto = contato_sanitizado.get("telefone")
    if telefone_bruto and str(telefone_bruto).strip():
        tel_principal, tel_extras = sanitizar_telefone_compras(telefone_bruto)
        if not tel_principal:
            raise HTTPException(
                status_code=400,
                detail="Telefone inválido. Informe DDD e número completos (SP: 11).",
            )
        fornecedor.telefone = tel_principal
        if tel_extras:
            extras_txt = " / ".join(formatar_telefone_compras(t) for t in tel_extras)
            obs_atual = contato_sanitizado.get("observacao") or ""
            if extras_txt not in obs_atual:
                obs_nova = f"{obs_atual} | Tel. adicional: {extras_txt}".strip(" |")
                contato_sanitizado["observacao"] = obs_nova
    else:
        fornecedor.telefone = None
    fornecedor.email = contato_sanitizado.get("email") or None
    fornecedor.email_empresa = contato_sanitizado.get("email_empresa") or None
    fornecedor.cep = re.sub(r"\D", "", contato_sanitizado.get("cep") or "") or None
    fornecedor.logradouro = (contato_sanitizado.get("logradouro") or "").strip() or None
    fornecedor.numero = (contato_sanitizado.get("numero") or "").strip() or None
    fornecedor.complemento = (payload.get("complemento") or "").strip() or None
    fornecedor.bairro = (contato_sanitizado.get("bairro") or "").strip() or None
    fornecedor.cidade = (contato_sanitizado.get("cidade") or "").strip() or None
    uf = (payload.get("uf") or "").strip().upper()
    fornecedor.uf = uf or None
    if "ativo" in payload:
        fornecedor.ativo = bool(payload["ativo"])
    if "bloqueado" in payload:
        fornecedor.bloqueado = bool(payload["bloqueado"])
    fornecedor.observacao = contato_sanitizado.get("observacao") or None

    # Garante INSERT do fornecedor antes dos vínculos (FK no Postgres).
    await db.flush()

    if "atende_geral" in payload or "projeto_ids" in payload:
        atende_geral = bool(payload.get("atende_geral", True))
        projeto_ids = payload.get("projeto_ids") or []
        if isinstance(projeto_ids, str):
            projeto_ids = [p.strip() for p in projeto_ids.split(",") if p.strip()]
        await _sync_projetos_fornecedor(
            db,
            fornecedor,
            atende_geral=atende_geral,
            projeto_ids=list(projeto_ids),
            org_id=_org_id(usuario),
        )
    elif payload.get("projetos_atendidos") is not None and not fornecedor_id:
        fornecedor.projetos_atendidos = payload.get("projetos_atendidos") or None

    await _sync_categorias_fornecedor(db, fornecedor, list(ids_cat or []), _org_id(usuario))
    fornecedor.atualizado_em = agora_operacional_naive()
    return fornecedor


async def importar_fornecedores_planilha(
    db: AsyncSession,
    usuario: dict,
    conteudo: bytes,
    nome_arquivo: str,
) -> dict:
    from compras_fornecedores_planilha import (
        extrair_linhas_fornecedores,
        linha_para_payload,
        mesclar_payload_fornecedor,
        _norm_chave_nome,
    )

    exigir_sede(usuario)
    org_id = _org_id(usuario)
    linhas = extrair_linhas_fornecedores(conteudo, nome_arquivo)
    if not linhas:
        raise HTTPException(status_code=400, detail="Nenhum fornecedor encontrado na planilha.")

    existentes = (
        await db.execute(
            select(ComprasFornecedorDB).where(ComprasFornecedorDB.organizacao_id == org_id)
        )
    ).scalars().all()
    indice = {_norm_chave_nome(f.nome): f for f in existentes}

    importados = 0
    atualizados = 0
    ignorados = 0
    for linha in linhas:
        chave = _norm_chave_nome(linha.nome)
        if not chave:
            ignorados += 1
            continue
        atual = indice.get(chave)
        if atual:
            payload = mesclar_payload_fornecedor(_serializar_fornecedor(atual), linha)
            await salvar_fornecedor(db, usuario, payload, atual.id)
            atualizados += 1
            continue
        payload = linha_para_payload(linha)
        novo = await salvar_fornecedor(db, usuario, payload)
        indice[chave] = novo
        importados += 1

    return {
        "total_linhas": len(linhas),
        "importados": importados,
        "atualizados": atualizados,
        "ignorados": ignorados,
    }


async def _contagem_uso_por_categoria(db: AsyncSession, organizacao_id: str) -> dict[str, dict[str, int]]:
    """Conta uso da categoria no catálogo de consumo e no patrimônio."""
    consumo_rows = (
        await db.execute(
            select(ComprasItemConsumoDB.categoria_id, func.count())
            .where(
                ComprasItemConsumoDB.organizacao_id == organizacao_id,
                ComprasItemConsumoDB.categoria_id.is_not(None),
            )
            .group_by(ComprasItemConsumoDB.categoria_id)
        )
    ).all()
    bens_rows = (
        await db.execute(
            select(ComprasPatrimonioDB.categoria_id, func.count())
            .where(
                ComprasPatrimonioDB.organizacao_id == organizacao_id,
                ComprasPatrimonioDB.categoria_id.is_not(None),
            )
            .group_by(ComprasPatrimonioDB.categoria_id)
        )
    ).all()
    saida: dict[str, dict[str, int]] = {}
    for cat_id, qtd in consumo_rows:
        if not cat_id:
            continue
        saida.setdefault(cat_id, {"consumo": 0, "bens": 0})["consumo"] = int(qtd)
    for cat_id, qtd in bens_rows:
        if not cat_id:
            continue
        saida.setdefault(cat_id, {"consumo": 0, "bens": 0})["bens"] = int(qtd)
    return saida


async def _contagem_itens_por_categoria(db: AsyncSession, organizacao_id: str) -> dict[str, int]:
    """Total (consumo + bens) por categoria — compatível com usos antigos."""
    uso = await _contagem_uso_por_categoria(db, organizacao_id)
    return {
        cat_id: int(vals.get("consumo", 0)) + int(vals.get("bens", 0))
        for cat_id, vals in uso.items()
    }


async def listar_categorias(db: AsyncSession, usuario: dict) -> list[dict]:
    org_id = _org_id(usuario)
    rows = (
        await db.execute(
            select(ComprasCategoriaDB)
            .where(ComprasCategoriaDB.organizacao_id == org_id)
            .order_by(ComprasCategoriaDB.nome.asc())
        )
    ).scalars().all()
    uso = await _contagem_uso_por_categoria(db, org_id)
    saida = []
    for r in rows:
        qtd_consumo = int((uso.get(r.id) or {}).get("consumo", 0))
        qtd_bens = int((uso.get(r.id) or {}).get("bens", 0))
        saida.append(
            {
                "id": r.id,
                "nome": r.nome,
                "segmento": normalizar_segmento_catalogo(
                    getattr(r, "segmento", None) or SEGMENTO_CONSUMO
                ),
                "ativo": bool(r.ativo),
                "qtd_itens_consumo": qtd_consumo,
                "qtd_bens": qtd_bens,
                "qtd_itens": qtd_consumo + qtd_bens,
                "ordem": int(getattr(r, "ordem", 0) or 0),
                "depreciacao_anual_percentual": getattr(r, "depreciacao_anual_percentual", None),
            }
        )
    saida.sort(key=lambda item: (item["ordem"], -item["qtd_itens"], (item["nome"] or "").lower()))
    return saida


async def _nomes_categorias_org(
    db: AsyncSession, organizacao_id: str, *, ignorar_id: Optional[str] = None
) -> list[str]:
    rows = (
        await db.execute(
            select(ComprasCategoriaDB).where(ComprasCategoriaDB.organizacao_id == organizacao_id)
        )
    ).scalars().all()
    return [r.nome for r in rows if r.id != ignorar_id]


def _recusar_nome_semelhante(
    *,
    tipo: str,
    nome: str,
    existentes: list[str],
    permitir_semelhante: bool = False,
) -> None:
    exato = nome_cadastro_exato(nome, existentes)
    if exato:
        raise HTTPException(
            status_code=400,
            detail=f'Já existe {tipo} "{exato}". Use a existente para não duplicar.',
        )
    if permitir_semelhante:
        return
    semelhantes = nomes_cadastro_semelhantes(nome, existentes)
    if semelhantes:
        raise HTTPException(
            status_code=400,
            detail=mensagem_nome_semelhante(tipo=tipo, semelhantes=semelhantes),
        )


async def salvar_categoria(db: AsyncSession, usuario: dict, payload: dict, categoria_id: Optional[str] = None):
    exigir_cadastro_mestre_compras(usuario)
    nome = texto_cadastro_caixa_alta(payload.get("nome"))
    if not nome:
        raise HTTPException(status_code=400, detail="Nome da categoria obrigatório.")
    org_id = _org_id(usuario)
    existentes = await _nomes_categorias_org(db, org_id, ignorar_id=categoria_id)
    _recusar_nome_semelhante(
        tipo="categoria",
        nome=nome,
        existentes=existentes,
        permitir_semelhante=bool(payload.get("permitir_semelhante")),
    )
    if categoria_id:
        row = (
            await db.execute(
                select(ComprasCategoriaDB).where(
                    ComprasCategoriaDB.id == categoria_id,
                    ComprasCategoriaDB.organizacao_id == org_id,
                )
            )
        ).scalar_one_or_none()
        if not row:
            raise HTTPException(status_code=404, detail="Categoria não encontrada.")
    else:
        row = ComprasCategoriaDB(organizacao_id=org_id)
        db.add(row)
    row.nome = nome
    if "segmento" in payload and payload.get("segmento") is not None:
        row.segmento = normalizar_segmento_catalogo(payload.get("segmento"))
    elif not categoria_id:
        row.segmento = inferir_segmento_por_nome_categoria(nome)
    elif not getattr(row, "segmento", None):
        row.segmento = inferir_segmento_por_nome_categoria(nome)
    if "ativo" in payload:
        row.ativo = bool(payload["ativo"])
    if "depreciacao_anual_percentual" in payload:
        bruto = payload.get("depreciacao_anual_percentual")
        if bruto in (None, ""):
            row.depreciacao_anual_percentual = None
        else:
            try:
                percentual = float(bruto)
            except (TypeError, ValueError) as exc:
                raise HTTPException(status_code=400, detail="Depreciação anual inválida.") from exc
            if percentual < 0 or percentual > 100:
                raise HTTPException(status_code=400, detail="Depreciação anual deve ficar entre 0 e 100.")
            row.depreciacao_anual_percentual = percentual
    return row


async def excluir_categoria(db: AsyncSession, usuario: dict, categoria_id: str) -> None:
    exigir_cadastro_mestre_compras(usuario)
    org_id = _org_id(usuario)
    row = (
        await db.execute(
            select(ComprasCategoriaDB).where(
                ComprasCategoriaDB.id == categoria_id,
                ComprasCategoriaDB.organizacao_id == org_id,
            )
        )
    ).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Categoria não encontrada.")
    uso_itens = (
        await db.execute(
            select(func.count()).select_from(ComprasItemConsumoDB).where(
                ComprasItemConsumoDB.categoria_id == categoria_id
            )
        )
    ).scalar_one()
    uso_bens = (
        await db.execute(
            select(func.count()).select_from(ComprasPatrimonioDB).where(
                ComprasPatrimonioDB.categoria_id == categoria_id
            )
        )
    ).scalar_one()
    uso_pedido_itens = (
        await db.execute(
            select(func.count()).select_from(ComprasPedidoItemDB).where(
                ComprasPedidoItemDB.categoria_id == categoria_id
            )
        )
    ).scalar_one()
    if int(uso_itens or 0) or int(uso_bens or 0) or int(uso_pedido_itens or 0):
        raise HTTPException(
            status_code=400,
            detail=(
                "Não é possível excluir: ainda há itens do catálogo, bens ou linhas de pedido "
                "nesta categoria. Mova-os ou inative a categoria."
            ),
        )
    # Fornecedores podem apontar a categoria legada sem item no catálogo — limpa o vínculo.
    await db.execute(
        update(ComprasFornecedorDB)
        .where(
            ComprasFornecedorDB.organizacao_id == org_id,
            ComprasFornecedorDB.categoria_id == categoria_id,
        )
        .values(categoria_id=None)
    )
    await db.execute(
        delete(ComprasFornecedorCategoriaDB).where(
            ComprasFornecedorCategoriaDB.categoria_id == categoria_id
        )
    )
    await db.delete(row)


async def excluir_item_consumo(db: AsyncSession, usuario: dict, item_id: str) -> None:
    exigir_cadastro_mestre_compras(usuario)
    org_id = _org_id(usuario)
    row = (
        await db.execute(
            select(ComprasItemConsumoDB).where(
                ComprasItemConsumoDB.id == item_id,
                ComprasItemConsumoDB.organizacao_id == org_id,
            )
        )
    ).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Item não encontrado.")
    uso = (
        await db.execute(
            select(func.count()).select_from(ComprasPedidoItemDB).where(
                ComprasPedidoItemDB.catalogo_item_id == item_id
            )
        )
    ).scalar_one()
    if int(uso or 0):
        raise HTTPException(
            status_code=400,
            detail="Não é possível excluir: este item já entrou em algum pedido. Inative-o.",
        )
    await db.delete(row)


def _serializar_item_consumo(row: ComprasItemConsumoDB, categorias: dict) -> dict:
    meta = categorias.get(row.categoria_id) if row.categoria_id else None
    if isinstance(meta, dict):
        cat_nome = meta.get("nome")
        segmento = normalizar_segmento_catalogo(meta.get("segmento") or SEGMENTO_CONSUMO)
    else:
        cat_nome = meta
        segmento = SEGMENTO_CONSUMO
    return {
        "id": row.id,
        "categoria_id": row.categoria_id,
        "categoria_nome": cat_nome,
        "segmento": segmento,
        "competencia_orcamento": normalizar_competencia_orcamento(
            getattr(row, "competencia_orcamento", None) or competencia_padrao_do_segmento(segmento)
        ),
        "descricao": row.descricao,
        "chave": row.chave,
        "unidade_medida": sanitizar_unidade_medida(row.unidade_medida),
        "embalagem": getattr(row, "embalagem", None),
        "marca_preferencial": row.marca_preferencial,
        "sinonimos": getattr(row, "sinonimos", None),
        "fator_embalagem": getattr(row, "fator_embalagem", None),
        "perecivel": bool(getattr(row, "perecivel", False)),
        "equivalente_item_id": getattr(row, "equivalente_item_id", None),
        "observacao": row.observacao,
        "ativo": bool(row.ativo),
        "atualizado_em": _iso(row.atualizado_em),
    }


async def _mapa_nomes_categoria(db: AsyncSession, organizacao_id: str) -> dict[str, dict]:
    rows = (
        await db.execute(
            select(
                ComprasCategoriaDB.id,
                ComprasCategoriaDB.nome,
                ComprasCategoriaDB.segmento,
                ComprasCategoriaDB.depreciacao_anual_percentual,
            ).where(ComprasCategoriaDB.organizacao_id == organizacao_id)
        )
    ).all()
    return {
        row[0]: {
            "nome": row[1],
            "segmento": normalizar_segmento_catalogo(row[2] or SEGMENTO_CONSUMO),
            "depreciacao_anual_percentual": row[3],
        }
        for row in rows
    }


async def listar_itens_consumo(db: AsyncSession, usuario: dict, ativos: Optional[bool] = None) -> list[dict]:
    filtros = [ComprasItemConsumoDB.organizacao_id == _org_id(usuario)]
    if ativos is True:
        filtros.append(ComprasItemConsumoDB.ativo.is_(True))
    elif ativos is False:
        filtros.append(ComprasItemConsumoDB.ativo.is_(False))
    rows = (
        await db.execute(
            select(ComprasItemConsumoDB)
            .where(*filtros)
            .order_by(ComprasItemConsumoDB.descricao.asc())
        )
    ).scalars().all()
    cats = await _mapa_nomes_categoria(db, _org_id(usuario))
    return [_serializar_item_consumo(r, cats) for r in rows]


async def salvar_item_consumo(db: AsyncSession, usuario: dict, payload: dict, item_id: Optional[str] = None):
    org_id = _org_id(usuario)
    pode_mestre = usuario_pode_cadastrar_mestre_compras(
        perfil=_perfil(usuario),
        is_manutencao=bool(usuario.get("is_manutencao")),
        compras_modulo_ativo=bool(usuario.get("compras_modulo_ativo")),
    )

    # Projeto/unidade sem ADM Pedidos: só atualiza embalagem/marca de item já cadastrado (via pedido).
    if not pode_mestre:
        if not item_id:
            raise HTTPException(
                status_code=403,
                detail="Sem permissão para cadastrar item novo. Escolha um do cadastro ou peça à Sede/ADM Pedidos.",
            )
        row = (
            await db.execute(
                select(ComprasItemConsumoDB).where(
                    ComprasItemConsumoDB.id == item_id,
                    ComprasItemConsumoDB.organizacao_id == org_id,
                )
            )
        ).scalar_one_or_none()
        if not row:
            raise HTTPException(status_code=404, detail="Item não encontrado.")
        limpo_parcial = limpar_item_consumo(
            descricao=row.descricao or "",
            unidade_medida=row.unidade_medida or "",
            marca_preferencial=(
                payload.get("marca_preferencial")
                if "marca_preferencial" in payload
                else (row.marca_preferencial or "")
            ),
            observacao=row.observacao or "",
            embalagem=(
                payload.get("embalagem")
                if "embalagem" in payload
                else (getattr(row, "embalagem", None) or "")
            ),
        )
        if "embalagem" in payload:
            row.embalagem = limpo_parcial["embalagem"] or None
            if getattr(row, "fator_embalagem", None) is None:
                row.fator_embalagem = inferir_fator_embalagem(row.embalagem)
        if "marca_preferencial" in payload:
            row.marca_preferencial = limpo_parcial["marca_preferencial"] or None
        row.atualizado_em = agora_operacional_naive()
        return row

    limpo = limpar_item_consumo(
        descricao=(payload.get("descricao") or "").strip(),
        unidade_medida=payload.get("unidade_medida") or "",
        marca_preferencial=payload.get("marca_preferencial") or "",
        observacao=payload.get("observacao") or "",
        embalagem=payload.get("embalagem") or "",
    )
    if limpo["lixo"] or not limpo["descricao"]:
        raise HTTPException(status_code=400, detail="Descrição do item inválida.")
    descricao = limpo["descricao"]
    chave = limpo["chave"] or chave_item_consumo(descricao)
    categoria_id = (payload.get("categoria_id") or "").strip() or None
    if not categoria_id:
        raise HTTPException(
            status_code=400,
            detail="Informe a categoria do item. Não é permitido cadastrar item sem categoria.",
        )
    cats = await _mapa_nomes_categoria(db, org_id)
    if categoria_id not in cats:
        raise HTTPException(status_code=400, detail="Categoria inválida para esta organização.")
    extra = [ComprasItemConsumoDB.id != item_id] if item_id else []
    duplicado = (
        await db.execute(
            select(ComprasItemConsumoDB).where(
                ComprasItemConsumoDB.organizacao_id == org_id,
                ComprasItemConsumoDB.chave == chave,
                *extra,
            )
        )
    ).scalar_one_or_none()
    if duplicado:
        raise HTTPException(
            status_code=400,
            detail=f"Já existe item semelhante no cadastro: {duplicado.descricao}.",
        )
    if item_id:
        row = (
            await db.execute(
                select(ComprasItemConsumoDB).where(
                    ComprasItemConsumoDB.id == item_id,
                    ComprasItemConsumoDB.organizacao_id == org_id,
                )
            )
        ).scalar_one_or_none()
        if not row:
            raise HTTPException(status_code=404, detail="Item não encontrado.")
    else:
        row = ComprasItemConsumoDB(organizacao_id=org_id)
        db.add(row)
    row.descricao = descricao
    row.chave = chave
    row.categoria_id = categoria_id
    row.unidade_medida = limpo["unidade_medida"]
    row.embalagem = limpo["embalagem"]
    row.marca_preferencial = limpo["marca_preferencial"]
    row.observacao = limpo["observacao"]
    row.sinonimos = (payload.get("sinonimos") or "").strip() or None
    seg_item = normalizar_segmento_catalogo((cats[categoria_id] or {}).get("segmento"))
    if "competencia_orcamento" in payload and payload.get("competencia_orcamento") is not None:
        row.competencia_orcamento = normalizar_competencia_orcamento(payload.get("competencia_orcamento"))
    elif not item_id or not getattr(row, "competencia_orcamento", None):
        row.competencia_orcamento = competencia_padrao_do_segmento(seg_item)
    fator = payload.get("fator_embalagem")
    if fator in (None, ""):
        if getattr(row, "fator_embalagem", None) is None:
            row.fator_embalagem = inferir_fator_embalagem(row.embalagem)
    else:
        try:
            row.fator_embalagem = float(str(fator).replace(",", "."))
        except ValueError:
            raise HTTPException(status_code=400, detail="Quantidade na embalagem inválida.")
    if "perecivel" in payload and payload.get("perecivel") is not None:
        row.perecivel = bool(payload.get("perecivel"))
    elif not item_id:
        row.perecivel = inferir_perecivel(
            categoria_nome=(cats.get(row.categoria_id) or {}).get("nome") if row.categoria_id else None,
            descricao=row.descricao,
        )
    eq_id = (payload.get("equivalente_item_id") or "").strip() or None
    if eq_id:
        if eq_id == (item_id or row.id):
            raise HTTPException(status_code=400, detail="Item equivalente não pode ser o próprio cadastro.")
        eq_row = (
            await db.execute(
                select(ComprasItemConsumoDB.id).where(
                    ComprasItemConsumoDB.id == eq_id,
                    ComprasItemConsumoDB.organizacao_id == org_id,
                )
            )
        ).scalar_one_or_none()
        if not eq_row:
            raise HTTPException(status_code=400, detail="Item equivalente inválido.")
    row.equivalente_item_id = eq_id
    if "ativo" in payload:
        row.ativo = bool(payload["ativo"])
    row.atualizado_em = agora_operacional_naive()
    return row


async def importar_itens_consumo(db: AsyncSession, usuario: dict, linhas) -> dict:
    exigir_sede(usuario)
    org_id = _org_id(usuario)
    await garantir_cadastros_padrao(db, org_id)
    cats = (
        await db.execute(
            select(ComprasCategoriaDB).where(ComprasCategoriaDB.organizacao_id == org_id)
        )
    ).scalars().all()
    por_nome = {(c.nome or "").strip().lower(): c for c in cats}
    existentes = (
        await db.execute(
            select(ComprasItemConsumoDB).where(ComprasItemConsumoDB.organizacao_id == org_id)
        )
    ).scalars().all()
    por_chave = {r.chave: r for r in existentes}
    criados = atualizados = ignorados = 0
    for linha in linhas:
        limpo = limpar_item_consumo(
            descricao=(linha.descricao or "").strip(),
            unidade_medida=linha.unidade_medida or "",
            marca_preferencial=linha.marca_preferencial or "",
            observacao=linha.observacao or "",
        )
        if limpo["lixo"] or not limpo["descricao"]:
            ignorados += 1
            continue
        chave = limpo["chave"]
        categoria = None
        nome_cat = (linha.categoria or "").strip()
        if nome_cat:
            nomes_existentes = [c.nome for c in por_nome.values()]
            canonico = resolver_nome_cadastro(nome_cat, nomes_existentes)
            if canonico:
                categoria = por_nome.get(canonico.lower())
            elif not nomes_cadastro_semelhantes(nome_cat, nomes_existentes):
                categoria = ComprasCategoriaDB(organizacao_id=org_id, nome=nome_cat, ativo=True)
                db.add(categoria)
                await db.flush()
                por_nome[nome_cat.lower()] = categoria
        row = por_chave.get(chave)
        if row is None:
            if categoria is None:
                # Novo item sem categoria não entra no catálogo.
                ignorados += 1
                continue
            row = ComprasItemConsumoDB(organizacao_id=org_id, chave=chave)
            db.add(row)
            por_chave[chave] = row
            criados += 1
        else:
            atualizados += 1
        row.descricao = limpo["descricao"]
        row.chave = chave
        row.categoria_id = categoria.id if categoria else row.categoria_id
        row.unidade_medida = limpo["unidade_medida"] or row.unidade_medida
        row.embalagem = limpo["embalagem"] or getattr(row, "embalagem", None)
        row.marca_preferencial = limpo["marca_preferencial"] or row.marca_preferencial
        row.observacao = limpo["observacao"] if limpo["observacao"] is not None else row.observacao
        row.ativo = bool(linha.ativo)
        if getattr(row, "fator_embalagem", None) is None:
            row.fator_embalagem = inferir_fator_embalagem(getattr(row, "embalagem", None))
        if not getattr(row, "perecivel", False):
            row.perecivel = inferir_perecivel(
                categoria_nome=categoria.nome if categoria else None,
                descricao=row.descricao,
            )
        row.atualizado_em = agora_operacional_naive()
    return {
        "criados": criados,
        "atualizados": atualizados,
        "ignorados": ignorados,
        "total": criados + atualizados,
    }


async def sanear_itens_consumo(db: AsyncSession, usuario: dict) -> dict:
    exigir_sede(usuario)
    org_id = _org_id(usuario)
    rows = list(
        (
            await db.execute(
                select(ComprasItemConsumoDB).where(ComprasItemConsumoDB.organizacao_id == org_id)
            )
        ).scalars().all()
    )
    grupos: dict[str, list] = {}
    excluidos = 0
    agora = agora_operacional_naive()
    for row in rows:
        limpo = limpar_item_consumo(
            descricao=row.descricao or "",
            unidade_medida=row.unidade_medida or "",
            marca_preferencial=row.marca_preferencial or "",
            observacao=row.observacao or "",
            embalagem=getattr(row, "embalagem", None) or "",
        )
        if limpo["lixo"] or not limpo["descricao"]:
            await db.execute(
                update(ComprasPedidoItemDB)
                .where(ComprasPedidoItemDB.catalogo_item_id == row.id)
                .values(catalogo_item_id=None)
            )
            await db.delete(row)
            excluidos += 1
            continue
        grupos.setdefault(limpo["chave"], []).append((row, limpo))
    await db.flush()

    limpos = mesclados = 0
    for chave, itens in grupos.items():
        keeper, limpo = itens[0]
        for extra, extra_limpo in itens[1:]:
            if not limpo["embalagem"] and extra_limpo["embalagem"]:
                limpo["embalagem"] = extra_limpo["embalagem"]
            if not limpo["unidade_medida"] and extra_limpo["unidade_medida"]:
                limpo["unidade_medida"] = extra_limpo["unidade_medida"]
            if not limpo["marca_preferencial"] and extra_limpo["marca_preferencial"]:
                limpo["marca_preferencial"] = extra_limpo["marca_preferencial"]
            await db.execute(
                update(ComprasPedidoItemDB)
                .where(ComprasPedidoItemDB.catalogo_item_id == extra.id)
                .values(catalogo_item_id=keeper.id)
            )
            await db.delete(extra)
            mesclados += 1
        await db.flush()
        keeper.descricao = limpo["descricao"]
        keeper.chave = chave
        keeper.embalagem = limpo["embalagem"]
        keeper.unidade_medida = limpo["unidade_medida"]
        keeper.marca_preferencial = limpo["marca_preferencial"]
        keeper.observacao = limpo["observacao"]
        keeper.atualizado_em = agora
        limpos += 1
    return {"limpos": limpos, "excluidos": excluidos, "mesclados": mesclados}


async def listar_fontes(db: AsyncSession, usuario: dict) -> list[dict]:
    org_id = _org_id(usuario)
    rows = (
        await db.execute(
            select(ComprasFonteRecursoDB)
            .where(ComprasFonteRecursoDB.organizacao_id == org_id)
            .order_by(ComprasFonteRecursoDB.nome.asc())
        )
    ).scalars().all()
    contagem = {
        row[0]: int(row[1])
        for row in (
            await db.execute(
                select(ComprasPedidoDB.fonte_recurso_id, func.count())
                .where(
                    ComprasPedidoDB.organizacao_id == org_id,
                    ComprasPedidoDB.fonte_recurso_id.is_not(None),
                )
                .group_by(ComprasPedidoDB.fonte_recurso_id)
            )
        ).all()
    }
    saida = [
        {
            "id": r.id,
            "nome": r.nome,
            "ativo": bool(r.ativo),
            "tipo": getattr(r, "tipo", None) or inferir_tipo_fonte(r.nome),
            "vigencia_inicio": r.vigencia_inicio.isoformat() if getattr(r, "vigencia_inicio", None) else None,
            "vigencia_fim": r.vigencia_fim.isoformat() if getattr(r, "vigencia_fim", None) else None,
            "qtd_pedidos": contagem.get(r.id, 0),
        }
        for r in rows
    ]
    saida.sort(key=lambda item: (-item["qtd_pedidos"], (item["nome"] or "").lower()))
    from compras_regras import FONTES_TIPOS_PEDIDO
    return [item for item in saida if item["tipo"] in FONTES_TIPOS_PEDIDO]


async def salvar_fonte(db: AsyncSession, usuario: dict, payload: dict, fonte_id: Optional[str] = None):
    exigir_sede(usuario)
    nome = (payload.get("nome") or "").strip()
    if not nome:
        raise HTTPException(status_code=400, detail="Nome da fonte obrigatório.")
    org_id = _org_id(usuario)
    existentes = [
        r.nome
        for r in (
            await db.execute(
                select(ComprasFonteRecursoDB).where(ComprasFonteRecursoDB.organizacao_id == org_id)
            )
        ).scalars().all()
        if r.id != fonte_id
    ]
    _recusar_nome_semelhante(
        tipo="fonte",
        nome=nome,
        existentes=existentes,
        permitir_semelhante=bool(payload.get("permitir_semelhante")),
    )
    if fonte_id:
        row = (
            await db.execute(
                select(ComprasFonteRecursoDB).where(
                    ComprasFonteRecursoDB.id == fonte_id,
                    ComprasFonteRecursoDB.organizacao_id == org_id,
                )
            )
        ).scalar_one_or_none()
        if not row:
            raise HTTPException(status_code=404, detail="Fonte não encontrada.")
    else:
        row = ComprasFonteRecursoDB(organizacao_id=org_id)
        db.add(row)
    row.nome = nome
    row.tipo = normalizar_tipo_fonte(payload.get("tipo"), nome=nome)
    from compras_regras import FONTES_TIPOS_PEDIDO
    if row.tipo not in FONTES_TIPOS_PEDIDO:
        raise HTTPException(
            status_code=400,
            detail="A fonte da verba só pode ser Convênio ou Custo indireto.",
        )
    row.vigencia_inicio = parse_data_aquisicao(payload.get("vigencia_inicio"))
    row.vigencia_fim = parse_data_aquisicao(payload.get("vigencia_fim"))
    if "ativo" in payload:
        row.ativo = bool(payload["ativo"])
    return row


async def excluir_fonte(db: AsyncSession, usuario: dict, fonte_id: str) -> None:
    """Remove fonte de verba sem pedidos. Só Sede (Manutenção / Suprimentos / Infra)."""
    exigir_sede(usuario)
    org_id = _org_id(usuario)
    row = (
        await db.execute(
            select(ComprasFonteRecursoDB).where(
                ComprasFonteRecursoDB.id == fonte_id,
                ComprasFonteRecursoDB.organizacao_id == org_id,
            )
        )
    ).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Fonte não encontrada.")
    uso_pedidos = (
        await db.execute(
            select(func.count()).select_from(ComprasPedidoDB).where(
                ComprasPedidoDB.fonte_recurso_id == fonte_id,
                ComprasPedidoDB.organizacao_id == org_id,
            )
        )
    ).scalar_one()
    if int(uso_pedidos or 0):
        raise HTTPException(
            status_code=400,
            detail=(
                f"Não é possível excluir: há {int(uso_pedidos)} pedido(s) com esta fonte. "
                "Inative-a ou troque a fonte nos pedidos."
            ),
        )
    await db.delete(row)


async def listar_patrimonio(db: AsyncSession, usuario: dict) -> list[dict]:
    # Resgata bens de imobilizado concluído que ficaram sem patrimônio (só descrição).
    if await resgatar_patrimonios_imobilizado_pendentes(db, usuario):
        await db.commit()
    filtros = [ComprasPatrimonioDB.organizacao_id == _org_id(usuario)]
    if not _sede(usuario):
        filtros.append(ComprasPatrimonioDB.instituicao_id == usuario.get("instituicao_id"))
    rows = (
        await db.execute(
            select(ComprasPatrimonioDB)
            .where(*filtros)
            .order_by(ComprasPatrimonioDB.descricao.asc())
        )
    ).scalars().all()
    nomes = await _nomes_instituicao(db, [r.instituicao_id for r in rows if r.instituicao_id])
    org_nome = await _nome_organizacao(db, _org_id(usuario))
    cats = await _mapa_nomes_categoria(db, _org_id(usuario))
    anexos = await _arquivos_patrimonio(db, rows)
    return [_serializar_patrimonio(r, nomes, org_nome, cats, anexos.get(r.id) or []) for r in rows]


def _arquivo_bem_publico(anexo, *, origem: str, pedido_id: Optional[str], tipo: Optional[str]) -> dict:
    return {
        "id": anexo.id,
        "nome_arquivo": anexo.nome_arquivo,
        "content_type": anexo.content_type,
        "tamanho_bytes": anexo.tamanho_bytes,
        "tipo": tipo or "outro",
        "origem": origem,
        "pedido_id": pedido_id,
    }


async def _arquivos_patrimonio(db: AsyncSession, bens: list) -> dict[str, list[dict]]:
    """Arquivos gravados no bem e os da compra (orçamentos, termo e notas) ainda não copiados."""
    ids = [bem.id for bem in bens]
    if not ids:
        return {}
    locais = (
        await db.execute(
            select(ComprasPatrimonioAnexoDB).where(
                ComprasPatrimonioAnexoDB.patrimonio_id.in_(ids),
                ComprasPatrimonioAnexoDB.ativo.is_(True),
            )
        )
    ).scalars().all()
    por_bem: dict[str, list] = {}
    for anexo in locais:
        por_bem.setdefault(anexo.patrimonio_id, []).append(anexo)

    pedido_ids = [bem.pedido_id for bem in bens if bem.pedido_id]
    por_pedido: dict[str, list] = {}
    if pedido_ids:
        da_compra = (
            await db.execute(
                select(ComprasPedidoAnexoDB).where(
                    ComprasPedidoAnexoDB.pedido_id.in_(pedido_ids),
                    ComprasPedidoAnexoDB.ativo.is_(True),
                    ComprasPedidoAnexoDB.tipo.in_(list(TIPOS_ANEXO_NO_BEM)),
                )
            )
        ).scalars().all()
        for anexo in da_compra:
            por_pedido.setdefault(anexo.pedido_id, []).append(anexo)

    saida: dict[str, list[dict]] = {}
    for bem in bens:
        vistos = set()
        lista = []
        for anexo in por_bem.get(bem.id, []):
            chave = anexo.caminho_arquivo or anexo.id
            vistos.add(chave)
            lista.append(_arquivo_bem_publico(
                anexo,
                origem="bem",
                pedido_id=None,
                tipo=getattr(anexo, "tipo", None) or "outro",
            ))
        for anexo in por_pedido.get(bem.pedido_id, []):
            chave = anexo.caminho_arquivo or anexo.id
            if chave in vistos:
                continue
            vistos.add(chave)
            lista.append(_arquivo_bem_publico(
                anexo,
                origem="compra",
                pedido_id=bem.pedido_id,
                tipo=tipo_arquivo_bem_de_anexo_pedido(anexo.tipo) or "outro",
            ))
        saida[bem.id] = lista
    return saida


def _serializar_patrimonio(
    r: ComprasPatrimonioDB,
    nomes: dict[str, str],
    org_nome: Optional[str],
    categorias: Optional[dict] = None,
    anexos: Optional[list] = None,
) -> dict:
    escopo = getattr(r, "escopo_unidade", ESCOPO_PROJETO) or ESCOPO_PROJETO
    inst_nome = rotulo_unidade_relatorio(
        escopo_unidade=ESCOPO_SEDE if pedido_escopo_sede(escopo) or not r.instituicao_id else ESCOPO_PROJETO,
        instituicao_nome=nomes.get(r.instituicao_id) if r.instituicao_id else None,
        organizacao_nome=org_nome,
    )
    if pedido_escopo_sede(escopo) or not r.instituicao_id:
        inst_nome = rotulo_unidade_relatorio(
            escopo_unidade=ESCOPO_SEDE,
            instituicao_nome=None,
            organizacao_nome=org_nome,
        )
    cat_id = getattr(r, "categoria_id", None)
    cat_meta = (categorias or {}).get(cat_id) if cat_id else None
    cat_nome = cat_meta.get("nome") if isinstance(cat_meta, dict) else cat_meta
    percentual = cat_meta.get("depreciacao_anual_percentual") if isinstance(cat_meta, dict) else None
    valor_atual = valor_atual_depreciado_centavos(
        r.valor_centavos,
        r.data_aquisicao,
        percentual,
        hoje=data_operacional(),
    )
    return {
        "id": r.id,
        "instituicao_id": r.instituicao_id,
        "instituicao_nome": inst_nome,
        "escopo_unidade": escopo if r.instituicao_id else ESCOPO_SEDE,
        "pedido_id": r.pedido_id,
        "descricao": r.descricao,
        "numero_etiqueta": r.numero_etiqueta,
        "localizacao": r.localizacao,
        "departamento": r.departamento,
        "propriedade": r.propriedade or "aeb",
        "documento_nf": r.documento_nf,
        "valor_centavos": r.valor_centavos,
        "valor_atual_centavos": valor_atual,
        "depreciacao_anual_percentual": percentual,
        "anexos": anexos or [],
        "origem": r.origem or PATRIMONIO_ORIGEM_COMPRA,
        "forma_aquisicao": r.forma_aquisicao,
        "data_aquisicao": r.data_aquisicao.isoformat() if r.data_aquisicao else None,
        "situacao": r.situacao or PATRIMONIO_SITUACAO_BOM,
        "motivo_baixa": r.motivo_baixa,
        "data_baixa": r.data_baixa.isoformat() if r.data_baixa else None,
        "observacao": r.observacao,
        "categoria_id": cat_id,
        "categoria_nome": cat_nome,
        "criado_em": _iso(r.criado_em),
    }


async def salvar_patrimonio(
    db: AsyncSession,
    usuario: dict,
    payload: dict,
    item_id: Optional[str] = None,
) -> ComprasPatrimonioDB:
    descricao = (payload.get("descricao") or "").strip()
    if not descricao:
        raise HTTPException(status_code=400, detail="Informe a descrição do bem.")

    if item_id:
        item = (
            await db.execute(
                select(ComprasPatrimonioDB).where(
                    ComprasPatrimonioDB.id == item_id,
                    ComprasPatrimonioDB.organizacao_id == _org_id(usuario),
                )
            )
        ).scalar_one_or_none()
        if not item:
            raise HTTPException(status_code=404, detail="Bem não encontrado.")
        if not _sede(usuario) and item.instituicao_id != usuario.get("instituicao_id"):
            raise HTTPException(status_code=403, detail="Sem permissão para editar este bem.")
    else:
        item = ComprasPatrimonioDB(organizacao_id=_org_id(usuario), descricao=descricao)
        db.add(item)

    item.descricao = descricao

    if _sede(usuario):
        escopo = normalizar_escopo_unidade(payload.get("escopo_unidade") or ESCOPO_PROJETO)
        instituicao_id = payload.get("instituicao_id") or None
        if pedido_escopo_sede(escopo):
            instituicao_id = None
        elif not instituicao_id:
            raise HTTPException(status_code=400, detail="Selecione o projeto do bem.")
        else:
            inst = (
                await db.execute(
                    select(InstituicaoDB.id).where(
                        InstituicaoDB.id == instituicao_id,
                        InstituicaoDB.organizacao_id == _org_id(usuario),
                    )
                )
            ).scalar_one_or_none()
            if not inst:
                raise HTTPException(status_code=400, detail="Projeto inválido.")
        item.escopo_unidade = escopo
        item.instituicao_id = instituicao_id
    else:
        inst_id = usuario.get("instituicao_id")
        if not inst_id:
            raise HTTPException(status_code=400, detail="Usuário sem projeto vinculado.")
        item.escopo_unidade = ESCOPO_PROJETO
        item.instituicao_id = inst_id

    item.numero_etiqueta = (payload.get("numero_etiqueta") or "").strip() or None
    item.localizacao = (payload.get("localizacao") or "").strip() or None
    item.departamento = (payload.get("departamento") or "").strip() or None
    item.propriedade = normalizar_propriedade(payload.get("propriedade"))
    item.origem = normalizar_origem(payload.get("origem"))
    item.forma_aquisicao = (payload.get("forma_aquisicao") or "").strip() or None
    item.documento_nf = (payload.get("documento_nf") or "").strip() or None
    item.data_aquisicao = parse_data_aquisicao(payload.get("data_aquisicao"))
    item.situacao = normalizar_situacao(payload.get("situacao"), data_baixa=payload.get("data_baixa"))
    item.motivo_baixa = (payload.get("motivo_baixa") or "").strip() or None
    item.data_baixa = parse_data_aquisicao(payload.get("data_baixa"))
    item.observacao = (payload.get("observacao") or "").strip() or None
    categoria_id = (payload.get("categoria_id") or "").strip() or None
    if categoria_id:
        cat = (
            await db.execute(
                select(ComprasCategoriaDB).where(
                    ComprasCategoriaDB.id == categoria_id,
                    ComprasCategoriaDB.organizacao_id == _org_id(usuario),
                )
            )
        ).scalar_one_or_none()
        if not cat:
            raise HTTPException(status_code=400, detail="Categoria inválida.")
        if normalizar_segmento_catalogo(getattr(cat, "segmento", None)) != SEGMENTO_IMOBILIZADO:
            raise HTTPException(
                status_code=400,
                detail="No patrimônio use apenas categorias de Bem / imobilizado.",
            )
    item.categoria_id = categoria_id
    if "valor_centavos" in payload and payload.get("valor_centavos") is not None:
        item.valor_centavos = int(payload["valor_centavos"])
    elif payload.get("valor_reais") not in (None, ""):
        item.valor_centavos = reais_para_centavos(payload.get("valor_reais"))
    item.atualizado_em = agora_operacional_naive()
    return item


async def anexar_arquivo_patrimonio(
    db: AsyncSession,
    usuario: dict,
    patrimonio_id: str,
    file,
    tipo: Optional[str] = None,
):
    from compras_upload_utils import salvar_arquivo_compras

    org_id = _org_id(usuario)
    row = (
        await db.execute(
            select(ComprasPatrimonioDB).where(
                ComprasPatrimonioDB.id == patrimonio_id,
                ComprasPatrimonioDB.organizacao_id == org_id,
            )
        )
    ).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Bem não encontrado.")
    if not _sede(usuario) and row.instituicao_id != usuario.get("instituicao_id"):
        raise HTTPException(status_code=403, detail="Sem acesso a este bem.")
    conteudo = await file.read()
    caminho, nome, tamanho, content_type = await salvar_arquivo_compras(
        organizacao_id=org_id,
        pedido_id=row.id,
        file=file,
        conteudo=conteudo,
    )
    anexo = ComprasPatrimonioAnexoDB(
        patrimonio_id=row.id,
        nome_arquivo=nome,
        caminho_arquivo=caminho,
        content_type=content_type,
        tamanho_bytes=tamanho,
        tipo=normalizar_tipo_arquivo_bem(tipo),
        ativo=True,
    )
    db.add(anexo)
    await db.flush()
    return anexo


async def obter_anexo_patrimonio(db: AsyncSession, usuario: dict, patrimonio_id: str, anexo_id: str):
    org_id = _org_id(usuario)
    row = (
        await db.execute(
            select(ComprasPatrimonioDB).where(
                ComprasPatrimonioDB.id == patrimonio_id,
                ComprasPatrimonioDB.organizacao_id == org_id,
            )
        )
    ).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Bem não encontrado.")
    anexo = (
        await db.execute(
            select(ComprasPatrimonioAnexoDB).where(
                ComprasPatrimonioAnexoDB.id == anexo_id,
                ComprasPatrimonioAnexoDB.patrimonio_id == patrimonio_id,
                ComprasPatrimonioAnexoDB.ativo.is_(True),
            )
        )
    ).scalar_one_or_none()
    if not anexo:
        raise HTTPException(status_code=404, detail="Arquivo não encontrado.")
    return anexo


def _parse_data_economia(valor: Optional[str], rotulo: str) -> Optional[date]:
    if valor is None or not str(valor).strip():
        return None
    try:
        return date.fromisoformat(str(valor).strip()[:10])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"{rotulo} inválida.") from exc


async def relatorio_economia(
    db: AsyncSession,
    usuario: dict,
    competencia: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
    instituicao_id: Optional[str] = None,
    escopo: Optional[str] = None,
) -> dict:
    visao_organizacao = _sede(usuario)
    inicio = _parse_data_economia(data_inicio, "Data inicial")
    fim = _parse_data_economia(data_fim, "Data final")
    if inicio and fim and inicio > fim:
        raise HTTPException(status_code=400, detail="A data inicial não pode ser depois da data final.")

    escopo_filtro = (escopo or "").strip().lower()
    instituicao_filtro = (instituicao_id or "").strip() or None
    if not visao_organizacao:
        instituicao_filtro = (usuario.get("instituicao_id") or "").strip() or None
        escopo_filtro = ""
        if not instituicao_filtro:
            raise HTTPException(status_code=403, detail="Usuário sem projeto vinculado.")
    elif escopo_filtro == ESCOPO_SEDE:
        instituicao_filtro = None
    elif escopo_filtro and escopo_filtro != ESCOPO_PROJETO:
        raise HTTPException(status_code=400, detail="Filtro de unidade inválido.")

    filtros = [
        ComprasPedidoDB.organizacao_id == _org_id(usuario),
        ComprasPedidoDB.status.in_({STATUS_APROVADO, STATUS_ENVIADO, STATUS_RECEBIDO}),
    ]
    if competencia:
        filtros.append(ComprasPedidoDB.competencia == normalizar_competencia(competencia))
    if instituicao_filtro:
        filtros.append(ComprasPedidoDB.instituicao_id == instituicao_filtro)
        filtros.append(ComprasPedidoDB.escopo_unidade != ESCOPO_SEDE)
    elif escopo_filtro == ESCOPO_SEDE:
        filtros.append(ComprasPedidoDB.escopo_unidade == ESCOPO_SEDE)

    pedidos = (
        await db.execute(select(ComprasPedidoDB).where(*filtros))
    ).scalars().all()
    pedidos = [
        pedido for pedido in pedidos
        if pedido_no_periodo_economia(data_referencia_economia(pedido), inicio, fim)
    ]
    ids = [pedido.id for pedido in pedidos]
    cotacoes_por_pedido: dict[str, list] = defaultdict(list)
    if ids:
        cotacoes = (
            await db.execute(
                select(ComprasCotacaoDB).where(ComprasCotacaoDB.pedido_id.in_(ids))
            )
        ).scalars().all()
        for cotacao in cotacoes:
            cotacoes_por_pedido[cotacao.pedido_id].append(cotacao)

    nomes_instituicao = await _nomes_instituicao(
        db,
        [pedido.instituicao_id for pedido in pedidos if pedido.instituicao_id],
    )
    org_nome = await _nome_organizacao(db, _org_id(usuario))

    total_escolhida = 0
    total_cheio = 0
    total_vs_maior = 0
    total_vs_media = 0
    linhas = []
    for pedido in pedidos:
        cotacoes = cotacoes_por_pedido.get(pedido.id, [])
        base = [c for c in cotacoes if getattr(c, "ativa", True) or c.escolhida]
        if not base:
            base = cotacoes
        escolhida = next((c for c in base if c.escolhida), None)
        eco = economia_centavos(
            [c.valor_centavos for c in base],
            escolhida.valor_centavos if escolhida else None,
        )
        valor_escolhida = escolhida.valor_centavos if escolhida else 0
        total_escolhida += valor_escolhida
        total_cheio += eco["valor_cheio_centavos"]
        total_vs_maior += eco["economia_vs_maior_centavos"]
        total_vs_media += eco["economia_vs_media_centavos"]
        escopo_pedido = getattr(pedido, "escopo_unidade", ESCOPO_PROJETO) or ESCOPO_PROJETO
        sede_pedido = escopo_pedido == ESCOPO_SEDE
        dia = data_referencia_economia(pedido)
        linhas.append({
            "pedido_id": pedido.id,
            "titulo": (pedido.titulo or pedido.grupo_codigo or "Pedido").strip(),
            "competencia": pedido.competencia,
            "data_referencia": dia.isoformat() if dia else None,
            "tipo": pedido.tipo,
            "tipo_rotulo": rotulo_tipo_pedido(pedido.tipo),
            "escopo_unidade": escopo_pedido,
            "grupo_chave": "sede" if sede_pedido else (pedido.instituicao_id or "projeto"),
            "instituicao_id": None if sede_pedido else pedido.instituicao_id,
            "instituicao_nome": rotulo_unidade_relatorio(
                escopo_unidade=escopo_pedido,
                instituicao_nome=nomes_instituicao.get(pedido.instituicao_id),
                organizacao_nome=org_nome,
            ),
            "valor_escolhida_centavos": valor_escolhida,
            "cotacoes": [
                {
                    "fornecedor_nome": c.fornecedor_nome,
                    "valor_centavos": c.valor_centavos,
                    "escolhida": bool(c.escolhida),
                }
                for c in base
            ],
            **eco,
        })

    grupos: dict[str, dict] = {}
    for linha in linhas:
        grupo = grupos.get(linha["grupo_chave"])
        if grupo is None:
            grupo = {
                "chave": linha["grupo_chave"],
                "nome": linha["instituicao_nome"],
                "instituicao_id": linha["instituicao_id"],
                "escopo_unidade": linha["escopo_unidade"],
                "pedidos": 0,
                "total_escolhida_centavos": 0,
                "total_cheio_centavos": 0,
                "economia_vs_maior_centavos": 0,
                "economia_vs_media_centavos": 0,
                "linhas": [],
            }
            grupos[linha["grupo_chave"]] = grupo
        grupo["pedidos"] += 1
        grupo["total_escolhida_centavos"] += linha["valor_escolhida_centavos"]
        grupo["total_cheio_centavos"] += linha["valor_cheio_centavos"]
        grupo["economia_vs_maior_centavos"] += linha["economia_vs_maior_centavos"]
        grupo["economia_vs_media_centavos"] += linha["economia_vs_media_centavos"]
        grupo["linhas"].append(linha)

    projetos = sorted(
        grupos.values(),
        key=lambda grupo: (grupo["chave"] != "sede", grupo["nome"].lower()),
    )
    for grupo in projetos:
        grupo["linhas"].sort(key=lambda linha: (linha["data_referencia"] or "", linha["titulo"]))

    return {
        "visao_organizacao": visao_organizacao,
        "data_inicio": inicio.isoformat() if inicio else None,
        "data_fim": fim.isoformat() if fim else None,
        "instituicao_id": instituicao_filtro,
        "escopo": escopo_filtro or None,
        "pedidos": len(linhas),
        "total_escolhida_centavos": total_escolhida,
        "total_cheio_centavos": total_cheio,
        "economia_vs_maior_centavos": total_vs_maior,
        "economia_vs_media_centavos": total_vs_media,
        "projetos": projetos,
        "linhas": linhas,
    }


def sugestao_janela(competencia: str, *, semana: Optional[int] = None) -> dict:
    competencia_n = normalizar_competencia(competencia)
    ano, mes = map(int, competencia_n.split("-"))
    if semana is not None:
        inicio, fim = periodo_semana_util_mes(ano, mes, semana)
    else:
        inicio, fim = sugerir_janela_competencia(ano, mes)
    return {
        "competencia": competencia_n,
        "data_inicio": inicio.isoformat(),
        "data_fim": fim.isoformat(),
        "semana": semana,
    }


async def definir_modulo_ativo(db: AsyncSession, usuario: dict, ativo: bool) -> dict:
    if usuario_global_consulta_compras(usuario):
        raise HTTPException(status_code=403, detail="Usuários globais apenas consultam o módulo Compras.")
    if not (
        _sede(usuario)
        or usuario.get("is_global")
        or _perfil(usuario) == "Global"
    ):
        raise HTTPException(status_code=403, detail="Somente Sede, Global ou Manutenção ativam o módulo.")
    org = (
        await db.execute(select(OrganizacaoDB).where(OrganizacaoDB.id == _org_id(usuario)))
    ).scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=404, detail="Organização não encontrada.")
    org.compras_ativo = bool(ativo)
    if org.compras_ativo:
        await garantir_cadastros_padrao(db, org.id)
    return {"compras_ativo": bool(org.compras_ativo)}
