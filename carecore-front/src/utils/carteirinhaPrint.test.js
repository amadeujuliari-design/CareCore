import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import {
  gerarHtmlCarteirinhaUnitaria,
  prefixarEstiloCarteirinha,
  resolverDadosCarteirinha,
} from './carteirinhaDados.js';

describe('prefixarEstiloCarteirinha', () => {
  it('prefixa seletores com escopo da carteirinha', () => {
    const css = '.head { background: #ea580c; } .acom { color: red; }';
    const resultado = prefixarEstiloCarteirinha(css, 'cc-lote-42');

    assert.match(resultado, /\.cc-lote-42 \.head \{ background: #ea580c; \}/);
    assert.match(resultado, /\.cc-lote-42 \.acom \{ color: red; \}/);
  });
});

describe('gerarHtmlCarteirinhaUnitaria', () => {
  it('gera cores distintas para provisória e padrão', () => {
    const conviventePadrao = {
      id: '1',
      nome_completo: 'Convivente A',
      leito_id: 'l1',
      numero_institucional: '100',
    };
    const conviventeProvisorio = {
      id: '2',
      nome_completo: 'Convivente B',
      leito_id: 'l2',
      leito_provisorio_desde: '2026-06-25T10:00:00',
      numero_institucional: '101',
    };
    const quartos = [
      {
        id: 'q1',
        nome: 'Quarto 1',
        modalidade: 'Fixo',
        rotativo: false,
        leitos: [{ id: 'l1', identificacao: 'A' }],
      },
      {
        id: 'q2',
        nome: 'Rotativo',
        modalidade: 'Transitorio',
        rotativo: true,
        leitos: [{ id: 'l2', identificacao: 'B' }],
      },
    ];

    const htmlPadrao = gerarHtmlCarteirinhaUnitaria(
      resolverDadosCarteirinha(conviventePadrao, quartos, []),
    );
    const htmlProvisorio = gerarHtmlCarteirinhaUnitaria(
      resolverDadosCarteirinha(conviventeProvisorio, quartos, []),
    );

    assert.match(htmlPadrao, /background: #0ea5e9/);
    assert.match(htmlProvisorio, /background: #ea580c/);
    assert.notEqual(htmlPadrao, htmlProvisorio);
  });

  it('usa o modelo do Criar & Tocar só nesse projeto', () => {
    const aluno = {
      id: '3',
      nome_completo: 'Aluno Teste',
      cpf: '12345678901',
      numero_institucional: '12',
      turmas_carteirinha: ['Coral Juvenil - Terça-feira 10:00 às 10:50'],
    };
    const htmlCriar = gerarHtmlCarteirinhaUnitaria(
      resolverDadosCarteirinha(aluno, [], [], null, 'CRIAR & TOCAR'),
      { nomeProjeto: 'CRIAR & TOCAR' },
    );
    const htmlOutro = gerarHtmlCarteirinhaUnitaria(
      resolverDadosCarteirinha(aluno, [], [], null, 'CEDESP'),
      { nomeProjeto: 'CEDESP' },
    );

    assert.match(htmlCriar, /Carteirinha Criar & Tocar/);
    assert.match(htmlCriar, /#0b6e86/);
    assert.match(htmlCriar, /Coral Juvenil/);
    assert.match(htmlCriar, /aeb-brasil.org.br/);
    assert.match(htmlCriar, /font-size: 13px/);
    assert.match(htmlCriar, /max-height: 19\.5mm/);
    assert.match(htmlCriar, /max-width: 42mm/);
    assert.match(htmlCriar, /\.parceiro/);
    assert.match(htmlCriar, /size=68x68/);
    assert.doesNotMatch(htmlCriar, /Estrada de Itapecerica/);
    assert.doesNotMatch(htmlCriar, /SISA/);
    assert.doesNotMatch(htmlCriar, /Acomodação Atual/);
    assert.match(htmlOutro, /Identidade Institucional|Acomodação Atual/);
    assert.doesNotMatch(htmlOutro, /Carteirinha Criar & Tocar/);

    const htmlPreferencial = gerarHtmlCarteirinhaUnitaria(
      resolverDadosCarteirinha(
        { ...aluno, preferencial: true },
        [],
        [],
        null,
        'CRIAR & TOCAR',
      ),
      { nomeProjeto: 'CRIAR & TOCAR' },
    );
    assert.match(htmlPreferencial, /faixa-preferencial/);
    assert.match(htmlPreferencial, /#fffbeb/);
    assert.match(htmlPreferencial, /#f59e0b/);
  });
});
