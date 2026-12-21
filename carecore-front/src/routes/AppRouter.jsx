import { lazy } from 'react';
import { Navigate, Route, Routes, useLocation } from 'react-router-dom';

import AusenciaJustificadaAlerta from '../components/AusenciaJustificadaAlerta';
import AlertaContratoAssinado from '../components/AlertaContratoAssinado';
import AlertaFilaAssinatura from '../components/AlertaFilaAssinatura';
import AlertaFilaDocumentosAssinatura from '../components/AlertaFilaDocumentosAssinatura';
import AlertaFilaInfra from '../components/AlertaFilaInfra';
import AlertaFilaExtrato from '../components/AlertaFilaExtrato';
import AlertaPresencaOperacional from '../components/AlertaPresencaOperacional';
import ProtectedRoute from './ProtectedRoute';
import { PERFIS_MODULO_ATIVIDADES, PERFIS_NFP_ENVIO_SEFAZ, PERFIS_NFP_GESTAO, PERFIS_NFP_LEITURA_CUPONS, PERFIS_ADM_COMPRAS_SEDE, PERFIL_ADM_COMPRAS_INFRAESTRUTURA, PERFIL_ADM_COMPRAS_SUPRIMENTOS, PERFIL_ADM_GLOBAL } from '../utils/rbacUtils';
import { deveExibirManutencaoProgramada } from '../config/manutencao';
import { useConfigOperacional } from '../hooks/useConfigOperacional';
import { menuOcultoNoProjeto, projetoEhCriarETocar } from '../utils/projetoPari';

