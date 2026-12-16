import { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';

import { inscreverFilaDocumentosAssinatura } from '../services/documentosAssinaturaFilaCliente';
import {
  obterUsuarioSessao,
  usuarioEhAdmComprasInfraestrutura,
  usuarioEhManutencao,
  usuarioGlobalAssinaOrcamento,
  usuarioVeAvisoDocsAssinadosProjeto,
} from '../utils/rbacUtils';

function obterTokenLocal() {
  return localStorage.getItem('@CareCore:token') || localStorage.getItem('token');
}

function usuarioVeFila(usuario) {
  return usuarioGlobalAssinaOrcamento(usuario)
    || usuarioEhAdmComprasInfraestrutura(usuario)
    || usuarioEhManutencao(usuario);
}

function chaveDoAviso(token, projeto) {
  const sufixo = String(token || '').slice(-16) || 'sessao';
  const tipo = projeto ? 'assinados' : 'fila';
  return `carecore-alerta-docs-assinatura-${tipo}:${sufixo}`;
}

export default function AlertaFilaDocumentosAssinatura() {
  const location = useLocation();
  const navigate = useNavigate();
  const [pendentes, setPendentes] = useState(0);
  const [ignorados, setIgnorados] = useState(null);
  const foraDoApp = location.pathname === '/' || location.pathname === '/cadastro';

  const usuario = obterUsuarioSessao();
  const avisoProjeto = usuarioVeAvisoDocsAssinadosProjeto(usuario) && !usuarioVeFila(usuario);

  useEffect(() => {
    const token = obterTokenLocal();
    if (!token || foraDoApp || (!usuarioVeFila(usuario) && !avisoProjeto)) {
      setPendentes(0);
      return undefined;
    }
    const guardado = sessionStorage.getItem(chaveDoAviso(token, avisoProjeto));
    setIgnorados(guardado === null ? null : Number(guardado));
    return inscreverFilaDocumentosAssinatura(setPendentes);
  }, [foraDoApp, avisoProjeto, usuario?.id]);

  useEffect(() => {
    if (ignorados === null || pendentes >= ignorados) return;
    const token = obterTokenLocal();
    sessionStorage.setItem(chaveDoAviso(token, avisoProjeto), String(pendentes));
    setIgnorados(pendentes);
  }, [avisoProjeto, ignorados, pendentes]);

  const naFila = location.pathname === '/documentos-assinatura';
  const oculto = ignorados !== null && pendentes <= ignorados;
  if (!pendentes || naFila || oculto) return null;

  const fechar = () => {
    const token = obterTokenLocal();
    sessionStorage.setItem(chaveDoAviso(token, avisoProjeto), String(pendentes));
    setIgnorados(pendentes);
  };

  const texto = avisoProjeto
    ? (pendentes === 1
      ? 'A sede assinou 1 documento. Visualize ou baixe o PDF para concluir o aviso deste arquivo.'
      : `A sede assinou ${pendentes} documentos. Visualize ou baixe cada PDF para concluir o aviso daquele arquivo.`)
    : (pendentes === 1
      ? 'Há 1 documento pendente para assinatura (rúbrica / gov.br).'
      : `Há ${pendentes} documentos pendentes para assinatura (rúbrica / gov.br).`);

  return (
    <div
      className="fixed inset-0 z-[80] flex items-center justify-center bg-slate-950/50 p-4 print:hidden"
      role="alertdialog"
      aria-modal="true"
      aria-labelledby="alerta-docs-assinatura-titulo"
    >
      <div className="w-full max-w-md rounded-2xl border border-sky-200 bg-white p-5 shadow-2xl">
        <p className="text-xs font-black uppercase tracking-wide text-sky-800">Documentos para assinatura</p>
        <h3 id="alerta-docs-assinatura-titulo" className="mt-1 text-lg font-semibold text-slate-900">
          {avisoProjeto ? 'Documento assinado' : 'Fila pendente'}
        </h3>
        <p className="mt-3 text-sm leading-relaxed text-slate-700">{texto}</p>
        <div className="mt-5 flex flex-wrap justify-end gap-2">
          <button
            type="button"
            onClick={fechar}
            className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"
          >
            Agora não
          </button>
          <button
            type="button"
            autoFocus
            onClick={() => {
              fechar();
              navigate('/documentos-assinatura');
            }}
            className="rounded-xl bg-sky-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-sky-800"
          >
            {avisoProjeto ? 'Ver documentos' : 'Abrir fila'}
          </button>
        </div>
      </div>
    </div>
  );
}
