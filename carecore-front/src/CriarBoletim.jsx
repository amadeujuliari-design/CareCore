import { useCallback, useEffect, useMemo, useState } from 'react';
import { Navigate } from 'react-router-dom';
import Sidebar from './Sidebar';
import {
  AppShell,
  MainShell,
  PageHeader,
  PremiumButton,
  ReportActionButton,
  ScrollArea,
} from './components/PremiumUI';
import api from './services/api';
import { useAuth } from './context/AuthContext';
import { useConfigOperacional } from './hooks/useConfigOperacional';
import { projetoEhCriarETocar } from './utils/projetoPari';
import { usuarioSomenteLeituraAtividades } from './config/atividadesConfig';
import {
  ordenarAtividadesPorIdentificacao,
  rotuloAtividadeIdentificacao,
} from './utils/atividadesIdentificacao';
import { exportarRelatorioXlsx } from './utils/exportarRelatorioXlsx';
import { imprimirRelatorio } from './utils/imprimirRelatorio';
import {
  buscarIdentidadeRelatorios,
  obterLogoRelatorioDataUrl,
} from './utils/relatorioIdentidadePrint';

const ABAS = [
  { id: 'periodos', rotulo: 'Períodos' },
  { id: 'lancar', rotulo: 'Lançar' },
  { id: 'relatorio', rotulo: 'Relatório' },
];

const MODOS = [
  { id: 'mensal', rotulo: 'Mensal' },
  { id: 'bimestral', rotulo: 'Bimestral' },
  { id: 'trimestral', rotulo: 'Trimestral' },
  { id: 'semestral', rotulo: 'Semestral' },
];

const COMPONENTES_ROTULO = {
  instrumento: 'Instrumento',
  teoria: 'Teoria',
  coral: 'Coral',
  orquestra: 'Orquestra',
};

const COMPONENTES_LISTA = Object.keys(COMPONENTES_ROTULO);
const POR_PAGINA = 20;

function anoOperacionalAtual() {
  return new Date().toLocaleString('en-US', { timeZone: 'America/Sao_Paulo', year: 'numeric' });
}

function formatarNota(valor) {
  if (valor === null || valor === undefined || valor === '') return '—';
  const num = Number(valor);
  if (Number.isNaN(num)) return '—';
  return Number.isInteger(num) ? String(num) : num.toFixed(1).replace('.', ',');
}

function classeNota(valor) {
  if (valor === null || valor === undefined || valor === '') return 'text-slate-400';
  return Number(valor) >= 7 ? 'text-emerald-700 font-bold' : 'text-rose-700 font-bold';
}

