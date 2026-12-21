import { useCallback, useEffect, useMemo, useState } from 'react';
import { Navigate } from 'react-router-dom';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import Sidebar from './Sidebar';
import { AppShell, MainShell, PageHeader, PremiumButton, ScrollArea } from './components/PremiumUI';
import api from './services/api';
import { useAuth } from './context/AuthContext';
import { useConfigOperacional } from './hooks/useConfigOperacional';
import { projetoEhCriarETocar } from './utils/projetoPari';
import { usuarioSomenteLeituraAtividades } from './config/atividadesConfig';
import { formatarDataBr } from './utils/dataBrasilUtils';
import {
  agruparEventosPorDia,
  avancarMes,
  avancarSemana,
  contarEventosNoMes,
  corPrincipalDoDia,
  diasSemanaRotulos,
  filtrarEventosDaVista,
  fimSemanaIso,
  hojeOperacionalIso,
  inicioSemanaIso,
  montarGradeMes,
  montarGradeSemana,
  mesesRotulos,
  partesDeIso,
  rotuloMesAno,
} from './utils/criarCalendarioVisao';

const TIPOS_PADRAO = [
  { titulo: 'Feriados', cor: '#e53935' },
  { titulo: 'Recesso escolar', cor: '#fdd835' },
  { titulo: 'Parada pedagógica', cor: '#f48fb1' },
  { titulo: 'Início das aulas', cor: '#7e57c2' },
  { titulo: 'Reunião de pais / Rematrícula', cor: '#d81b60' },
  { titulo: 'Provas Teóricas', cor: '#aed581' },
  { titulo: 'Provas Prática', cor: '#2e7d32' },
  { titulo: 'Apresentação das classes', cor: '#4fc3f7' },
  { titulo: 'Concerto / apresentação', cor: '#1e88e5' },
  { titulo: 'Formatura', cor: '#6d4c41' },
  { titulo: 'Matrículas', cor: '#43a047' },
  { titulo: 'Outro compromisso', cor: '#db4815' },
];

const VISTAS = [
  { id: 'mes', rotulo: 'Mês' },
  { id: 'semana', rotulo: 'Semana' },
  { id: 'ano', rotulo: 'Ano' },
];

const FORM_VAZIO = {
  data: '',
  data_fim: '',
  titulo: '',
  cor: TIPOS_PADRAO[0].cor,
};

function classeDiaHoje(ehHoje, selecionado) {
  if (ehHoje) {
    return selecionado
      ? 'ring-2 ring-brand ring-offset-1 bg-brand text-white font-black'
      : 'ring-2 ring-brand ring-offset-1 bg-white text-brand font-black';
  }
  if (selecionado) return 'bg-slate-900 text-white font-bold';
  return 'text-slate-800 font-semibold hover:bg-slate-100';
}

