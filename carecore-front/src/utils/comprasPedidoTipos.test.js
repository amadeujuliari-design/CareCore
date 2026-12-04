import assert from 'node:assert/strict';
import { describe, it } from 'node:test';

import {
  chaveSplitCategoriaPedido,
  anexoOrcamentoParaAssinar,
  anexosOrcamentoParaEnvio,
  cotacoesComEscolhidaPrimeiro,
  ehOrcamentoUnificado,
  fornecedorSemCategoria,
  fornecedoresParaCotacaoPedido,
  hortifrutiSemOrcamentoEscolhido,
  pedidoListaEhInfraestrutura,
  pedidoProjetoEscolheOrcamento,
  inferirFornecedorEnvioId,
  categoriasDoPedidoEdicao,
  categoriasDoSegmentoPedido,
  itemCatalogoCompativelComPedido,
  itemCompativelComPedidoEdicao,
  itensConsumoDoSegmentoPedido,
  itensConsumoDoSplitPedido,
  modoEmailPedeFornecedorEnvio,
  segmentoEfetivoPedido,
  segmentoFornecedorDoTipoPedido,
  sugerirFornecedoresBusca,
  tipoEhCotacaoSede,
  tipoEhEmergencia,
  emergenciaPagamentoPeloPedido,
  rotuloEmergenciaFormaPagamento,
  tipoExigeJanela,
  tipoPulaAprovacaoSede,
  tipoPulaOrcamento,
  projetoPodeTrocarOrcamento,
  pedidoPodeCorrigirNf,
} from './comprasPedidoTipos.js';

describe('cotacoesComEscolhidaPrimeiro', () => {
  it('coloca a escolhida no topo', () => {
    const lista = cotacoesComEscolhidaPrimeiro([
      { id: 'a', escolhida: false },
      { id: 'b', escolhida: true },
      { id: 'c', escolhida: false },
    ]);
    assert.equal(lista[0].id, 'b');
  });
});

describe('orcamento unificado do vencedor', () => {
  it('reconhece o pacote e prefere ele na assinatura', () => {
    assert.equal(ehOrcamentoUnificado({ nome_arquivo: 'orcamento-vencedor-unificado-ABC.pdf' }), true);
    assert.equal(ehOrcamentoUnificado({ nome_arquivo: 'cotacao-limpeza.pdf' }), false);
    const escolhido = anexoOrcamentoParaAssinar([
      { id: '1', cotacao_id: 'v', tipo: 'orcamento', nome_arquivo: 'limpeza.pdf' },
      { id: '2', cotacao_id: 'v', tipo: 'orcamento', nome_arquivo: 'orcamento-vencedor-unificado-X.pdf' },
    ], 'v');
    assert.equal(escolhido.id, '2');
  });

  it('no e-mail prefere assinado, senão o unificado', () => {
    const anexos = [
      { id: '1', cotacao_id: 'v', tipo: 'orcamento', nome_arquivo: 'parte.pdf' },
      { id: '2', cotacao_id: 'v', tipo: 'orcamento', nome_arquivo: 'orcamento-vencedor-unificado-X.pdf' },
      { id: '3', cotacao_id: 'v', tipo: 'orcamento_assinado', nome_arquivo: 'assinado.pdf' },
    ];
    assert.equal(anexosOrcamentoParaEnvio(anexos, 'v')[0].id, '3');
    assert.equal(anexosOrcamentoParaEnvio(anexos.slice(0, 2), 'v')[0].id, '2');
  });
});

