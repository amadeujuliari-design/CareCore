import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, Navigate, useSearchParams } from 'react-router-dom';
import Sidebar from './Sidebar';
import { AppShell, MainShell, PageHeader, ScrollArea } from './components/PremiumUI';
import api from './services/api';
import { useConfigOperacional } from './hooks/useConfigOperacional';
import { projetoEhCriarETocar } from './utils/projetoPari';
import {
  imprimirContratoContribuicaoCriar,
  imprimirTermoLgpdImagemCriar,
} from './utils/criarMatriculaPrint';
import { buscarIdentidadeRelatorios } from './utils/relatorioIdentidadePrint';

function textoBusca(valor) {
  return String(valor || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .trim();
}

function ItemChecklist({ ok, titulo, detalhe, acao }) {
  return (
    <div className={`rounded-2xl border px-4 py-3 ${ok ? 'border-emerald-200 bg-emerald-50/50' : 'border-amber-200 bg-amber-50/40'}`}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-sm font-bold text-slate-800">
            <span className={`mr-2 inline-block rounded-full px-2 py-0.5 text-[10px] font-black uppercase ${ok ? 'bg-emerald-600 text-white' : 'bg-amber-500 text-white'}`}>
              {ok ? 'Ok' : 'Pendente'}
            </span>
            {titulo}
          </p>
          {detalhe ? <p className="mt-1 text-xs text-slate-600">{detalhe}</p> : null}
        </div>
        {acao}
      </div>
    </div>
  );
}

export default function CriarMatricula() {
  const { nomeProjeto, config } = useConfigOperacional();
  const [searchParams, setSearchParams] = useSearchParams();
  const alunoParam = searchParams.get('aluno') || '';

  const [alunos, setAlunos] = useState([]);
  const [busca, setBusca] = useState('');
  const [alunoId, setAlunoId] = useState(alunoParam);
  const [aluno, setAluno] = useState(null);
  const [resumo, setResumo] = useState(null);
  const [identidade, setIdentidade] = useState(null);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState('');

  useEffect(() => {
    buscarIdentidadeRelatorios().then(setIdentidade);
  }, []);

  useEffect(() => {
    if (alunoParam && alunoParam !== alunoId) setAlunoId(alunoParam);
  }, [alunoParam, alunoId]);

  const carregarAlunos = useCallback(async () => {
    setCarregando(true);
    setErro('');
    try {
      const resp = await api.get('/api/conviventes', { params: { limite: 500, offset: 0, status: 'Ativo' } });
      const lista = Array.isArray(resp.data) ? resp.data : (resp.data?.items || []);
      setAlunos(lista);
    } catch (error) {
      setErro(error.response?.data?.detail || 'Não foi possível carregar os alunos.');
      setAlunos([]);
    } finally {
      setCarregando(false);
    }
  }, []);

  useEffect(() => {
    if (!projetoEhCriarETocar(nomeProjeto)) return undefined;
    carregarAlunos();
    return undefined;
  }, [nomeProjeto, carregarAlunos]);

  useEffect(() => {
    if (!alunoId) {
      setAluno(null);
      setResumo(null);
      return undefined;
    }
    let ativo = true;
    (async () => {
      setErro('');
      try {
        const [ficha, res] = await Promise.all([
          api.get(`/api/conviventes/${alunoId}`),
          api.get(`/api/criar/alunos/${alunoId}/resumo`),
        ]);
        if (!ativo) return;
        setAluno(ficha.data);
        setResumo(res.data);
      } catch (error) {
        if (!ativo) return;
        setErro(error.response?.data?.detail || 'Não foi possível carregar a matrícula deste aluno.');
        setAluno(null);
        setResumo(null);
      }
    })();
    return () => { ativo = false; };
  }, [alunoId]);

  const filtrados = useMemo(() => {
    const termo = textoBusca(busca);
    if (!termo) return alunos.slice(0, 40);
    return alunos
      .filter((item) => textoBusca(`${item.nome_completo} ${item.nome_social || ''}`).includes(termo))
      .slice(0, 40);
  }, [alunos, busca]);

  if (!projetoEhCriarETocar(nomeProjeto)) {
    return <Navigate to="/dashboard" replace />;
  }

  const contribuinte = (resumo?.contribuintes || [])[0] || null;
  const turmas = resumo?.turmas || [];
  // Período/escola são complementares (alunos antigos não tinham); não bloqueiam impressão.
  const fichaOk = Boolean(
    aluno?.periodo_projeto
    && (aluno?.escola_matriculado === false || (aluno?.escola_matriculado && aluno?.escola_nome))
  );
  const turmasOk = turmas.length > 0;
  const contribuinteOk = Boolean(contribuinte);
  const docsProntos = Boolean(aluno);

  function selecionarAluno(id) {
    setAlunoId(id);
    setSearchParams(id ? { aluno: id } : {});
  }

  function imprimirContrato() {
    if (!aluno || !contribuinte) return;
    void imprimirContratoContribuicaoCriar({
      aluno,
      contribuinte,
      identidade,
    });
  }

  function imprimirLgpd() {
    if (!aluno) return;
    void imprimirTermoLgpdImagemCriar({
      aluno,
      responsavelNome: contribuinte?.nome || '',
      responsavelCpf: contribuinte?.cpf || '',
      configOperacional: config,
      identidade,
    });
  }

  return (
    <AppShell>
      <Sidebar />
      <MainShell>
        <PageHeader
          title="Matrícula Criar & Tocar"
          subtitle="Checklist prático: ficha do aluno → turmas → contribuição → impressão do contrato e do termo LGPD."
        />
        <ScrollArea>
          <div className="mx-auto max-w-5xl space-y-5 p-4 pb-10 sm:p-6">
            {erro ? (
              <p className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{erro}</p>
            ) : null}

            <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <h2 className="text-sm font-bold text-slate-800">1. Escolher aluno</h2>
              <p className="mt-1 text-xs text-slate-500">
                Use os cadastros que já existem. Para preencher a ficha papel (escola, saúde, período), abra o aluno.
              </p>
              <div className="mt-3 flex flex-wrap gap-2">
                <input
                  className="min-w-[220px] flex-1 rounded-xl border border-slate-200 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-brand"
                  placeholder="Buscar por nome…"
                  value={busca}
                  onChange={(e) => setBusca(e.target.value)}
                />
                <Link
                  to="/conviventes"
                  className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-700 hover:bg-slate-50"
                >
                  Novo / lista de alunos
                </Link>
              </div>
              <div className="mt-3 max-h-56 overflow-auto rounded-xl border border-slate-100">
                {carregando ? (
                  <p className="p-3 text-sm text-slate-500">Carregando…</p>
                ) : filtrados.length === 0 ? (
                  <p className="p-3 text-sm text-slate-500">Nenhum aluno encontrado.</p>
                ) : (
                  <ul className="divide-y divide-slate-100">
                    {filtrados.map((item) => {
                      const ativo = item.id === alunoId;
                      return (
                        <li key={item.id}>
                          <button
                            type="button"
                            onClick={() => selecionarAluno(item.id)}
                            className={`flex w-full items-center justify-between gap-3 px-3 py-2.5 text-left text-sm hover:bg-slate-50 ${ativo ? 'bg-orange-50 font-bold text-slate-900' : 'text-slate-700'}`}
                          >
                            <span>{item.nome_social || item.nome_completo}</span>
                            {ativo ? <span className="text-[10px] uppercase text-brand">Selecionado</span> : null}
                          </button>
                        </li>
                      );
                    })}
                  </ul>
                )}
              </div>
            </section>

            {alunoId && aluno ? (
              <>
                <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <h2 className="text-sm font-bold text-slate-800">
                        2. Checklist — {aluno.nome_social || aluno.nome_completo}
                      </h2>
                      <p className="mt-1 text-xs text-slate-500">
                        Mesmo fluxo do papel: dados do aluno, turmas, contribuição e assinaturas impressas.
                      </p>
                    </div>
                    <Link
                      to={`/conviventes?abrir=${encodeURIComponent(alunoId)}`}
                      className="rounded-xl bg-slate-900 px-3 py-2 text-xs font-bold text-white hover:bg-slate-800"
                    >
                      Abrir ficha do aluno
                    </Link>
                  </div>

                  <div className="mt-4 space-y-3">
                    <ItemChecklist
                      ok={docsProntos}
                      titulo="Documentos para assinatura"
                      detalhe={
                        contribuinteOk
                          ? 'Contrato e termo LGPD / imagem e voz usam o aluno e o contribuinte vinculados. Período e escola não são exigidos para imprimir.'
                          : 'O termo LGPD já imprime com o aluno. Para o contrato com valor e responsável, vincule um contribuinte.'
                      }
                      acao={(
                        <div className="flex flex-wrap gap-2">
                          <button
                            type="button"
                            disabled={!contribuinteOk}
                            onClick={imprimirContrato}
                            className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
                          >
                            Contrato
                          </button>
                          <button
                            type="button"
                            onClick={imprimirLgpd}
                            className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-700 hover:bg-slate-50"
                          >
                            Termo LGPD
                          </button>
                        </div>
                      )}
                    />
                    <ItemChecklist
                      ok={turmasOk}
                      titulo="Turmas (instrumento / teoria / coral)"
                      detalhe={
                        turmasOk
                          ? turmas.map((t) => t.linha).join(' · ')
                          : 'Vincule o aluno no Mapa de turmas, como já é feito hoje (não bloqueia impressão).'
                      }
                      acao={(
                        <Link
                          to="/turmas"
                          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-700 hover:bg-slate-50"
                        >
                          Mapa de turmas
                        </Link>
                      )}
                    />
                    <ItemChecklist
                      ok={contribuinteOk}
                      titulo="Contribuinte / responsável financeiro"
                      detalhe={
                        contribuinteOk
                          ? `${contribuinte.nome} · ${contribuinte.papel}${contribuinte.email ? ` · ${contribuinte.email}` : ''}`
                          : 'Cadastre o contribuinte e vincule este aluno (valor padrão R$ 55). Necessário só para o contrato.'
                      }
                      acao={(
                        <Link
                          to="/conviventes/contribuintes"
                          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-700 hover:bg-slate-50"
                        >
                          Contribuintes
                        </Link>
                      )}
                    />
                    <ItemChecklist
                      ok={fichaOk}
                      titulo="Dados complementares (período + escola)"
                      detalhe={
                        fichaOk
                          ? `Período no projeto: ${aluno.periodo_projeto || '—'}. Escola: ${aluno.escola_matriculado ? (aluno.escola_nome || 'informada') : 'não matriculado'}.`
                          : 'Opcional para alunos antigos. Pode completar depois na ficha — não impede contrato nem termo LGPD.'
                      }
                      acao={(
                        <Link
                          to={`/conviventes?abrir=${encodeURIComponent(alunoId)}`}
                          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-700 hover:bg-slate-50"
                        >
                          Completar ficha
                        </Link>
                      )}
                    />
                  </div>
                </section>

                <section className="rounded-2xl border border-orange-100 bg-orange-50/40 p-4 text-sm text-slate-700">
                  <p className="font-bold text-slate-800">Como usa no dia a dia</p>
                  <ol className="mt-2 list-decimal space-y-1 pl-5 text-xs">
                    <li>Escolha o aluno já cadastrado (ou cadastre um novo).</li>
                    <li>Imprima o termo LGPD; com contribuinte vinculado, imprima também o contrato.</li>
                    <li>Turmas e dados de período/escola podem ser completados depois — não bloqueiam as impressões.</li>
                  </ol>
                </section>
              </>
            ) : null}
          </div>
        </ScrollArea>
      </MainShell>
    </AppShell>
  );
}