export default function CriarBoletim() {
  const { usuario } = useAuth();
  const { nomeProjeto } = useConfigOperacional();
  const somenteLeitura = usuarioSomenteLeituraAtividades(usuario);

  const [aba, setAba] = useState('lancar');
  const [ano, setAno] = useState(Number(anoOperacionalAtual()) || 2026);
  const [modo, setModo] = useState('bimestral');
  const [periodos, setPeriodos] = useState([]);
  const [periodo, setPeriodo] = useState('');
  const [semestresTurma, setSemestresTurma] = useState([]);
  const [semestreTurma, setSemestreTurma] = useState('');
  const [turmas, setTurmas] = useState([]);
  const [turmaId, setTurmaId] = useState('');
  const [turmaRelatorioId, setTurmaRelatorioId] = useState('');
  const [buscaRelatorio, setBuscaRelatorio] = useState('');
  const [lancamento, setLancamento] = useState(null);
  const [notasDraft, setNotasDraft] = useState({});
  const [relatorio, setRelatorio] = useState(null);
  const [carregando, setCarregando] = useState(true);
  const [salvando, setSalvando] = useState(false);
  const [erro, setErro] = useState('');
  const [sucesso, setSucesso] = useState('');
  const [paginaRelatorio, setPaginaRelatorio] = useState(1);
  const [identidadeRelatorio, setIdentidadeRelatorio] = useState(null);
  const [imprimindo, setImprimindo] = useState(false);

  useEffect(() => {
    buscarIdentidadeRelatorios().then(setIdentidadeRelatorio);
  }, []);

  const carregarPeriodos = useCallback(async (anoPedido = ano) => {
    const resp = await api.get('/api/criar/boletim/periodos', {
      params: anoPedido ? { ano: anoPedido } : {},
    });
    const lista = resp.data?.periodos || [];
    setPeriodos(lista);
    return lista;
  }, [ano]);

  const carregarTurmas = useCallback(async (semestrePedido = '') => {
    const resp = await api.get('/api/criar/boletim/turmas', {
      params: semestrePedido ? { periodo: semestrePedido } : {},
    });
    const lista = resp.data?.items || [];
    setSemestresTurma(resp.data?.periodos || []);
    const semestreResp = resp.data?.periodo || '';
    setSemestreTurma((atual) => (semestrePedido || atual || semestreResp));
    setTurmas(lista);
    setTurmaId((atual) => (atual && lista.some((item) => item.id === atual) ? atual : ''));
    setTurmaRelatorioId((atual) => (atual && lista.some((item) => item.id === atual) ? atual : ''));
    return lista;
  }, []);

  const carregarBase = useCallback(async () => {
    setCarregando(true);
    setErro('');
    try {
      const lista = await carregarPeriodos(ano);
      await carregarTurmas();
      setPeriodo((atual) => {
        if (atual && lista.some((item) => item.codigo === atual)) return atual;
        return lista.length ? lista[lista.length - 1].codigo : '';
      });
    } catch (error) {
      setErro(error.response?.data?.detail || 'Não foi possível carregar o boletim.');
    } finally {
      setCarregando(false);
    }
  }, [ano, carregarPeriodos, carregarTurmas]);

  useEffect(() => {
    carregarBase();
  }, [carregarBase]);

  useEffect(() => {
    if (!semestreTurma) return;
    carregarTurmas(semestreTurma).catch((error) => {
      setErro(error.response?.data?.detail || 'Não foi possível carregar as turmas.');
    });
  }, [semestreTurma, carregarTurmas]);

  const carregarLancamento = useCallback(async () => {
    if (!periodo || !turmaId) {
      setLancamento(null);
      setNotasDraft({});
      return;
    }
    setErro('');
    try {
      const resp = await api.get('/api/criar/boletim/lancamento', {
        params: { periodo, atividade_id: turmaId },
      });
      setLancamento(resp.data || null);
      const draft = {};
      (resp.data?.items || []).forEach((item) => {
        draft[item.id] = item.nota === null || item.nota === undefined ? '' : String(item.nota);
      });
      setNotasDraft(draft);
    } catch (error) {
      setLancamento(null);
      setNotasDraft({});
      setErro(error.response?.data?.detail || 'Não foi possível carregar o lançamento.');
    }
  }, [periodo, turmaId]);

  useEffect(() => {
    if (aba === 'lancar') carregarLancamento();
  }, [aba, carregarLancamento]);

  const carregarRelatorio = useCallback(async () => {
    setErro('');
    try {
      const resp = await api.get('/api/criar/boletim', {
        params: {
          ...(periodo ? { periodo } : {}),
          ...(ano ? { ano } : {}),
          ...(turmaRelatorioId ? { atividade_id: turmaRelatorioId } : {}),
          ...(buscaRelatorio.trim() ? { busca: buscaRelatorio.trim() } : {}),
        },
      });
      setRelatorio(resp.data || null);
      setPaginaRelatorio(1);
      if (resp.data?.periodo && !periodo) setPeriodo(resp.data.periodo);
    } catch (error) {
      setRelatorio(null);
      setErro(error.response?.data?.detail || 'Não foi possível carregar o relatório.');
    }
  }, [ano, periodo, turmaRelatorioId, buscaRelatorio]);

  useEffect(() => {
    if (aba === 'relatorio') carregarRelatorio();
  }, [aba, carregarRelatorio]);

  const turmasOrdenadas = useMemo(
    () => ordenarAtividadesPorIdentificacao(turmas, nomeProjeto),
    [turmas, nomeProjeto],
  );

  const periodoAtualMeta = useMemo(
    () => periodos.find((item) => item.codigo === periodo) || null,
    [periodos, periodo],
  );

  const turmaAtual = useMemo(
    () => turmasOrdenadas.find((item) => item.id === turmaId) || null,
    [turmasOrdenadas, turmaId],
  );

  async function gerarPeriodos() {
    setSalvando(true);
    setErro('');
    setSucesso('');
    try {
      const resp = await api.post('/api/criar/boletim/periodos', { ano: Number(ano), modo });
      const lista = resp.data?.periodos || [];
      setPeriodos(lista);
      if (lista.length) setPeriodo(lista[lista.length - 1].codigo);
      setSucesso(`Períodos ${MODOS.find((item) => item.id === modo)?.rotulo || modo} de ${ano} prontos.`);
    } catch (error) {
      setErro(error.response?.data?.detail || 'Não foi possível gerar os períodos.');
    } finally {
      setSalvando(false);
    }
  }

  async function salvarLancamento() {
    if (!periodo || !turmaId || !lancamento) return;
    setSalvando(true);
    setErro('');
    setSucesso('');
    try {
      const itens = (lancamento.items || []).map((item) => {
        const bruto = notasDraft[item.id];
        if (bruto === '' || bruto === undefined || bruto === null) {
          return { convivente_id: item.id, nota: null };
        }
        const num = Number(String(bruto).replace(',', '.'));
        if (Number.isNaN(num)) {
          throw new Error(`Nota inválida para ${item.nome}.`);
        }
        return { convivente_id: item.id, nota: num };
      });
      await api.put('/api/criar/boletim/lote', {
        periodo,
        atividade_id: turmaId,
        itens,
      });
      setSucesso('Notas salvas.');
      await carregarLancamento();
    } catch (error) {
      setErro(error.message || error.response?.data?.detail || 'Não foi possível salvar as notas.');
    } finally {
      setSalvando(false);
    }
  }

  if (nomeProjeto && !projetoEhCriarETocar(nomeProjeto)) {
    return <Navigate to="/dashboard" replace />;
  }

  const itensPeriodo = relatorio?.items || [];
  const periodoRelatorioRotulo = periodoAtualMeta?.rotulo || periodo || `Ano ${ano}`;
  const turmaRelatorioAtual = turmasOrdenadas.find((item) => item.id === turmaRelatorioId) || null;
  const filtrosRelatorio = {
    Ano: String(ano),
    Período: periodoRelatorioRotulo,
    Semestre: semestresTurma.find((item) => item.valor === semestreTurma)?.rotulo || semestreTurma || '—',
    Turma: turmaRelatorioAtual
      ? rotuloAtividadeIdentificacao(turmaRelatorioAtual, nomeProjeto)
      : (relatorio?.filtro_turma?.rotulo || 'Todas'),
    Busca: buscaRelatorio.trim() || '—',
  };
  const dadosRelatorio = itensPeriodo.map((item) => {
    const linha = { Aluno: item.nome };
    COMPONENTES_LISTA.forEach((chave) => {
      linha[COMPONENTES_ROTULO[chave]] = formatarNota(item.por_componente?.[chave]);
    });
    return linha;
  });
  const colunasRelatorio = ['Aluno', ...COMPONENTES_LISTA.map((chave) => COMPONENTES_ROTULO[chave])];
  const totalPaginasRelatorio = Math.max(1, Math.ceil(itensPeriodo.length / POR_PAGINA));
  const paginaRelatorioSegura = Math.min(paginaRelatorio, totalPaginasRelatorio);
  const indiceRelatorio = (paginaRelatorioSegura - 1) * POR_PAGINA;
  const itensRelatorioVisiveis = itensPeriodo.slice(indiceRelatorio, indiceRelatorio + POR_PAGINA);

  const exportar = async () => {
    if (!itensPeriodo.length) return;
    await exportarRelatorioXlsx({
      nomeArquivo: `boletim_${ano}_${periodo || 'ano'}`,
      titulo: 'Boletim escolar',
      filtros: filtrosRelatorio,
      colunas: colunasRelatorio,
      dados: dadosRelatorio,
    });
  };

  const imprimir = async () => {
    if (!itensPeriodo.length) return;
    setImprimindo(true);
    try {
      const logoRelatorioDataUrl = await obterLogoRelatorioDataUrl(identidadeRelatorio);
      imprimirRelatorio({
        titulo: 'Boletim escolar',
        subtitulo: Object.entries(filtrosRelatorio).map(([chave, valor]) => `${chave}: ${valor}`).join(' · '),
        colunas: colunasRelatorio,
        perfisColunas: {
          Aluno: { largura: '36%', wrap: true },
          Instrumento: { largura: '16%', nowrap: true },
          Teoria: { largura: '16%', nowrap: true },
          Coral: { largura: '16%', nowrap: true },
          Orquestra: { largura: '16%', nowrap: true },
        },
        dados: dadosRelatorio,
        identidade: {
          ...(identidadeRelatorio || {}),
          logo_src: logoRelatorioDataUrl || undefined,
        },
        orientacao: 'landscape',
      });
    } finally {
      setImprimindo(false);
    }
  };

  return (
    <AppShell>
      <Sidebar />
      <MainShell>
        <PageHeader
          title="Boletim"
          subtitle="Períodos configuráveis, lançamento por turma e relatório em grade (instrumento, teoria, coral e orquestra)."
          actions={aba === 'relatorio' ? (
            <>
              <ReportActionButton action="export" onClick={exportar} disabled={!itensPeriodo.length}>
                Exportar
              </ReportActionButton>
              <ReportActionButton action="print" onClick={imprimir} disabled={!itensPeriodo.length || imprimindo}>
                {imprimindo ? 'Preparando...' : 'Imprimir'}
              </ReportActionButton>
            </>
          ) : null}
        />

        <ScrollArea>
          <div className="mx-auto w-full max-w-7xl px-1 pb-8">
        <div className="mb-4 flex flex-wrap gap-2">
          {ABAS.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => setAba(item.id)}
              className={`rounded-xl px-4 py-2 text-sm font-bold transition ${
                aba === item.id
                  ? 'bg-slate-900 text-white'
                  : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
              }`}
            >
              {item.rotulo}
            </button>
          ))}
        </div>

        {(erro || sucesso) && (
          <div className="mb-4">
            {erro && <p className="text-sm font-semibold text-red-700">{erro}</p>}
            {sucesso && <p className="text-sm font-semibold text-emerald-700">{sucesso}</p>}
          </div>
        )}

        {carregando ? (
          <p className="text-sm text-slate-500">Carregando…</p>
        ) : (
          <>
            {aba === 'periodos' && (
              <section className="rounded-2xl border bg-white p-4 shadow-sm">
                <h2 className="mb-3 text-sm font-black uppercase tracking-wide text-slate-500">Configurar períodos</h2>
                <div className="flex flex-wrap items-end gap-3">
                  <label className="text-sm">
                    <span className="mb-1 block text-xs font-bold uppercase text-slate-500">Ano</span>
                    <input
                      type="number"
                      min={2000}
                      max={2100}
                      className="w-28 rounded-xl border px-3 py-2"
                      value={ano}
                      onChange={(e) => setAno(Number(e.target.value) || ano)}
                      disabled={somenteLeitura}
                    />
                  </label>
                  <label className="text-sm">
                    <span className="mb-1 block text-xs font-bold uppercase text-slate-500">Modo</span>
                    <select
                      className="rounded-xl border px-3 py-2"
                      value={modo}
                      onChange={(e) => setModo(e.target.value)}
                      disabled={somenteLeitura}
                    >
                      {MODOS.map((item) => (
                        <option key={item.id} value={item.id}>{item.rotulo}</option>
                      ))}
                    </select>
                  </label>
                  {!somenteLeitura && (
                    <PremiumButton type="button" onClick={gerarPeriodos} disabled={salvando}>
                      {salvando ? 'Gerando…' : 'Gerar períodos'}
                    </PremiumButton>
                  )}
                </div>
                <div className="mt-4 overflow-x-auto rounded-xl border">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="text-left text-xs uppercase text-slate-500">
                        <th className="px-3 py-2">Código</th>
                        <th className="px-3 py-2">Rótulo</th>
                        <th className="px-3 py-2">Modo</th>
                      </tr>
                    </thead>
                    <tbody>
                      {periodos.length === 0 ? (
                        <tr>
                          <td className="px-3 py-4 text-slate-500" colSpan={3}>
                            Nenhum período neste ano. Gere mensal, bimestral, trimestral ou semestral.
                          </td>
                        </tr>
                      ) : (
                        periodos.map((item) => (
                          <tr key={item.codigo} className="border-t">
                            <td className="px-3 py-2 font-mono text-xs">{item.codigo}</td>
                            <td className="px-3 py-2 font-semibold">{item.rotulo}</td>
                            <td className="px-3 py-2 capitalize">{item.modo}</td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </section>
            )}

            {aba === 'lancar' && (
              <section className="rounded-2xl border bg-white p-4 shadow-sm">
                <div className="mb-4 flex flex-wrap items-end gap-3">
                  <label className="text-sm">
                    <span className="mb-1 block text-xs font-bold uppercase text-slate-500">Ano</span>
                    <input
                      type="number"
                      min={2000}
                      max={2100}
                      className="w-28 rounded-xl border px-3 py-2"
                      value={ano}
                      onChange={(e) => setAno(Number(e.target.value) || ano)}
                    />
                  </label>
                  <label className="text-sm min-w-[12rem]">
                    <span className="mb-1 block text-xs font-bold uppercase text-slate-500">Período (nota)</span>
                    <select
                      className="w-full rounded-xl border px-3 py-2"
                      value={periodo}
                      onChange={(e) => setPeriodo(e.target.value)}
                    >
                      <option value="">Selecione</option>
                      {periodos.map((item) => (
                        <option key={item.codigo} value={item.codigo}>{item.rotulo || item.codigo}</option>
                      ))}
                    </select>
                  </label>
                  <label className="text-sm min-w-[12rem]">
                    <span className="mb-1 block text-xs font-bold uppercase text-slate-500">Semestre da turma</span>
                    <select
                      className="w-full rounded-xl border px-3 py-2"
                      value={semestreTurma}
                      onChange={(e) => setSemestreTurma(e.target.value)}
                    >
                      {semestresTurma.map((item) => (
                        <option key={item.valor} value={item.valor}>{item.rotulo || item.valor}</option>
                      ))}
                    </select>
                  </label>
                  <label className="text-sm min-w-[18rem] flex-1">
                    <span className="mb-1 block text-xs font-bold uppercase text-slate-500">Turma</span>
                    <select
                      className="w-full rounded-xl border px-3 py-2"
                      value={turmaId}
                      onChange={(e) => setTurmaId(e.target.value)}
                    >
                      <option value="">Selecione</option>
                      {turmasOrdenadas.map((item) => (
                        <option key={item.id} value={item.id}>
                          {rotuloAtividadeIdentificacao(item, nomeProjeto)}
                          {' · '}
                          {COMPONENTES_ROTULO[item.componente] || item.componente}
                        </option>
                      ))}
                    </select>
                  </label>
                  {!somenteLeitura && (
                    <PremiumButton type="button" onClick={salvarLancamento} disabled={salvando || !lancamento}>
                      {salvando ? 'Salvando…' : 'Salvar notas'}
                    </PremiumButton>
                  )}
                </div>

                {periodoAtualMeta && turmaAtual && (
                  <p className="mb-3 text-xs font-semibold text-slate-500">
                    Lançando {COMPONENTES_ROTULO[turmaAtual.componente] || turmaAtual.componente}
                    {' · '}
                    {rotuloAtividadeIdentificacao(turmaAtual, nomeProjeto)}
                    {' · '}
                    {periodoAtualMeta.rotulo || periodoAtualMeta.codigo}
                  </p>
                )}

                <div className="overflow-x-auto rounded-xl border">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="text-left text-xs uppercase text-slate-500">
                        <th className="px-3 py-2">Aluno</th>
                        <th className="px-3 py-2 w-36">Nota (0–10)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {!periodo || !turmaId ? (
                        <tr>
                          <td className="px-3 py-4 text-slate-500" colSpan={2}>
                            Escolha o período e a turma para lançar as notas.
                          </td>
                        </tr>
                      ) : !(lancamento?.items || []).length ? (
                        <tr>
                          <td className="px-3 py-4 text-slate-500" colSpan={2}>
                            Nenhum aluno matriculado nesta turma.
                          </td>
                        </tr>
                      ) : (
                        (lancamento.items || []).map((item) => (
                          <tr key={item.id} className="border-t">
                            <td className="px-3 py-2 font-semibold">{item.nome}</td>
                            <td className="px-3 py-2">
                              <input
                                type="text"
                                inputMode="decimal"
                                className="w-28 rounded-lg border px-2 py-1.5"
                                value={notasDraft[item.id] ?? ''}
                                onChange={(e) => setNotasDraft((prev) => ({ ...prev, [item.id]: e.target.value }))}
                                disabled={somenteLeitura}
                                placeholder="—"
                              />
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </section>
            )}

            {aba === 'relatorio' && (
              <section className="rounded-2xl border border-gray-100 bg-white p-5 shadow-sm">
                <div className="mb-4 flex flex-wrap items-end gap-3">
                  <label className="text-sm">
                    <span className="mb-1 block text-xs font-bold uppercase text-slate-500">Ano</span>
                    <input
                      type="number"
                      min={2000}
                      max={2100}
                      className="w-28 rounded-xl border px-3 py-2"
                      value={ano}
                      onChange={(e) => setAno(Number(e.target.value) || ano)}
                    />
                  </label>
                  <label className="text-sm min-w-[12rem]">
                    <span className="mb-1 block text-xs font-bold uppercase text-slate-500">Período</span>
                    <select
                      className="w-full rounded-xl border px-3 py-2"
                      value={periodo}
                      onChange={(e) => {
                        setPeriodo(e.target.value);
                        setPaginaRelatorio(1);
                      }}
                    >
                      {periodos.map((item) => (
                        <option key={item.codigo} value={item.codigo}>{item.rotulo || item.codigo}</option>
                      ))}
                    </select>
                  </label>
                  <label className="text-sm min-w-[12rem]">
                    <span className="mb-1 block text-xs font-bold uppercase text-slate-500">Semestre da turma</span>
                    <select
                      className="w-full rounded-xl border px-3 py-2"
                      value={semestreTurma}
                      onChange={(e) => setSemestreTurma(e.target.value)}
                    >
                      {semestresTurma.map((item) => (
                        <option key={item.valor} value={item.valor}>{item.rotulo || item.valor}</option>
                      ))}
                    </select>
                  </label>
                  <label className="text-sm min-w-[16rem] flex-1">
                    <span className="mb-1 block text-xs font-bold uppercase text-slate-500">Turma</span>
                    <select
                      className="w-full rounded-xl border px-3 py-2"
                      value={turmaRelatorioId}
                      onChange={(e) => {
                        setTurmaRelatorioId(e.target.value);
                        setPaginaRelatorio(1);
                      }}
                    >
                      <option value="">Todas as turmas</option>
                      {turmasOrdenadas.map((item) => (
                        <option key={item.id} value={item.id}>
                          {rotuloAtividadeIdentificacao(item, nomeProjeto)}
                          {' · '}
                          {COMPONENTES_ROTULO[item.componente] || item.componente}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="text-sm min-w-[12rem]">
                    <span className="mb-1 block text-xs font-bold uppercase text-slate-500">Buscar aluno</span>
                    <input
                      type="search"
                      className="w-full rounded-xl border px-3 py-2"
                      value={buscaRelatorio}
                      onChange={(e) => setBuscaRelatorio(e.target.value)}
                      placeholder="Nome do aluno"
                    />
                  </label>
                  <PremiumButton type="button" variant="brand" onClick={carregarRelatorio}>
                    Atualizar
                  </PremiumButton>
                </div>
                <p className="mb-3 text-xs font-semibold text-slate-500">
                  {turmaRelatorioId
                    ? `Filtro de turma ativo${turmaRelatorioAtual ? `: ${rotuloAtividadeIdentificacao(turmaRelatorioAtual, nomeProjeto)}` : ''}.`
                    : 'Sem filtro de turma — listando todos com nota no período.'}
                  {buscaRelatorio.trim() ? ` Busca: “${buscaRelatorio.trim()}”.` : ''}
                  {' '}Depois de mudar os filtros, use Atualizar.
                </p>

                <div className="overflow-x-auto rounded-xl border border-gray-100">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-gray-100 text-left text-xs uppercase text-slate-500">
                        <th className="p-3 font-medium">Aluno</th>
                        {COMPONENTES_LISTA.map((chave) => (
                          <th key={chave} className="p-3 text-center font-medium">{COMPONENTES_ROTULO[chave]}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {itensPeriodo.length === 0 ? (
                        <tr>
                          <td className="p-4 text-slate-500" colSpan={5}>
                            Sem notas neste período.
                          </td>
                        </tr>
                      ) : (
                        itensRelatorioVisiveis.map((item) => (
                          <tr key={item.id} className="border-b border-gray-100 last:border-0">
                            <td className="p-3 font-medium text-gray-900">{item.nome}</td>
                            {COMPONENTES_LISTA.map((chave) => (
                              <td key={chave} className={`p-3 text-center ${classeNota(item.por_componente?.[chave])}`}>
                                {formatarNota(item.por_componente?.[chave])}
                              </td>
                            ))}
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>

                {itensPeriodo.length > 0 && (
                  <div className="mt-4 flex flex-col gap-3 border-t border-gray-100 pt-4 sm:flex-row sm:items-center sm:justify-between">
                    <p className="text-xs font-semibold text-slate-500">
                      Exibindo {indiceRelatorio + 1} a {Math.min(indiceRelatorio + POR_PAGINA, itensPeriodo.length)} de {itensPeriodo.length} aluno(s).
                    </p>
                    <div className="flex items-center justify-between gap-2 sm:justify-end">
                      <button
                        type="button"
                        onClick={() => setPaginaRelatorio((atual) => Math.max(1, atual - 1))}
                        disabled={paginaRelatorioSegura <= 1}
                        className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-600 disabled:cursor-not-allowed disabled:opacity-40"
                      >
                        Anterior
                      </button>
                      <span className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-black text-slate-700">
                        Página {paginaRelatorioSegura} de {totalPaginasRelatorio}
                      </span>
                      <button
                        type="button"
                        onClick={() => setPaginaRelatorio((atual) => Math.min(totalPaginasRelatorio, atual + 1))}
                        disabled={paginaRelatorioSegura >= totalPaginasRelatorio}
                        className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-600 disabled:cursor-not-allowed disabled:opacity-40"
                      >
                        Próxima
                      </button>
                    </div>
                  </div>
                )}
              </section>
            )}
          </>
        )}
          </div>
        </ScrollArea>
      </MainShell>
    </AppShell>
  );
}