describe('chaveSplitCategoriaPedido', () => {
  it('agrupa carne / peixe / alimentação', () => {
    assert.deepEqual(chaveSplitCategoriaPedido('Carne bovina'), ['carne', 'Carne']);
    assert.deepEqual(chaveSplitCategoriaPedido('Peixe fresco'), ['peixe', 'Peixe']);
    assert.deepEqual(chaveSplitCategoriaPedido('Alimentação'), ['alimentacao', 'Alimentação']);
  });

  it('usa id nas demais categorias', () => {
    assert.deepEqual(
      chaveSplitCategoriaPedido('Higiene e limpeza', 'cat-hig'),
      ['cat:cat-hig', 'Higiene e limpeza'],
    );
  });

  it('não usa o texto do item para tirar de Alimentação', () => {
    assert.deepEqual(
      chaveSplitCategoriaPedido('Alimentação', 'ali'),
      ['alimentacao', 'Alimentação'],
    );
  });
});

describe('itensConsumoDoSplitPedido', () => {
  const itens = [
    { id: '1', descricao: 'Detergente', categoria_id: 'hig', categoria_nome: 'Higiene e limpeza', segmento: 'consumo' },
    { id: '2', descricao: 'Carne Seca', categoria_id: 'car', categoria_nome: 'Carne', segmento: 'consumo' },
    { id: '3', descricao: 'Arroz', categoria_id: 'ali', categoria_nome: 'Alimentação', segmento: 'consumo' },
    { id: '4', descricao: 'Acem Isca', categoria_id: 'ali', categoria_nome: 'Alimentação', segmento: 'consumo' },
    { id: '5', descricao: 'Fita Isolante', categoria_id: 'man', categoria_nome: 'Manutenção', segmento: 'manutencao' },
  ];

  it('sem split devolve só o segmento do tipo', () => {
    assert.deepEqual(
      itensConsumoDoSplitPedido(itens, { tipo: 'consumo', grupo_split_id: null }).map((i) => i.id),
      ['1', '2', '3', '4'],
    );
  });

  it('fatia Alimentação não lista itens de manutenção', () => {
    const filtrados = itensConsumoDoSplitPedido(itens, {
      tipo: 'consumo',
      grupo_split_id: 'abc',
      categoria_split_id: 'ali',
      categoria_split_nome: 'Alimentação',
    });
    assert.ok(!filtrados.some((i) => i.id === '5'));
  });

  it('fatia Manutenção lista itens de manutenção (mesmo em pedido tipo consumo)', () => {
    const filtrados = itensConsumoDoSplitPedido(itens, {
      tipo: 'consumo',
      grupo_split_id: 'abc',
      categoria_split_id: 'man',
      categoria_split_nome: 'Manutenção',
    });
    assert.deepEqual(filtrados.map((i) => i.id), ['5']);
  });

  it('filtra pela categoria do pedido separado', () => {
    const filtrados = itensConsumoDoSplitPedido(itens, {
      tipo: 'consumo',
      grupo_split_id: 'abc',
      categoria_split_id: 'hig',
      categoria_split_nome: 'Higiene e limpeza',
    });
    assert.deepEqual(filtrados.map((i) => i.id), ['1']);
  });

  it('filtra grupo carne pela categoria Carne', () => {
    const filtrados = itensConsumoDoSplitPedido(itens, {
      tipo: 'consumo',
      grupo_split_id: 'abc',
      categoria_split_id: 'car',
      categoria_split_nome: 'Carne',
    });
    assert.deepEqual(filtrados.map((i) => i.id), ['2']);
  });

  it('alimentação inclui itens ainda cadastrados nela', () => {
    const filtrados = itensConsumoDoSplitPedido(itens, {
      tipo: 'consumo',
      grupo_split_id: 'abc',
      categoria_split_id: 'ali',
      categoria_split_nome: 'Alimentação',
    });
    assert.deepEqual(filtrados.map((i) => i.id).sort(), ['3', '4']);
  });
});

describe('itensConsumoDoSegmentoPedido', () => {
  it('serviço não usa catálogo de produto', () => {
    assert.deepEqual(itensConsumoDoSegmentoPedido([{ id: '1', segmento: 'servico' }], 'servico'), []);
  });
});

