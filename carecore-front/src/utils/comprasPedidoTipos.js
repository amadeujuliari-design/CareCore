/** Tipos e rótulos de pedido Compras (espelha compras_regras.py). */

export const TIPO_CONSUMO = 'consumo';
export const TIPO_IMOBILIZADO = 'imobilizado';
export const TIPO_MANUTENCAO = 'manutencao';
export const TIPO_SERVICO = 'servico';
export const TIPO_HORTIFRUTI = 'hortifruti';
export const TIPO_EMERGENCIA = 'emergencia';

export const SEGMENTO_CONSUMO = 'consumo';
export const SEGMENTO_MANUTENCAO = 'manutencao';
export const SEGMENTO_IMOBILIZADO = 'imobilizado';
export const SEGMENTO_SERVICO = 'servico';
export const SEGMENTO_HORTIFRUTI = 'hortifruti';

export const COMPETENCIA_SEDE = 'sede';
export const COMPETENCIA_PROJETO = 'projeto';

export const COMPETENCIAS_ORCAMENTO = [COMPETENCIA_SEDE, COMPETENCIA_PROJETO];

export const ROTULO_COMPETENCIA_ORCAMENTO = {
  [COMPETENCIA_SEDE]: 'Sede (orçado pela Sede)',
  [COMPETENCIA_PROJETO]: 'Projeto (orçado pelo projeto)',
};

export const SEGMENTOS_CATALOGO = [
  SEGMENTO_CONSUMO,
  SEGMENTO_MANUTENCAO,
  SEGMENTO_IMOBILIZADO,
  SEGMENTO_SERVICO,
  SEGMENTO_HORTIFRUTI,
];

export const ROTULO_SEGMENTO_CATALOGO = {
  [SEGMENTO_CONSUMO]: 'Consumo (janela)',
  [SEGMENTO_MANUTENCAO]: 'Itens de manutenção',
  [SEGMENTO_IMOBILIZADO]: 'Bem / imobilizado',
  [SEGMENTO_SERVICO]: 'Prestação de serviço',
  [SEGMENTO_HORTIFRUTI]: 'Hortifruti (sem janela)',
};

export const TIPOS_COTACAO_PROJETO = new Set([
  TIPO_IMOBILIZADO,
  TIPO_SERVICO,
]);

export const TIPOS_COTACAO_SEDE = new Set([
  TIPO_CONSUMO,
  TIPO_HORTIFRUTI,
  TIPO_MANUTENCAO,
]);

export const TIPOS_VISAO_SUPRIMENTOS = new Set([
  TIPO_CONSUMO,
  TIPO_HORTIFRUTI,
  TIPO_MANUTENCAO,
  TIPO_EMERGENCIA,
]);

export const TIPOS_VISAO_INFRAESTRUTURA = new Set([
  TIPO_IMOBILIZADO,
  TIPO_SERVICO,
  TIPO_EMERGENCIA,
]);

export const ROTULO_TIPO_PEDIDO = {
  [TIPO_CONSUMO]: 'Consumo',
  [TIPO_IMOBILIZADO]: 'Bem / imobilizado',
  [TIPO_MANUTENCAO]: 'Itens de manutenção',
  [TIPO_SERVICO]: 'Prestação de serviço',
  [TIPO_HORTIFRUTI]: 'Hortifruti',
  [TIPO_EMERGENCIA]: 'Compras emergência',
};

export function tipoEhCotacaoProjeto(tipo) {
  return TIPOS_COTACAO_PROJETO.has(String(tipo || '').trim().toLowerCase());
}

/** Bem, serviço, emergência (exceto destino Suprimentos) ou manutenção da Infraestrutura. */
export function pedidoSegueInfraestrutura(tipo, destinoCompras) {
  const t = String(tipo || '').trim().toLowerCase();
  if (t === TIPO_IMOBILIZADO || t === TIPO_SERVICO) return true;
  if (t === TIPO_EMERGENCIA) {
    return String(destinoCompras || '').trim().toLowerCase() !== 'suprimentos';
  }
  if (t === TIPO_MANUTENCAO) {
    return String(destinoCompras || '').trim().toLowerCase() === 'infraestrutura';
  }
  return false;
}

