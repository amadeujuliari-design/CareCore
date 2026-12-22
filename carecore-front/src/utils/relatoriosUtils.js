import { formatarDataBr } from './dataBrasilUtils.js';

export const ABAS_RELATORIOS = [
  { id: 'conviventes', label: 'Conviventes' },
  { id: 'rotina', label: 'Rotina' },
  { id: 'ocorrencias', label: 'Ocorrências' },
  { id: 'pia', label: 'PIA' },
  { id: 'acomodacoes', label: 'Acomodações' },
  { id: 'documentacao', label: 'Documentação' },
  { id: 'carteirinhas', label: 'Carteirinhas' },
  { id: 'equipe', label: 'Equipe' },
  { id: 'auditoria', label: 'Auditoria' },
  { id: 'evolucao', label: 'Evolução' },
  { id: 'personalizacao', label: 'Personalização' },
];

/** Abas da Central que o CRIAR & TOCAR não usa (PIA, salas/leitos e auditoria de portaria). */
export const ABAS_RELATORIOS_OCULTAS_CRIAR = new Set(['pia', 'acomodacoes', 'auditoria']);

/** Aba só do CRIAR & TOCAR: atalhos para boletim, calendário, atividades e contribuintes. */
export const ABA_RELATORIOS_ESCOLA_CRIAR = { id: 'escola', label: 'Escola' };

/**
 * Abas da Central conforme o projeto.
 * No CRIAR & TOCAR: sem PIA/Salas/Auditoria; inclui Escola após Alunos.
 */
export function abasRelatoriosDoProjeto(nomeProjeto, { pessoaMenu, acomodacaoMenu, projetoCriar } = {}) {
  const base = ABAS_RELATORIOS.map((item) => {
    if (item.id === 'conviventes' && pessoaMenu) return { ...item, label: pessoaMenu };
    if (item.id === 'acomodacoes' && acomodacaoMenu) return { ...item, label: acomodacaoMenu };
    return item;
  });

  if (!projetoCriar) return base;

  const filtradas = base.filter((item) => !ABAS_RELATORIOS_OCULTAS_CRIAR.has(item.id));
  const indiceAlunos = filtradas.findIndex((item) => item.id === 'conviventes');
  if (indiceAlunos < 0) return [...filtradas, ABA_RELATORIOS_ESCOLA_CRIAR];
  return [
    ...filtradas.slice(0, indiceAlunos + 1),
    ABA_RELATORIOS_ESCOLA_CRIAR,
    ...filtradas.slice(indiceAlunos + 1),
  ];
}

export const FILTRO_TECNICO_SEM_VINCULADO = '__sem_tecnico__';

export function tecnicoIdEspecificoRelatorios(tecnicoId) {
  return Boolean(tecnicoId) && tecnicoId !== FILTRO_TECNICO_SEM_VINCULADO;
}

export function rotuloFiltroTecnicoRelatorios(tecnicoId, tecnicos = []) {
  if (!tecnicoId) return 'Todos';
  if (tecnicoId === FILTRO_TECNICO_SEM_VINCULADO) return 'Sem Técnico Vinculado';
  return tecnicos.find((t) => t.id === tecnicoId)?.nome || tecnicoId;
}

export function conviventeAtendeFiltroTecnico(convivente, tecnicoId) {
  if (!tecnicoId) return true;
  if (tecnicoId === FILTRO_TECNICO_SEM_VINCULADO) return !convivente?.tecnico_id;
  return convivente?.tecnico_id === tecnicoId;
}

export function criarFiltrosRelatoriosIniciais() {
  return {
    dataInicio: '',
    dataFim: '',
    tecnicoId: '',
    statusConvivente: 'Todos',
    statusOcorrencia: 'Todos',
    prioridadeOcorrencia: 'Todas',
    somentePendencias: false,
    tipoPia: 'Todos',
    statusPia: 'Todos',
    temaPia: '',
    acomodacaoStatusLeito: 'Todos',
    acomodacaoModalidade: 'Todas',
    acomodacaoPublico: 'Todos',
    busca: '',
  };
}