export default function CriarCalendario() {
  const { usuario } = useAuth();
  const { nomeProjeto } = useConfigOperacional();
  const somenteLeitura = usuarioSomenteLeituraAtividades(usuario);
  const hojeIso = useMemo(() => hojeOperacionalIso(), []);
  const hojePartes = useMemo(() => partesDeIso(hojeIso), [hojeIso]);

  const [vista, setVista] = useState('mes');
  const [ano, setAno] = useState(hojePartes?.ano || 2026);
  const [mes, setMes] = useState(hojePartes?.mes || 1);
  const [diaFoco, setDiaFoco] = useState(hojeIso);
  const [dataSelecionada, setDataSelecionada] = useState(hojeIso);
  const [itens, setItens] = useState([]);
  const [tipos, setTipos] = useState(TIPOS_PADRAO);
  const [form, setForm] = useState(() => ({ ...FORM_VAZIO, data: hojeIso }));
  const [editandoId, setEditandoId] = useState('');
  const [erro, setErro] = useState('');
  const [sucesso, setSucesso] = useState('');
  const [carregando, setCarregando] = useState(true);
  const [salvando, setSalvando] = useState(false);

  const carregar = useCallback(async (anoPedido = ano) => {
    setCarregando(true);
    setErro('');
    try {
      const resp = await api.get('/api/criar/calendario', {
        params: anoPedido ? { ano: anoPedido } : {},
      });
      setItens(resp.data?.items || []);
      if (Array.isArray(resp.data?.tipos) && resp.data.tipos.length) {
        setTipos(resp.data.tipos);
      }
    } catch (error) {
      setItens([]);
      setErro(error.response?.data?.detail || 'Não foi possível carregar o calendário.');
    } finally {
      setCarregando(false);
    }
  }, [ano]);

  useEffect(() => {
    carregar(ano);
  }, [ano, carregar]);

  const eventosPorDia = useMemo(() => agruparEventosPorDia(itens), [itens]);
  const eventosDaVista = useMemo(
    () => filtrarEventosDaVista(itens, { vista, ano, mes, diaFoco }),
    [itens, vista, ano, mes, diaFoco],
  );

  const gradeMes = useMemo(
    () => montarGradeMes(ano, mes, { hojeIso }),
    [ano, mes, hojeIso],
  );
  const gradeSemana = useMemo(
    () => montarGradeSemana(diaFoco, { hojeIso }),
    [diaFoco, hojeIso],
  );

  const tituloNavegacao = useMemo(() => {
    if (vista === 'ano') return String(ano);
    if (vista === 'semana') {
      return `${formatarDataBr(inicioSemanaIso(diaFoco))} a ${formatarDataBr(fimSemanaIso(diaFoco))}`;
    }
    return rotuloMesAno(ano, mes);
  }, [vista, ano, mes, diaFoco]);

  const tituloListaVista = useMemo(() => {
    if (vista === 'ano') return `Compromissos de ${ano}`;
    if (vista === 'semana') {
      return `Compromissos da semana (${formatarDataBr(inicioSemanaIso(diaFoco))} a ${formatarDataBr(fimSemanaIso(diaFoco))})`;
    }
    return `Compromissos de ${rotuloMesAno(ano, mes)}`;
  }, [vista, ano, mes, diaFoco]);

  function irParaHoje() {
    const partes = partesDeIso(hojeIso);
    if (!partes) return;
    setAno(partes.ano);
    setMes(partes.mes);
    setDiaFoco(hojeIso);
    setDataSelecionada(hojeIso);
    if (!editandoId) {
      setForm((atual) => ({ ...atual, data: hojeIso }));
    }
  }

  function navegar(delta) {
    if (vista === 'ano') {
      setAno((atual) => atual + delta);
      return;
    }
    if (vista === 'semana') {
      const novo = avancarSemana(diaFoco, delta * 7);
      const partes = partesDeIso(novo);
      setDiaFoco(novo);
      if (partes) {
        setAno(partes.ano);
        setMes(partes.mes);
      }
      return;
    }
    const proximo = avancarMes(ano, mes, delta);
    setAno(proximo.ano);
    setMes(proximo.mes);
    setDiaFoco(`${proximo.ano}-${String(proximo.mes).padStart(2, '0')}-01`);
  }

  function selecionarDia(iso) {
    if (!iso) return;
    const partes = partesDeIso(iso);
    setDataSelecionada(iso);
    setDiaFoco(iso);
    if (partes) {
      setAno(partes.ano);
      setMes(partes.mes);
    }
    if (!editandoId) {
      setForm((atual) => ({ ...atual, data: iso }));
    }
  }

  function aplicarTipo(titulo) {
    const tipo = tipos.find((item) => item.titulo === titulo);
    if (!tipo) return;
    setForm((atual) => ({ ...atual, titulo: tipo.titulo, cor: tipo.cor || atual.cor }));
  }

  function limparFormulario() {
    setEditandoId('');
    setForm({
      ...FORM_VAZIO,
      data: dataSelecionada || hojeIso,
      cor: tipos[0]?.cor || FORM_VAZIO.cor,
    });
  }

  function editar(item) {
    setEditandoId(item.id);
    setForm({
      data: item.data || '',
      data_fim: '',
      titulo: item.titulo || '',
      cor: item.cor || tipos[0]?.cor || FORM_VAZIO.cor,
    });
    if (item.data) selecionarDia(item.data);
    setSucesso('');
    setErro('');
  }

  async function salvar(e) {
    e.preventDefault();
    if (somenteLeitura) return;
    setSalvando(true);
    setErro('');
    setSucesso('');
    try {
      const payload = {
        data: form.data,
        titulo: form.titulo.trim(),
        cor: form.cor || null,
      };
      if (!payload.data || !payload.titulo) {
        throw new Error('Informe data e título.');
      }
      if (editandoId) {
        await api.put(`/api/criar/calendario/${editandoId}`, payload);
        setSucesso('Compromisso atualizado.');
      } else {
        const resp = await api.post('/api/criar/calendario', {
          ...payload,
          ...(form.data_fim ? { data_fim: form.data_fim } : {}),
        });
        const qtd = resp.data?.items?.length || 1;
        setSucesso(qtd > 1 ? `${qtd} dias incluídos.` : 'Compromisso incluído.');
      }
      limparFormulario();
      await carregar(ano);
    } catch (error) {
      setErro(error.message || error.response?.data?.detail || 'Não foi possível salvar.');
    } finally {
      setSalvando(false);
    }
  }

  async function excluir(item) {
    if (somenteLeitura) return;
    const ok = window.confirm(`Excluir “${item.titulo}” em ${formatarDataBr(item.data)}?`);
    if (!ok) return;
    setErro('');
    setSucesso('');
    try {
      await api.delete(`/api/criar/calendario/${item.id}`);
      if (editandoId === item.id) limparFormulario();
      setSucesso('Compromisso excluído.');
      await carregar(ano);
    } catch (error) {
      setErro(error.response?.data?.detail || 'Não foi possível excluir.');
    }
  }

  if (nomeProjeto && !projetoEhCriarETocar(nomeProjeto)) {
    return <Navigate to="/dashboard" replace />;
  }

  function renderEventosMini(iso, limite = 3) {
    const lista = eventosPorDia.get(iso) || [];
    if (!lista.length) return null;
    return (
      <div className="mt-1 space-y-0.5">
        {lista.slice(0, limite).map((ev) => (
          <div
            key={ev.id}
            className="truncate rounded px-1 py-0.5 text-[10px] font-semibold leading-tight text-slate-800"
            style={{ background: `${ev.cor || '#db4815'}33`, borderLeft: `3px solid ${ev.cor || '#db4815'}` }}
            title={ev.titulo}
          >
            {ev.titulo}
          </div>
        ))}
        {lista.length > limite && (
          <p className="text-[10px] font-bold text-slate-500">+{lista.length - limite}</p>
        )}
      </div>
    );
  }

  return (
    <AppShell>
      <Sidebar />
      <MainShell>
        <PageHeader
          title="Calendário letivo"
          subtitle="Visão de mês, semana ou ano, com o dia atual destacado e administração dos compromissos."
        />
        <ScrollArea>
          <div className="mx-auto w-full max-w-6xl space-y-5 px-1 pb-8">
            {(erro || sucesso) && (
              <div>
                {erro && <p className="text-sm font-semibold text-red-700">{erro}</p>}
                {sucesso && <p className="text-sm font-semibold text-emerald-700">{sucesso}</p>}
              </div>
            )}

            <section className="rounded-2xl border border-gray-100 bg-white p-4 shadow-sm sm:p-5">
              <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap gap-2">
                  {VISTAS.map((item) => (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => setVista(item.id)}
                      className={`rounded-xl px-3 py-2 text-sm font-bold transition ${
                        vista === item.id
                          ? 'bg-slate-900 text-white'
                          : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                      }`}
                    >
                      {item.rotulo}
                    </button>
                  ))}
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => navegar(-1)}
                    className="rounded-xl border border-slate-200 bg-white p-2 text-slate-700 hover:bg-slate-50"
                    aria-label="Anterior"
                  >
                    <ChevronLeft size={18} />
                  </button>
                  <p className="min-w-[10rem] text-center text-sm font-black text-slate-800 sm:min-w-[14rem]">
                    {tituloNavegacao}
                  </p>
                  <button
                    type="button"
                    onClick={() => navegar(1)}
                    className="rounded-xl border border-slate-200 bg-white p-2 text-slate-700 hover:bg-slate-50"
                    aria-label="Próximo"
                  >
                    <ChevronRight size={18} />
                  </button>
                  <PremiumButton type="button" variant="secondary" onClick={irParaHoje}>
                    Hoje
                  </PremiumButton>
                </div>
              </div>

              {carregando ? (
                <p className="text-sm text-slate-500">Carregando…</p>
              ) : (
                <>
                  {vista === 'mes' && (
                    <div>
                      <div className="mb-1 grid grid-cols-7 gap-1">
                        {diasSemanaRotulos().map((dia) => (
                          <div key={dia} className="px-1 py-1 text-center text-[11px] font-black uppercase text-slate-400">
                            {dia}
                          </div>
                        ))}
                      </div>
                      <div className="grid grid-cols-7 gap-1">
                        {gradeMes.map((celula) => {
                          if (celula.vazio) {
                            return <div key={celula.key} className="min-h-[5.5rem] rounded-xl bg-slate-50/60" />;
                          }
                          const selecionado = celula.iso === dataSelecionada;
                          return (
                            <button
                              key={celula.key}
                              type="button"
                              onClick={() => selecionarDia(celula.iso)}
                              className={`min-h-[5.5rem] rounded-xl border p-1.5 text-left transition ${
                                selecionado ? 'border-slate-900 bg-slate-50' : 'border-slate-100 bg-white hover:border-slate-300'
                              }`}
                            >
                              <span
                                className={`inline-flex h-7 w-7 items-center justify-center rounded-full text-xs ${classeDiaHoje(celula.ehHoje, selecionado && !celula.ehHoje)}`}
                              >
                                {celula.dia}
                              </span>
                              {renderEventosMini(celula.iso)}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  )}

                  {vista === 'semana' && (
                    <div>
                      <div className="mb-1 grid grid-cols-7 gap-2">
                        {diasSemanaRotulos().map((dia) => (
                          <div key={dia} className="px-1 py-1 text-center text-[11px] font-black uppercase text-slate-400">
                            {dia}
                          </div>
                        ))}
                      </div>
                      <div className="grid grid-cols-1 gap-2 sm:grid-cols-7">
                        {gradeSemana.map((celula) => {
                          const selecionado = celula.iso === dataSelecionada;
                          const lista = eventosPorDia.get(celula.iso) || [];
                          return (
                            <button
                              key={celula.key}
                              type="button"
                              onClick={() => selecionarDia(celula.iso)}
                              className={`min-h-[10rem] rounded-xl border p-2 text-left transition ${
                                selecionado ? 'border-slate-900 bg-slate-50' : 'border-slate-100 bg-white hover:border-slate-300'
                              }`}
                            >
                              <span
                                className={`inline-flex h-8 w-8 items-center justify-center rounded-full text-sm ${classeDiaHoje(celula.ehHoje, selecionado && !celula.ehHoje)}`}
                              >
                                {celula.dia}
                              </span>
                              <p className="mt-1 text-[10px] font-bold uppercase text-slate-400">
                                {mesesRotulos()[(celula.mes || 1) - 1]?.slice(0, 3)}
                              </p>
                              <div className="mt-2 space-y-1">
                                {lista.length === 0 && (
                                  <p className="text-[11px] text-slate-400">Sem compromissos</p>
                                )}
                                {lista.map((ev) => (
                                  <div
                                    key={ev.id}
                                    className="rounded-lg px-1.5 py-1 text-[11px] font-semibold"
                                    style={{ background: `${ev.cor || '#db4815'}22`, borderLeft: `3px solid ${ev.cor || '#db4815'}` }}
                                  >
                                    {ev.titulo}
                                  </div>
                                ))}
                              </div>
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  )}

                  {vista === 'ano' && (
                    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                      {Array.from({ length: 12 }, (_, idx) => {
                        const mesItem = idx + 1;
                        const grade = montarGradeMes(ano, mesItem, { hojeIso });
                        const qtd = contarEventosNoMes(itens, ano, mesItem);
                        return (
                          <button
                            key={mesItem}
                            type="button"
                            onClick={() => {
                              setVista('mes');
                              setMes(mesItem);
                              setDiaFoco(`${ano}-${String(mesItem).padStart(2, '0')}-01`);
                            }}
                            className="rounded-2xl border border-slate-100 bg-white p-3 text-left shadow-sm transition hover:border-slate-300"
                          >
                            <div className="mb-2 flex items-center justify-between">
                              <p className="text-xs font-black uppercase text-slate-600">
                                {mesesRotulos()[idx]}
                              </p>
                              {qtd > 0 && (
                                <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-600">
                                  {qtd}
                                </span>
                              )}
                            </div>
                            <div className="grid grid-cols-7 gap-0.5">
                              {diasSemanaRotulos().map((d) => (
                                <div key={d} className="text-center text-[8px] font-bold text-slate-300">
                                  {d.charAt(0)}
                                </div>
                              ))}
                              {grade.map((celula) => {
                                if (celula.vazio) return <div key={celula.key} />;
                                const doDia = eventosPorDia.get(celula.iso) || [];
                                const corDia = corPrincipalDoDia(doDia);
                                if (celula.ehHoje) {
                                  return (
                                    <div
                                      key={celula.key}
                                      className="flex h-5 items-center justify-center rounded-full bg-brand text-[9px] font-black text-white"
                                    >
                                      {celula.dia}
                                    </div>
                                  );
                                }
                                if (corDia) {
                                  return (
                                    <div
                                      key={celula.key}
                                      className="flex h-5 items-center justify-center rounded-full text-[9px] font-bold text-white"
                                      style={{ background: corDia }}
                                      title={doDia.map((ev) => ev.titulo).join(', ')}
                                    >
                                      {celula.dia}
                                    </div>
                                  );
                                }
                                return (
                                  <div
                                    key={celula.key}
                                    className="flex h-5 items-center justify-center rounded-full text-[9px] text-slate-500"
                                  >
                                    {celula.dia}
                                  </div>
                                );
                              })}
                            </div>
                          </button>
                        );
                      })}
                    </div>
                  )}
                </>
              )}
            </section>

            <section className="rounded-2xl border border-gray-100 bg-white p-5 shadow-sm">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-sm font-black uppercase tracking-wide text-slate-500">
                  {tituloListaVista}
                </h2>
                <p className="text-xs font-semibold text-slate-400">
                  {eventosDaVista.length} compromisso(s)
                </p>
              </div>
              {eventosDaVista.length === 0 ? (
                <p className="text-sm text-slate-500">Nenhum compromisso neste filtro.</p>
              ) : (
                <ul className="divide-y rounded-xl border border-gray-100">
                  {eventosDaVista.map((item) => (
                    <li key={item.id} className="flex flex-wrap items-center gap-3 px-3 py-2.5 text-sm">
                      <span
                        className="inline-block h-3.5 w-3.5 shrink-0 rounded-full border border-black/5"
                        style={{ background: item.cor || '#db4815' }}
                      />
                      <span className="w-24 font-semibold text-slate-800">{formatarDataBr(item.data)}</span>
                      <span className="min-w-0 flex-1 font-medium text-slate-700">{item.titulo}</span>
                      {!somenteLeitura && (
                        <div className="flex gap-2">
                          <button
                            type="button"
                            onClick={() => editar(item)}
                            className="rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-bold text-slate-600 hover:bg-slate-50"
                          >
                            Editar
                          </button>
                          <button
                            type="button"
                            onClick={() => excluir(item)}
                            className="rounded-lg border border-rose-200 px-2.5 py-1 text-xs font-bold text-rose-700 hover:bg-rose-50"
                          >
                            Excluir
                          </button>
                        </div>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </section>

            {!somenteLeitura && (
              <section className="rounded-2xl border border-gray-100 bg-white p-5 shadow-sm">
                <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-sm font-black uppercase tracking-wide text-slate-500">
                    {editandoId ? 'Editar compromisso' : 'Incluir compromisso'}
                  </h2>
                  {editandoId && (
                    <button
                      type="button"
                      onClick={limparFormulario}
                      className="text-xs font-bold text-slate-500 underline"
                    >
                      Cancelar edição
                    </button>
                  )}
                </div>
                <form onSubmit={salvar} className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                  <label className="text-sm">
                    <span className="mb-1 block text-xs font-bold uppercase text-slate-500">Tipo rápido</span>
                    <select
                      className="w-full rounded-xl border px-3 py-2"
                      value=""
                      onChange={(e) => {
                        if (e.target.value) aplicarTipo(e.target.value);
                      }}
                    >
                      <option value="">Escolher tipo…</option>
                      {tipos.map((tipo) => (
                        <option key={tipo.titulo} value={tipo.titulo}>{tipo.titulo}</option>
                      ))}
                    </select>
                  </label>
                  <label className="text-sm">
                    <span className="mb-1 block text-xs font-bold uppercase text-slate-500">Cor</span>
                    <input
                      type="color"
                      className="h-10 w-full cursor-pointer rounded-xl border bg-white p-1"
                      value={form.cor || '#db4815'}
                      onChange={(e) => setForm((atual) => ({ ...atual, cor: e.target.value }))}
                    />
                  </label>
                  <label className="text-sm lg:col-span-2">
                    <span className="mb-1 block text-xs font-bold uppercase text-slate-500">Título</span>
                    <input
                      type="text"
                      className="w-full rounded-xl border px-3 py-2"
                      value={form.titulo}
                      onChange={(e) => setForm((atual) => ({ ...atual, titulo: e.target.value }))}
                      required
                    />
                  </label>
                  <label className="text-sm">
                    <span className="mb-1 block text-xs font-bold uppercase text-slate-500">
                      {editandoId ? 'Data' : 'Data inicial'}
                    </span>
                    <input
                      type="date"
                      className="w-full rounded-xl border px-3 py-2"
                      value={form.data}
                      onChange={(e) => setForm((atual) => ({ ...atual, data: e.target.value }))}
                      required
                    />
                  </label>
                  {!editandoId && (
                    <label className="text-sm">
                      <span className="mb-1 block text-xs font-bold uppercase text-slate-500">Data final</span>
                      <input
                        type="date"
                        className="w-full rounded-xl border px-3 py-2"
                        value={form.data_fim}
                        onChange={(e) => setForm((atual) => ({ ...atual, data_fim: e.target.value }))}
                      />
                    </label>
                  )}
                  <div className="flex items-end sm:col-span-2 lg:col-span-2">
                    <PremiumButton type="submit" variant="brand" disabled={salvando}>
                      {salvando ? 'Salvando…' : (editandoId ? 'Salvar alteração' : 'Incluir')}
                    </PremiumButton>
                  </div>
                </form>
              </section>
            )}
          </div>
        </ScrollArea>
      </MainShell>
    </AppShell>
  );
}
