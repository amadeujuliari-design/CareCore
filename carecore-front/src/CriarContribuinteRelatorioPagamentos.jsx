import { useEffect, useMemo, useState } from 'react';
import { Navigate } from 'react-router-dom';
import Sidebar from './Sidebar';
import { AppShell, MainShell, PageHeader, PremiumButton, ReportActionButton, ScrollArea } from './components/PremiumUI';
import api from './services/api';
import { useConfigOperacional } from './hooks/useConfigOperacional';
import { projetoEhCriarETocar } from './utils/projetoPari';
import { exportarRelatorioXlsx } from './utils/exportarRelatorioXlsx';
import { imprimirRelatorio } from './utils/imprimirRelatorio';
import {
  buscarIdentidadeRelatorios,
  obterLogoRelatorioDataUrl,
} from './utils/relatorioIdentidadePrint';
import {
  competenciaAtualLocal,
  formatarMoedaContribuicao,
  rotuloCompetencia,
  rotuloSituacaoPagamento,
} from './utils/criarPagamentosUtils';

const ROTULO_SITUACAO_FILTRO = {
  todos: 'Todos',
  pago: 'Pago',
  nao_pago: 'Não pago',
  em_atraso: 'Em atraso',
};
const ROTULO_STATUS_FILTRO = {
  Ativo: 'Apenas Ativos',
  Inativo: 'Inativos',
  Todos: 'Todos',
};
const ROTULO_ORIGEM_FILTRO = {
  2026: '2026',
  2023: 'Histórico 2023',
  todos: 'Todos',
};
const ROTULO_TIPO_FILTRO = {
  todos: 'Todos',
  pagante: 'Pagantes',
  bolsa: 'Bolsa',
  apadrinhamento: 'Apadrinhamento',
};
const POR_PAGINA = 20;

