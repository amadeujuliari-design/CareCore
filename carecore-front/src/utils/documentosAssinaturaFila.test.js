import assert from 'node:assert/strict';
import { describe, it } from 'node:test';

import { criarObservadorFilaDocumentos, INTERVALO_FILA_DOCS_MS } from './documentosAssinaturaFila.js';

describe('fila de documentos para assinatura', () => {
  it('consulta uma vez por minuto e reparte o número entre os ouvintes', async () => {
    let chamadas = 0;
    let pendurar = true;
    let concluir = null;
    const agendados = [];
    const cancelados = [];
    let retorno = null;
    const obs = criarObservadorFilaDocumentos({
      consultar: () => {
        chamadas += 1;
        if (!pendurar) return Promise.resolve(3);
        return new Promise((resolve) => {
          concluir = () => resolve(2);
        });
      },
      agendar(fn, ms) {
        agendados.push({ fn, ms });
        return agendados.length;
      },
      cancelar(id) {
        cancelados.push(id);
      },
      escutarRetorno(fn) {
        retorno = fn;
        return () => {
          retorno = null;
        };
      },
    });

    const vistos = [];
    const sairA = obs.inscrever((n) => vistos.push(['a', n]));
    const sairB = obs.inscrever((n) => vistos.push(['b', n]));
    const espera = obs.atualizar();
    assert.equal(chamadas, 1);
    concluir();
    await espera;

    assert.equal(chamadas, 1);
    assert.equal(agendados.length, 1);
    assert.equal(agendados[0].ms, INTERVALO_FILA_DOCS_MS);
    assert.deepEqual(vistos.filter((item) => item[1] === 2).map((item) => item[0]), ['a', 'b']);

    pendurar = false;
    await agendados[0].fn();
    assert.equal(chamadas, 2);

    sairA();
    assert.equal(cancelados.length, 0);
    sairB();
    assert.deepEqual(cancelados, [1]);
    assert.equal(retorno, null);
  });

  it('não consulta com a aba oculta e consulta de novo ao voltar', async () => {
    let chamadas = 0;
    let oculto = true;
    let retorno = null;
    const obs = criarObservadorFilaDocumentos({
      consultar: async () => {
        chamadas += 1;
        return 1;
      },
      agendar() {
        return 1;
      },
      cancelar() {},
      estaOculto: () => oculto,
      escutarRetorno(fn) {
        retorno = fn;
        return () => {
          retorno = null;
        };
      },
    });

    obs.inscrever(() => {});
    await Promise.resolve();
    assert.equal(chamadas, 0);

    oculto = false;
    await retorno();
    assert.equal(chamadas, 1);
  });

  it('não consulta se ninguém está inscrito', async () => {
    let chamadas = 0;
    const obs = criarObservadorFilaDocumentos({
      consultar: async () => {
        chamadas += 1;
        return 4;
      },
      agendar() {
        return 1;
      },
      cancelar() {},
    });
    await obs.atualizar();
    assert.equal(chamadas, 0);
  });
});
