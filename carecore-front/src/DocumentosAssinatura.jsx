import { Component, useEffect, useState } from 'react';
import { FilePenLine, Upload } from 'lucide-react';

import Sidebar from './Sidebar';
import {
  AppShell,
  EmptyState,
  MainShell,
  PageHeader,
  PremiumButton,
  ScrollArea,
  SectionCard,
} from './components/PremiumUI';
import ModalVisualizarDocumentoAssinatura from './components/ModalVisualizarDocumentoAssinatura';
import {
  docsAssinaturaAcesso,
  docsAssinaturaAplicarRubrica,
  docsAssinaturaBaixar,
  docsAssinaturaCancelar,
  docsAssinaturaCiencia,
  docsAssinaturaCriar,
  docsAssinaturaGovbr,
  docsAssinaturaListar,
} from './services/documentosAssinaturaService';
import { atualizarFilaDocumentosAssinatura } from './services/documentosAssinaturaFilaCliente';
import { formatarDataHoraBr } from './utils/dataBrasilUtils';
import {
  obterUsuarioSessao,
  usuarioEhAdmComprasInfraestrutura,
  usuarioGlobalAssinaOrcamento,
} from './utils/rbacUtils';

const ROTULO_STATUS = {
  pendente: 'Pendente',
  aguardando_govbr: 'Aguardando gov.br',
  assinado: 'Assinado',
  cancelado: 'Cancelado',
};

function corStatus(status) {
  if (status === 'assinado') return 'bg-emerald-50 text-emerald-800 border-emerald-200';
  if (status === 'cancelado') return 'bg-slate-100 text-slate-600 border-slate-200';
  if (status === 'aguardando_govbr') return 'bg-amber-50 text-amber-900 border-amber-200';
  return 'bg-sky-50 text-sky-900 border-sky-200';
}

function detalheErro(err) {
  const d = err?.response?.data?.detail;
  if (typeof d === 'string') return d;
  if (Array.isArray(d)) return d.map((x) => x?.msg || JSON.stringify(x)).join('; ');
  if (d && typeof d === 'object') return JSON.stringify(d);
  return err?.message || 'Não foi possível concluir.';
}

class ErroLimiteDocs extends Component {
  constructor(props) {
    super(props);
    this.state = { erro: null };
  }

  static getDerivedStateFromError(erro) {
    return { erro };
  }

  render() {
    if (this.state.erro) {
      return (
        <AppShell>
          <Sidebar />
          <MainShell>
            <div className="p-6">
              <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
                Falha ao abrir Documentos para assinatura: {String(this.state.erro?.message || this.state.erro)}
              </div>
            </div>
          </MainShell>
        </AppShell>
      );
    }
    return this.props.children;
  }
}

