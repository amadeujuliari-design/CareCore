/** Uma consulta compartilhada do número de documentos pendentes. */

export const INTERVALO_FILA_DOCS_MS = 60_000;

export function criarObservadorFilaDocumentos({
  consultar,
  intervaloMs = INTERVALO_FILA_DOCS_MS,
  estaOculto = () => false,
  agendar = (fn, ms) => setInterval(fn, ms),
  cancelar = (id) => clearInterval(id),
  escutarRetorno = null,
}) {
  let pendentes = 0;
  let pedido = null;
  let timer = null;
  let pararRetorno = null;
  const ouvintes = new Set();

  function publicar(valor) {
    pendentes = Number(valor) || 0;
    ouvintes.forEach((ouvinte) => ouvinte(pendentes));
    return pendentes;
  }

  function consultarAgora() {
    if (ouvintes.size === 0 || estaOculto()) return Promise.resolve(pendentes);
    if (pedido) return pedido;
    let resultado;
    try {
      resultado = consultar();
    } catch {
      return Promise.resolve(publicar(0));
    }
    pedido = Promise.resolve(resultado)
      .then((valor) => publicar(valor))
      .catch(() => publicar(0))
      .finally(() => {
        pedido = null;
      });
    return pedido;
  }

  function garantir() {
    if (!timer) {
      timer = agendar(() => {
        consultarAgora();
      }, intervaloMs);
    }
    if (!pararRetorno && escutarRetorno) {
      pararRetorno = escutarRetorno(() => consultarAgora());
    }
  }

  function parar() {
    if (timer) cancelar(timer);
    timer = null;
    if (pararRetorno) {
      pararRetorno();
      pararRetorno = null;
    }
  }

  return {
    inscrever(ouvinte) {
      ouvintes.add(ouvinte);
      ouvinte(pendentes);
      garantir();
      consultarAgora();
      return () => {
        ouvintes.delete(ouvinte);
        if (ouvintes.size === 0) parar();
      };
    },
    atualizar() {
      return consultarAgora();
    },
  };
}
