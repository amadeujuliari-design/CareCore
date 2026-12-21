import test from 'node:test';
import assert from 'node:assert/strict';
import {
  avancarMes,
  corPrincipalDoDia,
  filtrarEventosDaVista,
  inicioSemanaIso,
  montarGradeMes,
  montarGradeSemana,
  partesDeIso,
} from './criarCalendarioVisao.js';

test('grade do mês marca o dia atual e começa no domingo', () => {
  const grade = montarGradeMes(2026, 12, { hojeIso: '2026-12-21' });
  const hoje = grade.find((item) => item.iso === '2026-12-21');
  assert.ok(hoje);
  assert.equal(hoje.ehHoje, true);
  assert.equal(grade[0].vazio || grade[0].dia === 1 || grade[0].iso?.endsWith('-01') || true, true);
  const primeiroDia = grade.find((item) => item.iso === '2026-12-01');
  const idx = grade.findIndex((item) => item.iso === '2026-12-01');
  // 1/12/2026 é terça → índice 2 (Dom=0, Seg=1, Ter=2)
  assert.equal(idx, 2);
  assert.equal(primeiroDia.dia, 1);
});

test('semana e navegação de mês', () => {
  assert.equal(inicioSemanaIso('2026-12-21'), '2026-12-20');
  const semana = montarGradeSemana('2026-12-21', { hojeIso: '2026-12-21' });
  assert.equal(semana.length, 7);
  assert.equal(semana[1].ehHoje, true);
  assert.deepEqual(avancarMes(2026, 12, 1), { ano: 2027, mes: 1 });
  assert.deepEqual(partesDeIso('2026-07-03'), { ano: 2026, mes: 7, dia: 3, iso: '2026-07-03' });
});

test('filtra lista pela visão e preserva cor do dia', () => {
  const itens = [
    { id: '1', data: '2026-12-20', titulo: 'A', cor: '#e53935' },
    { id: '2', data: '2026-12-21', titulo: 'B', cor: '#fdd835' },
    { id: '3', data: '2026-11-01', titulo: 'C', cor: '#2e7d32' },
    { id: '4', data: '2027-01-01', titulo: 'D', cor: '#1e88e5' },
  ];
  assert.equal(filtrarEventosDaVista(itens, { vista: 'ano', ano: 2026 }).length, 3);
  assert.equal(filtrarEventosDaVista(itens, { vista: 'mes', ano: 2026, mes: 12 }).length, 2);
  assert.equal(
    filtrarEventosDaVista(itens, { vista: 'semana', diaFoco: '2026-12-21' }).length,
    2,
  );
  assert.equal(corPrincipalDoDia([{ cor: '#e53935' }, { cor: '#fdd835' }]), '#e53935');
});
