import { criarObservadorFilaDocumentos } from '../utils/documentosAssinaturaFila';
import { docsAssinaturaResumo } from './documentosAssinaturaService';

const fila = criarObservadorFilaDocumentos({
  consultar: async () => {
    const dados = await docsAssinaturaResumo();
    return Number(dados?.pendentes) || 0;
  },
  estaOculto: () => typeof document !== 'undefined' && document.hidden,
  escutarRetorno(consultar) {
    const aoVoltar = () => {
      if (!document.hidden) consultar();
    };
    document.addEventListener('visibilitychange', aoVoltar);
    return () => document.removeEventListener('visibilitychange', aoVoltar);
  },
});

export function inscreverFilaDocumentosAssinatura(ouvinte) {
  return fila.inscrever(ouvinte);
}

export function atualizarFilaDocumentosAssinatura() {
  return fila.atualizar();
}
