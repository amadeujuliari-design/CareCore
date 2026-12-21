import { useCallback, useEffect, useMemo, useState } from 'react';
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
  const [alunos, setAlunos] = useState([]);
  const [origem, setOrigem] = useState('2026');
  const [busca, setBusca] = useState('');
  const [filtroStatus, setFiltroStatus] = useState('Ativo');
  const [pagina, setPagina] = useState(1);
  const [tela, setTela] = useState('lista');
  const [form, setForm] = useState(VAZIO);
  const [editandoId, setEditandoId] = useState(null);
  const [lancamentos, setLancamentos] = useState([]);
  const [erro, setErro] = useState('');
  const [sucesso, setSucesso] = useState('');
  const [carregando, setCarregando] = useState(true);

  const carregar = useCallback(async () => {
    setErro('');
    setCarregando(true);
    try {
      const [contrib, listaAlunos] = await Promise.all([
        api.get('/api/criar/contribuintes', { params: origem === '2023' ? { origem: '2023' } : {} }),
        api.get('/api/conviventes', { params: { limite: 500, offset: 0 } }),
      ]);
      setItens(contrib.data?.items || []);
      const bruto = Array.isArray(listaAlunos.data) ? listaAlunos.data : (listaAlunos.data?.items || []);
      setAlunos(bruto);
    } catch (error) {
      setErro(error.response?.data?.detail || 'Não foi possível carregar os contribuintes.');
    } finally {
      setCarregando(false);
    }
  }, [origem]);

  useEffect(() => {
    carregar();
  }, [carregar]);

  const filtrados = useMemo(() => {
    const termo = busca.trim().toLowerCase();
    return itens.filter((item) => {
      if (filtroStatus === 'Ativo' && !item.ativo) return false;
      if (filtroStatus === 'Inativo' && item.ativo) return false;
      if (!termo) return true;
      const alunosNomes = (item.alunos || []).map((aluno) => aluno.nome).join(' ');
      return `${item.nome} ${alunosNomes}`.toLowerCase().includes(termo);
    });
  }, [busca, filtroStatus, itens]);

  const totalPaginas = Math.max(1, Math.ceil(filtrados.length / POR_PAGINA));
  const paginaSegura = Math.min(pagina, totalPaginas);
  const indiceInicial = (paginaSegura - 1) * POR_PAGINA;
  const visiveis = filtrados.slice(indiceInicial, indiceInicial + POR_PAGINA);

  useEffect(() => {
    setPagina(1);
  }, [busca, filtroStatus, origem]);

  if (nomeProjeto && !projetoEhCriarETocar(nomeProjeto)) {
    return <Navigate to="/dashboard" replace />;
  }

  const voltarLista = () => {
    setTela('lista');
    setEditandoId(null);
    setForm(VAZIO);
    setLancamentos([]);
  };

  const abrirNovo = () => {
    setEditandoId(null);
    setForm({
      ...VAZIO,
      origem: origem === '2023' ? '2023' : '2026',
      valor_mensal: formatarMoedaCampo(VAZIO.valor_mensal),
    });
    setLancamentos([]);
    setErro('');
    setSucesso('');
    setTela('form');
  };

  const abrir = async (item) => {
    setEditandoId(item.id);
    setForm({
      ...VAZIO,
      ...item,
      valor_mensal: formatarMoedaCampo(item.valor_mensal),
      dia_vencimento: item.dia_vencimento || 10,
      aluno_ids: (item.alunos || []).map((aluno) => aluno.id),
      papel: item.alunos?.[0]?.papel || 'responsavel',
    });
    setErro('');
    setSucesso('');
    setTela('form');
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
                ) : filtrados.length === 0 ? (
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
                          {visiveis.map((item) => (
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
                        Exibindo {filtrados.length === 0 ? 0 : indiceInicial + 1} a {Math.min(indiceInicial + POR_PAGINA, filtrados.length)} de {filtrados.length} contribuinte{filtrados.length === 1 ? '' : 's'}.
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
                    <div className="max-h-56 overflow-auto rounded-xl border border-gray-200 p-3 text-sm">
                      {alunos.map((aluno) => (
                        <label key={aluno.id} className="flex items-center gap-2 py-0.5">
                          <input type="checkbox" checked={form.aluno_ids.includes(aluno.id)} onChange={() => alternarAluno(aluno.id)} />
                          {aluno.nome_social || aluno.nome_completo}
                        </label>
                      ))}
                    </div>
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
