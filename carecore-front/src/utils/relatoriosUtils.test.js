import assert from 'node:assert/strict';
import { describe, it } from 'node:test';

import {
  ABA_RELATORIOS_ESCOLA_CRIAR,
  ABAS_RELATORIOS,
  ABAS_RELATORIOS_OCULTAS_CRIAR,
  abasRelatoriosDoProjeto,
} from './relatoriosUtils.js';

describe('abasRelatoriosDoProjeto', () => {
  it('mantém abas padrão fora do Criar & Tocar', () => {
    const abas = abasRelatoriosDoProjeto('CDI - CENTRO DIA IDOSOS', {
      pessoaMenu: 'Conviventes',
      acomodacaoMenu: 'Acomodações',
      projetoCriar: false,
    });
    assert.equal(abas.length, ABAS_RELATORIOS.length);
    assert.ok(abas.some((a) => a.id === 'pia'));
    assert.ok(abas.some((a) => a.id === 'acomodacoes'));
    assert.ok(abas.some((a) => a.id === 'auditoria'));
    assert.ok(!abas.some((a) => a.id === 'escola'));
  });

  it('no Criar & Tocar oculta PIA/Salas/Auditoria e inclui Escola após Alunos', () => {
    const abas = abasRelatoriosDoProjeto('CRIAR & TOCAR', {
      pessoaMenu: 'Alunos',
      acomodacaoMenu: 'Salas',
      projetoCriar: true,
    });
    const ids = abas.map((a) => a.id);
    assert.equal(abas[0].label, 'Alunos');
    assert.equal(abas[1].id, ABA_RELATORIOS_ESCOLA_CRIAR.id);
    assert.equal(abas[1].label, 'Escola');
    for (const id of ABAS_RELATORIOS_OCULTAS_CRIAR) {
      assert.ok(!ids.includes(id), `aba ${id} deveria estar oculta`);
    }
    assert.ok(ids.includes('rotina'));
    assert.ok(ids.includes('ocorrencias'));
    assert.ok(ids.includes('documentacao'));
    assert.ok(ids.includes('carteirinhas'));
    assert.ok(ids.includes('equipe'));
    assert.ok(ids.includes('evolucao'));
    assert.ok(ids.includes('personalizacao'));
  });
});