describe('segmentoEfetivoPedido e edição com split', () => {
  const categorias = [
    { id: 'man', nome: 'Manutenção', segmento: 'manutencao' },
    { id: 'ali', nome: 'Alimentação', segmento: 'consumo' },
  ];

  it('Consumo · Manutenção usa segmento manutenção', () => {
    assert.equal(
      segmentoEfetivoPedido({
        tipo: 'consumo',
        grupo_split_id: 'g1',
        categoria_split_id: 'man',
        categoria_split_nome: 'Manutenção',
      }, categorias),
      'manutencao',
    );
  });

  it('sem split usa segmento do tipo', () => {
    assert.equal(segmentoEfetivoPedido({ tipo: 'consumo' }, categorias), 'consumo');
  });

  it('categoriasDoPedidoEdicao na fatia Manutenção só Manutenção', () => {
    assert.deepEqual(
      categoriasDoPedidoEdicao(categorias, {
        tipo: 'consumo',
        grupo_split_id: 'g1',
        categoria_split_id: 'man',
        categoria_split_nome: 'Manutenção',
      }).map((c) => c.id),
      ['man'],
    );
  });

  it('item de manutenção compatível na fatia Consumo · Manutenção', () => {
    assert.equal(
      itemCompativelComPedidoEdicao(
        { categoria_id: 'man', categoria_nome: 'Manutenção', segmento: 'manutencao' },
        {
          tipo: 'consumo',
          grupo_split_id: 'g1',
          categoria_split_id: 'man',
          categoria_split_nome: 'Manutenção',
        },
        categorias,
      ),
      true,
    );
  });

  it('fornecedores da fatia Manutenção são de manutenção', () => {
    const fornecedores = [
      { id: 'f-cons', nome: 'Cons', categoria_ids: ['ali'] },
      { id: 'f-man', nome: 'Felmar', categoria_ids: ['man'] },
      { id: 'f-todos', nome: 'Geral' },
    ];
    const ids = fornecedoresParaCotacaoPedido(
      fornecedores,
      categorias,
      'consumo',
      {
        tipo: 'consumo',
        grupo_split_id: 'g1',
        categoria_split_id: 'man',
        categoria_split_nome: 'Manutenção',
      },
    ).map((f) => f.id);
    assert.deepEqual(ids.sort(), ['f-man', 'f-todos']);
  });
});

describe('categorias e item no segmento do pedido', () => {
  const categorias = [
    { id: 'coz', nome: 'COZINHA', segmento: 'consumo' },
    { id: 'hor', nome: 'HORTIFRUTI', segmento: 'hortifruti' },
    { id: 'man', nome: 'Manutenção', segmento: 'manutencao' },
    { id: 'srv', nome: 'Serviços', segmento: 'servico' },
  ];

  it('no hortifruti só lista categoria hortifruti', () => {
    assert.deepEqual(
      categoriasDoSegmentoPedido(categorias, 'hortifruti').map((c) => c.id),
      ['hor'],
    );
  });

  it('no consumo não lista hortifruti', () => {
    assert.deepEqual(
      categoriasDoSegmentoPedido(categorias, 'consumo').map((c) => c.id),
      ['coz'],
    );
  });

  it('avental de cozinha não entra em pedido hortifruti', () => {
    assert.equal(
      itemCatalogoCompativelComPedido({ segmento: 'consumo' }, 'hortifruti'),
      false,
    );
    assert.equal(
      itemCatalogoCompativelComPedido({ segmento: 'hortifruti' }, 'hortifruti'),
      true,
    );
  });

  it('serviço filtra categorias de serviço', () => {
    assert.deepEqual(
      categoriasDoSegmentoPedido(categorias, 'servico').map((c) => c.id),
      ['srv'],
    );
  });
});

