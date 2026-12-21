export const COLUNAS_RANKING_PONTOS_BRINDES = [
  '#',
  'Convivente',
  'Prontuário',
  'Presenças',
  'Ganhos',
  'Usados',
  'Saldo',
];

export function filtrarItensComSaldoPontos(itens = []) {
  return (itens || []).filter((item) => Number(item?.saldo_pontos || 0) > 0);
}

export function resolverItensRelatorioPontosBrindes({
  ranking = [],
  selecionado = null,
  texto = (valor) => valor,
} = {}) {
  if (selecionado?.convivente_id) {
    const noRanking = ranking.find(
      (item) => item.convivente_id === selecionado.convivente_id,
    );
    return {
      itens: [noRanking || selecionado],
      escopo: 'selecionado',
      rotuloEscopo: `${texto('Convivente')} selecionado: ${selecionado.nome || '—'}`,
    };
  }

  const comSaldo = filtrarItensComSaldoPontos(ranking);
  return {
    itens: comSaldo,
    escopo: 'com_saldo',
    rotuloEscopo: 'Todos com saldo de pontos',
  };
}

export function colunasRankingPontosBrindes(texto = (valor) => valor) {
  return COLUNAS_RANKING_PONTOS_BRINDES.map((coluna) => texto(coluna));
}

export function montarDadosExportacaoRankingPontos(itens = [], texto = (valor) => valor) {
  const pessoa = texto('Convivente');
  return (itens || []).map((item, indice) => ({
    '#': item.posicao ?? indice + 1,
    [pessoa]: item.nome || '',
    Prontuário: item.numero_institucional ?? '',
    Presenças: item.total_presencas ?? 0,
    Ganhos: item.pontos_ganhos ?? 0,
    Usados: item.pontos_utilizados ?? 0,
    Saldo: item.saldo_pontos ?? 0,
  }));
}

export function montarMetricasRankingPontos(itens = [], texto = (valor) => valor) {
  const lista = itens || [];
  const totalSaldo = lista.reduce((acc, item) => acc + Number(item.saldo_pontos || 0), 0);
  const totalGanhos = lista.reduce((acc, item) => acc + Number(item.pontos_ganhos || 0), 0);
  const totalUsados = lista.reduce((acc, item) => acc + Number(item.pontos_utilizados || 0), 0);
  return [
    { label: texto('Conviventes'), valor: lista.length },
    { label: 'Pontos ganhos', valor: totalGanhos },
    { label: 'Pontos usados', valor: totalUsados },
    { label: 'Saldo total', valor: totalSaldo },
  ];
}