export function pedidoListaEhInfraestrutura(pedido) {
  if (pedido?.segue_infraestrutura != null) return Boolean(pedido.segue_infraestrutura);
  return pedidoSegueInfraestrutura(pedido?.tipo, pedido?.destino_compras);
}

/** Consumo e manutenção+Suprimentos: o projeto marca o orçamento vencedor. */
export function pedidoProjetoEscolheOrcamento(tipo, destinoCompras) {
  const t = String(tipo || '').trim().toLowerCase();
  if (t === TIPO_CONSUMO) return true;
  if (t === TIPO_MANUTENCAO) {
    return !pedidoSegueInfraestrutura(t, destinoCompras);
  }
  return false;
}

export function tipoEhCotacaoSede(tipo) {
  return TIPOS_COTACAO_SEDE.has(String(tipo || '').trim().toLowerCase());
}

export function tipoExigeJanela(tipo) {
  return String(tipo || '').trim().toLowerCase() === TIPO_CONSUMO;
}

export function tipoPulaAprovacaoSede() {
  return false;
}

export function tipoSuprimentosAprovaEEnvia(tipo) {
  return String(tipo || '').trim().toLowerCase() === TIPO_HORTIFRUTI;
}

export function tipoEhEmergencia(tipo) {
  return String(tipo || '').trim().toLowerCase() === TIPO_EMERGENCIA;
}

export const EMERGENCIA_PAGAMENTO_PEDIDO = 'pedido';
export const EMERGENCIA_PAGAMENTO_NOTA_FISCAL = 'nota_fiscal';

export function emergenciaPagamentoPeloPedido(pedido) {
  if (!tipoEhEmergencia(pedido?.tipo)) return false;
  if (pedido?.emergencia_pagamento_pelo_pedido === true) return true;
  return String(pedido?.emergencia_forma_pagamento || '').trim().toLowerCase() === EMERGENCIA_PAGAMENTO_PEDIDO;
}

export function rotuloEmergenciaFormaPagamento(forma) {
  const f = String(forma || '').trim().toLowerCase();
  if (f === EMERGENCIA_PAGAMENTO_PEDIDO) return 'Pelo pedido';
  if (f === EMERGENCIA_PAGAMENTO_NOTA_FISCAL) return 'Pela nota fiscal';
  return 'Pela nota fiscal';
}

export function tipoPulaOrcamento(tipo) {
  return tipoEhEmergencia(tipo);
}

/** Linha fornecedor · valor: 3pt acima do text-sm (14px) e negrito. */
export const CLASSE_LINHA_ORCAMENTO = 'text-[17px] font-bold leading-snug';

/** Projeto troca PDF/orçamento até a Sede assinar (e de novo se a Sede reabrir). */
export function projetoPodeTrocarOrcamento(pedido) {
  if (!pedido || tipoPulaOrcamento(pedido.tipo)) return false;
  if ((pedido.anexos || []).some((a) => a.tipo === 'orcamento_assinado')) return false;
  const s = String(pedido.status || '').trim();
  if (![
    'rascunho',
    'em_cotacao',
    'aguardando_cotacao',
    'aguardando_escolha_orcamento',
    'aguardando_aprovacao_sede',
  ].includes(s)) {
    return false;
  }
  return tipoEhCotacaoProjeto(pedido.tipo) || pedidoSegueInfraestrutura(pedido.tipo, pedido.destino_compras);
}

/** NF pode ser excluída/reanexada enquanto a Sede ainda não imprimiu o pagamento definitivo. */
export function pedidoPodeCorrigirNf(pedido) {
  if (!pedido) return false;
  const s = String(pedido.status || '').trim();
  if (['recebido', 'imprimir_nf', 'cancelado', 'reprovado'].includes(s)) return false;
  // Boleto já impresso: pedido volta a enviado e ainda pode anexar/trocar a NF do bem.
  if (pedido.nf_impressa || pedido.nf_impressa_em) {
    return !tipoEhEmergencia(pedido.tipo) && s === 'enviado_fornecedor';
  }
  if (tipoEhEmergencia(pedido.tipo)) {
    return [
      'aguardando_nf',
      'aguardando_assinatura_nf',
      'rascunho',
      'aguardando_pagamento',
      'aguardando_conferencia_extrato',
    ].includes(s);
  }
  return ['enviado_fornecedor', 'aguardando_pagamento'].includes(s);
}