describe('fornecedoresParaCotacaoPedido', () => {
  const categorias = [
    { id: 'hig', nome: 'Higiene', segmento: 'consumo' },
    { id: 'man', nome: 'Manutenção', segmento: 'manutencao' },
    { id: 'bem', nome: 'Bem / imobilizado', segmento: 'imobilizado' },
    { id: 'srv', nome: 'Serviços', segmento: 'servico' },
  ];
  const fornecedores = [
    { id: 'sem', nome: 'Sem categoria' },
    { id: 'hig1', nome: 'Limpeza SA', categoria_ids: ['hig'] },
    { id: 'man1', nome: 'Manutencao SA', categoria_id: 'man' },
    { id: 'bem1', nome: 'Moveis SA', categoria_ids: ['bem', 'hig'] },
    { id: 'srv1', nome: 'Servicos SA', categoria_ids: ['srv'] },
  ];

  it('sem categoria entra em qualquer tipo', () => {
    assert.equal(fornecedorSemCategoria(fornecedores[0]), true);
    for (const tipo of ['consumo', 'manutencao', 'imobilizado', 'servico']) {
      const ids = fornecedoresParaCotacaoPedido(fornecedores, categorias, tipo).map((f) => f.id);
      assert.ok(ids.includes('sem'));
    }
  });

  it('filtra pelo segmento do pedido quando tem categoria', () => {
    assert.deepEqual(
      fornecedoresParaCotacaoPedido(fornecedores, categorias, 'consumo').map((f) => f.id),
      ['sem', 'hig1', 'bem1'],
    );
    assert.deepEqual(
      fornecedoresParaCotacaoPedido(fornecedores, categorias, 'manutencao').map((f) => f.id),
      ['sem', 'man1'],
    );
    assert.deepEqual(
      fornecedoresParaCotacaoPedido(fornecedores, categorias, 'imobilizado').map((f) => f.id),
      ['sem', 'bem1'],
    );
    assert.deepEqual(
      fornecedoresParaCotacaoPedido(fornecedores, categorias, 'servico').map((f) => f.id),
      ['sem', 'srv1'],
    );
  });

  it('mapeia tipo serviço para segmento serviço', () => {
    assert.equal(segmentoFornecedorDoTipoPedido('servico'), 'servico');
    assert.equal(segmentoFornecedorDoTipoPedido('consumo'), 'consumo');
  });

  it('hortifruti é cotação da Sede e filtra segmento próprio', () => {
    assert.equal(tipoEhCotacaoSede('hortifruti'), true);
    assert.equal(tipoPulaAprovacaoSede('hortifruti'), false);
    assert.equal(tipoExigeJanela('hortifruti'), false);
    assert.equal(segmentoFornecedorDoTipoPedido('hortifruti'), 'hortifruti');
  });

  it('emergência não tem orçamento nem cotação da Sede', () => {
    assert.equal(tipoEhEmergencia('emergencia'), true);
    assert.equal(tipoPulaOrcamento('emergencia'), true);
    assert.equal(tipoEhCotacaoSede('emergencia'), false);
    assert.equal(tipoPulaOrcamento('imobilizado'), false);
  });

  it('projeto escolhe vencedor em consumo e manutenção+Suprimentos', () => {
    assert.equal(pedidoProjetoEscolheOrcamento('consumo'), true);
    assert.equal(pedidoProjetoEscolheOrcamento('manutencao', 'suprimentos'), true);
    assert.equal(pedidoProjetoEscolheOrcamento('manutencao', null), true);
    assert.equal(pedidoProjetoEscolheOrcamento('manutencao', 'infraestrutura'), false);
    assert.equal(pedidoProjetoEscolheOrcamento('hortifruti'), false);
    assert.equal(pedidoProjetoEscolheOrcamento('imobilizado'), false);
  });
});

