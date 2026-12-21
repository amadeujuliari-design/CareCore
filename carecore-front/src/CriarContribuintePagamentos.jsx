import { useCallback, useEffect, useMemo, useState } from 'react';
import { Navigate } from 'react-router-dom';
import Sidebar from './Sidebar';
import { AppShell, MainShell, PageHeader, ScrollArea } from './components/PremiumUI';
import api from './services/api';
import { useConfigOperacional } from './hooks/useConfigOperacional';
import { projetoEhCriarETocar } from './utils/projetoPari';
import {
  formatarMoedaContribuicao,
  mascararMoedaContribuicao,
  moedaParaNumero,
  rotuloCompetencia,
  rotuloSituacaoPagamento,
} from './utils/criarPagamentosUtils';

const POR_PAGINA = 20;

export default function CriarContribuintePagamentos() {
  const { nomeProjeto } = useConfigOperacional();
  const [itens, setItens] = useState([]);
  const [busca, setBusca] = useState('');
  const [filtroStatus, setFiltroStatus] = useState('Ativo');
  const [pagina, setPagina] = useState(1);
  const [selecionado, setSelecionado] = useState(null);
  const [detalhe, setDetalhe] = useState(null);
  const [valores, setValores] = useState({});
  const [erro, setErro] = useState('');
  const [sucesso, setSucesso] = useState('');
  const [carregando, setCarregando] = useState(true);
  const [salvando, setSalvando] = useState('');

  const carregar = useCallback(async () => {
    setErro('');
    setCarregando(true);
    try {
      const resp = await api.get('/api/criar/contribuintes');
      setItens(resp.data?.items || []);
    } catch (error) {
      setErro(error.response?.data?.detail || 'Não foi possível carregar os contribuintes.');
    } finally {
      setCarregando(false);
    }
  }, []);

  useEffect(() => {
    carregar();
  }, [carregar]);

  const filtrados = useMemo(() => {
    const termo = busca.trim().toLowerCase();
    return itens.filter((item) => {
      if (filtroStatus === 'Ativo' && !item.ativo) return false;
      if (filtroStatus === 'Inativo' && item.ativo) return false;
      if (!termo) return true;
      const alunos = (item.alunos || []).map((aluno) => aluno.nome).join(' ');
      return `${item.nome} ${alunos}`.toLowerCase().includes(termo);
    });
  }, [busca, filtroStatus, itens]);

  const totalPaginas = Math.max(1, Math.ceil(filtrados.length / POR_PAGINA));
  const paginaSegura = Math.min(pagina, totalPaginas);
  const visiveis = filtrados.slice((paginaSegura - 1) * POR_PAGINA, paginaSegura * POR_PAGINA);

  useEffect(() => {
    setPagina(1);
  }, [busca, filtroStatus]);

  const grupos = useMemo(() => {
    const competencias = detalhe?.competencias || [];
    return {
      atraso: competencias.filter((item) => item.situacao === 'em_atraso'),
      mes: competencias.filter((item) => item.situacao === 'do_mes'),
      proximas: competencias.filter((item) => item.situacao === 'a_vencer'),
      pagas: competencias.filter((item) => item.situacao === 'pago'),
    };
  }, [detalhe]);

  if (nomeProjeto && !projetoEhCriarETocar(nomeProjeto)) {
    return <Navigate to="/dashboard" replace />;
  }

  const abrir = async (item, { manterAviso = false } = {}) => {
    setSelecionado(item);
    setErro('');
    if (!manterAviso) setSucesso('');
    try {
      const resp = await api.get(`/api/criar/contribuintes/${item.id}/pagamentos`);
      setDetalhe(resp.data);
      const proximos = {};
      (resp.data?.competencias || []).forEach((linha) => {
        proximos[linha.competencia] = formatarMoedaContribuicao(linha.valor);
      });
      setValores(proximos);
    } catch (error) {
      setDetalhe(null);
      setErro(error.response?.data?.detail || 'Não foi possível carregar os pagamentos.');
    }
  };

  const registrar = async (linha, pago) => {
    if (!selecionado) return;
    setSalvando(linha.competencia);
    setErro('');
    setSucesso('');
    try {
      await api.put(`/api/criar/contribuintes/${selecionado.id}/lancamentos`, {
        competencia: linha.competencia,
        pago,
        valor: moedaParaNumero(valores[linha.competencia]) ?? selecionado.valor_mensal,
        meio_pagamento: selecionado.meio_pagamento,
      });
      await abrir(selecionado, { manterAviso: true });
      setSucesso(pago ? 'Pagamento registrado.' : 'Competência reaberta.');
      await carregar();
    } catch (error) {
      setErro(error.response?.data?.detail || 'Não foi possível salvar o pagamento.');
    } finally {
      setSalvando('');
    }
  };

  const renderLinha = (linha, permitirPago) => (
    <div key={linha.competencia} className="flex flex-col gap-3 rounded-xl border border-gray-100 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <p className="font-semibold text-gray-900">{rotuloCompetencia(linha.competencia)}</p>
        <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{rotuloSituacaoPagamento(linha.situacao)}</p>
      </div>
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
        <input
          className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-brand sm:w-36"
          value={valores[linha.competencia] ?? ''}
          onChange={(e) => setValores((atual) => ({ ...atual, [linha.competencia]: mascararMoedaContribuicao(e.target.value) }))}
          placeholder="R$ 0,00"
          inputMode="numeric"
          disabled={linha.pago}
        />
        {permitirPago && !linha.pago && (
          <button
            type="button"
            disabled={salvando === linha.competencia}
            onClick={() => registrar(linha, true)}
            className="rounded-lg bg-brand px-4 py-2 text-sm font-semibold text-white hover:bg-brandDark disabled:opacity-50"
          >
            Pago
          </button>
        )}
        {linha.pago && (
          <button
            type="button"
            disabled={salvando === linha.competencia}
            onClick={() => registrar(linha, false)}
            className="rounded-lg border border-gray-300 bg-white px-4 py-2 text-sm font-semibold text-gray-700 hover:bg-gray-50 disabled:opacity-50"
          >
            Desfazer
          </button>
        )}
      </div>
    </div>
  );

  return (
    <AppShell>
      <Sidebar />
      <MainShell>
        <PageHeader
          eyebrow="Assistência"
          title="Pagamentos"
          subtitle="Escolha o contribuinte, confira o vencimento e marque a competência em atraso ou do mês."
        />
        <ScrollArea>
          <div className="mx-auto w-full max-w-7xl">
            {erro && <p className="mb-4 rounded-xl border border-red-100 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{erro}</p>}
            {sucesso && <p className="mb-4 rounded-xl border border-green-100 bg-green-50 px-4 py-3 text-sm font-semibold text-green-700">{sucesso}</p>}

            {!selecionado ? (
              <div className="rounded-2xl border border-gray-100 bg-white p-4 shadow-sm sm:p-8">
                <h2 className="mb-6 border-b pb-4 text-2xl font-bold text-gray-800">Escolher contribuinte</h2>
                <div className="mb-6 grid grid-cols-1 gap-4 rounded-xl border border-gray-200 bg-gray-50/50 p-5 shadow-inner md:grid-cols-3">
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
                </div>
                {carregando ? (
                  <div className="flex justify-center p-12"><p className="animate-pulse text-lg font-medium text-brand">Carregando contribuintes...</p></div>
                ) : visiveis.length === 0 ? (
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
                            <th className="p-4 font-medium">Vencimento</th>
                            <th className="p-4 font-medium">Valor</th>
                            <th className="p-4 text-right font-medium">Ações</th>
                          </tr>
                        </thead>
                        <tbody>
                          {visiveis.map((item) => (
                            <tr key={item.id} className="border-b border-gray-100 last:border-0 hover:bg-gray-50">
                              <td className="p-4 font-medium text-gray-900">{item.nome}</td>
                              <td className="p-4 text-gray-600">Dia {item.dia_vencimento || 10}</td>
                              <td className="p-4 text-gray-600">{formatarMoedaContribuicao(item.valor_mensal) || '—'}</td>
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
                    <div className="mt-5 flex items-center justify-between rounded-2xl border border-slate-100 bg-slate-50 px-4 py-3 text-sm">
                      <p className="text-xs font-semibold text-slate-500">Página {paginaSegura} de {totalPaginas}</p>
                      <div className="flex gap-2">
                        <button type="button" disabled={paginaSegura <= 1} onClick={() => setPagina((atual) => Math.max(1, atual - 1))} className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-600 disabled:opacity-40">Anterior</button>
                        <button type="button" disabled={paginaSegura >= totalPaginas} onClick={() => setPagina((atual) => Math.min(totalPaginas, atual + 1))} className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-600 disabled:opacity-40">Próxima</button>
                      </div>
                    </div>
                  </>
                )}
              </div>
            ) : (
              <div className="rounded-2xl border border-gray-100 bg-white p-4 shadow-sm sm:p-8">
                <div className="mb-6 flex flex-col gap-3 border-b pb-4 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <h2 className="text-2xl font-bold text-gray-800">{detalhe?.contribuinte?.nome || selecionado.nome}</h2>
                    <p className="mt-1 text-sm text-gray-600">
                      Vencimento dia {detalhe?.contribuinte?.dia_vencimento || selecionado.dia_vencimento || 10}
                      {' · '}
                      {formatarMoedaContribuicao(detalhe?.contribuinte?.valor_mensal ?? selecionado.valor_mensal) || 'sem valor'}
                      {' · '}
                      {detalhe?.contribuinte?.meio_pagamento || selecionado.meio_pagamento || 'sem meio'}
                    </p>
                  </div>
                  <button type="button" onClick={() => { setSelecionado(null); setDetalhe(null); }} className="rounded-xl border border-gray-300 bg-white px-4 py-2 text-sm font-semibold text-gray-700 hover:bg-gray-50">
                    Trocar contribuinte
                  </button>
                </div>

                <section className="mb-6">
                  <h3 className="mb-3 text-sm font-bold uppercase tracking-wide text-amber-700">Em atraso</h3>
                  <div className="space-y-2">
                    {grupos.atraso.length ? grupos.atraso.map((linha) => renderLinha(linha, true)) : <p className="text-sm text-gray-500">Nenhuma competência em atraso.</p>}
                  </div>
                </section>
                <section className="mb-6">
                  <h3 className="mb-3 text-sm font-bold uppercase tracking-wide text-slate-600">Do mês</h3>
                  <div className="space-y-2">
                    {grupos.mes.length ? grupos.mes.map((linha) => renderLinha(linha, true)) : <p className="text-sm text-gray-500">Nenhuma competência do mês em aberto.</p>}
                  </div>
                </section>
                <section className="mb-6">
                  <h3 className="mb-3 text-sm font-bold uppercase tracking-wide text-slate-600">Próximas</h3>
                  <div className="space-y-2">
                    {grupos.proximas.length ? grupos.proximas.map((linha) => renderLinha(linha, true)) : <p className="text-sm text-gray-500">Não há competência futura em aberto.</p>}
                  </div>
                </section>
                <section>
                  <h3 className="mb-3 text-sm font-bold uppercase tracking-wide text-slate-600">Pagas</h3>
                  <div className="space-y-2">
                    {grupos.pagas.length ? grupos.pagas.map((linha) => renderLinha(linha, false)) : <p className="text-sm text-gray-500">Nenhuma competência paga.</p>}
                  </div>
                </section>
              </div>
            )}
          </div>
        </ScrollArea>
      </MainShell>
    </AppShell>
  );
}