function DocumentosAssinaturaConteudo() {
  const usuario = obterUsuarioSessao();
  const [acesso, setAcesso] = useState(null);
  const [erro, setErro] = useState('');
  const [ok, setOk] = useState('');
  const [carregando, setCarregando] = useState(true);
  const [itens, setItens] = useState([]);
  const [escopo, setEscopo] = useState('projeto');
  const [filtro, setFiltro] = useState('');
  const [titulo, setTitulo] = useState('');
  const [descricao, setDescricao] = useState('');
  const [precisaRubrica, setPrecisaRubrica] = useState(false);
  const [arquivo, setArquivo] = useState(null);
  const [enviando, setEnviando] = useState(false);
  const [acaoId, setAcaoId] = useState('');
  const [visualizando, setVisualizando] = useState(null);

  async function carregar() {
    setErro('');
    setCarregando(true);
    try {
      const [perm, lista] = await Promise.all([
        docsAssinaturaAcesso(),
        docsAssinaturaListar(filtro || undefined),
      ]);
      setAcesso(perm || null);
      setItens(Array.isArray(lista?.itens) ? lista.itens : []);
      setEscopo(lista?.escopo || 'projeto');
      atualizarFilaDocumentosAssinatura();
    } catch (err) {
      setErro(detalheErro(err));
      setItens([]);
    } finally {
      setCarregando(false);
    }
  }

  useEffect(() => {
    carregar();
  }, [filtro]);

  const podeEnviar = acesso?.enviar === true;
  const sede = escopo === 'sede'
    || usuarioGlobalAssinaOrcamento(usuario)
    || usuarioEhAdmComprasInfraestrutura(usuario);

  const nomeArquivoItem = (item) => (
    item?.nome_arquivo_assinado || item?.nome_arquivo_trabalho || item?.nome_arquivo || 'documento.pdf'
  );

  const registrarCiencia = async (item) => {
    if (sede || item?.status !== 'assinado') return;
    try {
      await docsAssinaturaCiencia(item.id);
      await atualizarFilaDocumentosAssinatura();
    } catch (err) {
      setErro(detalheErro(err) || 'Não foi possível concluir o aviso deste arquivo.');
    }
  };

  const baixarItem = (item) => {
    docsAssinaturaBaixar(item.id, nomeArquivoItem(item))
      .then(() => registrarCiencia(item))
      .catch((err) => setErro(detalheErro(err) || 'Não foi possível baixar.'));
  };

  const enviar = async (event) => {
    event.preventDefault();
    setErro('');
    setOk('');
    if (!titulo.trim()) {
      setErro('Informe o título.');
      return;
    }
    if (!arquivo) {
      setErro('Selecione o PDF.');
      return;
    }
    setEnviando(true);
    try {
      await docsAssinaturaCriar({
        titulo: titulo.trim(),
        descricao: descricao.trim(),
        precisaRubrica,
        arquivo,
      });
      setTitulo('');
      setDescricao('');
      setPrecisaRubrica(false);
      setArquivo(null);
      setOk('Documento enviado. Infraestrutura e a representante legal foram avisadas pela fila.');
      await carregar();
    } catch (err) {
      setErro(detalheErro(err));
    } finally {
      setEnviando(false);
    }
  };

  return (
    <AppShell>
      <Sidebar />
      <MainShell>
        <PageHeader
          eyebrow={sede ? 'Sede · Assinatura' : 'Projeto · Envio'}
          title="Documentos para assinatura"
          subtitle={
            sede
              ? 'Fila dos projetos. A Noemi aplica a rúbrica (quando houver) e arquiva o PDF assinado no gov.br.'
              : 'Envie PDFs para assinatura da sede. Marque se o documento precisa de rúbrica nas folhas. Quando a sede assinar, o aviso fica até você visualizar ou baixar o PDF.'
          }
          icon={<FilePenLine className="h-5 w-5" />}
          actions={(
            <PremiumButton type="button" variant="secondary" onClick={() => carregar()}>
              Atualizar
            </PremiumButton>
          )}
        />
        <ScrollArea>
          <div className="space-y-4 p-4 md:p-6">
            {erro ? (
              <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
                {erro}
              </div>
            ) : null}
            {ok ? (
              <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
                {ok}
              </div>
            ) : null}

            {podeEnviar ? (
              <SectionCard title="Enviar documento">
                <form className="space-y-3" onSubmit={enviar}>
                  <label className="block text-sm font-semibold text-slate-700">
                    Título
                    <input
                      className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
                      value={titulo}
                      onChange={(e) => setTitulo(e.target.value)}
                      placeholder="Ex.: Termo de parceria — março/2026"
                    />
                  </label>
                  <label className="block text-sm font-semibold text-slate-700">
                    Observação (opcional)
                    <textarea
                      className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
                      rows={2}
                      value={descricao}
                      onChange={(e) => setDescricao(e.target.value)}
                    />
                  </label>
                  <label className="flex items-center gap-2 text-sm text-slate-700">
                    <input
                      type="checkbox"
                      checked={precisaRubrica}
                      onChange={(e) => setPrecisaRubrica(e.target.checked)}
                    />
                    Precisa de rúbrica nas folhas
                  </label>
                  <label className="block text-sm font-semibold text-slate-700">
                    PDF
                    <input
                      type="file"
                      accept=".pdf,application/pdf"
                      className="mt-1 block w-full text-sm"
                      onChange={(e) => setArquivo(e.target.files?.[0] || null)}
                    />
                  </label>
                  <PremiumButton type="submit" disabled={enviando}>
                    <span className="inline-flex items-center gap-2">
                      <Upload className="h-4 w-4" />
                      {enviando ? 'Enviando…' : 'Enviar para assinatura'}
                    </span>
                  </PremiumButton>
                </form>
              </SectionCard>
            ) : null}

            <SectionCard
              title={sede ? `Fila da sede (${itens.length})` : `Documentos do projeto (${itens.length})`}
              actions={(
                <select
                  className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                  value={filtro}
                  onChange={(e) => setFiltro(e.target.value)}
                >
                  <option value="">Todos</option>
                  <option value="pendente">Pendentes</option>
                  <option value="aguardando_govbr">Aguardando gov.br</option>
                  <option value="assinado">Assinados</option>
                  <option value="cancelado">Cancelados</option>
                </select>
              )}
            >
              {carregando ? (
                <p className="text-sm text-slate-500">Carregando…</p>
              ) : itens.length === 0 ? (
                <EmptyState
                  title="Nenhum documento"
                  subtitle={sede ? 'Quando um projeto enviar, aparece aqui.' : 'Envie o primeiro PDF acima.'}
                />
              ) : (
                <ul className="space-y-3">
                  {itens.map((item) => (
                    <li key={item.id} className="rounded-2xl border border-slate-200 bg-white px-4 py-3">
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div>
                          <p className="text-sm font-semibold text-slate-900">
                            {[item.titulo, item.projeto].filter(Boolean).join(' · ')}
                          </p>
                          <p className="mt-1 text-xs text-slate-500">
                            {item.nome_arquivo}
                            {item.criado_em ? ` · ${formatarDataHoraBr(item.criado_em)}` : ''}
                            {item.precisa_rubrica ? ' · Com rúbrica' : ''}
                            {item.rubrica_aplicada ? ' · Rúbrica aplicada' : ''}
                          </p>
                          {item.descricao ? (
                            <p className="mt-1 text-xs text-slate-600">{item.descricao}</p>
                          ) : null}
                        </div>
                        <span className={`rounded-full border px-2.5 py-1 text-xs font-semibold ${corStatus(item.status)}`}>
                          {ROTULO_STATUS[item.status] || item.status}
                        </span>
                      </div>
                      <div className="mt-3 flex flex-wrap items-center gap-2">
                        <PremiumButton
                          type="button"
                          onClick={() => {
                            setErro('');
                            setVisualizando(item);
                          }}
                        >
                          Visualizar
                        </PremiumButton>
                        <PremiumButton
                          type="button"
                          variant="secondary"
                          onClick={() => baixarItem(item)}
                        >
                          Baixar
                        </PremiumButton>

                        {item.pode_aplicar_rubrica ? (
                          <PremiumButton
                            type="button"
                            disabled={acaoId === item.id}
                            onClick={async () => {
                              setErro('');
                              setOk('');
                              setAcaoId(item.id);
                              try {
                                await docsAssinaturaAplicarRubrica(item.id, true);
                                setOk('Rúbrica aplicada em todas as folhas. Agora registre o PDF do gov.br.');
                                await carregar();
                              } catch (err) {
                                setErro(detalheErro(err));
                              } finally {
                                setAcaoId('');
                              }
                            }}
                          >
                            {acaoId === item.id ? 'Aplicando…' : 'Aplicar rúbrica'}
                          </PremiumButton>
                        ) : null}

                        {item.pode_registrar_govbr ? (
                          <label className="inline-flex cursor-pointer items-center rounded-xl bg-slate-900 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-800">
                            {acaoId === `govbr-${item.id}` ? 'Enviando…' : 'Enviar PDF gov.br'}
                            <input
                              type="file"
                              accept=".pdf,application/pdf"
                              className="sr-only"
                              disabled={acaoId === `govbr-${item.id}`}
                              onChange={async (event) => {
                                const file = event.target.files?.[0];
                                event.target.value = '';
                                if (!file) return;
                                setErro('');
                                setOk('');
                                setAcaoId(`govbr-${item.id}`);
                                try {
                                  await docsAssinaturaGovbr(item.id, file);
                                  setOk('Assinatura gov.br arquivada.');
                                  await carregar();
                                } catch (err) {
                                  setErro(detalheErro(err));
                                } finally {
                                  setAcaoId('');
                                }
                              }}
                            />
                          </label>
                        ) : null}

                        {item.pode_cancelar ? (
                          <PremiumButton
                            type="button"
                            variant="secondary"
                            disabled={Boolean(acaoId)}
                            onClick={async () => {
                              if (!window.confirm('Cancelar este documento?')) return;
                              setErro('');
                              setOk('');
                              setAcaoId(`cancel-${item.id}`);
                              try {
                                await docsAssinaturaCancelar(item.id);
                                setOk('Documento cancelado.');
                                await carregar();
                              } catch (err) {
                                setErro(detalheErro(err));
                              } finally {
                                setAcaoId('');
                              }
                            }}
                          >
                            Cancelar
                          </PremiumButton>
                        ) : null}
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </SectionCard>
          </div>
        </ScrollArea>
      </MainShell>
      <ModalVisualizarDocumentoAssinatura
        aberto={Boolean(visualizando)}
        documento={visualizando}
        onFechar={() => setVisualizando(null)}
        onAberto={registrarCiencia}
        onBaixar={baixarItem}
        onErro={(mensagem) => setErro(mensagem || 'Não foi possível visualizar.')}
      />
    </AppShell>
  );
}

export default function DocumentosAssinatura() {
  return (
    <ErroLimiteDocs>
      <DocumentosAssinaturaConteudo />
    </ErroLimiteDocs>
  );
}