describe('sugerirFornecedoresBusca', () => {
  const lista = [
    { id: '1', nome: 'CARECORE TESTE Compras1', email: 'a@x.com' },
    { id: '2', nome: 'Mercado Central', email: 'mercado@x.com' },
    { id: '3', nome: 'Ação Limpeza', email: 'acao@x.com' },
    { id: '4', nome: 'Beta Alimentos', email_empresa: 'beta@x.com' },
  ];

  it('mostra resultados a partir da 1ª letra (prefixo)', () => {
    const ids = sugerirFornecedoresBusca(lista, 'c').map((f) => f.id);
    assert.ok(ids.includes('1')); // CARECORE…
    assert.ok(ids.includes('2')); // …Central
    assert.ok(!ids.includes('3')); // Ação — "c" no meio, curto demais
    assert.ok(!ids.includes('4'));
  });

  it('normaliza acento na busca', () => {
    const ids = sugerirFornecedoresBusca(lista, 'acao').map((f) => f.id);
    assert.deepEqual(ids, ['3']);
  });

  it('sem termo não lista ninguém (typeahead)', () => {
    assert.deepEqual(sugerirFornecedoresBusca(lista, ''), []);
    assert.deepEqual(sugerirFornecedoresBusca(lista, '  '), []);
  });

  it('não lista nome que só contém o termo no meio', () => {
    const ids = sugerirFornecedoresBusca(lista, 'ompras').map((f) => f.id);
    assert.deepEqual(ids, []);
  });
});

describe('hortifrutiSemOrcamentoEscolhido', () => {
  it('só hortifruti sem cotação escolhida', () => {
    assert.equal(hortifrutiSemOrcamentoEscolhido({ tipo: 'hortifruti', cotacoes: [] }), true);
    assert.equal(
      hortifrutiSemOrcamentoEscolhido({ tipo: 'hortifruti', cotacoes: [{ escolhida: true }] }),
      false,
    );
    assert.equal(hortifrutiSemOrcamentoEscolhido({ tipo: 'consumo', cotacoes: [] }), false);
  });
});

describe('modoEmailPedeFornecedorEnvio', () => {
  it('vale no primeiro envio e no reenvio, não na cotação', () => {
    assert.equal(modoEmailPedeFornecedorEnvio('pedido_compra'), true);
    assert.equal(modoEmailPedeFornecedorEnvio('reenvio'), true);
    assert.equal(modoEmailPedeFornecedorEnvio('cotacao'), false);
  });
});

describe('inferirFornecedorEnvioId', () => {
  const fornecedores = [
    { id: 'f1', nome: 'Hortifruti', email: 'certo@x.com' },
    { id: 'f2', nome: 'Outro', email_empresa: 'outro@x.com' },
  ];

  it('pega o último envio se o e-mail ainda estiver no cadastro', () => {
    assert.equal(
      inferirFornecedorEnvioId(fornecedores, [
        { texto: 'E-mail enviado para outro@x.com' },
        { texto: 'E-mail enviado para certo@x.com.' },
      ]),
      'f1',
    );
  });

  it('não infere depois que o e-mail do cadastro mudou', () => {
    assert.equal(
      inferirFornecedorEnvioId(fornecedores, [
        { texto: 'E-mail enviado para hncomerciohortfrut@hotmail.com' },
      ]),
      '',
    );
  });
});

describe('projetoPodeTrocarOrcamento', () => {
  it('libera serviço em Aguardando Sede e trava depois da assinatura', () => {
    assert.equal(
      projetoPodeTrocarOrcamento({ tipo: 'servico', status: 'aguardando_aprovacao_sede', anexos: [] }),
      true,
    );
    assert.equal(
      projetoPodeTrocarOrcamento({
        tipo: 'servico',
        status: 'aguardando_aprovacao_sede',
        anexos: [{ tipo: 'orcamento_assinado' }],
      }),
      false,
    );
    assert.equal(
      projetoPodeTrocarOrcamento({ tipo: 'servico', status: 'aprovado', anexos: [] }),
      false,
    );
    assert.equal(
      projetoPodeTrocarOrcamento({ tipo: 'consumo', status: 'aguardando_aprovacao_sede', anexos: [] }),
      false,
    );
  });

  it('libera de novo quando a Sede reabre (aguardando escolha)', () => {
    assert.equal(
      projetoPodeTrocarOrcamento({
        tipo: 'servico',
        status: 'aguardando_escolha_orcamento',
        anexos: [],
      }),
      true,
    );
    assert.equal(
      projetoPodeTrocarOrcamento({
        tipo: 'imobilizado',
        status: 'aguardando_escolha_orcamento',
        anexos: [{ tipo: 'orcamento_assinado' }],
      }),
      false,
    );
  });
});

