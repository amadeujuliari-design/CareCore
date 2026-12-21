import { projetoEhCriarETocar } from './projetoPari.js';

const DIAS_SEMANA_ATIVIDADE_LONGO = ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo'];

export function rotuloPeriodoAtividade(inicio, fim) {
  const dataInicio = String(inicio || '').slice(0, 10);
  const dataFim = String(fim || '').slice(0, 10);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(dataInicio)) return '';
  const ano = dataInicio.slice(0, 4);
  const mes = dataInicio.slice(5, 7);
  if (mes === '02' && (!dataFim || dataFim === `${ano}-06-30` || dataFim.startsWith(`${ano}-06`))) {
    return `1º semestre ${ano}`;
  }
  if (mes === '08' && (!dataFim || dataFim === `${ano}-12-31` || dataFim.startsWith(`${ano}-12`))) {
    return `2º semestre ${ano}`;
  }
  const formatar = (iso) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;
  return dataFim ? `${formatar(dataInicio)} a ${formatar(dataFim)}` : formatar(dataInicio);
}

export function rotuloAtividadeIdentificacao(item, nomeProjeto) {
  const nome = String(item?.nome || '').trim() || 'Atividade';
  if (!projetoEhCriarETocar(nomeProjeto)) return nome;
  const dias = (item?.configuracao_agenda?.dias_semana || [])
    .map((dia) => DIAS_SEMANA_ATIVIDADE_LONGO[Number(dia)])
    .filter(Boolean);
  const partes = [nome];
  if (dias.length) partes.push(dias.join(', '));
  const horario = String(item?.sisa_horario_padrao || '').trim();
  if (horario) partes.push(horario);
  const periodo = rotuloPeriodoAtividade(item?.vigencia_inicio, item?.vigencia_fim);
  if (periodo) partes.push(periodo);
  return partes.join(' · ');
}

export function rotuloAtividadePorId(atividades, atividadeId, nomeFallback, nomeProjeto) {
  const atividade = (atividades || []).find((item) => item.id === atividadeId);
  if (atividade) return rotuloAtividadeIdentificacao(atividade, nomeProjeto);
  return String(nomeFallback || '').trim();
}

export function ordenarAtividadesPorIdentificacao(atividades, nomeProjeto) {
  return [...(atividades || [])].sort((a, b) => (
    rotuloAtividadeIdentificacao(a, nomeProjeto).localeCompare(
      rotuloAtividadeIdentificacao(b, nomeProjeto),
      'pt-BR',
    )
  ));
}