/** Boleto pago (impresso) e aguardando NF na entrega do bem. */
export function pedidoAguardandoNfAposBoletoPago(pedido) {
  if (pedido?.aguardando_proxima_parcela) return false;
  if (Number(pedido?.pagamento_qtd_parcelas || 0) > 1) return false;
  return Boolean(pedido?.aguardando_nf_apos_boleto_pago)
    || (
      String(pedido?.status || '') === 'enviado_fornecedor'
      && Boolean(pedido?.nf_impressa || pedido?.nf_impressa_em)
    );
}

/** Parcela impressa; aguarda próxima NF para voltar a A pagar. */
export function pedidoAguardandoProximaParcela(pedido) {
  return Boolean(pedido?.aguardando_proxima_parcela)
    || (
      String(pedido?.status || '') === 'enviado_fornecedor'
      && Boolean(pedido?.nf_impressa || pedido?.nf_impressa_em)
      && Number(pedido?.pagamento_qtd_parcelas || 0) > 1
    );
}

/** Hortifruti sem orçamento escolhido: o envio precisa do fornecedor na hora. */
export function hortifrutiSemOrcamentoEscolhido(pedido) {
  if (!tipoSuprimentosAprovaEEnvia(pedido?.tipo)) return false;
  return !(pedido?.cotacoes || []).some((c) => c.escolhida);
}

export function modoEmailPedeFornecedorEnvio(modo) {
  return modo === 'pedido_compra' || modo === 'reenvio';
}

/** Último e-mail da timeline, se ainda bater com o cadastro (depois de corrigir o endereço, a pessoa escolhe na lista). */
export function inferirFornecedorEnvioId(fornecedores = [], eventos = []) {
  let ultimoEmail = '';
  for (const ev of eventos || []) {
    const texto = String(ev?.texto || '');
    const m = texto.match(/e-mail enviado para\s+(\S+)/i);
    if (!m) continue;
    ultimoEmail = m[1].replace(/[.,;>]+$/g, '').trim().toLowerCase();
  }
  if (!ultimoEmail) return '';
  const hit = (fornecedores || []).find((f) => {
    const email = String(f?.email || '').trim().toLowerCase();
    const empresa = String(f?.email_empresa || '').trim().toLowerCase();
    return email === ultimoEmail || empresa === ultimoEmail;
  });
  return hit?.id ? String(hit.id) : '';
}

export function rotuloTipoPedido(tipo) {
  const chave = String(tipo || '').trim().toLowerCase();
  return ROTULO_TIPO_PEDIDO[chave] || chave || 'Pedido';
}