describe('pedidoPodeCorrigirNf', () => {
  it('permite corrigir até a impressão e trava depois', () => {
    assert.equal(
      pedidoPodeCorrigirNf({ tipo: 'servico', status: 'enviado_fornecedor' }),
      true,
    );
    assert.equal(
      pedidoPodeCorrigirNf({ tipo: 'servico', status: 'aguardando_pagamento' }),
      true,
    );
    assert.equal(
      pedidoPodeCorrigirNf({
        tipo: 'servico',
        status: 'aguardando_pagamento',
        nf_impressa: true,
      }),
      false,
    );
    // Boleto pago: volta a enviado e ainda permite anexar/trocar a NF do bem.
    assert.equal(
      pedidoPodeCorrigirNf({
        tipo: 'servico',
        status: 'enviado_fornecedor',
        nf_impressa: true,
      }),
      true,
    );
    assert.equal(
      pedidoPodeCorrigirNf({ tipo: 'servico', status: 'recebido' }),
      false,
    );
    assert.equal(
      pedidoPodeCorrigirNf({ tipo: 'emergencia', status: 'aguardando_nf' }),
      true,
    );
  });
});

describe('emergenciaPagamentoPeloPedido', () => {
  it('reconhece forma pedido e legado pela NF', () => {
    assert.equal(
      emergenciaPagamentoPeloPedido({ tipo: 'emergencia', emergencia_forma_pagamento: 'pedido' }),
      true,
    );
    assert.equal(
      emergenciaPagamentoPeloPedido({ tipo: 'emergencia', emergencia_pagamento_pelo_pedido: true }),
      true,
    );
    assert.equal(
      emergenciaPagamentoPeloPedido({ tipo: 'emergencia', emergencia_forma_pagamento: 'nota_fiscal' }),
      false,
    );
    assert.equal(
      emergenciaPagamentoPeloPedido({ tipo: 'emergencia' }),
      false,
    );
    assert.equal(
      emergenciaPagamentoPeloPedido({ tipo: 'imobilizado', emergencia_forma_pagamento: 'pedido' }),
      false,
    );
    assert.equal(rotuloEmergenciaFormaPagamento('pedido'), 'Pelo pedido');
    assert.equal(rotuloEmergenciaFormaPagamento('nota_fiscal'), 'Pela nota fiscal');
  });
});

describe('pedidoListaEhInfraestrutura', () => {
  it('usa a flag da API ou o tipo/destino', () => {
    assert.equal(pedidoListaEhInfraestrutura({ segue_infraestrutura: true, tipo: 'consumo' }), true);
    assert.equal(pedidoListaEhInfraestrutura({ segue_infraestrutura: false, tipo: 'imobilizado' }), false);
    assert.equal(pedidoListaEhInfraestrutura({ tipo: 'servico' }), true);
    assert.equal(pedidoListaEhInfraestrutura({ tipo: 'hortifruti' }), false);
    assert.equal(pedidoListaEhInfraestrutura({ tipo: 'manutencao', destino_compras: 'infraestrutura' }), true);
    assert.equal(pedidoListaEhInfraestrutura({ tipo: 'emergencia' }), true);
    assert.equal(pedidoListaEhInfraestrutura({ tipo: 'emergencia', destino_compras: 'suprimentos' }), false);
  });
});
