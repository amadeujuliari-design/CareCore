import test from 'node:test';
import assert from 'node:assert/strict';
import { rotuloAtividadeIdentificacao, rotuloAtividadePorId } from './atividadesIdentificacao.js';

const turma = {
  nome: 'Bateria 1',
  configuracao_agenda: { dias_semana: [2] },
  sisa_horario_padrao: '10:50 - 11:40',
  vigencia_inicio: '2026-08-01',
  vigencia_fim: '2026-12-31',
};

test('Criar identifica a turma pelo dia, horario e semestre', () => {
  assert.equal(
    rotuloAtividadeIdentificacao(turma, 'CRIAR & TOCAR'),
    'Bateria 1 · Quarta · 10:50 - 11:40 · 2º semestre 2026',
  );
});

test('outros projetos mantem so o nome da atividade', () => {
  assert.equal(rotuloAtividadeIdentificacao(turma, 'CEDESP'), 'Bateria 1');
});

test('relatorio do Criar usa o mesmo rotulo da turma', () => {
  assert.equal(
    rotuloAtividadePorId([{ ...turma, id: 't1' }], 't1', 'Bateria 1', 'CRIAR & TOCAR'),
    'Bateria 1 · Quarta · 10:50 - 11:40 · 2º semestre 2026',
  );
});
