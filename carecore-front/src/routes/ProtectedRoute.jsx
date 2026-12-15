import { Navigate, useLocation, useNavigate } from 'react-router-dom';

import ChatFlutuante from '../components/ChatFlutuante';
import BannerConferenciaNfpPrazo from '../components/BannerConferenciaNfpPrazo';
import { useAuth } from '../context/AuthContext';
import {
  manutencaoProgramadaAtiva,
  MENSAGEM_LOGIN_BLOQUEADO_MANUTENCAO,
  usuarioPodeAcessarDuranteManutencao,
} from '../config/manutencao';
import {
  normalizarPerfilRbac,
  rotaEhLeituraCuponsNfp,
  rotaEhModuloAtividades,
  rotaEhDocumentosAssinatura,
  rotaEhModuloCompras,
  rotaEhModuloNfp,
  rotaInicialPosLogin,
  rotaPermitidaAdmCompras,
  rotaPermitidaAdmGlobal,
  rotaPermitidaAdmPedidos,
  usuarioEhAdmCompras,
  usuarioEhAdmComprasInfraestrutura,
  usuarioEhAdmGlobal,
  usuarioEhAdmPedidos,
  usuarioEhAdmProducao,
  usuarioEhOficineiro,
  usuarioPodeGestaoNfp,
  usuarioPodeVerCompras,
  usuarioPodeAcessarNfp,
  usuarioGlobalAssinaOrcamento,
} from '../utils/rbacUtils';
import {
  rotaEhFinanceiro,
  usuarioOrganizacaoFinanceira,
} from '../utils/orgPacoteUtils';

const PERFIS_LEGADOS = {
  Gestao: 'Gestor',
  Gestão: 'Gestor',
  Gerente: 'Gestor',
  Tecnico: 'Técnico',
  Executivo: 'Global',
  Oficineiro: 'Oficineiro(a)',
};

function normalizarPerfil(perfil) {
  if (!perfil) {
    return '';
  }

  return PERFIS_LEGADOS[perfil] || normalizarPerfilRbac(perfil);
}

export default function ProtectedRoute({
  children,
  perfis = [],
}) {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const {
    usuario,
    loading,
  } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="bg-white p-6 rounded-xl shadow border border-gray-100">
          <div className="animate-pulse text-gray-600 text-sm">
            Validando sessão...
          </div>
        </div>
      </div>
    );
  }

  if (!usuario) {
    return <Navigate to="/" replace />;
  }

  const orgFinanceira = usuarioOrganizacaoFinanceira(usuario);
  const rotaOrganizacao = pathname === '/organizacao';

  if (orgFinanceira && !rotaEhFinanceiro(pathname) && !rotaOrganizacao) {
    return <Navigate to="/financeiro/dashboard" replace />;
  }

  if (!orgFinanceira && rotaEhFinanceiro(pathname)) {
    return <Navigate to={rotaInicialPosLogin(usuario)} replace />;
  }

  if (
    manutencaoProgramadaAtiva()
    && !usuarioPodeAcessarDuranteManutencao(usuario)
  ) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4">
        <div className="bg-white p-8 rounded-xl shadow-xl border border-amber-100 max-w-md text-center">
          <h1 className="text-xl font-bold text-amber-700">
            Manutenção programada
          </h1>

          <p className="mt-3 text-sm text-gray-600">
            {MENSAGEM_LOGIN_BLOQUEADO_MANUTENCAO}
          </p>
        </div>
      </div>
    );
  }

  if (usuarioEhOficineiro(usuario) && !rotaEhModuloAtividades(pathname)) {
    return <Navigate to="/atividades/chamada" replace />;
  }

  if (usuarioEhAdmProducao(usuario) && !rotaEhLeituraCuponsNfp(pathname)) {
    return <Navigate to="/nfp/leitura-cupons" replace />;
  }

  if (usuarioEhAdmPedidos(usuario) && !rotaPermitidaAdmPedidos(pathname)) {
    return <Navigate to="/compras" replace />;
  }

  if (usuarioEhAdmCompras(usuario) && !rotaPermitidaAdmCompras(pathname)) {
    return <Navigate to="/compras" replace />;
  }

  if (usuarioEhAdmGlobal(usuario) && !rotaPermitidaAdmGlobal(pathname)) {
    return <Navigate to="/nfp" replace />;
  }

  if (rotaEhModuloNfp(pathname) && !usuarioPodeAcessarNfp(usuario) && usuario.is_manutencao !== true) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4">
        <div className="bg-white p-8 rounded-xl shadow-xl border border-red-100 max-w-md text-center">
          <h1 className="text-xl font-bold text-red-600">
            Acesso negado
          </h1>
          <p className="mt-3 text-sm text-gray-600">
            Você não possui permissão para o módulo NFP.
          </p>
          <button
            type="button"
            onClick={() => navigate(rotaInicialPosLogin(usuario))}
            className="mt-6 inline-flex items-center justify-center rounded-xl bg-brand px-5 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-brandDark transition-colors"
          >
            Voltar
          </button>
        </div>
      </div>
    );
  }

  if (rotaEhModuloCompras(pathname) && !usuarioPodeVerCompras(usuario) && usuario.is_manutencao !== true) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4">
        <div className="bg-white p-8 rounded-xl shadow-xl border border-red-100 max-w-md text-center">
          <h1 className="text-xl font-bold text-red-600">
            Acesso negado
          </h1>
          <p className="mt-3 text-sm text-gray-600">
            Você não possui permissão para o módulo Compras.
          </p>
          <button
            type="button"
            onClick={() => navigate(rotaInicialPosLogin(usuario))}
            className="mt-6 inline-flex items-center justify-center rounded-xl bg-brand px-5 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-brandDark transition-colors"
          >
            Voltar
          </button>
        </div>
      </div>
    );
  }

  const perfilDaRota = perfis.map(normalizarPerfil).includes(normalizarPerfil(usuario.perfil_acesso));
  const globalAssinaNestaRota = (
    pathname === '/compras/aguardando-assinatura'
    || pathname === '/compras/documentos-assinados'
    || rotaEhDocumentosAssinatura(pathname)
  ) && usuarioGlobalAssinaOrcamento(usuario);
  const infraDocsAssinatura = rotaEhDocumentosAssinatura(pathname)
    && usuarioEhAdmComprasInfraestrutura(usuario);

  if (
    perfis.length > 0 &&
    usuario.is_manutencao !== true &&
    !perfilDaRota &&
    !globalAssinaNestaRota &&
    !infraDocsAssinatura
  ) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4">
        <div className="bg-white p-8 rounded-xl shadow-xl border border-red-100 max-w-md text-center">
          <h1 className="text-xl font-bold text-red-600">
            Acesso negado
          </h1>

          <p className="mt-3 text-sm text-gray-600">
            Você não possui permissão para acessar este módulo.
          </p>

          <button
            type="button"
            onClick={() => navigate(rotaInicialPosLogin(usuario))}
            className="mt-6 inline-flex items-center justify-center rounded-xl bg-brand px-5 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-brandDark transition-colors"
          >
            Voltar
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="carecore-premium-frame">
      <div className="flex min-h-0 w-full flex-col overflow-hidden">
        {usuarioPodeGestaoNfp(usuario) && (
          <div className="shrink-0 px-4 pt-3 md:px-6">
            <BannerConferenciaNfpPrazo usuario={usuario} />
          </div>
        )}
        {children}
      </div>
      <ChatFlutuante />
    </div>
  );
}
