import { centavosParaInput, reaisParaCentavos } from './comprasPatrimonioUtils.js';

const MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];

export function formatarMoedaContribuicao(valor) {
  if (valor == null || valor === '') return '';
  const centavos = reaisParaCentavos(valor);
  if (centavos == null) return '';
  return `R$ ${centavosParaInput(centavos)}`;
}

export function mascararMoedaContribuicao(texto) {
  const digitos = String(texto || '').replace(/\D/g, '');
  if (!digitos) return '';
  return `R$ ${centavosParaInput(Number(digitos))}`;
}

export function moedaParaNumero(valor) {
  const centavos = reaisParaCentavos(valor);
  return centavos == null ? null : centavos / 100;
}

export function rotuloCompetencia(competencia) {
  const texto = String(competencia || '');
  if (texto.length !== 7) return texto || '—';
  const mes = Number(texto.slice(5));
  return `${MESES[mes - 1] || texto.slice(5)}/${texto.slice(0, 4)}`;
}

export function rotuloSituacaoPagamento(situacao) {
  if (situacao === 'pago') return 'Pago';
  if (situacao === 'em_atraso') return 'Em atraso';
  if (situacao === 'do_mes') return 'Do mês';
  if (situacao === 'a_vencer') return 'A vencer';
  return situacao || '—';
}

export function competenciaAtualLocal(data = new Date()) {
  const mes = String(data.getMonth() + 1).padStart(2, '0');
  return `${data.getFullYear()}-${mes}`;
}
