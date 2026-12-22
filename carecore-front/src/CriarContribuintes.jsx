import { useCallback, useEffect, useState } from 'react';
import { Navigate } from 'react-router-dom';
import Sidebar from './Sidebar';
import { AppShell, MainShell, PageHeader, ScrollArea } from './components/PremiumUI';
import api from './services/api';
import { useConfigOperacional } from './hooks/useConfigOperacional';
import { projetoEhCriarETocar } from './utils/projetoPari';
import { centavosParaInput, reaisParaCentavos } from './utils/comprasPatrimonioUtils';

const POR_PAGINA = 20;

const VAZIO = {
  nome: '',
  cpf: '',
  telefone: '',
  email: '',
  status: 'cadastrado',
  meio_pagamento: 'PIX',
  dia_vencimento: 10,
  valor_mensal: 55,
  bolsa: false,
  apadrinhamento: false,
  origem: '2026',
  observacao: '',
  ativo: true,
  aluno_ids: [],
  papel: 'responsavel',
};

function situacaoContribuinte(item) {
  return item?.ativo ? 'ATIVO' : 'INATIVO';
}

function formatarMoedaCampo(valor) {
  if (valor == null || valor === '') return '';
  const centavos = reaisParaCentavos(valor);
  if (centavos == null) return '';
  return `R$ ${centavosParaInput(centavos)}`;
}

function mascararMoedaDigitando(texto) {
  const digitos = String(texto || '').replace(/\D/g, '');
  if (!digitos) return '';
  return `R$ ${centavosParaInput(Number(digitos))}`;
}

function valorMoedaParaNumero(valor) {
  const centavos = reaisParaCentavos(valor);
  return centavos == null ? null : centavos / 100;
}