export function descreverFiltrosAtivosRelatorios({ aba, filtros, tecnicos }) {
  const lista = [];

  if (filtros.dataInicio) lista.push(`Início: ${formatarData(filtros.dataInicio)}`);
  if (filtros.dataFim) lista.push(`Fim: ${formatarData(filtros.dataFim)}`);
  if (filtros.tecnicoId) {
    lista.push(`Técnico: ${rotuloFiltroTecnicoRelatorios(filtros.tecnicoId, tecnicos)}`);
  }
  if (filtros.statusConvivente !== 'Todos') lista.push(`Status convivente: ${filtros.statusConvivente}`);
  if (aba === 'ocorrencias') {
    if (filtros.statusOcorrencia !== 'Todos') lista.push(`Status ocorrência: ${filtros.statusOcorrencia}`);
    if (filtros.prioridadeOcorrencia !== 'Todas') lista.push(`Prioridade: ${filtros.prioridadeOcorrencia}`);
    if (filtros.somentePendencias) lista.push('Somente ocorrências pendentes');
  }
  if (['rotina', 'auditoria'].includes(aba) && filtros.somentePendencias) {
    lista.push('Somente registros com ajuste');
  }
  if (aba === 'pia') {
    if (filtros.tipoPia !== 'Todos') lista.push(`Tipo PIA: ${filtros.tipoPia}`);
    if (filtros.statusPia !== 'Todos') lista.push(`Status PIA: ${filtros.statusPia}`);
    if (filtros.temaPia.trim()) lista.push(`Tema PIA: ${filtros.temaPia.trim()}`);
  }
  if (aba === 'acomodacoes') {
    if (filtros.acomodacaoStatusLeito !== 'Todos') lista.push(`Status leito: ${filtros.acomodacaoStatusLeito}`);
    if (filtros.acomodacaoModalidade !== 'Todas') lista.push(`Modalidade: ${filtros.acomodacaoModalidade}`);
    if (filtros.acomodacaoPublico !== 'Todos') lista.push(`Público: ${filtros.acomodacaoPublico}`);
    if (filtros.somentePendencias) lista.push('Somente leitos livres');
  }
  if (filtros.busca.trim()) lista.push(`Busca: ${filtros.busca.trim()}`);

  return lista;
}

export function contar(lista, predicado) {
  return (Array.isArray(lista) ? lista : []).filter(predicado).length;
}

export function porcentagem(parte, total) {
  if (!total) return 0;
  return Math.round((Number(parte || 0) / Number(total)) * 100);
}

export function normalizarPrioridade(valor) {
  const v = String(valor || '').trim().toLowerCase();
  if (['critica', 'crítica', 'critico', 'crítico'].includes(v)) return 'Crítica';
  if (['alta', 'alto'].includes(v)) return 'Alta';
  if (['baixa', 'baixo'].includes(v)) return 'Baixa';
  return 'Média';
}

export function dataDentroDoPeriodo(valor, dataInicio, dataFim) {
  if (!dataInicio && !dataFim) return true;
  if (!valor) return false;

  const valorIso = String(valor).slice(0, 10);
  if (/^\d{4}-\d{2}-\d{2}$/.test(valorIso)) {
    if (dataInicio && valorIso < String(dataInicio).slice(0, 10)) return false;
    if (dataFim && valorIso > String(dataFim).slice(0, 10)) return false;
    return true;
  }

  const data = new Date(valor);
  if (Number.isNaN(data.getTime())) return false;

  if (dataInicio) {
    const inicio = new Date(`${dataInicio}T00:00:00`);
    if (data < inicio) return false;
  }

  if (dataFim) {
    const fim = new Date(`${dataFim}T23:59:59`);
    if (data > fim) return false;
  }

  return true;
}

export function campoTexto(item, campos) {
  return campos
    .map((campo) => item?.[campo] || '')
    .join(' ')
    .toLowerCase();
}

export function formatarData(valor) {
  if (!valor) return '-';

  if (/^\d{4}-\d{2}-\d{2}$/.test(String(valor).slice(0, 10)) && !String(valor).includes('T')) {
    return formatarDataBr(valor) || '-';
  }

  if (/^\d{4}-\d{2}-\d{2}T/.test(String(valor))) {
    // Datetime: mantém hora; se só a data for usada em relatório, formatarDataBr no caller.
    try {
      return new Date(valor).toLocaleDateString('pt-BR');
    } catch {
      return '-';
    }
  }

  try {
    return new Date(valor).toLocaleDateString('pt-BR');
  } catch {
    return '-';
  }
}

export function formatarDataHora(valor) {
  if (!valor) return '-';
  try {
    return new Date(valor).toLocaleString('pt-BR');
  } catch {
    return '-';
  }
}
