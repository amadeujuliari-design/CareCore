import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import {
  nomeTurmaDeLinha,
  nomesTurmasDeLinhas,
  rotuloTurmasAluno,
} from './criarTurmasListaUtils.js';

describe('criarTurmasListaUtils', () => {
  it('extrai o nome antes do dia e horario', () => {
    assert.equal(
      nomeTurmaDeLinha('Violino 2 · Sexta-feira · 10:50 às 11:40'),
      'Violino 2',
    );
    assert.equal(
      nomeTurmaDeLinha('Coral Juvenil - Terça-feira 10:00 às 10:50'),
      'Coral Juvenil',
    );
  });

  it('lista turmas unicas e monta o rotulo da coluna', () => {
    const linhas = [
      'Violino 2 · Sexta-feira · 10:50 às 11:40',
      'Teoria 1 · Terça-feira · 10:50 às 11:40',
      'Violino 2 · Outro horário',
    ];
    assert.deepEqual(nomesTurmasDeLinhas(linhas), ['Violino 2', 'Teoria 1']);
    assert.equal(rotuloTurmasAluno(linhas), 'Violino 2, Teoria 1');
    assert.equal(rotuloTurmasAluno([]), '');
  });
});