export function normalizarSegmentoCatalogo(valor) {
  const chave = String(valor || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .trim()
    .toLowerCase()
    .replace(/\s+/g, '_');
  if (chave === 'manutencao' || chave.startsWith('manuten')) return SEGMENTO_MANUTENCAO;
  if (chave === 'imobilizado' || chave.includes('imobil')) return SEGMENTO_IMOBILIZADO;
  if (chave === 'servico' || chave.includes('servic')) return SEGMENTO_SERVICO;
  if (chave === 'hortifruti' || chave.startsWith('horti') || chave.includes('hortifruti')) {
    return SEGMENTO_HORTIFRUTI;
  }
  return SEGMENTO_CONSUMO;
}

export function rotuloSegmentoCatalogo(segmento) {
  const chave = normalizarSegmentoCatalogo(segmento);
  return ROTULO_SEGMENTO_CATALOGO[chave] || chave;
}

export function normalizarCompetenciaOrcamento(valor) {
  const chave = String(valor || '').trim().toLowerCase();
  if (chave === 'projeto' || chave === 'unidade') return COMPETENCIA_PROJETO;
  return COMPETENCIA_SEDE;
}

export function rotuloCompetenciaOrcamento(valor) {
  return ROTULO_COMPETENCIA_ORCAMENTO[normalizarCompetenciaOrcamento(valor)]
    || ROTULO_COMPETENCIA_ORCAMENTO[COMPETENCIA_SEDE];
}

export function competenciaPadraoDoSegmento(segmento) {
  const seg = normalizarSegmentoCatalogo(segmento);
  if (seg === SEGMENTO_IMOBILIZADO || seg === SEGMENTO_SERVICO) {
    return COMPETENCIA_PROJETO;
  }
  return COMPETENCIA_SEDE;
}

/** Segmento do catálogo para o tipo de pedido. Serviço → null (sem catálogo de produto). */
export function segmentoDoTipoPedido(tipo) {
  const t = String(tipo || '').trim().toLowerCase();
  if (t === TIPO_CONSUMO) return SEGMENTO_CONSUMO;
  if (t === TIPO_MANUTENCAO) return SEGMENTO_MANUTENCAO;
  if (t === TIPO_IMOBILIZADO) return SEGMENTO_IMOBILIZADO;
  if (t === TIPO_HORTIFRUTI) return SEGMENTO_HORTIFRUTI;
  if (t === TIPO_SERVICO || t === TIPO_EMERGENCIA) return null;
  return SEGMENTO_CONSUMO;
}

/**
 * Segmento usado para filtrar fornecedores na cotação.
 * Diferente de segmentoDoTipoPedido: serviço também tem segmento próprio.
 */
export function segmentoFornecedorDoTipoPedido(tipo) {
  const t = String(tipo || '').trim().toLowerCase();
  if (t === TIPO_MANUTENCAO) return SEGMENTO_MANUTENCAO;
  if (t === TIPO_IMOBILIZADO) return SEGMENTO_IMOBILIZADO;
  if (t === TIPO_SERVICO) return SEGMENTO_SERVICO;
  if (t === TIPO_HORTIFRUTI) return SEGMENTO_HORTIFRUTI;
  return SEGMENTO_CONSUMO;
}

export function idsCategoriasFornecedor(fornecedor) {
  const ids = [];
  const vistos = new Set();
  const push = (raw) => {
    const id = String(raw || '').trim();
    if (!id || vistos.has(id)) return;
    vistos.add(id);
    ids.push(id);
  };
  if (Array.isArray(fornecedor?.categoria_ids)) {
    fornecedor.categoria_ids.forEach(push);
  }
  push(fornecedor?.categoria_id);
  return ids;
}

/** Sem nenhuma categoria no cadastro → entra em qualquer tipo de pedido. */
export function fornecedorSemCategoria(fornecedor) {
  return idsCategoriasFornecedor(fornecedor).length === 0;
}

/** Espelha compras_regras.inferir_segmento_por_nome_categoria. */
export function inferirSegmentoPorNomeCategoria(nome) {
  const n = _normTipoTexto(nome);
  if (n.includes('hortifruti') || n.startsWith('horti')) return SEGMENTO_HORTIFRUTI;
  if (n === 'epi' || n.startsWith('epi ') || ` ${n} `.includes(' epi ') || n.endsWith(' epi')) {
    return SEGMENTO_MANUTENCAO;
  }
  if (n.includes('manuten') || n.includes('infraestrutura')) return SEGMENTO_MANUTENCAO;
  if (n.includes('imobil') || n.includes('patrimon')) return SEGMENTO_IMOBILIZADO;
  if (n.includes('servic')) return SEGMENTO_SERVICO;
  return SEGMENTO_CONSUMO;
}

/**
 * Segmento usado na edição/cotação do pedido.
 * Pedido já fatiado (grupo_split): usa o segmento da categoria do split
 * (ex.: Consumo · Manutenção → manutencao), não o tipo do pedido.
 */
export function segmentoEfetivoPedido(pedido, categorias = []) {
  if (pedido?.grupo_split_id) {
    const splitId = String(pedido.categoria_split_id || '').trim();
    if (splitId) {
      const cat = (categorias || []).find((c) => String(c.id) === splitId);
      if (cat) return normalizarSegmentoCatalogo(cat.segmento || SEGMENTO_CONSUMO);
    }
    return inferirSegmentoPorNomeCategoria(pedido.categoria_split_nome);
  }
  const t = String(pedido?.tipo || '').trim().toLowerCase();
  if (t === TIPO_SERVICO) return SEGMENTO_SERVICO;
  return segmentoFornecedorDoTipoPedido(pedido?.tipo);
}

export function fornecedorAtendeSegmentoPedido(fornecedor, categorias = [], tipoPedido, segmentoAlvo = null) {
  if (fornecedorSemCategoria(fornecedor)) return true;
  const alvo = segmentoAlvo || segmentoFornecedorDoTipoPedido(tipoPedido);
  const mapa = new Map(
    (categorias || []).map((cat) => [
      String(cat.id),
      normalizarSegmentoCatalogo(cat.segmento || SEGMENTO_CONSUMO),
    ]),
  );
  return idsCategoriasFornecedor(fornecedor).some(
    (id) => (mapa.get(id) || SEGMENTO_CONSUMO) === alvo,
  );
}

/** Lista de fornecedores elegíveis para pedir/registrar cotação deste pedido. */
export function fornecedoresParaCotacaoPedido(fornecedores = [], categorias = [], tipoPedido, pedido = null) {
  const segmentoAlvo = pedido
    ? segmentoEfetivoPedido(pedido, categorias)
    : segmentoFornecedorDoTipoPedido(tipoPedido);
  return (fornecedores || []).filter((f) => (
    fornecedorAtendeSegmentoPedido(f, categorias, tipoPedido, segmentoAlvo)
  ));
}

function _normBuscaFornecedor(texto) {
  return String(texto || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .trim()
    .replace(/\s+/g, ' ');
}

/**
 * Busca de fornecedores no pedido de cotação: a partir da 1ª letra.
 * Prioriza nome que começa com o termo; depois palavra do nome; depois e-mail / contém.
 */
export function sugerirFornecedoresBusca(fornecedores = [], busca = '', limite = 40) {
  const termo = _normBuscaFornecedor(busca);
  if (!termo) return [];
  const ranqueados = [];
  for (const f of fornecedores || []) {
    const nome = _normBuscaFornecedor(f?.nome);
    const email = _normBuscaFornecedor(f?.email || f?.email_empresa);
    if (!nome && !email) continue;
    let score = null;
    if (nome.startsWith(termo)) score = 0;
    else {
      const palavras = nome.split(/[^a-z0-9]+/).filter(Boolean);
      if (palavras.some((p) => p.startsWith(termo))) score = 1;
      else if (email.startsWith(termo)) score = 2;
    }
    if (score == null) continue;
    ranqueados.push({ f, score, nome });
  }
  ranqueados.sort((a, b) => a.score - b.score || a.nome.localeCompare(b.nome, 'pt-BR'));
  return ranqueados.slice(0, limite).map((row) => row.f);
}

export function itensConsumoDoSegmentoPedido(itens = [], tipoPedido) {
  const segmento = segmentoDoTipoPedido(tipoPedido);
  if (segmento == null) return [];
  return (itens || []).filter(
    (item) => normalizarSegmentoCatalogo(item.segmento || SEGMENTO_CONSUMO) === segmento,
  );
}

/** Categorias permitidas ao cadastrar item a partir de um pedido (mesmo segmento). */
export function categoriasDoSegmentoPedido(categorias = [], tipoPedido) {
  const t = String(tipoPedido || '').trim().toLowerCase();
  let segmento = segmentoDoTipoPedido(tipoPedido);
  if (segmento == null && t === TIPO_SERVICO) {
    segmento = SEGMENTO_SERVICO;
  }
  if (segmento == null) return categorias || [];
  return (categorias || []).filter(
    (cat) => normalizarSegmentoCatalogo(cat?.segmento || SEGMENTO_CONSUMO) === segmento,
  );
}

/**
 * Categorias ao cadastrar item na edição do pedido.
 * Com split: só a categoria da fatia (ex.: Manutenção).
 */
export function categoriasDoPedidoEdicao(categorias = [], pedido) {
  if (!pedido?.grupo_split_id) {
    return categoriasDoSegmentoPedido(categorias, pedido?.tipo);
  }
  const [chavePedido] = chaveSplitCategoriaPedido(
    pedido.categoria_split_nome,
    pedido.categoria_split_id,
  );
  const daFatia = (categorias || []).filter((cat) => {
    const [chave] = chaveSplitCategoriaPedido(cat.nome, cat.id);
    return chave === chavePedido;
  });
  if (daFatia.length) return daFatia;
  // Fallback: categorias do segmento da fatia (cadastro ainda sem id no split).
  const seg = segmentoEfetivoPedido(pedido, categorias);
  return (categorias || []).filter(
    (cat) => normalizarSegmentoCatalogo(cat?.segmento || SEGMENTO_CONSUMO) === seg,
  );
}

/** Item do catálogo pode entrar neste tipo de pedido? */
export function itemCatalogoCompativelComPedido(item, tipoPedido) {
  const t = String(tipoPedido || '').trim().toLowerCase();
  let segmento = segmentoDoTipoPedido(tipoPedido);
  if (segmento == null && t === TIPO_SERVICO) {
    segmento = SEGMENTO_SERVICO;
  }
  if (segmento == null) return true;
  if (!item) return false;
  return normalizarSegmentoCatalogo(item.segmento || SEGMENTO_CONSUMO) === segmento;
}

/** Compatibilidade na edição: com split, a categoria da fatia manda. */
export function itemCompativelComPedidoEdicao(item, pedido, categorias = []) {
  if (!item) return false;
  if (pedido?.grupo_split_id) {
    const [chavePedido] = chaveSplitCategoriaPedido(
      pedido.categoria_split_nome,
      pedido.categoria_split_id,
    );
    const [chaveItem] = chaveSplitCategoriaPedido(item.categoria_nome, item.categoria_id);
    if (chaveItem === chavePedido) return true;
    // Item novo pode vir só com segmento; aceita se bater o segmento da fatia.
    const segFatia = segmentoEfetivoPedido(pedido, categorias);
    return normalizarSegmentoCatalogo(item.segmento || SEGMENTO_CONSUMO) === segFatia;
  }
  return itemCatalogoCompativelComPedido(item, pedido?.tipo);
}

export const BOTOES_NOVO_PEDIDO = [
  {
    tipo: TIPO_CONSUMO,
    titulo: 'Itens de consumo',
    descricao: 'Pedido da janela mensal. A Sede Suprimentos pede os orçamentos.',
  },
  {
    tipo: TIPO_HORTIFRUTI,
    titulo: 'Hortifruti',
    descricao: 'Frutas, legumes e verduras a qualquer momento. A Sede Suprimentos cota; só o projeto aprova.',
  },
  {
    tipo: TIPO_IMOBILIZADO,
    titulo: 'Bem / imobilizado',
    descricao: 'Compra de bem. O projeto cota; a Sede Infraestrutura acompanha.',
  },
  {
    tipo: TIPO_MANUTENCAO,
    titulo: 'Itens de manutenção',
    descricao: 'Reparos. Suprimentos (Sede cota; projeto escolhe) ou Infraestrutura (projeto cota, como bem).',
  },
  {
    tipo: TIPO_SERVICO,
    titulo: 'Prestação de serviço',
    descricao: 'Serviços. O projeto cota; a Sede Infraestrutura acompanha.',
  },
  {
    tipo: TIPO_EMERGENCIA,
    titulo: 'Compras emergência',
    descricao: 'Sem orçamentos. O projeto anexa a NF; a Infraestrutura envia para pagamento.',
  },
];

/** Etapas do stepper (cotação do projeto). */
export function etapaCotacaoProjeto(status) {
  const s = String(status || '').trim().toLowerCase();
  if (s === 'rascunho') return 1;
  if (s === 'em_cotacao' || s === 'aguardando_cotacao') return 2;
  if (s === 'aguardando_aprovacao_sede' || s === 'aguardando_aprovacao_unidade') return 4;
  if (s === 'aprovado') return 5;
  if (s === 'enviado_fornecedor') return 6;
  if (s === 'recebido') return 7;
  return 1;
}

export const STEPS_COTACAO_PROJETO = [
  { n: 1, rotulo: 'Montar' },
  { n: 2, rotulo: 'Pedir orçamento' },
  { n: 3, rotulo: 'Registrar' },
  { n: 4, rotulo: 'Sede' },
  { n: 5, rotulo: 'Assinado' },
  { n: 6, rotulo: 'Ao fornecedor' },
  { n: 7, rotulo: 'NF' },
];

function _normTipoTexto(valor) {
  return String(valor || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .trim()
    .toLowerCase();
}

/**
 * Espelha compras_regras.chave_split_categoria_pedido.
 * Separação Carne/Peixe = pela categoria do cadastro, não pelo texto do item.
 * @returns {[string, string]} [chave, rotulo]
 */
export function chaveSplitCategoriaPedido(nomeCategoria, categoriaId = '') {
  const n = _normTipoTexto(nomeCategoria);
  if (n.includes('carne')) return ['carne', 'Carne'];
  if (n.includes('peixe')) return ['peixe', 'Peixe'];
  if (n.includes('aliment')) return ['alimentacao', 'Alimentação'];
  const cid = String(categoriaId || '').trim();
  const rotulo = String(nomeCategoria || '').trim() || 'Sem categoria';
  if (cid) return [`cat:${cid}`, rotulo];
  const chaveNome = _normTipoTexto(rotulo) || 'sem';
  return [`nome:${chaveNome}`, rotulo];
}

/**
 * Itens do catálogo permitidos na edição do pedido.
 * Sem split: segmento do tipo (consumo → só consumo).
 * Com split: só a categoria da fatia (Consumo · Manutenção → itens de Manutenção,
 * inclusive segmento manutenção — não lista carne/higiene).
 */
export function itensConsumoDoSplitPedido(itens = [], pedido) {
  if (!pedido?.grupo_split_id) {
    return itensConsumoDoSegmentoPedido(itens, pedido?.tipo);
  }
  const [chavePedido] = chaveSplitCategoriaPedido(
    pedido.categoria_split_nome,
    pedido.categoria_split_id,
  );
  return (itens || []).filter((item) => {
    const [chaveItem] = chaveSplitCategoriaPedido(item.categoria_nome, item.categoria_id);
    return chaveItem === chavePedido;
  });
}

/** Orçamento escolhido fica no topo da lista. */
export function cotacoesComEscolhidaPrimeiro(cotacoes = []) {
  return [...(cotacoes || [])].sort(
    (a, b) => Number(Boolean(b?.escolhida)) - Number(Boolean(a?.escolhida)),
  );
}

export const PREFIXO_ORCAMENTO_UNIFICADO = 'orcamento-vencedor-unificado';

export function ehOrcamentoUnificado(anexo) {
  return String(anexo?.nome_arquivo || '').startsWith(PREFIXO_ORCAMENTO_UNIFICADO);
}

export function anexoOrcamentoParaAssinar(anexos = [], cotacaoId) {
  const lista = (anexos || []).filter(
    (item) => item.cotacao_id === cotacaoId && item.tipo === 'orcamento',
  );
  return lista.find((item) => ehOrcamentoUnificado(item)) || lista[0] || null;
}

/** Pacote que acompanha o pedido de compra no e-mail (assinado, unificado ou os PDFs ativos). */
export function anexosOrcamentoParaEnvio(anexos = [], cotacaoId) {
  const daCotacao = (anexos || []).filter((item) => !cotacaoId || item.cotacao_id === cotacaoId);
  const assinados = daCotacao.filter((item) => item.tipo === 'orcamento_assinado');
  if (assinados.length) return [assinados[assinados.length - 1]];
  const unificados = daCotacao.filter((item) => item.tipo === 'orcamento' && ehOrcamentoUnificado(item));
  if (unificados.length) return [unificados[unificados.length - 1]];
  return daCotacao.filter((item) => item.tipo === 'orcamento');
}