export default function CriarContribuinteRelatorioPagamentos() {
  const { nomeProjeto } = useConfigOperacional();
  const competenciaPadrao = useMemo(() => competenciaAtualLocal(), []);
  const [inicio, setInicio] = useState(competenciaPadrao);
  const [fim, setFim] = useState(competenciaPadrao);
  const [situacao, setSituacao] = useState('todos');
  const [status, setStatus] = useState('Ativo');
  const [origem, setOrigem] = useState('2026');
  const [tipo, setTipo] = useState('todos');
  const [busca, setBusca] = useState('');
  const [relatorio, setRelatorio] = useState(null);
  const [erro, setErro] = useState('');
  const [carregando, setCarregando] = useState(false);
  const [identidadeRelatorio, setIdentidadeRelatorio] = useState(null);
  const [imprimindo, setImprimindo] = useState(false);
  const [pagina, setPagina] = useState(1);

  useEffect(() => {
    buscarIdentidadeRelatorios().then(setIdentidadeRelatorio);
  }, []);

  if (nomeProjeto && !projetoEhCriarETocar(nomeProjeto)) {
    return <Navigate to="/dashboard" replace />;
  }

  const gerar = async () => {
    setCarregando(true);
    setErro('');
    try {
      const resp = await api.get('/api/criar/contribuintes/pagamentos/relatorio', {
        params: {
          competencia_inicio: inicio,
          competencia_fim: fim,
          situacao,
          status,
          origem,
          tipo,
          busca,
        },
      });
      setRelatorio(resp.data);
      setPagina(1);
    } catch (error) {
      setRelatorio(null);
      setErro(error.response?.data?.detail || 'Não foi possível gerar o relatório.');
    } finally {
      setCarregando(false);
    }
  };

  const linhas = relatorio?.items || [];
  const totais = relatorio?.totais;
  const totalPaginas = Math.max(1, Math.ceil(linhas.length / POR_PAGINA));
  const paginaSegura = Math.min(pagina, totalPaginas);
  const linhasVisiveis = linhas.slice((paginaSegura - 1) * POR_PAGINA, paginaSegura * POR_PAGINA);
  const filtrosRelatorio = {
    Período: `${rotuloCompetencia(inicio)} a ${rotuloCompetencia(fim)}`,
    Situação: ROTULO_SITUACAO_FILTRO[situacao] || situacao,
    Status: ROTULO_STATUS_FILTRO[status] || status,
    Origem: ROTULO_ORIGEM_FILTRO[origem] || origem,
    Tipo: ROTULO_TIPO_FILTRO[tipo] || tipo,
    Busca: busca || '—',
  };
  const dadosRelatorio = linhas.map((linha) => ({
    Contribuinte: linha.contribuinte,
    Alunos: (linha.alunos || []).join(', ') || '—',
    Competência: rotuloCompetencia(linha.competencia),
    Vencimento: `Dia ${linha.dia_vencimento}`,
    Situação: rotuloSituacaoPagamento(linha.situacao),
    Valor: formatarMoedaContribuicao(linha.valor) || '—',
    Meio: linha.meio_pagamento || '—',
  }));

  const exportar = async () => {
    if (!linhas.length) return;
    await exportarRelatorioXlsx({
      nomeArquivo: `pagamentos_contribuintes_${inicio}_a_${fim}`,
      titulo: 'Pagamentos de contribuintes',
      filtros: filtrosRelatorio,
      colunas: ['Contribuinte', 'Alunos', 'Competência', 'Vencimento', 'Situação', 'Valor', 'Meio'],
      dados: dadosRelatorio,
      blocoTotais: [
        ['Pagos', totais?.pagos ?? 0],
        ['Não pagos', totais?.nao_pagos ?? 0],
        ['Em atraso', totais?.em_atraso ?? 0],
        ['Valor pago', formatarMoedaContribuicao(totais?.valor_pago) || 'R$ 0,00'],
        ['Valor em aberto', formatarMoedaContribuicao(totais?.valor_em_aberto) || 'R$ 0,00'],
      ],
    });
  };

  const imprimir = async () => {
    if (!linhas.length) return;
    setImprimindo(true);
    try {
      const logoRelatorioDataUrl = await obterLogoRelatorioDataUrl(identidadeRelatorio);
      imprimirRelatorio({
        titulo: 'Relatório de pagamentos',
        subtitulo: Object.entries(filtrosRelatorio).map(([chave, valor]) => `${chave}: ${valor}`).join(' · '),
        metricas: [
          { label: 'Pagos', valor: totais?.pagos ?? 0 },
          { label: 'Não pagos', valor: totais?.nao_pagos ?? 0 },
          { label: 'Em atraso', valor: totais?.em_atraso ?? 0 },
          { label: 'Valor pago', valor: formatarMoedaContribuicao(totais?.valor_pago) || 'R$ 0,00' },
          { label: 'Em aberto', valor: formatarMoedaContribuicao(totais?.valor_em_aberto) || 'R$ 0,00' },
        ],
        colunas: ['Contribuinte', 'Alunos', 'Competência', 'Vencimento', 'Situação', 'Valor', 'Meio'],
        perfisColunas: {
          Contribuinte: { largura: '22%', wrap: true },
          Alunos: { largura: '22%', wrap: true },
          Competência: { largura: '12%', nowrap: true },
          Vencimento: { largura: '10%', nowrap: true },
          Situação: { largura: '12%', nowrap: true },
          Valor: { largura: '11%', nowrap: true },
          Meio: { largura: '11%', nowrap: true },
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
          eyebrow="Assistência"
          title="Relatório de pagamentos"
          subtitle="Filtre o período, quem pagou, quem não pagou e os totais das competências."
          actions={(
            <>
              <ReportActionButton action="export" onClick={exportar} disabled={!linhas.length}>Exportar</ReportActionButton>
              <ReportActionButton action="print" onClick={imprimir} disabled={!linhas.length || imprimindo}>
                {imprimindo ? 'Preparando...' : 'Imprimir'}
              </ReportActionButton>
              <PremiumButton type="button" variant="brand" onClick={gerar} disabled={carregando}>
                {carregando ? 'Gerando…' : 'Gerar relatório'}
              </PremiumButton>
            </>
          )}
        />
        <ScrollArea>
          <div className="mx-auto w-full max-w-7xl">
            {erro && <p className="mb-4 rounded-xl border border-red-100 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{erro}</p>}
            <section className="mb-6 rounded-2xl border border-gray-100 bg-white p-5 shadow-sm">
              <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
                <div>
                  <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">Competência inicial</label>
                  <input type="month" value={inicio} onChange={(e) => setInicio(e.target.value)} className="w-full rounded-lg border border-gray-300 px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand" />
                </div>
                <div>
                  <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">Competência final</label>
                  <input type="month" value={fim} onChange={(e) => setFim(e.target.value)} className="w-full rounded-lg border border-gray-300 px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand" />
                </div>
                <div>
                  <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">Situação</label>
                  <select value={situacao} onChange={(e) => setSituacao(e.target.value)} className="w-full rounded-lg border border-gray-300 bg-white px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand">
                    {Object.entries(ROTULO_SITUACAO_FILTRO).map(([valor, rotulo]) => (
                      <option key={valor} value={valor}>{rotulo}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">Status</label>
                  <select value={status} onChange={(e) => setStatus(e.target.value)} className="w-full rounded-lg border border-gray-300 bg-white px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand">
                    <option value="Ativo">Apenas Ativos</option>
                    <option value="Inativo">Inativos</option>
                    <option value="Todos">Todos</option>
                  </select>
                </div>
                <div>
                  <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">Origem</label>
                  <select value={origem} onChange={(e) => setOrigem(e.target.value)} className="w-full rounded-lg border border-gray-300 bg-white px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand">
                    <option value="2026">2026</option>
                    <option value="2023">Histórico 2023</option>
                    <option value="todos">Todos</option>
                  </select>
                </div>
                <div>
                  <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">Tipo</label>
                  <select value={tipo} onChange={(e) => setTipo(e.target.value)} className="w-full rounded-lg border border-gray-300 bg-white px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand">
                    <option value="todos">Todos</option>
                    <option value="pagante">Pagantes</option>
                    <option value="bolsa">Bolsa</option>
                    <option value="apadrinhamento">Apadrinhamento</option>
                  </select>
                </div>
                <div className="md:col-span-2">
                  <label className="mb-1.5 block text-xs font-medium uppercase text-gray-500">Pesquisar</label>
                  <input value={busca} onChange={(e) => setBusca(e.target.value)} placeholder="Nome do contribuinte ou do aluno" className="w-full rounded-lg border border-gray-300 px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-brand" />
                </div>
              </div>
            </section>

            {totais && (
              <div className="mb-6 grid grid-cols-2 gap-3 md:grid-cols-5">
                {[
                  ['Pagos', totais.pagos],
                  ['Não pagos', totais.nao_pagos],
                  ['Em atraso', totais.em_atraso],
                  ['Valor pago', formatarMoedaContribuicao(totais.valor_pago) || 'R$ 0,00'],
                  ['Em aberto', formatarMoedaContribuicao(totais.valor_em_aberto) || 'R$ 0,00'],
                ].map(([rotulo, valor]) => (
                  <div key={rotulo} className="rounded-2xl border border-gray-100 bg-white p-4 shadow-sm">
                    <p className="text-xs font-medium uppercase text-gray-500">{rotulo}</p>
                    <p className="mt-1 text-lg font-bold text-gray-900">{valor}</p>
                  </div>
                ))}
              </div>
            )}

            <div className="rounded-2xl border border-gray-100 bg-white p-4 shadow-sm">
              {!relatorio ? (
                <p className="py-10 text-center text-sm text-gray-500">Gere o relatório para ver os pagamentos do período.</p>
              ) : linhas.length === 0 ? (
                <p className="py-10 text-center text-sm text-gray-500">Nenhum lançamento encontrado com esses filtros.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-gray-100 text-left text-xs uppercase text-slate-500">
                        <th className="p-3 font-medium">Contribuinte</th>
                        <th className="p-3 font-medium">Alunos</th>
                        <th className="p-3 font-medium">Competência</th>
                        <th className="p-3 font-medium">Vencimento</th>
                        <th className="p-3 font-medium">Situação</th>
                        <th className="p-3 font-medium">Valor</th>
                      </tr>
                    </thead>
                    <tbody>
                      {linhasVisiveis.map((linha) => (
                        <tr key={`${linha.contribuinte_id}-${linha.competencia}`} className="border-b border-gray-100 last:border-0">
                          <td className="p-3 font-medium text-gray-900">{linha.contribuinte}</td>
                          <td className="p-3 text-gray-600">{(linha.alunos || []).join(', ') || '—'}</td>
                          <td className="p-3 text-gray-600">{rotuloCompetencia(linha.competencia)}</td>
                          <td className="p-3 text-gray-600">Dia {linha.dia_vencimento}</td>
                          <td className="p-3 text-gray-600">{rotuloSituacaoPagamento(linha.situacao)}</td>
                          <td className="p-3 text-gray-600">{formatarMoedaContribuicao(linha.valor) || '—'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              {linhas.length > 0 && (
                <div className="mt-4 flex flex-col gap-3 border-t border-gray-100 pt-4 sm:flex-row sm:items-center sm:justify-between">
                  <p className="text-xs font-semibold text-slate-500">
                    Exibindo {(paginaSegura - 1) * POR_PAGINA + 1} a {Math.min(paginaSegura * POR_PAGINA, linhas.length)} de {linhas.length} registro(s).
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
              )}
            </div>
          </div>
        </ScrollArea>
      </MainShell>
    </AppShell>
  );
}