export default function CriarContribuintes() {
  const { nomeProjeto } = useConfigOperacional();
  const [itens, setItens] = useState([]);
  const [total, setTotal] = useState(0);
  const [alunos, setAlunos] = useState([]);
  const [buscaAluno, setBuscaAluno] = useState('');
  const [origem, setOrigem] = useState('2026');
  const [busca, setBusca] = useState('');
  const [buscaAplicada, setBuscaAplicada] = useState('');
  const [filtroStatus, setFiltroStatus] = useState('Ativo');
  const [pagina, setPagina] = useState(1);
  const [tela, setTela] = useState('lista');
  const [form, setForm] = useState(VAZIO);
  const [editandoId, setEditandoId] = useState(null);
  const [lancamentos, setLancamentos] = useState([]);
  const [erro, setErro] = useState('');
  const [sucesso, setSucesso] = useState('');
  const [carregando, setCarregando] = useState(true);
  const [carregandoAlunos, setCarregandoAlunos] = useState(false);

  const totalPaginas = Math.max(1, Math.ceil(total / POR_PAGINA));
  const paginaSegura = Math.min(pagina, totalPaginas);
  const indiceInicial = total === 0 ? 0 : (paginaSegura - 1) * POR_PAGINA;

  const carregar = useCallback(async () => {
    setErro('');
    setCarregando(true);
    try {
      const resp = await api.get('/api/criar/contribuintes', {
        params: {
          origem: origem === '2023' ? '2023' : undefined,
          status: filtroStatus,
          busca: buscaAplicada || undefined,
          limite: POR_PAGINA,
          offset: (paginaSegura - 1) * POR_PAGINA,
        },
      });
      setItens(resp.data?.items || []);
      setTotal(Number(resp.data?.total || 0));
    } catch (error) {
      setErro(error.response?.data?.detail || 'Não foi possível carregar os contribuintes.');
    } finally {
      setCarregando(false);
    }
  }, [buscaAplicada, filtroStatus, origem, paginaSegura]);

  useEffect(() => {
    carregar();
  }, [carregar]);

  useEffect(() => {
    const timer = setTimeout(() => {
      setBuscaAplicada(busca.trim());
      setPagina(1);
    }, 300);
    return () => clearTimeout(timer);
  }, [busca]);

  useEffect(() => {
    setPagina(1);
  }, [filtroStatus, origem]);

  const mesclarAlunosSelecionados = useCallback((lista, selecionados) => {
    const mapa = new Map();
    (selecionados || []).forEach((aluno) => {
      if (!aluno?.id) return;
      mapa.set(aluno.id, {
        id: aluno.id,
        nome_completo: aluno.nome || aluno.nome_completo || '',
        nome_social: aluno.nome_social || null,
        status: aluno.status || 'Ativo',
      });
    });
    (lista || []).forEach((aluno) => {
      if (!aluno?.id) return;
      mapa.set(aluno.id, aluno);
    });
    return Array.from(mapa.values()).sort((a, b) => (
      String(a.nome_social || a.nome_completo || '').localeCompare(
        String(b.nome_social || b.nome_completo || ''),
        'pt-BR',
      )
    ));
  }, []);

  const carregarAlunosOpcoes = useCallback(async (termo = '', selecionados = []) => {
    setCarregandoAlunos(true);
    try {
      const resp = await api.get('/api/criar/alunos-opcoes', {
        params: {
          busca: termo.trim() || undefined,
          limite: 100,
        },
      });
      setAlunos(mesclarAlunosSelecionados(resp.data?.items || [], selecionados));
    } catch (error) {
      setErro(error.response?.data?.detail || 'Não foi possível carregar os alunos.');
      setAlunos(mesclarAlunosSelecionados([], selecionados));
    } finally {
      setCarregandoAlunos(false);
    }
  }, [mesclarAlunosSelecionados]);

  if (nomeProjeto && !projetoEhCriarETocar(nomeProjeto)) {
    return <Navigate to="/dashboard" replace />;
  }

  const voltarLista = () => {
    setTela('lista');
    setEditandoId(null);
    setForm(VAZIO);
    setLancamentos([]);
    setAlunos([]);
    setBuscaAluno('');
  };

  const abrirNovo = async () => {
    setEditandoId(null);
    setForm({
      ...VAZIO,
      origem: origem === '2023' ? '2023' : '2026',
      valor_mensal: formatarMoedaCampo(VAZIO.valor_mensal),
    });
    setLancamentos([]);
    setErro('');
    setSucesso('');
    setBuscaAluno('');
    setTela('form');
    await carregarAlunosOpcoes('');
  };

  const abrir = async (item) => {
    const vinculados = item.alunos || [];
    setEditandoId(item.id);
    setForm({
      ...VAZIO,
      ...item,
      valor_mensal: formatarMoedaCampo(item.valor_mensal),
      dia_vencimento: item.dia_vencimento || 10,
      aluno_ids: vinculados.map((aluno) => aluno.id),
      papel: vinculados[0]?.papel || 'responsavel',
    });
    setErro('');
    setSucesso('');
    setBuscaAluno('');
    setTela('form');
    await carregarAlunosOpcoes('', vinculados);
    try {
      const resp = await api.get(`/api/criar/contribuintes/${item.id}/lancamentos`);
      setLancamentos(resp.data?.items || []);
    } catch (error) {
      setErro(error.response?.data?.detail || 'Não foi possível carregar as competências.');
    }
  };

  const salvar = async () => {
    setErro('');
    setSucesso('');
    try {
      const payload = {
        ...form,
        dia_vencimento: Number(form.dia_vencimento) || 10,
        valor_mensal: valorMoedaParaNumero(form.valor_mensal),
      };
      if (editandoId) await api.put(`/api/criar/contribuintes/${editandoId}`, payload);
      else await api.post('/api/criar/contribuintes', payload);
      setSucesso('Contribuinte salvo.');
      voltarLista();
      await carregar();
    } catch (error) {
      setErro(error.response?.data?.detail || 'Não foi possível salvar.');
    }
  };

  const alternarAluno = (id) => {
    setForm((atual) => ({
      ...atual,
      aluno_ids: atual.aluno_ids.includes(id)
        ? atual.aluno_ids.filter((item) => item !== id)
        : [...atual.aluno_ids, id],
    }));
  };

  return (
    <AppShell>
      <Sidebar />
      <MainShell>
        <PageHeader
          eyebrow="Assistência"
          title="Contribuintes"
          subtitle="Cadastro de quem contribui, com vínculo ao aluno. O atraso de dois meses gera alerta e não desliga o aluno."
        />
        <ScrollArea>
          <div className="mx-auto w-full max-w-7xl">
            {erro && <p className="mb-4 rounded-xl border border-red-100 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{erro}</p>}
            {sucesso && tela === 'lista' && <p className="mb-4 rounded-xl border border-green-100 bg-green-50 px-4 py-3 text-sm font-semibold text-green-700">{sucesso}</p>}

            {tela === 'lista' ? (
              <div className="rounded-2xl border border-gray-100 bg-white p-4 shadow-sm sm:p-8">
                <div className="mb-8 flex flex-col gap-3 border-b pb-4 sm:flex-row sm:items-center sm:justify-between">
                  <h2 className="text-2xl font-bold text-gray-800">Contribuintes</h2>
                  <button
                    type="button"
                    onClick={abrirNovo}
                    className="w-full rounded-xl bg-brand px-6 py-2.5 font-semibold text-white shadow-md transition-all hover:bg-brandDark sm:w-auto"
                  >
                    + Novo contribuinte
                  </button>
                </div>

                <div className="mb-6 grid grid-cols-1 gap-4 rounded-xl border border-gray-200 bg-gray-50/50 p-5 shadow-inner md:grid-cols-4">
                  <div className="md:col-span-2">
                    <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">Pesquisar contribuinte</label>
                    <input
                      value={busca}
                      onChange={(e) => setBusca(e.target.value)}
                      placeholder="Nome do contribuinte ou do aluno"
                      className="w-full rounded-lg border border-gray-300 bg-white px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand"
                    />
                  </div>
                  <div>
                    <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">Status</label>
                    <select
                      value={filtroStatus}
                      onChange={(e) => setFiltroStatus(e.target.value)}
                      className="w-full rounded-lg border border-gray-300 bg-white px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand"
                    >
                      <option value="Todos">Todos</option>
                      <option value="Ativo">Apenas Ativos</option>
                      <option value="Inativo">Inativos</option>
                    </select>
                  </div>
                  <div>
                    <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">Origem</label>
                    <select
                      value={origem}
                      onChange={(e) => setOrigem(e.target.value)}
                      className="w-full rounded-lg border border-gray-300 bg-white px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand"
                    >
                      <option value="2026">2026</option>
                      <option value="2023">Histórico 2023</option>
                    </select>
                  </div>
                </div>

                {filtroStatus === 'Ativo' && (
                  <p className="mb-5 rounded-xl border border-blue-100 bg-blue-50 px-4 py-2 text-xs font-medium text-blue-700">
                    Exibindo apenas contribuintes ativos. Para consultar inativos, altere o filtro de status.
                  </p>
                )}

                {carregando ? (
                  <div className="flex justify-center p-12"><p className="animate-pulse text-lg font-medium text-brand">Carregando contribuintes...</p></div>
                ) : total === 0 ? (
                  <div className="rounded-2xl border-2 border-dashed border-gray-300 bg-gray-50 py-16 text-center">
                    <p className="text-lg font-medium text-gray-600">Nenhum contribuinte encontrado.</p>
                  </div>
                ) : (
                  <>
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm">
                        <thead>
                          <tr className="border-b border-gray-100 text-left text-xs uppercase text-slate-500">
                            <th className="p-4 font-medium">Contribuinte</th>
                            <th className="p-4 font-medium">Alunos</th>
                            <th className="p-4 font-medium">Situação</th>
                            <th className="p-4 text-right font-medium">Ações</th>
                          </tr>
                        </thead>
                        <tbody>
                          {itens.map((item) => (
                            <tr key={item.id} className="border-b border-gray-100 last:border-0 hover:bg-gray-50">
                              <td className="p-4 font-medium text-gray-900">{item.nome}</td>
                              <td className="p-4 text-gray-600">{(item.alunos || []).map((aluno) => aluno.nome).join(', ') || '—'}</td>
                              <td className="p-4">
                                {item.alerta_dois_meses ? (
                                  <span className="font-bold text-amber-700">Alerta: 2 meses</span>
                                ) : (
                                  <span className={`rounded-lg px-3 py-1.5 text-xs font-medium uppercase tracking-wider ${item.ativo ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}`}>
                                    {situacaoContribuinte(item)}
                                  </span>
                                )}
                              </td>
                              <td className="p-4 text-right">
                                <button
                                  type="button"
                                  onClick={() => abrir(item)}
                                  className="rounded-lg bg-brand/10 px-4 py-2 font-semibold text-brand transition-all hover:bg-brand hover:text-white"
                                >
                                  Abrir
                                </button>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>

                    <div className="mt-5 flex flex-col gap-3 rounded-2xl border border-slate-100 bg-slate-50 px-4 py-3 text-sm sm:flex-row sm:items-center sm:justify-between">
                      <p className="text-xs font-semibold text-slate-500">
                        Exibindo {indiceInicial + 1} a {Math.min(indiceInicial + itens.length, total)} de {total} contribuinte{total === 1 ? '' : 's'}.
                      </p>
                      <div className="flex items-center justify-between gap-2 sm:justify-end">
                        <button
                          type="button"
                          onClick={() => setPagina((atual) => Math.max(1, atual - 1))}
                          disabled={paginaSegura <= 1}
                          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-600 disabled:cursor-not-allowed disabled:opacity-40"
                        >
                          Anterior
                        </button>
                        <span className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-black text-slate-700">
                          Página {paginaSegura} de {totalPaginas}
                        </span>
                        <button
                          type="button"
                          onClick={() => setPagina((atual) => Math.min(totalPaginas, atual + 1))}
                          disabled={paginaSegura >= totalPaginas}
                          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-600 disabled:cursor-not-allowed disabled:opacity-40"
                        >
                          Próxima
                        </button>
                      </div>
                    </div>
                  </>
                )}
              </div>
            ) : (
              <div className="rounded-2xl border border-gray-100 bg-white p-4 shadow-sm sm:p-8">
                <div className="mb-6 flex flex-col gap-3 border-b pb-4 sm:flex-row sm:items-center sm:justify-between">
                  <h2 className="text-2xl font-bold text-gray-800">{editandoId ? 'Ficha do contribuinte' : 'Novo contribuinte'}</h2>
                  <button
                    type="button"
                    onClick={voltarLista}
                    className="rounded-xl border border-gray-300 bg-white px-4 py-2 text-sm font-semibold text-gray-700 hover:bg-gray-50"
                  >
                    Fechar
                  </button>
                </div>
                {sucesso && <p className="mb-4 text-sm font-semibold text-emerald-700">{sucesso}</p>}
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="md:col-span-2">
                    <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">Nome</label>
                    <input className="w-full rounded-lg border border-gray-300 px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand" value={form.nome} onChange={(e) => setForm({ ...form, nome: e.target.value })} />
                  </div>
                  <div>
                    <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">CPF</label>
                    <input className="w-full rounded-lg border border-gray-300 px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand" value={form.cpf || ''} onChange={(e) => setForm({ ...form, cpf: e.target.value })} />
                  </div>
                  <div>
                    <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">Telefone</label>
                    <input className="w-full rounded-lg border border-gray-300 px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand" value={form.telefone || ''} onChange={(e) => setForm({ ...form, telefone: e.target.value })} />
                  </div>
                  <div>
                    <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">E-mail</label>
                    <input className="w-full rounded-lg border border-gray-300 px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand" value={form.email || ''} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="opcional" />
                  </div>
                  <div>
                    <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">Meio de pagamento</label>
                    <input className="w-full rounded-lg border border-gray-300 px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand" value={form.meio_pagamento || ''} onChange={(e) => setForm({ ...form, meio_pagamento: e.target.value })} />
                  </div>
                  <div>
                    <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">Dia de vencimento</label>
                    <input
                      className="w-full rounded-lg border border-gray-300 px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand"
                      type="number"
                      min="1"
                      max="31"
                      value={form.dia_vencimento ?? 10}
                      onChange={(e) => setForm({ ...form, dia_vencimento: e.target.value })}
                    />
                    <p className="mt-1 text-xs text-gray-500">Dia de cada mês. Se ficar vazio, vale o dia 10.</p>
                  </div>
                  <div>
                    <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">Valor</label>
                    <input
                      className="w-full rounded-lg border border-gray-300 px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand"
                      value={form.valor_mensal ?? ''}
                      onChange={(e) => setForm({ ...form, valor_mensal: mascararMoedaDigitando(e.target.value) })}
                      placeholder="R$ 0,00"
                      inputMode="numeric"
                    />
                  </div>
                  <div>
                    <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">Status</label>
                    <select
                      className="w-full rounded-lg border border-gray-300 bg-white px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand"
                      value={form.ativo ? 'Ativo' : 'Inativo'}
                      onChange={(e) => setForm({ ...form, ativo: e.target.value === 'Ativo' })}
                    >
                      <option value="Ativo">Ativo</option>
                      <option value="Inativo">Inativo</option>
                    </select>
                  </div>
                  <div>
                    <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">Vínculo</label>
                    <select className="w-full rounded-lg border border-gray-300 bg-white px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand" value={form.papel} onChange={(e) => setForm({ ...form, papel: e.target.value })}>
                      <option value="responsavel">Responsável</option>
                      <option value="padrinho">Padrinho</option>
                      <option value="proprio">O próprio aluno</option>
                    </select>
                  </div>
                  <label className="flex items-center gap-2 text-sm font-medium text-gray-700"><input type="checkbox" checked={form.bolsa} onChange={(e) => setForm({ ...form, bolsa: e.target.checked })} /> Bolsa</label>
                  <label className="flex items-center gap-2 text-sm font-medium text-gray-700"><input type="checkbox" checked={form.apadrinhamento} onChange={(e) => setForm({ ...form, apadrinhamento: e.target.checked })} /> Apadrinhamento</label>
                  <div className="md:col-span-2">
                    <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">Alunos vinculados</label>
                    <input
                      value={buscaAluno}
                      onChange={(e) => {
                        const valor = e.target.value;
                        setBuscaAluno(valor);
                        const selecionados = (form.aluno_ids || []).map((id) => (
                          alunos.find((aluno) => aluno.id === id) || { id }
                        ));
                        carregarAlunosOpcoes(valor, selecionados);
                      }}
                      placeholder="Buscar aluno ativo"
                      className="mb-2 w-full rounded-lg border border-gray-300 px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand"
                    />
                    <div className="max-h-56 overflow-auto rounded-xl border border-gray-200 p-3 text-sm">
                      {carregandoAlunos ? (
                        <p className="text-gray-500">Carregando alunos...</p>
                      ) : alunos.length === 0 ? (
                        <p className="text-gray-500">Nenhum aluno ativo encontrado.</p>
                      ) : (
                        alunos.map((aluno) => (
                          <label key={aluno.id} className="flex items-center gap-2 py-0.5">
                            <input type="checkbox" checked={form.aluno_ids.includes(aluno.id)} onChange={() => alternarAluno(aluno.id)} />
                            {aluno.nome_social || aluno.nome_completo}
                          </label>
                        ))
                      )}
                    </div>
                    {(form.aluno_ids || []).length > 0 && (
                      <p className="mt-2 text-xs text-gray-500">
                        {(form.aluno_ids || []).length} aluno{(form.aluno_ids || []).length === 1 ? '' : 's'} selecionado{(form.aluno_ids || []).length === 1 ? '' : 's'}.
                      </p>
                    )}
                  </div>
                </div>
                {lancamentos.length > 0 && (
                  <div className="mt-5 text-sm">
                    <p className="mb-1 font-semibold">Competências</p>
                    <p className="mb-2 text-xs text-gray-500">Consulta. O pagamento do mês é registrado em Contribuintes, Pagamentos.</p>
                    {lancamentos.map((item) => (
                      <p key={item.id}>{item.competencia}: {item.pago ? `pago ${formatarMoedaCampo(item.valor) || '—'}` : 'em aberto'}</p>
                    ))}
                  </div>
                )}
                <div className="mt-6 flex flex-col gap-2 sm:flex-row sm:justify-end">
                  <button type="button" onClick={voltarLista} className="rounded-lg border border-gray-300 bg-white px-5 py-2 text-sm font-semibold text-gray-700 hover:bg-gray-50">Cancelar</button>
                  <button type="button" onClick={salvar} className="rounded-lg bg-brand px-5 py-2 text-sm font-semibold text-white hover:bg-brandDark">Salvar</button>
                </div>
              </div>
            )}
          </div>
        </ScrollArea>
      </MainShell>
    </AppShell>
  );
}
