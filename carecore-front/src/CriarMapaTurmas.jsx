import { useCallback, useEffect, useMemo, useState } from 'react';
import { Navigate } from 'react-router-dom';
import Sidebar from './Sidebar';
import { AppShell, MainShell, PageHeader, PremiumButton, ScrollArea } from './components/PremiumUI';
import api from './services/api';
import { useAuth } from './context/AuthContext';
import { useConfigOperacional } from './hooks/useConfigOperacional';
import { projetoEhCriarETocar } from './utils/projetoPari';
import { usuarioSomenteLeituraAtividades } from './config/atividadesConfig';
import {
  ordenarAtividadesPorIdentificacao,
  rotuloAtividadeIdentificacao,
} from './utils/atividadesIdentificacao';

const POR_PAGINA = 20;

function textoBusca(valor) {
  return String(valor || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .trim();
}

function Paginacao({ pagina, totalPaginas, indiceInicial, total, rotulo, onAnterior, onProxima }) {
  return (
    <div className="mt-5 flex flex-col gap-3 rounded-2xl border border-slate-100 bg-slate-50 px-4 py-3 text-sm sm:flex-row sm:items-center sm:justify-between">
      <p className="text-xs font-semibold text-slate-500">
        Exibindo {total === 0 ? 0 : indiceInicial + 1} a {Math.min(indiceInicial + POR_PAGINA, total)} de {total} {rotulo}.
      </p>
      <div className="flex items-center justify-between gap-2 sm:justify-end">
        <button
          type="button"
          onClick={onAnterior}
          disabled={pagina <= 1}
          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-600 disabled:cursor-not-allowed disabled:opacity-40"
        >
          Anterior
        </button>
        <span className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-black text-slate-700">
          Página {pagina} de {totalPaginas}
        </span>
        <button
          type="button"
          onClick={onProxima}
          disabled={pagina >= totalPaginas}
          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-600 disabled:cursor-not-allowed disabled:opacity-40"
        >
          Próxima
        </button>
      </div>
    </div>
  );
}

export default function CriarMapaTurmas() {
  const { usuario } = useAuth();
  const { nomeProjeto } = useConfigOperacional();
  const somenteLeitura = usuarioSomenteLeituraAtividades(usuario);
  const [periodo, setPeriodo] = useState('');
  const [periodos, setPeriodos] = useState([]);
  const [turmas, setTurmas] = useState([]);
  const [alunos, setAlunos] = useState([]);
  const [busca, setBusca] = useState('');
  const [pagina, setPagina] = useState(1);
  const [paginaAlunos, setPaginaAlunos] = useState(1);
  const [abertaId, setAbertaId] = useState('');
  const [alunoIncluir, setAlunoIncluir] = useState('');
  const [remanejarAlunoId, setRemanejarAlunoId] = useState('');
  const [destinoId, setDestinoId] = useState('');
  const [carregando, setCarregando] = useState(true);
  const [salvando, setSalvando] = useState(false);
  const [erro, setErro] = useState('');
  const [sucesso, setSucesso] = useState('');

  const carregar = useCallback(async (periodoPedido) => {
    setCarregando(true);
    setErro('');
    try {
      const resp = await api.get('/api/criar/mapa-turmas', {
        params: periodoPedido ? { periodo: periodoPedido } : {},
      });
      setPeriodos(resp.data?.periodos || []);
      setPeriodo(resp.data?.periodo || '');
      setTurmas(resp.data?.turmas || []);
      setAlunos(resp.data?.alunos || []);
    } catch (error) {
      setErro(error.response?.data?.detail || 'Não foi possível carregar o mapa de turmas.');
    } finally {
      setCarregando(false);
    }
  }, []);

  useEffect(() => {
    carregar(periodo);
  }, [carregar, periodo]);

  useEffect(() => {
    setPagina(1);
  }, [busca, periodo]);

  const turmasOrdenadas = useMemo(
    () => ordenarAtividadesPorIdentificacao(turmas, nomeProjeto),
    [turmas, nomeProjeto],
  );

  const turmasFiltradas = useMemo(() => {
    const termo = textoBusca(busca);
    if (!termo) return turmasOrdenadas;
    return turmasOrdenadas.filter((turma) => {
      const rotulo = textoBusca(rotuloAtividadeIdentificacao(turma, nomeProjeto));
      if (rotulo.includes(termo)) return true;
      return (turma.alunos || []).some((aluno) => textoBusca(aluno.nome).includes(termo));
    });
  }, [turmasOrdenadas, busca, nomeProjeto]);

  const totalPaginas = Math.max(1, Math.ceil(turmasFiltradas.length / POR_PAGINA));
  const paginaSegura = Math.min(pagina, totalPaginas);
  const indiceInicial = (paginaSegura - 1) * POR_PAGINA;
  const turmasVisiveis = turmasFiltradas.slice(indiceInicial, indiceInicial + POR_PAGINA);

  const turmaAberta = turmas.find((item) => item.id === abertaId) || null;
  const totalMatriculas = turmasFiltradas.reduce((soma, turma) => soma + (turma.total_alunos || 0), 0);
  const alunosDaTurma = turmaAberta?.alunos || [];
  const totalPaginasAlunos = Math.max(1, Math.ceil(alunosDaTurma.length / POR_PAGINA));
  const paginaAlunosSegura = Math.min(paginaAlunos, totalPaginasAlunos);
  const indiceAlunos = (paginaAlunosSegura - 1) * POR_PAGINA;
  const alunosVisiveis = alunosDaTurma.slice(indiceAlunos, indiceAlunos + POR_PAGINA);

  const jaNaTurma = new Set(alunosDaTurma.map((aluno) => aluno.id));
  const alunosDisponiveis = alunos.filter((aluno) => !jaNaTurma.has(aluno.id));
  const destinos = turmasOrdenadas.filter((turma) => turma.id !== abertaId);

  const fecharJanela = () => {
    setAbertaId('');
    setAlunoIncluir('');
    setRemanejarAlunoId('');
    setDestinoId('');
    setPaginaAlunos(1);
    setSucesso('');
  };

  const abrirTurma = (turmaId) => {
    setAbertaId(turmaId);
    setAlunoIncluir('');
    setRemanejarAlunoId('');
    setDestinoId('');
    setPaginaAlunos(1);
    setSucesso('');
    setErro('');
  };

  const executar = async (acao) => {
    setSalvando(true);
    setErro('');
    setSucesso('');
    try {
      await acao();
      await carregar(periodo);
    } catch (error) {
      setErro(error.response?.data?.detail || 'Não foi possível atualizar a matrícula.');
    } finally {
      setSalvando(false);
    }
  };

  if (nomeProjeto && !projetoEhCriarETocar(nomeProjeto)) {
    return <Navigate to="/dashboard" replace />;
  }

  return (
    <AppShell>
      <Sidebar />
      <MainShell>
        <PageHeader
          title="Mapa de turmas"
          subtitle="Veja cada turma com dia, horário e semestre, os alunos matriculados e remaneje quando precisar."
        />

        <div className="mb-4 grid gap-3 md:grid-cols-2">
          <label className="text-sm font-semibold text-gray-600">
            Semestre
            <select
              value={periodo}
              onChange={(event) => {
                fecharJanela();
                setPeriodo(event.target.value);
              }}
              className="mt-1 w-full rounded-xl border border-gray-200 px-3 py-2 text-sm"
            >
              {periodos.map((item) => (
                <option key={item.valor} value={item.valor}>{item.rotulo}</option>
              ))}
            </select>
          </label>
          <label className="text-sm font-semibold text-gray-600">
            Buscar turma ou aluno
            <input
              value={busca}
              onChange={(event) => setBusca(event.target.value)}
              className="mt-1 w-full rounded-xl border border-gray-200 px-3 py-2 text-sm"
              placeholder="Nome da turma, dia, horário ou aluno"
            />
          </label>
        </div>

        <p className="mb-3 text-sm text-gray-600">
          {turmasFiltradas.length} turma(s) · {totalMatriculas} matrícula(s) neste semestre
        </p>

        {!turmaAberta && erro && <p className="mb-3 text-sm font-semibold text-red-700">{erro}</p>}
        {!turmaAberta && sucesso && <p className="mb-3 text-sm font-semibold text-emerald-700">{sucesso}</p>}

        <ScrollArea className="rounded-2xl border border-gray-100 bg-white shadow-sm">
          {carregando ? (
            <p className="p-6 text-sm text-gray-500">Carregando mapa de turmas...</p>
          ) : turmasFiltradas.length === 0 ? (
            <p className="p-6 text-sm text-gray-500">Nenhuma turma encontrada neste semestre.</p>
          ) : (
            <div className="p-4">
              <div className="divide-y divide-gray-100">
                {turmasVisiveis.map((turma) => (
                  <div key={turma.id} className="flex flex-col gap-3 py-4 md:flex-row md:items-center md:justify-between">
                    <div>
                      <p className="text-base font-bold text-gray-900">
                        {rotuloAtividadeIdentificacao(turma, nomeProjeto)}
                      </p>
                      <p className="mt-1 text-sm text-gray-600">{turma.total_alunos || 0} aluno(s)</p>
                    </div>
                    <PremiumButton type="button" variant="secondary" onClick={() => abrirTurma(turma.id)}>
                      Abrir
                    </PremiumButton>
                  </div>
                ))}
              </div>
              <Paginacao
                pagina={paginaSegura}
                totalPaginas={totalPaginas}
                indiceInicial={indiceInicial}
                total={turmasFiltradas.length}
                rotulo={turmasFiltradas.length === 1 ? 'turma' : 'turmas'}
                onAnterior={() => setPagina((atual) => Math.max(1, atual - 1))}
                onProxima={() => setPagina((atual) => Math.min(totalPaginas, atual + 1))}
              />
            </div>
          )}
        </ScrollArea>

        {turmaAberta && (
          <div className="carecore-modal-overlay fixed inset-0 z-[70] flex items-center justify-center bg-gray-900/70 p-4 backdrop-blur-sm">
            <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl bg-white p-6 shadow-2xl">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h2 className="text-xl font-bold text-gray-900">
                    {rotuloAtividadeIdentificacao(turmaAberta, nomeProjeto)}
                  </h2>
                  <p className="mt-1 text-sm text-gray-600">{turmaAberta.total_alunos || 0} aluno(s)</p>
                </div>
                <PremiumButton type="button" variant="secondary" onClick={fecharJanela}>
                  Fechar
                </PremiumButton>
              </div>

              {erro && <p className="mt-3 text-sm font-semibold text-red-700">{erro}</p>}
              {sucesso && <p className="mt-3 text-sm font-semibold text-emerald-700">{sucesso}</p>}

              <div className="mt-4 space-y-3">
                {alunosDaTurma.length === 0 ? (
                  <p className="text-sm text-gray-500">Nenhum aluno matriculado nesta turma.</p>
                ) : (
                  <>
                    <ul className="space-y-2">
                      {alunosVisiveis.map((aluno) => (
                        <li key={aluno.id} className="flex flex-col gap-2 rounded-xl border border-gray-100 px-3 py-2 md:flex-row md:items-center md:justify-between">
                          <span className="text-sm font-semibold text-gray-800">{aluno.nome}</span>
                          {!somenteLeitura && (
                            <span className="flex flex-wrap gap-2">
                              <PremiumButton
                                type="button"
                                variant="secondary"
                                disabled={salvando}
                                onClick={() => {
                                  setRemanejarAlunoId(aluno.id);
                                  setDestinoId('');
                                }}
                              >
                                Remanejar
                              </PremiumButton>
                              <PremiumButton
                                type="button"
                                variant="secondary"
                                disabled={salvando}
                                onClick={() => executar(async () => {
                                  await api.post('/api/criar/mapa-turmas/retirar', {
                                    atividade_id: turmaAberta.id,
                                    convivente_id: aluno.id,
                                  });
                                  setSucesso('Aluno retirado da turma. As presenças anteriores permanecem.');
                                })}
                              >
                                Retirar
                              </PremiumButton>
                            </span>
                          )}
                        </li>
                      ))}
                    </ul>
                    <Paginacao
                      pagina={paginaAlunosSegura}
                      totalPaginas={totalPaginasAlunos}
                      indiceInicial={indiceAlunos}
                      total={alunosDaTurma.length}
                      rotulo={alunosDaTurma.length === 1 ? 'aluno' : 'alunos'}
                      onAnterior={() => setPaginaAlunos((atual) => Math.max(1, atual - 1))}
                      onProxima={() => setPaginaAlunos((atual) => Math.min(totalPaginasAlunos, atual + 1))}
                    />
                  </>
                )}

                {!somenteLeitura && remanejarAlunoId && (
                  <div className="rounded-xl border border-brand/10 bg-brand/5 p-3">
                    <p className="text-sm font-semibold text-gray-700">Remanejar para outra turma deste semestre</p>
                    <div className="mt-2 flex flex-col gap-2 md:flex-row">
                      <select
                        value={destinoId}
                        onChange={(event) => setDestinoId(event.target.value)}
                        className="w-full rounded-xl border border-gray-200 px-3 py-2 text-sm"
                      >
                        <option value="">Selecione a turma de destino</option>
                        {destinos.map((item) => (
                          <option key={item.id} value={item.id}>
                            {rotuloAtividadeIdentificacao(item, nomeProjeto)}
                          </option>
                        ))}
                      </select>
                      <PremiumButton
                        type="button"
                        disabled={salvando || !destinoId}
                        onClick={() => executar(async () => {
                          await api.post('/api/criar/mapa-turmas/remanejar', {
                            convivente_id: remanejarAlunoId,
                            origem_id: turmaAberta.id,
                            destino_id: destinoId,
                          });
                          setRemanejarAlunoId('');
                          setDestinoId('');
                          setSucesso('Aluno remanejado. As presenças ficam na turma de origem.');
                        })}
                      >
                        Confirmar remanejamento
                      </PremiumButton>
                    </div>
                  </div>
                )}

                {!somenteLeitura && (
                  <div className="flex flex-col gap-2 md:flex-row">
                    <select
                      value={alunoIncluir}
                      onChange={(event) => setAlunoIncluir(event.target.value)}
                      className="w-full rounded-xl border border-gray-200 px-3 py-2 text-sm"
                    >
                      <option value="">Incluir aluno nesta turma</option>
                      {alunosDisponiveis.map((aluno) => (
                        <option key={aluno.id} value={aluno.id}>{aluno.nome}</option>
                      ))}
                    </select>
                    <PremiumButton
                      type="button"
                      disabled={salvando || !alunoIncluir}
                      onClick={() => executar(async () => {
                        await api.post('/api/criar/mapa-turmas/incluir', {
                          atividade_id: turmaAberta.id,
                          convivente_id: alunoIncluir,
                        });
                        setAlunoIncluir('');
                        setSucesso('Aluno incluído na turma.');
                      })}
                    >
                      Incluir
                    </PremiumButton>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </MainShell>
    </AppShell>
  );
}