const Login = lazy(() => import('../Login'));
const ManutencaoProgramada = lazy(() => import('../ManutencaoProgramada'));
const Dashboard = lazy(() => import('../Dashboard'));
const Quartos = lazy(() => import('../Quartos'));
const Cadastro = lazy(() => import('../Cadastro'));
const Conviventes = lazy(() => import('../Conviventes'));
const CentralOcorrencias = lazy(() => import('../CentralOcorrencias'));
const RotinaDiaria = lazy(() => import('../RotinaDiaria'));
const Lavanderia = lazy(() => import('../Lavanderia'));
const PariKitHigiene = lazy(() => import('../PariKitHigiene'));
const PertencesRecolhidos = lazy(() => import('../PertencesRecolhidos'));
const RotinaHistorico = lazy(() => import('../RotinaHistorico'));
const RotinaAjustesTotais = lazy(() => import('../RotinaAjustesTotais'));
const DashboardOperacional = lazy(() => import('../DashboardOperacional'));
const ConvenioSisa = lazy(() => import('../ConvenioSisa'));
const Avisos = lazy(() => import('../Avisos'));
const Usuarios = lazy(() => import('../Usuarios'));
const Relatorios = lazy(() => import('../Relatorios'));
const RelatoriosConfigOperacional = lazy(() => import('../RelatoriosConfigOperacional'));
const RelatorioPresencaAusencia = lazy(() => import('../RelatorioPresencaAusencia'));
const RelatorioCadastrosNovos = lazy(() => import('../RelatorioCadastrosNovos'));
const RelatorioAvaliacaoMensal = lazy(() => import('../RelatorioAvaliacaoMensal'));
const AvaliacaoMensalPublica = lazy(() => import('../AvaliacaoMensalPublica'));
const Organizacao = lazy(() => import('../Organizacao'));
const GestaoGlobal = lazy(() => import('../GestaoGlobal'));
const HistoricoLegado = lazy(() => import('../HistoricoLegado'));
const RelatorioPresencaLegado = lazy(() => import('../components/historico-legado/RelatorioPresencaLegado'));
const Suporte = lazy(() => import('../Suporte'));
const Cobrancas = lazy(() => import('../Cobrancas'));
const CobrancasAdmin = lazy(() => import('../CobrancasAdmin'));
const AcompanhamentoModulo = lazy(() => import('../AcompanhamentoModulo'));
const AcompanhamentoResumoMensal = lazy(() => import('../AcompanhamentoResumoMensal'));
const AtividadesCadastro = lazy(() => import('../AtividadesCadastro'));
const AtividadesChamada = lazy(() => import('../AtividadesChamada'));
const AtividadesGrade = lazy(() => import('../AtividadesGrade'));
const AtividadesConteudo = lazy(() => import('../AtividadesConteudo'));
const AtividadesRelatorios = lazy(() => import('../AtividadesRelatorios'));
const AtividadesConferenciaSisa = lazy(() => import('../AtividadesConferenciaSisa'));
const AtividadesPontosBrindes = lazy(() => import('../AtividadesPontosBrindes'));
const CriarContribuintes = lazy(() => import('../CriarContribuintes'));
const CriarContribuintePagamentos = lazy(() => import('../CriarContribuintePagamentos'));
const CriarContribuinteRelatorioPagamentos = lazy(() => import('../CriarContribuinteRelatorioPagamentos'));
const CriarBoletim = lazy(() => import('../CriarBoletim'));
const CriarCalendario = lazy(() => import('../CriarCalendario'));
const CriarMapaTurmas = lazy(() => import('../CriarMapaTurmas'));
const CriarMatricula = lazy(() => import('../CriarMatricula'));
const NfpCreditos = lazy(() => import('../NfpCreditos'));
const NfpAgentes = lazy(() => import('../NfpAgentes'));
const NfpDoadores = lazy(() => import('../NfpDoadores'));
const NfpCnpjs = lazy(() => import('../NfpCnpjs'));
const NfpLeituraCupons = lazy(() => import('../NfpLeituraCupons'));
const NfpEnvioSefaz = lazy(() => import('../NfpEnvioSefaz'));
const NfpConferenciaSefaz = lazy(() => import('../NfpConferenciaSefaz'));
const NfpMetas = lazy(() => import('../NfpMetas'));
const NfpRelatorios = lazy(() => import('../NfpRelatorios'));
const RelatorioNfpRateioConsolidado = lazy(() => import('../RelatorioNfpRateioConsolidado'));
const RelatorioNfpRateioDetalhado = lazy(() => import('../RelatorioNfpRateioDetalhado'));
const RelatorioNfpCupons = lazy(() => import('../RelatorioNfpCupons'));
const Compras = lazy(() => import('../Compras'));
const ComprasPedido = lazy(() => import('../ComprasPedido'));
const ComprasPedidoNovo = lazy(() => import('../ComprasPedidoNovo'));
const ComprasAguardandoAssinatura = lazy(() => import('../ComprasAguardandoAssinatura'));
const ComprasFilaInfra = lazy(() => import('../ComprasFilaInfra'));
const ComprasDocumentosAssinados = lazy(() => import('../ComprasDocumentosAssinados'));
const DocumentosAssinatura = lazy(() => import('../DocumentosAssinatura'));
const FinanceDashboard = lazy(() => import('../financeiro/FinanceDashboardPro'));
const FinanceContas = lazy(() => import('../financeiro/FinanceContasPro'));
const FinanceExtrato = lazy(() => import('../financeiro/FinanceExtratoPro'));
const FinancePayables = lazy(() => import('../financeiro/FinancePayablesPro'));
const FinanceInvoices = lazy(() => import('../financeiro/FinanceInvoicesPro'));
const FinanceNotasConferencia = lazy(() => import('../financeiro/FinanceNotasConferencia'));
const FinanceWhatsapp = lazy(() => import('../financeiro/FinanceWhatsappPro'));
const FinanceCards = lazy(() => import('../financeiro/FinanceCardsPro'));
const FinanceInvestments = lazy(() => import('../financeiro/FinanceInvestmentsPro'));
const FinanceSettings = lazy(() => import('../financeiro/FinanceSettingsPro'));

function GuardaMenuDoProjeto() {
  const location = useLocation();
  const { nomeProjeto, carregando } = useConfigOperacional();
  if (carregando || !menuOcultoNoProjeto(location.pathname, nomeProjeto)) return null;
  if (projetoEhCriarETocar(nomeProjeto) && location.pathname.startsWith('/quartos')) {
    return <Navigate to="/turmas" replace />;
  }
  return <Navigate to="/dashboard" replace />;
}

