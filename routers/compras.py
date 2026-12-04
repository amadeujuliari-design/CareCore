"""API do modulo Compras."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Body, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from compras_itens_consumo_planilha import extrair_itens_consumo
from compras_pedido_fluxo import (
    arquivar_orcamento_assinado_govbr,
    assinar_orcamento_e_aprovar_sede,
    confirmar_evento_pedido,
    confirmar_revisao_itens_pedido,
    desativar_cotacao,
    contagem_fila_assinatura,
    enviar_email_fornecedor,
    enviar_orcamento_para_representante,
    enviar_solicitacao_cotacao_fornecedores,
    gerar_pedido_compra,
    ler_bytes_anexo,
    listar_contratos_assinados_representante,
    listar_alertas_contrato_assinado,
    liberar_cotacao_para_escolha,
    editar_texto_evento_pedido,
    registrar_comunicacao_pedido,
    marcar_leitura_caixa_suprimentos,
    registrar_impressao_nf_e_opcional_encerrar,
    registrar_impressao_nf_suprimentos,
    registrar_nota_fiscal,
    remover_nota_fiscal,
    assinar_nota_fiscal_pendente,
    marcar_leitura_a_pagar,
    reabrir_pedido_a_pagar,
    reabrir_processo_para_fase,
    reabrir_orcamento_aprovado,
    reabrir_pedido,
    resgatar_pedidos_nf_pronta_a_pagar,
    resgatar_patrimonios_imobilizado_pendentes,
    remover_anexo_pedido,
    separar_fila_assinatura,
    listar_fila_nf_pagamento,
    listar_fila_nf_pagamento_suprimentos,
    listar_fila_extrato_projeto,
    enviar_emergencia_para_pagamento,
    confirmar_nf_enviada_pagamento,
    enviar_nfs_notas_pendentes,
    substituir_contrato_assinado,
    reprovar_pedido,
    rascunho_email_compras,
    upload_anexo_pedido,
    liberar_contrato_infraestrutura,
    registrar_ausencia_contrato,
    registrar_contrato_assinado,
    definir_pagamento_parcelas,
    quitar_pagamento_infra,
)
from compras_service import (
    _iso,
    alinhar_status_consumo_escolhido_pelo_projeto,
    aprovar_sede,
    aprovar_unidade,
    cancelar_pedido,
    copiar_pedido_concluido,
    criar_pedido,
    excluir_pedido_cancelado,
    excluir_rascunho_pedido,
    definir_modulo_ativo,
    escolher_cotacao,
    enviar_fornecedor,
    registrar_compra_direta,
    exigir_modulo,
    garantir_cadastros_padrao,
    listar_categorias,
    listar_fontes,
    listar_fornecedores,
    listar_itens_consumo,
    listar_janelas,
    anexar_arquivo_patrimonio,
    listar_patrimonio,
    obter_anexo_patrimonio,
    listar_pedidos,
    listar_unidades,
    liberar_unidade_janela,
    obter_pedido,
    org_compras_ativo,
    publicar_janelas_ano,
    receber_pedido,
    registrar_cotacao,
    relatorio_economia,
    revogar_escolha_cotacao,
    excluir_categoria,
    excluir_fonte,
    excluir_item_consumo,
    salvar_categoria,
    salvar_fonte,
    salvar_fornecedor,
    salvar_janela,
    excluir_janela,
    salvar_item_consumo,
    importar_itens_consumo,
    sanear_itens_consumo,
    salvar_patrimonio,
    atualizar_rascunho,
    _nome_organizacao,
    _nomes_instituicao,
    _serializar_patrimonio,
    serializar_pedido,
    submeter_pedido,
    substituir_itens,
    sugestao_janela,
    _mapa_projetos_fornecedores,
    _mapa_categorias_fornecedores,
    _serializar_fornecedor,
)
from compras_regras import (
    STATUS_AGUARDANDO_SEDE,
    TIPOS_COTACAO_PROJETO,
    usuario_e_sede_compras,
    usuario_global_assina_orcamento,
    usuario_global_consulta_compras,
    usuario_pode_aprovar_sede,
    usuario_pode_cadastrar_mestre_compras,
    usuario_sede_pode_ver_tipo,
    usuario_ve_modulo_compras,
)
from database import get_db
from security import get_usuario_logado


def _escrita_assinatura_global(path: str) -> bool:
    if path.endswith("/assinar-orcamento-sede") or path.endswith("/assinatura-digital"):
        return True
    if path.endswith("/orcamento-govbr"):
        return True
    if "/contratos/" in path and (path.endswith("/assinado") or path.endswith("/substituir")):
        return True
    if path.endswith("/escolher") and "/cotacoes/" in path:
        return True
    return path.endswith("/cotacoes/revogar-escolha")


async def _bloquear_escrita_global(
    request: Request,
    usuario_atual: dict = Depends(get_usuario_logado),
) -> None:
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return
    if not usuario_global_consulta_compras(usuario_atual):
        return
    if _escrita_assinatura_global(request.url.path) and usuario_global_assina_orcamento(usuario_atual):
        return
    raise HTTPException(status_code=403, detail="Usuários globais apenas consultam o módulo Compras.")


router = APIRouter(
    prefix="/api/compras",
    tags=["Compras"],
    dependencies=[Depends(_bloquear_escrita_global)],
)


class PedidoItemIn(BaseModel):
    descricao: str
    quantidade: float = 1
    unidade_medida: Optional[str] = None
    marca_preferencial: Optional[str] = None
    categoria_id: Optional[str] = None
    observacao: Optional[str] = None
    catalogo_item_id: Optional[str] = None
    embalagem: Optional[str] = None


class PedidoCreateIn(BaseModel):
    tipo: str = "consumo"
    competencia: Optional[str] = None
    escopo_unidade: Optional[str] = "projeto"
    instituicao_id: Optional[str] = None
    fonte_recurso_id: Optional[str] = None
    observacao: Optional[str] = None
    data_envio_prevista: Optional[str] = None
    envio_automatico: Optional[bool] = False
    titulo: Optional[str] = None
    justificativa: Optional[str] = None
    urgencia: Optional[str] = None
    data_desejada: Optional[str] = None
    local_texto: Optional[str] = None
    patrimonio_id: Optional[str] = None
    defeito: Optional[str] = None
    tipo_manutencao: Optional[str] = None
    escopo_servico: Optional[str] = None
    valor_estimado_centavos: Optional[int] = None
    valor_estimado_reais: Optional[float] = None
    info_pedido: Optional[str] = None
    fornecedor_pedido_nome: Optional[str] = None
    fornecedor_pedido_info: Optional[str] = None
    destino_compras: Optional[str] = None
    emergencia_forma_pagamento: Optional[str] = None
    itens: list[PedidoItemIn] = Field(default_factory=list)


class PedidoRascunhoIn(BaseModel):
    data_envio_prevista: Optional[str] = None
    envio_automatico: Optional[bool] = None
    titulo: Optional[str] = None
    justificativa: Optional[str] = None
    urgencia: Optional[str] = None
    data_desejada: Optional[str] = None
    local_texto: Optional[str] = None
    patrimonio_id: Optional[str] = None
    defeito: Optional[str] = None
    tipo_manutencao: Optional[str] = None
    escopo_servico: Optional[str] = None
    valor_estimado_centavos: Optional[int] = None
    valor_estimado_reais: Optional[float] = None
    fonte_recurso_id: Optional[str] = None
    observacao: Optional[str] = None
    info_pedido: Optional[str] = None
    fornecedor_pedido_nome: Optional[str] = None
    fornecedor_pedido_info: Optional[str] = None


class PedidoItensIn(BaseModel):
    itens: list[PedidoItemIn] = Field(default_factory=list)


class CotacaoIn(BaseModel):
    fornecedor_id: Optional[str] = None
    fornecedor_nome: Optional[str] = None
    fornecedor_contato: Optional[str] = None
    valor_centavos: Optional[int] = None
    valor_reais: Optional[float] = None
    observacao: Optional[str] = None


class RecebimentoItemIn(BaseModel):
    id: str
    quantidade_recebida: Optional[float] = None
    validade_lote: Optional[str] = None


class RecebimentoIn(BaseModel):
    observacao: Optional[str] = None
    divergencia: bool = False
    documento_nf: Optional[str] = None
    itens: list[RecebimentoItemIn] = Field(default_factory=list)


class EmailNotasPendentesIn(BaseModel):
    corpo: Optional[str] = None
    substituir: bool = False


class PagamentoParcelasIn(BaseModel):
    qtd_parcelas: int


class CancelarIn(BaseModel):
    motivo: Optional[str] = None


class ComunicacaoIn(BaseModel):
    tipo: str
    texto: str
    cotacao_id: Optional[str] = None


class EditarEventoIn(BaseModel):
    texto: str


class CopiarPedidoIn(BaseModel):
    modo: str = "inteiro"


class ReprovarIn(BaseModel):
    motivo: str


class ReabrirAprovadoIn(BaseModel):
    motivo: str


class ReabrirProcessoFaseIn(BaseModel):
    fase: str = Field(..., min_length=1)
    motivo: str = Field(..., min_length=3, max_length=2000)


class DesativarCotacaoIn(BaseModel):
    motivo: Optional[str] = None


class AssinarOrcamentoSedeIn(BaseModel):
    """Posição da assinatura em pontos PDF (origem inferior esquerdo). Todos opcionais = rodapé."""
    page: Optional[int] = Field(default=None, ge=0, description="Índice da página (0 = primeira)")
    x: Optional[float] = None
    y: Optional[float] = None
    width: Optional[float] = Field(default=None, gt=0)
    height: Optional[float] = Field(default=None, gt=0)


class SolicitacaoCotacaoIn(BaseModel):
    fornecedor_ids: list[str] = Field(default_factory=list, min_length=1)
    corpo: Optional[str] = Field(default=None, max_length=8000)


class EnviarEmailComprasIn(BaseModel):
    corpo: Optional[str] = Field(default=None, max_length=8000)
    fornecedor_id: Optional[str] = None


class JanelaIn(BaseModel):
    competencia: str
    data_inicio: str
    data_fim: str


class JanelaAnoIn(BaseModel):
    ano: int
    semana: int = Field(default=2, ge=1, le=4)


class LiberacaoIn(BaseModel):
    instituicao_id: str
    motivo: Optional[str] = None


class NomeCadastroIn(BaseModel):
    nome: str
    ativo: Optional[bool] = True
    segmento: Optional[str] = None
    # Aviso de nome parecido no front; se True, grava mesmo assim (nome idêntico continua bloqueado).
    permitir_semelhante: Optional[bool] = False


class CategoriaIn(NomeCadastroIn):
    segmento: Optional[str] = "consumo"
    depreciacao_anual_percentual: Optional[float] = None


class FonteIn(NomeCadastroIn):
    tipo: Optional[str] = None
    vigencia_inicio: Optional[str] = None
    vigencia_fim: Optional[str] = None


class FornecedorIn(BaseModel):
    nome: str
    categoria_id: Optional[str] = None
    cnpj: Optional[str] = None
    segmento: Optional[str] = None
    contato: Optional[str] = None
    telefone: Optional[str] = None
    email: Optional[str] = None
    email_empresa: Optional[str] = None
    cep: Optional[str] = None
    logradouro: Optional[str] = None
    numero: Optional[str] = None
    complemento: Optional[str] = None
    bairro: Optional[str] = None
    cidade: Optional[str] = None
    uf: Optional[str] = None
    atende_geral: Optional[bool] = True
    prazo_entrega_dias: Optional[int] = None
    categoria_ids: Optional[list[str]] = None
    projeto_ids: Optional[list[str]] = None
    ativo: Optional[bool] = True
    bloqueado: Optional[bool] = False
    observacao: Optional[str] = None


class PatrimonioIn(BaseModel):
    descricao: str
    escopo_unidade: Optional[str] = "projeto"
    instituicao_id: Optional[str] = None
    numero_etiqueta: Optional[str] = None
    localizacao: Optional[str] = None
    departamento: Optional[str] = None
    propriedade: Optional[str] = "aeb"
    origem: Optional[str] = "inventario"
    forma_aquisicao: Optional[str] = None
    documento_nf: Optional[str] = None
    data_aquisicao: Optional[str] = None
    valor_centavos: Optional[int] = None
    valor_reais: Optional[str] = None
    situacao: Optional[str] = "bom"
    motivo_baixa: Optional[str] = None
    data_baixa: Optional[str] = None
    observacao: Optional[str] = None
    categoria_id: Optional[str] = None


class ModuloIn(BaseModel):
    ativo: bool


async def _ctx(db: AsyncSession, usuario: dict) -> None:
    await exigir_modulo(db, usuario)
    from compras_horario_projeto import usuario_projeto_bloqueado_horario_compras

    bloqueio = usuario_projeto_bloqueado_horario_compras(usuario)
    if bloqueio:
        raise HTTPException(status_code=403, detail=bloqueio)
    org_id = usuario.get("organizacao_id")
    if org_id:
        await garantir_cadastros_padrao(db, org_id)


@router.get("/me/acesso")
async def me_acesso(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    org_id = usuario_atual.get("organizacao_id")
    ativo = await org_compras_ativo(db, org_id) if org_id else False
    consulta_global = usuario_global_consulta_compras(usuario_atual)
    permitido = consulta_global and ativo or usuario_ve_modulo_compras(
        perfil=usuario_atual.get("perfil_acesso") or "",
        compras_modulo_ativo=bool(usuario_atual.get("compras_modulo_ativo")),
        is_manutencao=bool(usuario_atual.get("is_manutencao")),
        org_compras_ativo=ativo,
    )
    sede = usuario_e_sede_compras(
        perfil=usuario_atual.get("perfil_acesso") or "",
        is_manutencao=bool(usuario_atual.get("is_manutencao")),
    )
    pode_mestre = usuario_pode_cadastrar_mestre_compras(
        perfil=usuario_atual.get("perfil_acesso") or "",
        is_manutencao=bool(usuario_atual.get("is_manutencao")),
        compras_modulo_ativo=bool(usuario_atual.get("compras_modulo_ativo")),
    )
    return {
        "permitido": permitido,
        "compras_ativo": ativo,
        "sede": sede,
        "pode_cadastrar_mestre": pode_mestre,
        "pode_ativar": (
            sede
            or bool(usuario_atual.get("is_global"))
            or (usuario_atual.get("perfil_acesso") == "Global")
        ) and not usuario_global_consulta_compras(usuario_atual),
        "consulta_global": consulta_global,
        "pode_assinar_orcamento": usuario_global_assina_orcamento(usuario_atual),
        "compras_modulo_ativo": bool(usuario_atual.get("compras_modulo_ativo")),
        "nfp_modulo_ativo": bool(usuario_atual.get("nfp_modulo_ativo")),
        "perfil": usuario_atual.get("perfil_acesso"),
        "instituicao_id": usuario_atual.get("instituicao_id"),
    }


@router.patch("/modulo")
async def patch_modulo(
    payload: ModuloIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    resultado = await definir_modulo_ativo(db, usuario_atual, payload.ativo)
    await db.commit()
    return resultado


@router.get("/janela/sugestao")
async def get_sugestao_janela(
    competencia: str = Query(...),
    semana: Optional[int] = Query(default=None, ge=1, le=4),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await exigir_modulo(db, usuario_atual)
    return sugestao_janela(competencia, semana=semana)


@router.get("/unidades")
async def get_unidades(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    return {"itens": await listar_unidades(db, usuario_atual["organizacao_id"])}


@router.get("/janelas")
async def get_janelas(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    return await listar_janelas(db, usuario_atual)


@router.post("/janelas")
async def post_janela(
    payload: JanelaIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    janela = await salvar_janela(db, usuario_atual, payload.model_dump())
    await db.commit()
    await db.refresh(janela)
    return {
        "id": janela.id,
        "competencia": janela.competencia,
        "data_inicio": janela.data_inicio.isoformat(),
        "data_fim": janela.data_fim.isoformat(),
    }


@router.post("/janelas/ano")
async def post_janelas_ano(
    payload: JanelaAnoIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    resultado = await publicar_janelas_ano(db, usuario_atual, payload.ano, semana=payload.semana)
    await db.commit()
    return resultado


@router.delete("/janelas/{janela_id}")
async def delete_janela(
    janela_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    await excluir_janela(db, usuario_atual, janela_id)
    await db.commit()
    return {"ok": True}


@router.post("/janelas/{janela_id}/liberar")
async def post_liberar(
    janela_id: str,
    payload: LiberacaoIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    lib = await liberar_unidade_janela(
        db, usuario_atual, janela_id, payload.instituicao_id, payload.motivo
    )
    await db.commit()
    return {"id": lib.id, "instituicao_id": lib.instituicao_id, "motivo": lib.motivo}


@router.get("/categorias")
async def get_categorias(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    return {"itens": await listar_categorias(db, usuario_atual)}


@router.post("/categorias")
async def post_categoria(
    payload: CategoriaIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    row = await salvar_categoria(db, usuario_atual, payload.model_dump())
    await db.commit()
    await db.refresh(row)
    return {
        "id": row.id,
        "nome": row.nome,
        "segmento": getattr(row, "segmento", None) or "consumo",
        "ativo": row.ativo,
    }


@router.put("/categorias/{categoria_id}")
async def put_categoria(
    categoria_id: str,
    payload: CategoriaIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    row = await salvar_categoria(db, usuario_atual, payload.model_dump(), categoria_id)
    await db.commit()
    return {
        "id": row.id,
        "nome": row.nome,
        "segmento": getattr(row, "segmento", None) or "consumo",
        "ativo": row.ativo,
        "depreciacao_anual_percentual": getattr(row, "depreciacao_anual_percentual", None),
    }


@router.delete("/categorias/{categoria_id}")
async def delete_categoria(
    categoria_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    await excluir_categoria(db, usuario_atual, categoria_id)
    await db.commit()
    return {"ok": True}


class ItemConsumoIn(BaseModel):
    descricao: str
    categoria_id: Optional[str] = None
    unidade_medida: Optional[str] = None
    embalagem: Optional[str] = None
    marca_preferencial: Optional[str] = None
    sinonimos: Optional[str] = None
    fator_embalagem: Optional[float] = None
    perecivel: Optional[bool] = None
    equivalente_item_id: Optional[str] = None
    observacao: Optional[str] = None
    competencia_orcamento: Optional[str] = None
    ativo: Optional[bool] = True


@router.get("/itens-consumo")
async def get_itens_consumo(
    ativos: Optional[bool] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    return {"itens": await listar_itens_consumo(db, usuario_atual, ativos)}


async def _resposta_item_consumo(db, usuario, row) -> dict:
    cats = await listar_categorias(db, usuario)
    meta = {c["id"]: c for c in cats}
    cat = meta.get(row.categoria_id) if row.categoria_id else None
    return {
        "id": row.id,
        "categoria_id": row.categoria_id,
        "categoria_nome": cat.get("nome") if cat else None,
        "segmento": cat.get("segmento") if cat else "consumo",
        "competencia_orcamento": getattr(row, "competencia_orcamento", None) or "sede",
        "descricao": row.descricao,
        "chave": row.chave,
        "unidade_medida": row.unidade_medida,
        "embalagem": getattr(row, "embalagem", None),
        "marca_preferencial": row.marca_preferencial,
        "sinonimos": getattr(row, "sinonimos", None),
        "fator_embalagem": getattr(row, "fator_embalagem", None),
        "perecivel": bool(getattr(row, "perecivel", False)),
        "equivalente_item_id": getattr(row, "equivalente_item_id", None),
        "observacao": row.observacao,
        "ativo": bool(row.ativo),
    }


@router.post("/itens-consumo")
async def post_item_consumo(
    payload: ItemConsumoIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    row = await salvar_item_consumo(db, usuario_atual, payload.model_dump())
    await db.commit()
    await db.refresh(row)
    return await _resposta_item_consumo(db, usuario_atual, row)


@router.put("/itens-consumo/{item_id}")
async def put_item_consumo(
    item_id: str,
    payload: ItemConsumoIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    row = await salvar_item_consumo(db, usuario_atual, payload.model_dump(), item_id)
    await db.commit()
    await db.refresh(row)
    return await _resposta_item_consumo(db, usuario_atual, row)


@router.delete("/itens-consumo/{item_id}")
async def delete_item_consumo(
    item_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    await excluir_item_consumo(db, usuario_atual, item_id)
    await db.commit()
    return {"ok": True}


@router.post("/itens-consumo/importar")
async def post_importar_itens_consumo(
    arquivo: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    conteudo = await arquivo.read()
    linhas = extrair_itens_consumo(conteudo, arquivo.filename or "")
    if not linhas:
        raise HTTPException(status_code=400, detail="Nenhum item encontrado na planilha.")
    resumo = await importar_itens_consumo(db, usuario_atual, linhas)
    await db.commit()
    return resumo


@router.post("/itens-consumo/sanear")
async def post_sanear_itens_consumo(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    resumo = await sanear_itens_consumo(db, usuario_atual)
    await db.commit()
    return resumo


@router.get("/fontes")
async def get_fontes(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    return {"itens": await listar_fontes(db, usuario_atual)}


@router.post("/fontes")
async def post_fonte(
    payload: FonteIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    row = await salvar_fonte(db, usuario_atual, payload.model_dump())
    await db.commit()
    await db.refresh(row)
    return {"id": row.id, "nome": row.nome, "ativo": row.ativo, "tipo": getattr(row, "tipo", None)}


@router.put("/fontes/{fonte_id}")
async def put_fonte(
    fonte_id: str,
    payload: FonteIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    row = await salvar_fonte(db, usuario_atual, payload.model_dump(), fonte_id)
    await db.commit()
    return {"id": row.id, "nome": row.nome, "ativo": row.ativo}


@router.delete("/fontes/{fonte_id}")
async def delete_fonte(
    fonte_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    await excluir_fonte(db, usuario_atual, fonte_id)
    await db.commit()
    return {"ok": True}


@router.get("/fornecedores")
async def get_fornecedores(
    ativos: Optional[bool] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    return {"itens": await listar_fornecedores(db, usuario_atual, ativos)}


async def _resposta_fornecedor(db, row) -> dict:
    mapa = await _mapa_projetos_fornecedores(db, [row.id])
    cats = await _mapa_categorias_fornecedores(db, [row.id])
    return _serializar_fornecedor(row, mapa.get(row.id, []), cats.get(row.id, []))


@router.post("/fornecedores")
async def post_fornecedor(
    payload: FornecedorIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    row = await salvar_fornecedor(db, usuario_atual, payload.model_dump())
    await db.commit()
    await db.refresh(row)
    return await _resposta_fornecedor(db, row)


@router.put("/fornecedores/{fornecedor_id}")
async def put_fornecedor(
    fornecedor_id: str,
    payload: FornecedorIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    row = await salvar_fornecedor(db, usuario_atual, payload.model_dump(), fornecedor_id)
    await db.commit()
    await db.refresh(row)
    return await _resposta_fornecedor(db, row)


@router.get("/pedidos")
async def get_pedidos(
    competencia: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None, alias="status_pedido"),
    status_grupo: Optional[str] = Query(default=None),
    tipo: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    return {
        "itens": await listar_pedidos(
            db,
            usuario_atual,
            competencia=competencia,
            status_filtro=status,
            status_grupo=status_grupo,
            tipo=tipo,
        )
    }


@router.post("/pedidos")
async def post_pedido(
    payload: PedidoCreateIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await criar_pedido(db, usuario_atual, payload.model_dump())
    await db.commit()
    await db.refresh(pedido)
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.get("/pedidos/{pedido_id}")
async def get_pedido(
    pedido_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await alinhar_status_consumo_escolhido_pelo_projeto(db, [pedido])
    await resgatar_pedidos_nf_pronta_a_pagar(db, usuario_atual, [pedido])
    mudou = False
    if await resgatar_patrimonios_imobilizado_pendentes(db, usuario_atual, [pedido]):
        mudou = True
    if marcar_leitura_caixa_suprimentos(usuario_atual, pedido):
        mudou = True
    if await marcar_leitura_a_pagar(usuario_atual, pedido):
        mudou = True
    if mudou:
        await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.patch("/pedidos/{pedido_id}")
async def patch_pedido(
    pedido_id: str,
    payload: PedidoRascunhoIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await atualizar_rascunho(db, usuario_atual, pedido, payload.model_dump(exclude_unset=True))
    await db.commit()
    await db.refresh(pedido)
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.put("/pedidos/{pedido_id}/itens")
async def put_itens(
    pedido_id: str,
    payload: PedidoItensIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await substituir_itens(db, usuario_atual, pedido, [i.model_dump() for i in payload.itens])
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/submeter")
async def post_submeter(
    pedido_id: str,
    confirmar_sem_tres_orcamentos: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    pedidos = await submeter_pedido(
        db,
        usuario_atual,
        pedido,
        confirmar_sem_tres_orcamentos=confirmar_sem_tres_orcamentos,
    )
    await db.commit()
    serializados = [
        await serializar_pedido(db, p, incluir_detalhe=True, usuario=usuario_atual)
        for p in pedidos
    ]
    return {
        "pedido": serializados[0],
        "pedidos": serializados,
        "dividido": len(serializados) > 1,
    }


@router.post("/pedidos/{pedido_id}/cotacoes")
async def post_cotacao(
    pedido_id: str,
    payload: CotacaoIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    cotacao = await registrar_cotacao(db, usuario_atual, pedido, payload.model_dump())
    await db.flush()
    cotacao_criada_id = cotacao.id
    await db.commit()
    serializado = await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)
    serializado["cotacao_criada_id"] = cotacao_criada_id
    return serializado


@router.post("/pedidos/{pedido_id}/cotacoes/{cotacao_id}/escolher")
async def post_escolher(
    pedido_id: str,
    cotacao_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await escolher_cotacao(db, usuario_atual, pedido, cotacao_id)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/liberar-escolha")
async def post_liberar_escolha(
    pedido_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    """Sede libera escolha do vencedor com menos de 3 orçamentos anexados."""
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await liberar_cotacao_para_escolha(db, usuario_atual, pedido)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/cotacoes/revogar-escolha")
async def post_revogar_escolha(
    pedido_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await revogar_escolha_cotacao(db, usuario_atual, pedido)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.get("/fila-assinatura/resumo")
async def get_fila_assinatura_resumo(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    """Contagem de pedidos aguardando escolha/assinatura da Sede (badge do menu)."""
    await _ctx(db, usuario_atual)
    if not usuario_global_assina_orcamento(usuario_atual) and not usuario_pode_aprovar_sede(
        perfil=str(usuario_atual.get("perfil_acesso") or ""),
        is_manutencao=bool(usuario_atual.get("is_manutencao")),
    ):
        return {"pendentes": 0}
    separada = await separar_fila_assinatura(db, usuario_atual)
    return {"pendentes": contagem_fila_assinatura(separada)}


@router.get("/alertas-contrato-assinado")
async def get_alertas_contrato_assinado(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    return {"itens": await listar_alertas_contrato_assinado(db, usuario_atual)}


@router.get("/fila-assinatura")
async def get_fila_assinatura(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    separada = await separar_fila_assinatura(db, usuario_atual)

    async def serial(pedido):
        return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)

    async def contratos(pares):
        saida = []
        for anexo, pedido in pares:
            item = await serial(pedido)
            item["contrato"] = {
                "id": anexo.id,
                "nome_arquivo": anexo.nome_arquivo,
                "etapa_contrato": anexo.etapa_contrato,
                "criado_em": _iso(anexo.criado_em),
            }
            saida.append(item)
        return saida

    return {
        "ver_infra": separada["ver_infra"],
        "ver_representante": separada["ver_representante"],
        "orcamentos_infra": [await serial(p) for p in separada["orcamentos_infra"]] if separada["ver_infra"] else [],
        "orcamentos_representante": [
            await serial(p) for p in separada["orcamentos_representante"]
        ] if separada["ver_representante"] else [],
        "contratos_infra": await contratos(separada["contratos_infra"]) if separada["ver_infra"] else [],
        "contratos_representante": (
            await contratos(separada["contratos_representante"]) if separada["ver_representante"] else []
        ),
    }


async def _resumo_fila_a_pagar(db: AsyncSession, pedidos: list, usuario: dict | None = None) -> dict:
    from time_operacional import agora_operacional_naive

    hoje = agora_operacional_naive().date()
    serializados = [
        await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario)
        for pedido in pedidos
    ]

    def chave_pagamento(item: dict):
        datas = [
            n.get("data_pagamento")
            for n in (item.get("notas_fiscais") or [])
            if n.get("data_pagamento") and (n.get("tipo_nf") or "") != "boleto"
        ]
        return min(datas) if datas else "9999-99-99"

    serializados.sort(key=lambda p: (chave_pagamento(p), p.get("atualizado_em") or ""))
    vencem_hoje = 0
    for item in serializados:
        datas = [
            n.get("data_pagamento")
            for n in (item.get("notas_fiscais") or [])
            if n.get("data_pagamento") and (n.get("tipo_nf") or "") != "boleto"
        ]
        if any(d == hoje.isoformat() for d in datas):
            vencem_hoje += 1
    return {
        "pendentes": len(serializados),
        "vencem_hoje": vencem_hoje,
        "pedidos": serializados,
    }


@router.get("/fila-nf-pagamento/resumo")
async def get_fila_nf_pagamento_resumo(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    try:
        pedidos = await listar_fila_nf_pagamento(db, usuario_atual)
    except HTTPException:
        return {"pendentes": 0, "vencem_hoje": 0}
    resumo = await _resumo_fila_a_pagar(db, pedidos, usuario_atual)
    return {"pendentes": resumo["pendentes"], "vencem_hoje": resumo["vencem_hoje"]}


@router.get("/fila-nf-pagamento")
async def get_fila_nf_pagamento(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedidos = await listar_fila_nf_pagamento(db, usuario_atual)
    resumo = await _resumo_fila_a_pagar(db, pedidos, usuario_atual)
    return {"pedidos": resumo["pedidos"], "vencem_hoje": resumo["vencem_hoje"]}


@router.get("/fila-nf-pagamento-suprimentos/resumo")
async def get_fila_nf_pagamento_suprimentos_resumo(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    try:
        pedidos = await listar_fila_nf_pagamento_suprimentos(db, usuario_atual)
    except HTTPException:
        return {"pendentes": 0, "vencem_hoje": 0}
    resumo = await _resumo_fila_a_pagar(db, pedidos, usuario_atual)
    return {"pendentes": resumo["pendentes"], "vencem_hoje": resumo["vencem_hoje"]}


@router.get("/fila-nf-pagamento-suprimentos")
async def get_fila_nf_pagamento_suprimentos(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedidos = await listar_fila_nf_pagamento_suprimentos(db, usuario_atual)
    resumo = await _resumo_fila_a_pagar(db, pedidos, usuario_atual)
    return {"pedidos": resumo["pedidos"], "vencem_hoje": resumo["vencem_hoje"]}


@router.get("/fila-extrato/resumo")
async def get_fila_extrato_resumo(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedidos = await listar_fila_extrato_projeto(db, usuario_atual)
    return {"pendentes": len(pedidos)}


@router.post("/pedidos/{pedido_id}/enviar-pagamento")
async def post_enviar_emergencia_pagamento(
    pedido_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await enviar_emergencia_para_pagamento(db, usuario_atual, pedido)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/confirmar-nf-pagamento")
async def post_confirmar_nf_pagamento(
    pedido_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    """Legado: confirmação antiga. Preferir impressão em A pagar, que já conclui."""
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await confirmar_nf_enviada_pagamento(db, usuario_atual, pedido)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/reabrir-a-pagar")
async def post_reabrir_a_pagar(
    pedido_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await reabrir_pedido_a_pagar(db, usuario_atual, pedido)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/reabrir-processo")
async def post_reabrir_processo(
    pedido_id: str,
    payload: ReabrirProcessoFaseIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    """Sede escolhe a fase do fluxo para a qual o pedido deve voltar."""
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await reabrir_processo_para_fase(
        db,
        usuario_atual,
        pedido,
        fase=payload.fase,
        motivo=payload.motivo,
    )
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/email-notas-pendentes")
async def post_email_notas_pendentes(
    pedido_id: str,
    payload: EmailNotasPendentesIn = Body(default_factory=EmailNotasPendentesIn),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    resultado = await enviar_nfs_notas_pendentes(
        db,
        usuario_atual,
        pedido,
        corpo=payload.corpo,
        substituir=payload.substituir,
    )
    await db.commit()
    return resultado


@router.post("/pedidos/{pedido_id}/fila-representante")
async def post_fila_representante(
    pedido_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await enviar_orcamento_para_representante(db, usuario_atual, pedido)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.get("/assinatura-eletronica-gestor")
async def get_assinatura_eletronica_gestor(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    """Informa se o gestor logado já definiu a senha de assinatura de documentos."""
    perfil = str(usuario_atual.get("perfil_acesso") or "").strip()
    if perfil != "Gestor":
        return {"gestor": False, "cadastrada": False}
    from models import UsuarioDB
    from sqlalchemy import select

    row = (
        await db.execute(select(UsuarioDB).where(UsuarioDB.id == usuario_atual.get("id")))
    ).scalar_one_or_none()
    return {
        "gestor": True,
        "cadastrada": bool(row and getattr(row, "assinatura_eletronica_senha_hash", None)),
    }


@router.get("/assinatura-digital")
async def get_assinatura_digital(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    from models import UsuarioDB
    from sqlalchemy import select

    row = (
        await db.execute(select(UsuarioDB).where(UsuarioDB.id == usuario_atual.get("id")))
    ).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    return {
        "cadastrada": bool(getattr(row, "assinatura_digital_caminho", None)),
        "nome_arquivo": getattr(row, "assinatura_digital_nome", None),
    }


@router.get("/assinatura-digital/arquivo")
async def get_assinatura_digital_arquivo(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    """Baixa o PDF de assinatura do usuário logado (para prévia no posicionamento)."""
    await _ctx(db, usuario_atual)
    from models import UsuarioDB
    from sqlalchemy import select

    row = (
        await db.execute(select(UsuarioDB).where(UsuarioDB.id == usuario_atual.get("id")))
    ).scalar_one_or_none()
    if not row or not getattr(row, "assinatura_digital_caminho", None):
        raise HTTPException(status_code=404, detail="Assinatura digital não cadastrada.")
    conteudo, content_type = ler_bytes_anexo(row.assinatura_digital_caminho)
    nome = getattr(row, "assinatura_digital_nome", None) or "assinatura.pdf"
    return Response(
        content=conteudo,
        media_type=content_type or "application/pdf",
        headers={"Content-Disposition": f'inline; filename="{nome}"'},
    )


@router.post("/assinatura-digital")
async def post_assinatura_digital(
    arquivo: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    """Cadastra/atualiza o PDF de assinatura digital do usuário da Sede."""
    await _ctx(db, usuario_atual)
    if not usuario_global_assina_orcamento(usuario_atual) and not usuario_pode_aprovar_sede(
        perfil=str(usuario_atual.get("perfil_acesso") or ""),
        is_manutencao=bool(usuario_atual.get("is_manutencao")),
    ):
        raise HTTPException(status_code=403, detail="Somente quem assina o orçamento cadastra a assinatura digital.")
    from models import UsuarioDB
    from sqlalchemy import select
    from compras_upload_utils import salvar_arquivo_compras, remover_arquivo_compras

    nome = (arquivo.filename or "").lower()
    if not nome.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Envie um arquivo PDF da assinatura.")
    conteudo = await arquivo.read()
    if not conteudo:
        raise HTTPException(status_code=400, detail="Arquivo vazio.")
    row = (
        await db.execute(select(UsuarioDB).where(UsuarioDB.id == usuario_atual.get("id")))
    ).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    caminho_antigo = getattr(row, "assinatura_digital_caminho", None)
    caminho, nome_original, _tam, _ct = await salvar_arquivo_compras(
        organizacao_id=usuario_atual.get("organizacao_id") or row.organizacao_id,
        pedido_id=f"assinatura-{row.id}",
        file=arquivo,
        conteudo=conteudo,
    )
    row.assinatura_digital_caminho = caminho
    row.assinatura_digital_nome = nome_original
    if caminho_antigo and caminho_antigo != caminho:
        remover_arquivo_compras(caminho_antigo)
    await db.commit()
    return {"cadastrada": True, "nome_arquivo": nome_original}


@router.post("/pedidos/{pedido_id}/orcamento-govbr")
async def post_orcamento_govbr(
    pedido_id: str,
    arquivo: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    """Arquiva o PDF assinado no portal gov.br e aprova o pedido na Sede."""
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await arquivar_orcamento_assinado_govbr(db, usuario_atual, pedido, file=arquivo)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/aprovar-unidade")
async def post_aprovar_unidade(
    pedido_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await aprovar_unidade(db, usuario_atual, pedido)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/aprovar-sede")
async def post_aprovar_sede(
    pedido_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await aprovar_sede(db, usuario_atual, pedido)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/assinar-orcamento-sede")
async def post_assinar_orcamento_sede(
    pedido_id: str,
    payload: Optional[AssinarOrcamentoSedeIn] = Body(default=None),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    """Assina o orçamento vencedor (posição opcional) e aprova — cotação do projeto."""
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    dados = payload or AssinarOrcamentoSedeIn()
    await assinar_orcamento_e_aprovar_sede(
        db,
        usuario_atual,
        pedido,
        page_index=dados.page,
        x=dados.x,
        y=dados.y,
        width=dados.width,
        height=dados.height,
    )
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/enviar")
async def post_enviar(
    pedido_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await enviar_fornecedor(db, usuario_atual, pedido)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/compra-direta")
async def post_compra_direta(
    pedido_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await registrar_compra_direta(db, usuario_atual, pedido)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/sem-contrato")
async def post_sem_contrato(
    pedido_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await registrar_ausencia_contrato(db, usuario_atual, pedido)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/receber")
async def post_receber(
    pedido_id: str,
    payload: RecebimentoIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await receber_pedido(db, usuario_atual, pedido, payload.model_dump())
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/pagamento")
async def post_pagamento_parcelas(
    pedido_id: str,
    payload: PagamentoParcelasIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await definir_pagamento_parcelas(db, usuario_atual, pedido, payload.qtd_parcelas)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/pagamento/quitar")
async def post_pagamento_quitar(
    pedido_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await quitar_pagamento_infra(db, usuario_atual, pedido)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/nf-impressa")
async def post_nf_impressa(
    pedido_id: str,
    encerrar: bool = Query(default=False),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    """Sede imprime a NF; se encerrar=true e o status for Imprimir NF, vai para Encerrado."""
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await registrar_impressao_nf_e_opcional_encerrar(
        db, usuario_atual, pedido, encerrar=bool(encerrar),
    )
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/cancelar")
async def post_cancelar(
    pedido_id: str,
    payload: CancelarIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await cancelar_pedido(db, usuario_atual, pedido, payload.motivo)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/excluir")
async def post_excluir_rascunho(
    pedido_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await excluir_rascunho_pedido(db, usuario_atual, pedido)
    await db.commit()
    return {"ok": True}


@router.post("/pedidos/{pedido_id}/excluir-cancelado")
async def post_excluir_cancelado(
    pedido_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await excluir_pedido_cancelado(db, usuario_atual, pedido)
    await db.commit()
    return {"ok": True}


@router.post("/pedidos/{pedido_id}/reprovar")
async def post_reprovar(
    pedido_id: str,
    payload: ReprovarIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await reprovar_pedido(db, usuario_atual, pedido, payload.motivo)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/reabrir")
async def post_reabrir(
    pedido_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await reabrir_pedido(db, usuario_atual, pedido)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/reabrir-aprovado")
async def post_reabrir_aprovado(
    pedido_id: str,
    payload: ReabrirAprovadoIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await reabrir_orcamento_aprovado(db, usuario_atual, pedido, payload.motivo)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/comunicacao")
async def post_comunicacao(
    pedido_id: str,
    payload: ComunicacaoIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await registrar_comunicacao_pedido(
        db,
        usuario_atual,
        pedido,
        tipo=payload.tipo,
        texto=payload.texto,
        cotacao_id=payload.cotacao_id,
    )
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/copiar")
async def post_copiar_pedido(
    pedido_id: str,
    payload: CopiarPedidoIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    novo = await copiar_pedido_concluido(db, usuario_atual, pedido_id, payload.modo)
    await db.commit()
    return await serializar_pedido(db, novo, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/eventos/{evento_id}")
async def post_editar_evento(
    pedido_id: str,
    evento_id: str,
    payload: EditarEventoIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await editar_texto_evento_pedido(db, usuario_atual, pedido, evento_id, payload.texto)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/itens-revisados")
async def post_itens_revisados(
    pedido_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    """Confirma conferência da última alteração de itens (aviso âmbar → padrão)."""
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await confirmar_revisao_itens_pedido(db, usuario_atual, pedido)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/eventos/{evento_id}/confirmar")
async def post_confirmar_evento(
    pedido_id: str,
    evento_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    """Ok na timeline: outra parte confirma alteração/anexo pendente."""
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await confirmar_evento_pedido(db, usuario_atual, pedido, evento_id)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/anexos")
async def post_anexo(
    pedido_id: str,
    tipo: str = Form(...),
    cotacao_id: Optional[str] = Form(default=None),
    substituir_anexo_id: Optional[str] = Form(default=None),
    classe_documento: Optional[str] = Form(default=None),
    parcela_numero: Optional[int] = Form(default=None),
    arquivo: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await upload_anexo_pedido(
        db,
        usuario_atual,
        pedido,
        file=arquivo,
        tipo=tipo,
        cotacao_id=cotacao_id,
        substituir_anexo_id=substituir_anexo_id,
        classe_documento=classe_documento,
        parcela_numero=parcela_numero,
    )
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/contratos/{anexo_id}/revisar")
async def post_revisar_contrato(
    pedido_id: str,
    anexo_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await liberar_contrato_infraestrutura(db, usuario_atual, pedido, anexo_id)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/contratos/{anexo_id}/assinado")
async def post_contrato_assinado(
    pedido_id: str,
    anexo_id: str,
    arquivo: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await registrar_contrato_assinado(db, usuario_atual, pedido, anexo_id, file=arquivo)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.get("/documentos-assinados")
async def get_documentos_assinados(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    return await listar_contratos_assinados_representante(db, usuario_atual)


@router.post("/pedidos/{pedido_id}/contratos/{anexo_id}/substituir")
async def post_substituir_contrato_assinado(
    pedido_id: str,
    anexo_id: str,
    arquivo: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await substituir_contrato_assinado(db, usuario_atual, pedido, anexo_id, file=arquivo)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.get("/pedidos/{pedido_id}/anexos/{anexo_id}/arquivo")
async def get_anexo_arquivo(
    pedido_id: str,
    anexo_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    from models import ComprasPedidoAnexoDB
    from sqlalchemy import select
    from urllib.parse import quote

    anexo = (
        await db.execute(
            select(ComprasPedidoAnexoDB).where(
                ComprasPedidoAnexoDB.id == anexo_id,
                ComprasPedidoAnexoDB.pedido_id == pedido.id,
            )
        )
    ).scalar_one_or_none()
    if not anexo:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Anexo não encontrado.")
    conteudo, content_type = ler_bytes_anexo(anexo.caminho_arquivo)
    media = content_type or anexo.content_type or "application/octet-stream"
    nome = (anexo.nome_arquivo or "anexo").replace('"', "").strip() or "anexo"
    # ASCII fallback + filename* evita o browser salvar o UUID do path.
    nome_ascii = nome.encode("ascii", "ignore").decode("ascii").strip() or "anexo"
    if "." not in nome_ascii and media == "application/pdf":
        nome_ascii = f"{nome_ascii}.pdf"
        if "." not in nome:
            nome = f"{nome}.pdf"
    disposition = (
        f'inline; filename="{nome_ascii}"; '
        f"filename*=UTF-8''{quote(nome)}"
    )
    return Response(
        content=conteudo,
        media_type=media,
        headers={
            "Content-Disposition": disposition,
            "Cache-Control": "private, no-store",
        },
    )


@router.post("/pedidos/{pedido_id}/anexos/{anexo_id}/remover")
async def post_remover_anexo(
    pedido_id: str,
    anexo_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    """Remove PDF de orçamento anexado (projeto em cotação ou Sede)."""
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await remover_anexo_pedido(db, usuario_atual, pedido, anexo_id)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pdf/juntar")
async def post_juntar_pdfs_nf(
    arquivos: list[UploadFile] = File(default=[]),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    """Une PDFs na ordem enviada para pré-visualizar/posicionar carimbos no pacote final."""
    from compras_assinatura_pdf import juntar_pdfs

    _ = usuario_atual
    partes: list[bytes] = []
    for item in arquivos or []:
        if not item or not item.filename:
            continue
        bruto = await item.read()
        if bruto:
            partes.append(bruto)
    if not partes:
        raise HTTPException(status_code=400, detail="Selecione ao menos um PDF.")
    try:
        raw = partes[0] if len(partes) == 1 else juntar_pdfs(partes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc) or "Não foi possível unir os PDFs.") from exc
    return Response(
        content=raw,
        media_type="application/pdf",
        headers={"Content-Disposition": 'inline; filename="nf-unificada.pdf"'},
    )


@router.post("/pedidos/{pedido_id}/notas-fiscais")
async def post_nota_fiscal(
    pedido_id: str,
    tipo_nf: str = Form(default="produto"),
    numero: Optional[str] = Form(default=None),
    serie: Optional[str] = Form(default=None),
    chave_acesso: Optional[str] = Form(default=None),
    emitente_nome: Optional[str] = Form(default=None),
    emitente_cnpj: Optional[str] = Form(default=None),
    data_emissao: Optional[str] = Form(default=None),
    data_pagamento: Optional[str] = Form(default=None),
    valor_reais: Optional[str] = Form(default=None),
    observacao: Optional[str] = Form(default=None),
    carimbo_pagina: Optional[int] = Form(default=0),
    carimbo_x: Optional[float] = Form(default=None),
    carimbo_y: Optional[float] = Form(default=None),
    carimbo_w: Optional[float] = Form(default=None),
    carimbo_h: Optional[float] = Form(default=None),
    assinatura_pagina: Optional[int] = Form(default=0),
    assinatura_x: Optional[float] = Form(default=None),
    assinatura_y: Optional[float] = Form(default=None),
    assinatura_w: Optional[float] = Form(default=None),
    assinatura_h: Optional[float] = Form(default=None),
    carimbos_texto_json: Optional[str] = Form(default=None),
    carimbos_assinatura_json: Optional[str] = Form(default=None),
    senha_assinatura_eletronica: Optional[str] = Form(default=None),
    classe_documento: Optional[str] = Form(default=None),
    parcela_numero: Optional[int] = Form(default=None),
    arquivo: Optional[UploadFile] = File(default=None),
    arquivos: list[UploadFile] = File(default=[]),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    payload = {
        "tipo_nf": tipo_nf,
        "numero": numero,
        "serie": serie,
        "chave_acesso": chave_acesso,
        "emitente_nome": emitente_nome,
        "emitente_cnpj": emitente_cnpj,
        "data_emissao": data_emissao,
        "data_pagamento": data_pagamento,
        "valor_reais": valor_reais,
        "observacao": observacao,
        "carimbo_pagina": carimbo_pagina,
        "carimbo_x": carimbo_x,
        "carimbo_y": carimbo_y,
        "carimbo_w": carimbo_w,
        "carimbo_h": carimbo_h,
        "assinatura_pagina": assinatura_pagina,
        "assinatura_x": assinatura_x,
        "assinatura_y": assinatura_y,
        "assinatura_w": assinatura_w,
        "assinatura_h": assinatura_h,
        "carimbos_texto_json": carimbos_texto_json,
        "carimbos_assinatura_json": carimbos_assinatura_json,
        "senha_assinatura_eletronica": senha_assinatura_eletronica,
        "classe_documento": classe_documento,
        "parcela_numero": parcela_numero,
    }
    extras = []
    for item in arquivos or []:
        if item and item.filename:
            bruto = await item.read()
            if bruto:
                extras.append(bruto)
    await registrar_nota_fiscal(
        db, usuario_atual, pedido, file=arquivo, conteudo_xml=None, payload=payload, pdfs_junto=extras,
    )
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/notas-fiscais/{nota_id}/assinar")
async def post_assinar_nota_fiscal(
    pedido_id: str,
    nota_id: str,
    senha_assinatura_eletronica: Optional[str] = Form(default=None),
    data_pagamento: Optional[str] = Form(default=None),
    carimbo_pagina: Optional[int] = Form(default=0),
    carimbo_x: Optional[float] = Form(default=None),
    carimbo_y: Optional[float] = Form(default=None),
    carimbo_w: Optional[float] = Form(default=None),
    carimbo_h: Optional[float] = Form(default=None),
    assinatura_pagina: Optional[int] = Form(default=0),
    assinatura_x: Optional[float] = Form(default=None),
    assinatura_y: Optional[float] = Form(default=None),
    assinatura_w: Optional[float] = Form(default=None),
    assinatura_h: Optional[float] = Form(default=None),
    carimbos_texto_json: Optional[str] = Form(default=None),
    carimbos_assinatura_json: Optional[str] = Form(default=None),
    arquivo: Optional[UploadFile] = File(default=None),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    payload = {
        "senha_assinatura_eletronica": senha_assinatura_eletronica,
        "data_pagamento": data_pagamento,
        "carimbo_pagina": carimbo_pagina,
        "carimbo_x": carimbo_x,
        "carimbo_y": carimbo_y,
        "carimbo_w": carimbo_w,
        "carimbo_h": carimbo_h,
        "assinatura_pagina": assinatura_pagina,
        "assinatura_x": assinatura_x,
        "assinatura_y": assinatura_y,
        "assinatura_w": assinatura_w,
        "assinatura_h": assinatura_h,
        "carimbos_texto_json": carimbos_texto_json,
        "carimbos_assinatura_json": carimbos_assinatura_json,
    }
    await assinar_nota_fiscal_pendente(
        db, usuario_atual, pedido, nota_id, file=arquivo, payload=payload,
    )
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/notas-fiscais/{nota_id}/remover")
async def post_remover_nota_fiscal(
    pedido_id: str,
    nota_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await remover_nota_fiscal(db, usuario_atual, pedido, nota_id)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.post("/pedidos/{pedido_id}/gerar-pedido-compra")
async def post_gerar_pedido_compra(
    pedido_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await gerar_pedido_compra(db, usuario_atual, pedido)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.get("/pedidos/{pedido_id}/rascunho-email")
async def get_rascunho_email(
    pedido_id: str,
    tipo: str = Query("cotacao"),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    return await rascunho_email_compras(db, usuario_atual, pedido, tipo)


@router.post("/pedidos/{pedido_id}/enviar-email")
async def post_enviar_email(
    pedido_id: str,
    payload: Optional[EnviarEmailComprasIn] = Body(default=None),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    resultado = await enviar_email_fornecedor(
        db,
        usuario_atual,
        pedido,
        corpo=payload.corpo if payload else None,
        fornecedor_id=payload.fornecedor_id if payload else None,
    )
    await db.commit()
    return resultado


@router.post("/pedidos/{pedido_id}/solicitar-cotacao")
async def post_solicitar_cotacao(
    pedido_id: str,
    payload: SolicitacaoCotacaoIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    """Pede cotação por e-mail a N fornecedores (To individual em cada envio)."""
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    resultado = await enviar_solicitacao_cotacao_fornecedores(
        db, usuario_atual, pedido, payload.fornecedor_ids, corpo=payload.corpo,
    )
    await db.commit()
    detalhe = await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)
    return {**resultado, "pedido": detalhe}


@router.post("/pedidos/{pedido_id}/cotacoes/{cotacao_id}/desativar")
async def post_desativar_cotacao(
    pedido_id: str,
    cotacao_id: str,
    payload: DesativarCotacaoIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    pedido = await obter_pedido(db, usuario_atual, pedido_id)
    await desativar_cotacao(db, usuario_atual, pedido, cotacao_id, payload.motivo)
    await db.commit()
    return await serializar_pedido(db, pedido, incluir_detalhe=True, usuario=usuario_atual)


@router.get("/patrimonio")
async def get_patrimonio(
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    return {"itens": await listar_patrimonio(db, usuario_atual)}


async def _resposta_patrimonio(db, usuario, row) -> dict:
    nomes = await _nomes_instituicao(db, [row.instituicao_id] if row.instituicao_id else [])
    org_nome = await _nome_organizacao(db, usuario["organizacao_id"])
    return _serializar_patrimonio(row, nomes, org_nome)


@router.post("/patrimonio")
async def post_patrimonio(
    payload: PatrimonioIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    row = await salvar_patrimonio(db, usuario_atual, payload.model_dump())
    await db.commit()
    await db.refresh(row)
    return await _resposta_patrimonio(db, usuario_atual, row)


@router.put("/patrimonio/{item_id}")
async def put_patrimonio(
    item_id: str,
    payload: PatrimonioIn,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    row = await salvar_patrimonio(db, usuario_atual, payload.model_dump(), item_id)
    await db.commit()
    await db.refresh(row)
    return await _resposta_patrimonio(db, usuario_atual, row)


@router.post("/patrimonio/{item_id}/anexos")
async def post_patrimonio_anexo(
    item_id: str,
    arquivo: UploadFile = File(...),
    tipo: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    await anexar_arquivo_patrimonio(db, usuario_atual, item_id, arquivo, tipo)
    await db.commit()
    itens = await listar_patrimonio(db, usuario_atual)
    return {"itens": itens}


@router.get("/patrimonio/{item_id}/anexos/{anexo_id}/arquivo")
async def get_patrimonio_anexo(
    item_id: str,
    anexo_id: str,
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    anexo = await obter_anexo_patrimonio(db, usuario_atual, item_id, anexo_id)
    conteudo, content_type = ler_bytes_anexo(anexo.caminho_arquivo)
    return Response(
        content=conteudo,
        media_type=content_type or anexo.content_type or "application/octet-stream",
        headers={"Content-Disposition": f'inline; filename="{anexo.nome_arquivo}"'},
    )


@router.get("/economia")
async def get_economia(
    competencia: Optional[str] = Query(default=None),
    data_inicio: Optional[str] = Query(default=None),
    data_fim: Optional[str] = Query(default=None),
    instituicao_id: Optional[str] = Query(default=None),
    escopo: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    usuario_atual: dict = Depends(get_usuario_logado),
):
    await _ctx(db, usuario_atual)
    return await relatorio_economia(
        db,
        usuario_atual,
        competencia,
        data_inicio=data_inicio,
        data_fim=data_fim,
        instituicao_id=instituicao_id,
        escopo=escopo,
    )
