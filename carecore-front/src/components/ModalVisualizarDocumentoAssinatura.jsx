import { useEffect, useState } from 'react';
import { X } from 'lucide-react';

import { PremiumButton } from './PremiumUI';
import { docsAssinaturaAbrirBlob } from '../services/documentosAssinaturaService';

/**
 * Pré-visualização do PDF de Documentos para assinatura, no mesmo espírito
 * do modal de anexos de Compras.
 */
export default function ModalVisualizarDocumentoAssinatura({
  aberto,
  documento,
  onFechar,
  onAberto,
  onBaixar,
  onErro,
}) {
  const [url, setUrl] = useState('');
  const [carregando, setCarregando] = useState(false);

  useEffect(() => {
    if (!aberto || !documento?.id) return undefined;
    let vivo = true;
    let objectUrl = '';
    (async () => {
      setCarregando(true);
      setUrl('');
      try {
        const dados = await docsAssinaturaAbrirBlob(documento.id);
        if (!vivo) {
          URL.revokeObjectURL(dados.url);
          return;
        }
        objectUrl = dados.url;
        setUrl(dados.url);
        onAberto?.(documento);
      } catch (err) {
        if (vivo) onErro?.(err?.response?.data?.detail || err?.message || 'Não foi possível visualizar.');
      } finally {
        if (vivo) setCarregando(false);
      }
    })();
    return () => {
      vivo = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [aberto, documento?.id]);

  if (!aberto || !documento) return null;

  const nome = documento.nome_arquivo_assinado
    || documento.nome_arquivo_trabalho
    || documento.nome_arquivo
    || 'documento.pdf';

  return (
    <div className="fixed inset-0 z-[80] flex items-center justify-center bg-slate-900/50 p-4">
      <div className="flex max-h-[92vh] w-full max-w-5xl flex-col overflow-hidden rounded-2xl bg-white shadow-xl">
        <div className="flex items-center justify-between gap-3 border-b border-slate-100 px-4 py-3">
          <div className="min-w-0">
            <p className="truncate text-sm font-bold text-slate-900">{documento.titulo || nome}</p>
            <p className="text-xs text-slate-500">Pré-visualização — o arquivo não é baixado automaticamente</p>
          </div>
          <div className="flex shrink-0 flex-wrap items-center gap-2">
            <PremiumButton type="button" variant="secondary" onClick={() => onBaixar?.(documento)}>
              Baixar
            </PremiumButton>
            <button
              type="button"
              className="rounded-lg p-2 text-slate-500 hover:bg-slate-100"
              aria-label="Fechar"
              onClick={onFechar}
            >
              <X size={18} />
            </button>
          </div>
        </div>
        <div className="min-h-[50vh] flex-1 bg-slate-50 p-2">
          {carregando ? (
            <p className="p-8 text-center text-sm text-slate-500">Carregando…</p>
          ) : !url ? (
            <p className="p-8 text-center text-sm text-slate-500">Não foi possível pré-visualizar.</p>
          ) : (
            <iframe title={nome} src={`${url}#toolbar=1`} className="h-[70vh] w-full rounded-lg border border-slate-200 bg-white" />
          )}
        </div>
      </div>
    </div>
  );
}