function RotasAplicacao() {
  return (
    <>
      <GuardaMenuDoProjeto />
      <Routes>
        <Route path="/" element={<Login />} />
        <Route path="/cadastro" element={<Cadastro />} />
        <Route path="/avaliacao" element={<AvaliacaoMensalPublica />} />
        <Route path="/manutencao" element={<ManutencaoProgramada />} />

        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <Dashboard />
            </ProtectedRoute>
          }
        />

        <Route
          path="/financeiro"
          element={<Navigate to="/financeiro/dashboard" replace />}
        />

        <Route
          path="/financeiro/dashboard"
          element={
            <ProtectedRoute>
              <FinanceDashboard />
            </ProtectedRoute>
          }
        />

        <Route
          path="/financeiro/contas"
          element={
            <ProtectedRoute>
              <FinanceContas />
            </ProtectedRoute>
          }
        />

        <Route
          path="/financeiro/extrato"
          element={
            <ProtectedRoute>
              <FinanceExtrato />
            </ProtectedRoute>
          }
        />

        <Route
          path="/financeiro/pagar-receber"
          element={
            <ProtectedRoute>
              <FinancePayables />
            </ProtectedRoute>
          }
        />

        <Route
          path="/financeiro/notas/conferencia-nfse"
          element={
            <ProtectedRoute>
              <FinanceNotasConferencia />
            </ProtectedRoute>
          }
        />

        <Route
          path="/financeiro/notas"
          element={
            <ProtectedRoute>
              <FinanceInvoices />
            </ProtectedRoute>
          }
        />

        <Route
          path="/financeiro/whatsapp"
          element={
            <ProtectedRoute>
              <FinanceWhatsapp />
            </ProtectedRoute>
          }
        />

        <Route
          path="/financeiro/cartoes"
          element={
            <ProtectedRoute>
              <FinanceCards />
            </ProtectedRoute>
          }
        />

        <Route
          path="/financeiro/investimentos"
          element={
            <ProtectedRoute>
              <FinanceInvestments />
            </ProtectedRoute>
          }
        />

        <Route
          path="/financeiro/configuracoes"
          element={
            <ProtectedRoute>
              <FinanceSettings />
            </ProtectedRoute>
          }
        />

        <Route
          path="/turmas"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Orientador', 'Administrativo', 'Global']}>
              <CriarMapaTurmas />
            </ProtectedRoute>
          }
        />

        <Route
          path="/conviventes/matricula-criar"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Orientador', 'Administrativo', 'Global']}>
              <CriarMatricula />
            </ProtectedRoute>
          }
        />

        <Route
          path="/quartos"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Orientador', 'Administrativo', 'Global']}>
              <Quartos />
            </ProtectedRoute>
          }
        />

        <Route
          path="/conviventes"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Orientador', 'Administrativo', 'Global']}>
              <Conviventes />
            </ProtectedRoute>
          }
        />

        <Route
          path="/conviventes/contribuintes"
          element={
            <ProtectedRoute perfis={PERFIS_MODULO_ATIVIDADES}>
              <CriarContribuintes />
            </ProtectedRoute>
          }
        />

        <Route
          path="/conviventes/contribuintes/pagamentos"
          element={
            <ProtectedRoute perfis={PERFIS_MODULO_ATIVIDADES}>
              <CriarContribuintePagamentos />
            </ProtectedRoute>
          }
        />

        <Route
          path="/conviventes/contribuintes/relatorio"
          element={
            <ProtectedRoute perfis={PERFIS_MODULO_ATIVIDADES}>
              <CriarContribuinteRelatorioPagamentos />
            </ProtectedRoute>
          }
        />

        <Route
          path="/conviventes/acompanhamentos"
          element={<Navigate to="/conviventes/acompanhamentos/transferencias" replace />}
        />

        <Route
          path="/conviventes/acompanhamentos/resumo-mensal"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Global']}>
              <AcompanhamentoResumoMensal />
            </ProtectedRoute>
          }
        />

        <Route
          path="/conviventes/acompanhamentos/:slug"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Global']}>
              <AcompanhamentoModulo />
            </ProtectedRoute>
          }
        />

        <Route
          path="/ocorrencias"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Orientador', 'Administrativo', 'Global']}>
              <CentralOcorrencias />
            </ProtectedRoute>
          }
        />

        <Route
          path="/rotina"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Orientador', 'Administrativo', 'Global']}>
              <RotinaDiaria />
            </ProtectedRoute>
          }
        />

        <Route
          path="/rotina/dashboard"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Orientador', 'Administrativo', 'Global']}>
              <DashboardOperacional />
            </ProtectedRoute>
          }
        />

        <Route
          path="/rotina/lavanderia"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Orientador', 'Administrativo', 'Global']}>
              <Lavanderia />
            </ProtectedRoute>
          }
        />

        <Route
          path="/rotina/kit-higiene"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Orientador', 'Administrativo', 'Global']}>
              <PariKitHigiene />
            </ProtectedRoute>
          }
        />

        <Route
          path="/rotina/pertences-recolhidos"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Orientador', 'Administrativo', 'Global']}>
              <PertencesRecolhidos />
            </ProtectedRoute>
          }
        />

        <Route
          path="/rotina/historico"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Orientador', 'Administrativo', 'Global']}>
              <RotinaHistorico />
            </ProtectedRoute>
          }
        />

        <Route
          path="/rotina/ajustes-totais"
          element={
            <ProtectedRoute perfis={['Gestor', 'Manutenção']}>
              <RotinaAjustesTotais />
            </ProtectedRoute>
          }
        />

        <Route
          path="/atividades"
          element={
            <ProtectedRoute perfis={PERFIS_MODULO_ATIVIDADES}>
              <AtividadesCadastro />
            </ProtectedRoute>
          }
        />

        <Route
          path="/atividades/chamada"
          element={
            <ProtectedRoute perfis={PERFIS_MODULO_ATIVIDADES}>
              <AtividadesChamada />
            </ProtectedRoute>
          }
        />

        <Route
          path="/atividades/grade"
          element={
            <ProtectedRoute perfis={PERFIS_MODULO_ATIVIDADES}>
              <AtividadesGrade />
            </ProtectedRoute>
          }
        />

        <Route
          path="/atividades/conteudo"
          element={
            <ProtectedRoute perfis={PERFIS_MODULO_ATIVIDADES}>
              <AtividadesConteudo />
            </ProtectedRoute>
          }
        />

        <Route
          path="/atividades/relatorios"
          element={
            <ProtectedRoute perfis={PERFIS_MODULO_ATIVIDADES}>
              <AtividadesRelatorios />
            </ProtectedRoute>
          }
        />

        <Route
          path="/atividades/conferencia-sisa"
          element={
            <ProtectedRoute perfis={PERFIS_MODULO_ATIVIDADES}>
              <AtividadesConferenciaSisa />
            </ProtectedRoute>
          }
        />

        <Route
          path="/atividades/contribuintes"
          element={<Navigate to="/conviventes/contribuintes" replace />}
        />

        <Route
          path="/atividades/boletim"
          element={
            <ProtectedRoute perfis={PERFIS_MODULO_ATIVIDADES}>
              <CriarBoletim />
            </ProtectedRoute>
          }
        />

        <Route
          path="/atividades/calendario"
          element={
            <ProtectedRoute perfis={PERFIS_MODULO_ATIVIDADES}>
              <CriarCalendario />
            </ProtectedRoute>
          }
        />

        <Route
          path="/atividades/pontos-brindes"
          element={
            <ProtectedRoute perfis={PERFIS_MODULO_ATIVIDADES}>
              <AtividadesPontosBrindes />
            </ProtectedRoute>
          }
        />

        <Route
          path="/avisos"
          element={
            <ProtectedRoute>
              <Avisos />
            </ProtectedRoute>
          }
        />

        <Route
          path="/relatorios/cadastros-novos"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Orientador', 'Administrativo', 'Global']}>
              <RelatorioCadastrosNovos />
            </ProtectedRoute>
          }
        />

        <Route
          path="/relatorios/avaliacao-mensal"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Orientador', 'Administrativo', 'Global']}>
              <RelatorioAvaliacaoMensal />
            </ProtectedRoute>
          }
        />

        <Route
          path="/relatorios/presenca-ausencia"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Orientador', 'Administrativo', 'Global']}>
              <RelatorioPresencaAusencia />
            </ProtectedRoute>
          }
        />

        <Route
          path="/relatorios/config-operacional"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Global', 'Manutenção']}>
              <RelatoriosConfigOperacional />
            </ProtectedRoute>
          }
        />

        <Route
          path="/relatorios"
          element={
            <ProtectedRoute>
              <Relatorios />
            </ProtectedRoute>
          }
        />

        <Route
          path="/historico-legado"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Orientador', 'Administrativo', 'Global']}>
              <HistoricoLegado />
            </ProtectedRoute>
          }
        />

        <Route
          path="/historico-legado/rotina"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Orientador', 'Administrativo', 'Global']}>
              <HistoricoLegado />
            </ProtectedRoute>
          }
        />

        <Route
          path="/historico-legado/rotina/presencas"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Orientador', 'Administrativo', 'Global']}>
              <RelatorioPresencaLegado />
            </ProtectedRoute>
          }
        />

        <Route
          path="/usuarios"
          element={
            <ProtectedRoute perfis={['Gestor', 'Global', PERFIL_ADM_GLOBAL, ...PERFIS_ADM_COMPRAS_SEDE]}>
              <Usuarios />
            </ProtectedRoute>
          }
        />

        <Route
          path="/compras"
          element={
            <ProtectedRoute>
              <Compras />
            </ProtectedRoute>
          }
        />

        <Route
          path="/documentos-assinatura"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Administrativo', PERFIL_ADM_COMPRAS_INFRAESTRUTURA, 'Manutenção']}>
              <DocumentosAssinatura />
            </ProtectedRoute>
          }
        />

        <Route
          path="/compras/aguardando-assinatura"
          element={
            <ProtectedRoute perfis={[...PERFIS_ADM_COMPRAS_SEDE, 'Manutenção']}>
              <ComprasAguardandoAssinatura />
            </ProtectedRoute>
          }
        />

        <Route
          path="/compras/fila-nf-pagamento"
          element={
            <ProtectedRoute perfis={[PERFIL_ADM_COMPRAS_INFRAESTRUTURA, 'Manutenção']}>
              <ComprasFilaInfra modo="nf" />
            </ProtectedRoute>
          }
        />

        <Route
          path="/compras/fila-nf-pagamento-suprimentos"
          element={
            <ProtectedRoute perfis={[PERFIL_ADM_COMPRAS_SUPRIMENTOS, 'Manutenção']}>
              <ComprasFilaInfra modo="nf-suprimentos" />
            </ProtectedRoute>
          }
        />

        <Route
          path="/compras/fila-concluidos-infra"
          element={<Navigate to="/compras?visao=concluidos" replace />}
        />

        <Route
          path="/compras/documentos-assinados"
          element={
            <ProtectedRoute perfis={['Manutenção']}>
              <ComprasDocumentosAssinados />
            </ProtectedRoute>
          }
        />

        <Route
          path="/compras/novo/:tipo"
          element={
            <ProtectedRoute>
              <ComprasPedidoNovo />
            </ProtectedRoute>
          }
        />

        <Route
          path="/compras/pedidos/:pedidoId"
          element={
            <ProtectedRoute>
              <ComprasPedido />
            </ProtectedRoute>
          }
        />

        <Route
          path="/nfp"
          element={
            <ProtectedRoute perfis={PERFIS_NFP_GESTAO}>
              <NfpCreditos />
            </ProtectedRoute>
          }
        />

        <Route
          path="/nfp/cadastro/agentes"
          element={
            <ProtectedRoute perfis={PERFIS_NFP_GESTAO}>
              <NfpAgentes />
            </ProtectedRoute>
          }
        />

        <Route
          path="/nfp/cadastro/doadores"
          element={
            <ProtectedRoute perfis={PERFIS_NFP_GESTAO}>
              <NfpDoadores />
            </ProtectedRoute>
          }
        />

        <Route
          path="/nfp/cadastro/cnpjs"
          element={
            <ProtectedRoute perfis={PERFIS_NFP_GESTAO}>
              <NfpCnpjs />
            </ProtectedRoute>
          }
        />

        <Route
          path="/nfp/leitura-cupons"
          element={
            <ProtectedRoute perfis={PERFIS_NFP_LEITURA_CUPONS}>
              <NfpLeituraCupons />
            </ProtectedRoute>
          }
        />

        <Route
          path="/nfp/envio-sefaz"
          element={
            <ProtectedRoute perfis={PERFIS_NFP_ENVIO_SEFAZ}>
              <NfpEnvioSefaz />
            </ProtectedRoute>
          }
        />

        <Route
          path="/nfp/conferencia-sefaz"
          element={
            <ProtectedRoute perfis={PERFIS_NFP_GESTAO}>
              <NfpConferenciaSefaz />
            </ProtectedRoute>
          }
        />

        <Route
          path="/nfp/metas"
          element={
            <ProtectedRoute perfis={PERFIS_NFP_GESTAO}>
              <NfpMetas />
            </ProtectedRoute>
          }
        />

        <Route
          path="/nfp/relatorios"
          element={
            <ProtectedRoute perfis={PERFIS_NFP_GESTAO}>
              <NfpRelatorios />
            </ProtectedRoute>
          }
        />

        <Route
          path="/nfp/relatorios/cupons"
          element={
            <ProtectedRoute perfis={PERFIS_NFP_GESTAO}>
              <RelatorioNfpCupons />
            </ProtectedRoute>
          }
        />

        <Route
          path="/nfp/relatorios/rateio-consolidado"
          element={
            <ProtectedRoute perfis={PERFIS_NFP_GESTAO}>
              <RelatorioNfpRateioConsolidado />
            </ProtectedRoute>
          }
        />

        <Route
          path="/nfp/relatorios/rateio-detalhado"
          element={
            <ProtectedRoute perfis={PERFIS_NFP_GESTAO}>
              <RelatorioNfpRateioDetalhado />
            </ProtectedRoute>
          }
        />

        <Route
          path="/organizacao"
          element={
            <ProtectedRoute perfis={['Gestor', 'Global']}>
              <Organizacao />
            </ProtectedRoute>
          }
        />

        <Route
          path="/gestao-global"
          element={
            <ProtectedRoute perfis={['Gestor', 'Global']}>
              <GestaoGlobal />
            </ProtectedRoute>
          }
        />

        <Route
          path="/cobrancas"
          element={
            <ProtectedRoute perfis={['Manutenção']}>
              <Cobrancas />
            </ProtectedRoute>
          }
        />

        <Route
          path="/admin/cobrancas"
          element={
            <ProtectedRoute perfis={['Manutenção']}>
              <CobrancasAdmin />
            </ProtectedRoute>
          }
        />

        <Route
          path="/convenio-sisa"
          element={
            <ProtectedRoute perfis={['Gestor', 'Técnico', 'Administrativo', 'Global']}>
              <ConvenioSisa />
            </ProtectedRoute>
          }
        />

        <Route
          path="/suporte"
          element={
            <ProtectedRoute>
              <Suporte />
            </ProtectedRoute>
          }
        />
      </Routes>
      <AusenciaJustificadaAlerta />
      <AlertaPresencaOperacional />
      <AlertaFilaAssinatura />
      <AlertaFilaDocumentosAssinatura />
      <AlertaFilaInfra />
      <AlertaFilaExtrato />
      <AlertaContratoAssinado />
    </>
  );
}

export default function AppRouter() {
  const { pathname } = useLocation();

  if (deveExibirManutencaoProgramada(pathname)) {
    return (
      <Routes>
        <Route path="*" element={<ManutencaoProgramada />} />
      </Routes>
    );
  }

  return <RotasAplicacao />;
}
