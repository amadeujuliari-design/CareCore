// === INÍCIO DA SEÇÃO 1: IMPORTAÇÕES E ESTADOS INICIAIS ===
import { useState, useEffect, useRef, useMemo } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import Sidebar from './Sidebar';
import ConviventesLista from './components/conviventes/ConviventesLista';
import ModalCamera from './components/conviventes/ModalCamera';
import ModalCarteirinha from './components/conviventes/ModalCarteirinha';
import ModalFichaCompleta from './components/conviventes/ModalFichaCompleta';
import ModalImpressaoFormularioPia from './components/conviventes/ModalImpressaoFormularioPia';
import ModalOpcaoCabecalhoPia from './components/conviventes/ModalOpcaoCabecalhoPia';
import ProntuarioCabecalho from './components/conviventes/ProntuarioCabecalho';
import ProntuarioDocumentos from './components/conviventes/ProntuarioDocumentos';
import ProntuarioFluxo from './components/conviventes/ProntuarioFluxo';
import ProntuarioHistorico from './components/conviventes/ProntuarioHistorico';
import ProntuarioPia from './components/conviventes/ProntuarioPia';
import ProntuarioPessoais from './components/conviventes/ProntuarioPessoais';
import CriarAlunoResumo from './components/conviventes/CriarAlunoResumo';
import ProntuarioSaude from './components/conviventes/ProntuarioSaude';
import ProntuarioSensiveis from './components/conviventes/ProntuarioSensiveis';
import ProntuarioSocial from './components/conviventes/ProntuarioSocial';
import BannerSomenteLeituraGlobal from './components/BannerSomenteLeituraGlobal';
import ModalAlertaOk from './components/ModalAlertaOk';
import { AppShell, MainShell, PageHeader, ScrollArea } from './components/PremiumUI';
import {
  corrigirDataInclusaoNoFormulario,
  criarEstadoInicialConvivente,
  formatarDadosConviventeParaTela,
  formatarNumeroNIS,
  montarPayloadProntuario,
  statusConviventeClasse,
  validarCampoProntuario,
  validarProntuarioAntesSalvar,
} from './utils/conviventesProntuarioUtils';
import { obterMensagemErro } from './utils/usuariosUtils';
import {
  useDeviceInfo,
} from './hooks/useDeviceInfo';
import { useConviventesLista, usuarioEhTecnico } from './hooks/useConviventesLista';
import { usePermissoesProntuario } from './hooks/usePermissoesProntuario';
import { useProntuarioDocumentos } from './hooks/useProntuarioDocumentos';
import { useProntuarioHistorico } from './hooks/useProntuarioHistorico';
import { useProntuarioImpressao } from './hooks/useProntuarioImpressao';
import { useProntuarioPia } from './hooks/useProntuarioPia';
import { useTokenIdentity } from './hooks/useTokenIdentity';
import {
  formatarCEP,
  formatarCPF,
  formatarTelefone,
} from './utils/conviventesUtils';
import { abrirPreviewHtml } from './utils/imprimirRelatorio';
import { montarHtmlPiaCompleto } from './utils/piaCompletoPrint';
import { montarHtmlFormularioPia } from './utils/piaFormularioPrint';
import { agruparRegistrosPiaConvivente } from './utils/piaEvolucaoPrint';
import { obterLogoRelatorioDataUrl } from './utils/relatorioIdentidadePrint';
import {
  atualizarConviventeProntuario,
  carregarDadosAuxiliaresProntuario,
  carregarListaConviventesCadastro,
  carregarResumoCompletoConviventes,
  criarConviventeProntuario,
  excluirConviventeSemVinculos,
  obterConviventeProntuario,
} from './services/conviventesProntuarioService';
import { consultarCep } from './services/cepService';
import { useConfigOperacional } from './hooks/useConfigOperacional';
import api from './services/api';
import { abasOcultasProntuario, menuOcultoNoProjeto, projetoEhCriarETocar, projetoOcultaCofreSenhas, projetoOcultaSisa, projetoUsaFamilias, rotulosAcomodacao, rotulosPessoa } from './utils/projetoPari';

const BNMP_PORTAL_URL = 'https://portalbnmp.cnj.jus.br/#/captcha/';
const TIPO_DOC_CONSULTA_BNMP = 'Consulta BNMP';

export default function Conviventes() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const token = localStorage.getItem('@CareCore:token');
  const deviceInfo = useDeviceInfo();
  const { payload: usuarioPayload, perfilUsuario, idUsuarioLogado } = useTokenIdentity(token);
  const { config: configOperacional, nomeProjeto } = useConfigOperacional();
  const projetoPari = projetoUsaFamilias(nomeProjeto);
  const rotulosPess = rotulosPessoa(nomeProjeto);
  const abasOcultas = useMemo(() => abasOcultasProntuario(nomeProjeto), [nomeProjeto]);
  const ocultarCofre = projetoOcultaCofreSenhas(nomeProjeto);
  const projetoCriar = projetoEhCriarETocar(nomeProjeto);

  // Dados Principais
  const [conviventes, setConviventes] = useState([]);
  const [turmasPorAluno, setTurmasPorAluno] = useState({});
  const [loading, setLoading] = useState(true);
  const [erro, setErro] = useState('');
  const [alertaOk, setAlertaOk] = useState({ aberto: false, titulo: 'Atenção', mensagem: '' });
  const [sucesso, setSucesso] = useState('');
  const [quartos, setQuartos] = useState([]);
  const [familiasPari, setFamiliasPari] = useState([]);
  const [proximoCodigoFamilia, setProximoCodigoFamilia] = useState('');
  const [vinculoFamiliar, setVinculoFamiliar] = useState('');
  const [vinculoFamiliarOriginal, setVinculoFamiliarOriginal] = useState('');

  // Dados do Cérebro de Ocorrências e Histórico
  const [listaTecnicos, setListaTecnicos] = useState([]);
  const [historicoMotivos, setHistoricoMotivos] = useState([]);
  const [origensEncaminhamento, setOrigensEncaminhamento] = useState([]);

  // Validações
  const [errosValidacao, setErrosValidacao] = useState({
    email_pessoal: '', cpf: '', cep: '', telefone_celular: '', contato_emergencia_telefone: ''
  });

  // Controles de Tela
  const [telaAtual, setTelaAtual] = useState('lista'); 
  const [abaAtual, setAbaAtual] = useState('pessoais'); 
  const [editandoId, setEditandoId] = useState(null);
  const [statusOriginal, setStatusOriginal] = useState('Ativo');
  
  const [termoPesquisa, setTermoPesquisa] = useState('');
  const [filtroStatus, setFiltroStatus] = useState('Ativo'); 
  const [filtroLeito, setFiltroLeito] = useState('Todos');
  const [paginaConviventes, setPaginaConviventes] = useState(1);

  const scrollAreaRef = useRef(null);
  const snapshotSalvoRef = useRef(null);
  const abrirQueryProcessadoRef = useRef('');

  const estadoInicial = useMemo(() => criarEstadoInicialConvivente(), []);
  const [formData, setFormData] = useState(estadoInicial);
  const [mostrarSenhaEmail, setMostrarSenhaEmail] = useState(false);
  const [mostrarSenhaGovbr, setMostrarSenhaGovbr] = useState(false);
  const [salvandoProntuario, setSalvandoProntuario] = useState(false);
  const [piaEvolucaoModalAberto, setPiaEvolucaoModalAberto] = useState(false);
  const [formularioPiaImpressao, setFormularioPiaImpressao] = useState(null);
  const [numeroProntuarioEdicao, setNumeroProntuarioEdicao] = useState(null);
  const [imprimindoPiaEvolucao, setImprimindoPiaEvolucao] = useState(false);
  const {
    evolucoesPorRegistroPia,
    formPia,
    formularioPiaEdicao,
    formularioPiaEvolucao,
    loadingPia,
    piaCarregadoPara,
    prepararEdicaoPia,
    cancelarEdicaoPia,
    prepararEvolucaoPia,
    prepararNovoPiaPrincipal,
    registroPiaMaisRecente,
    registrosPia,
    registrosPiaPrincipais,
    salvandoPia,
    setFormPia,
    temasEvolucaoPia,
    carregarRegistrosPia,
    handleSalvarRegistroPia,
    resetarPia,
    carregarMaisRegistrosPia,
    piaTemMais,
    totalRegistrosPia,
    handleExcluirEvolucaoPia,
    alertaSubtituloPia,
    fecharAlertaSubtituloPia,
    excluindoPiaId,
  } = useProntuarioPia({ editandoId, setErro, setSucesso });

  const {
    somenteLeitura,
    usuarioPodeGerenciarDocumentosRestritos,
    usuarioPodeEnviarDocumentosRestritos,
    podeMudarStatus,
    podeCriarHistoricoConvivente,
    podeEditarHistoricoConvivente,
    podeGerenciarPiaConvivente,
    podeExcluirEvolucaoPia,
    podeEditarAcomodacao,
  } = usePermissoesProntuario({
    perfilUsuario,
    usuario: usuarioPayload,
    idUsuarioLogado,
    editandoId,
    tecnicoId: formData.tecnico_id,
  });
  const {
    abrirCamera,
    abrirConsultaBnmp,
    arquivoSelecionado,
    cameraAberta,
    canvasRef,
    capturarFoto,
    carregarDocumentos,
    carregarMaisDocumentos,
    documentosTemMais,
    totalDocumentos,
    documentoConsultaBnmp,
    documentoSensivelSelecionado,
    documentos,
    enviarPdfConsultaBnmp,
    fecharCamera,
    fotoPerfilData,
    handleExcluirDocumento,
    handleRemoverFotoPerfil,
    handleUploadDocumento,
    loadingDocs,
    resetarDocumentosProntuario,
    salvandoConsultaBnmp,
    setArquivoSelecionado,
    setDocumentoSensivelSelecionado,
    setTipoDocumentoSelecionado,
    tipoDocumentoSelecionado,
    videoRef,
  } = useProntuarioDocumentos({
    bnmpPortalUrl: BNMP_PORTAL_URL,
    editandoId,
    deviceInfo,
    tipoDocConsultaBnmp: TIPO_DOC_CONSULTA_BNMP,
    usuarioPodeEnviarDocumentosRestritos,
    usuarioPodeGerenciarDocumentosRestritos,
    setErro,
    setSucesso,
    setFormData,
    carregarDadosIniciais,
  });
  const fotoPerfilUrl = fotoPerfilData?.caminho_arquivo || formData.foto_url || null;
  const usuarioLogadoEhTecnico = usuarioEhTecnico(perfilUsuario);
  const podeExcluirConviventeSemVinculos =
    !somenteLeitura && (
      perfilUsuario === 'Gestor' ||
      perfilUsuario === 'Manutenção' ||
      usuarioPayload?.is_manutencao === true ||
      usuarioPayload?.is_master === true
    );
  const {
    abrirCarteirinha,
    carteirinhaAberta,
    fichaCompletaPendente,
    fotoCarteirinha,
    identidadeRelatorio,
    imprimindoFicha,
    imprimirFichaCompleta,
    setCarteirinhaAberta,
    setFichaCompletaPendente,
    setIdentidadeRelatorio,
    solicitarImpressaoFichaCompleta,
  } = useProntuarioImpressao({
    listaTecnicos,
    quartos,
    origensEncaminhamento,
  });
  const {
    aplicarFiltrosFluxo,
    aplicarFiltrosHistorico,
    aplicarFiltrosOcorrencias,
    cancelarEdicaoHistoricoConvivente,
    carregarHistoricoFluxo,
    carregarHistoricosConvivente,
    carregarMaisHistoricoFluxo,
    carregarMaisHistoricosConvivente,
    carregarMaisOcorrenciasConvivente,
    carregarOcorrencias,
    carregandoMaisFluxo,
    carregandoMaisHistorico,
    carregandoMaisOcorrencias,
    excluirHistoricoConvivente,
    filtrosFluxo,
    filtrosHistorico,
    filtrosOcorrencias,
    fluxoCarregadoPara,
    fluxoTemMais,
    ocorrenciasTemMais,
    formHistoricoConvivente,
    handleSalvarHistoricoConvivente,
    historicoEditando,
    historicoFluxo,
    historicosCarregadosPara,
    historicosConvivente,
    iniciarEdicaoHistoricoConvivente,
    loadingHistoricoFluxo,
    loadingHistoricosConvivente,
    loadingOcorrencias,
    ocorrencias,
    ocorrenciasCarregadasPara,
    resetarHistoricoProntuario,
    restaurarFiltrosFluxoPadrao,
    restaurarFiltrosHistoricoPadrao,
    restaurarFiltrosOcorrenciasPadrao,
    salvandoHistoricoConvivente,
    setFiltrosFluxo,
    setFiltrosHistorico,
    setFiltrosOcorrencias,
    setFormHistoricoConvivente,
    totalHistoricoConvivente,
    totalOcorrenciasConvivente,
  } = useProntuarioHistorico({
    editandoId,
    podeCriarHistoricoConvivente,
    setErro,
    setSucesso,
  });
// === FIM DA SEÇÃO 1 ===





// === INÍCIO DA SEÇÃO 2: CARREGAMENTO DA API E CONTROLE DE TELAS ===
  useEffect(() => {
    if (!token) { navigate('/'); return; }
    carregarDadosIniciais();
  }, [token]);

  useEffect(() => {
    setPaginaConviventes(1);
  }, [termoPesquisa, filtroStatus, filtroLeito]);

  useEffect(() => {
    if (!projetoCriar) {
      setTurmasPorAluno({});
      return undefined;
    }
    if (filtroLeito !== 'Todos') {
      setFiltroLeito('Todos');
    }
    let ativo = true;
    api.get('/api/criar/turmas-carteirinha')
      .then((resposta) => {
        if (!ativo) return;
        setTurmasPorAluno(resposta.data?.items || {});
      })
      .catch(() => {
        if (ativo) setTurmasPorAluno({});
      });
    return () => {
      ativo = false;
    };
  }, [projetoCriar, conviventes.length, telaAtual]);

  async function carregarDadosIniciais() {
    setLoading(true);
    try {
      const statusResumo = filtroStatus === 'Ativo'
        ? 'Ativo'
        : (filtroStatus === 'Todos' || filtroStatus === 'Inativos' ? null : filtroStatus);

      const { conviventes: listaInicial, quartos: quartosIniciais } = await carregarListaConviventesCadastro({
        status: statusResumo,
      });

      setConviventes(listaInicial.map(formatarDadosConviventeParaTela));
      setQuartos(quartosIniciais);

      void carregarDadosAuxiliaresProntuario().then((dados) => {
        setListaTecnicos(dados.tecnicos);
        setHistoricoMotivos(dados.motivos);
        setOrigensEncaminhamento(dados.origens || []);
        if (dados.identidade) setIdentidadeRelatorio(dados.identidade);
      });

      if (filtroStatus === 'Ativo') {
        void carregarResumoCompletoConviventes().then((listaCompleta) => {
          setConviventes(listaCompleta.map(formatarDadosConviventeParaTela));
        });
      }
    } catch {
      setErro('Erro ao sincronizar dados com o servidor.');
    } finally {
      setLoading(false);
    }
  }

  const abrirFormulario = () => {
    if (somenteLeitura) return;
    setFormData(estadoInicial);
    setMostrarSenhaEmail(false);
    setMostrarSenhaGovbr(false);
    setStatusOriginal('Ativo'); // <-- NOVO: Define a memória inicial como Ativo
    setAbaAtual('pessoais');
    setTelaAtual('form');
    setErro('');
    setErrosValidacao({ email_pessoal: '', cpf: '', cep: '', telefone_celular: '', contato_emergencia_telefone: '' });
    setEditandoId(null);
    setVinculoFamiliar('');
    setVinculoFamiliarOriginal('');
    snapshotSalvoRef.current = null;
    resetarDocumentosProntuario();
    resetarPia();
    resetarHistoricoProntuario();
  };

  const abrirParaEdicao = async (convivente) => {
    let prontuario;
    try {
      setErro('');
      prontuario = await obterConviventeProntuario(convivente.id);
    } catch (error) {
      console.error('Erro ao abrir prontuário', error);
      setErro('Não foi possível carregar o prontuário completo.');
      return;
    }

    const conviventeFormatado = formatarDadosConviventeParaTela(prontuario);
    const dadosEditados = {};
    Object.keys(estadoInicial).forEach((key) => {
      dadosEditados[key] = conviventeFormatado[key] !== null && conviventeFormatado[key] !== undefined
        ? conviventeFormatado[key]
        : '';
    });
    const dadosCorrigidos = corrigirDataInclusaoNoFormulario(dadosEditados);
    setFormData(dadosCorrigidos);
    snapshotSalvoRef.current = JSON.stringify(
      montarPayloadProntuario(dadosCorrigidos, prontuario.status || 'Ativo'),
    );
    setMostrarSenhaEmail(false);
    setMostrarSenhaGovbr(false);
    setStatusOriginal(prontuario.status || 'Ativo'); // <-- NOVO: Salva na memória o status que veio do banco
    setEditandoId(prontuario.id);
    setVinculoFamiliar(convivente.familia_id || '');
    setVinculoFamiliarOriginal(convivente.familia_id || '');
    setNumeroProntuarioEdicao(prontuario.numero_institucional ?? null);
    setAbaAtual('pessoais');
    setTelaAtual('form');
    setErro('');
    setErrosValidacao({ email_pessoal: '', cpf: '', cep: '', telefone_celular: '', contato_emergencia_telefone: '' });
    resetarPia();
    resetarHistoricoProntuario();
    carregarDocumentos(prontuario.id);
  };

  useEffect(() => {
    const abrirId = String(searchParams.get('abrir') || '').trim();
    if (!abrirId || abrirQueryProcessadoRef.current === abrirId) return undefined;
    if (loading) return undefined;
    abrirQueryProcessadoRef.current = abrirId;
    void abrirParaEdicao({ id: abrirId });
    const next = new URLSearchParams(searchParams);
    next.delete('abrir');
    setSearchParams(next, { replace: true });
    return undefined;
  }, [searchParams, loading, setSearchParams]);
// === FIM DA SEÇÃO 2 ===





// === INÍCIO DA SEÇÃO 3: WEBCAM, GED E SALVAMENTO DE FORMULÁRIO ===
  useEffect(() => {
    if (!projetoPari) return undefined;
    let ativo = true;
    api.get('/api/pari/familias')
      .then((resposta) => {
        if (!ativo) return;
        setFamiliasPari(resposta.data.familias || []);
        setProximoCodigoFamilia(resposta.data.proximo_codigo || '');
      })
      .catch(() => {});
    return () => {
      ativo = false;
    };
  }, [projetoPari]);

  useEffect(() => {
    if (!editandoId || telaAtual !== 'form') return;

    if (abaAtual === 'pia' && !podeGerenciarPiaConvivente) {
      setAbaAtual('pessoais');
      return;
    }

    if (abasOcultas.includes(abaAtual)) {
      setAbaAtual('pessoais');
      return;
    }

    if (abaAtual === 'historico' && ocorrenciasCarregadasPara !== editandoId) {
      carregarOcorrencias(editandoId);
    }

    if (abaAtual === 'historico' && historicosCarregadosPara !== editandoId) {
      carregarHistoricosConvivente(editandoId);
    }

    if (abaAtual === 'fluxo' && fluxoCarregadoPara !== editandoId) {
      carregarHistoricoFluxo(editandoId);
    }

    if (abaAtual === 'pia' && podeGerenciarPiaConvivente && piaCarregadoPara !== editandoId) {
      carregarRegistrosPia(editandoId);
    }
  }, [abaAtual, editandoId, telaAtual, ocorrenciasCarregadasPara, historicosCarregadosPara, fluxoCarregadoPara, piaCarregadoPara, podeGerenciarPiaConvivente, abasOcultas]);

  useEffect(() => {
    if (telaAtual !== 'form') return;
    scrollAreaRef.current?.scrollTo({ top: 0, behavior: 'auto' });
  }, [abaAtual, telaAtual, editandoId]);

  const buscarCep = async (cepBuscado) => {
    const cepLimpo = cepBuscado.replace(/\D/g, '');
    if (cepLimpo.length === 8) {
      try {
        const endereco = await consultarCep(cepLimpo);
        if (endereco) {
          setFormData(prev => ({
            ...prev,
            logradouro: endereco.logradouro,
            bairro: endereco.bairro,
            cidade: endereco.cidade,
            uf: endereco.uf,
          }));
          setErrosValidacao(prev => ({ ...prev, cep: '' }));
        } else {
          setErrosValidacao(prev => ({ ...prev, cep: 'CEP NÃO ENCONTRADO' }));
        }
      } catch (err) {
        console.error("Erro na busca de CEP", err);
        setErrosValidacao(prev => ({ ...prev, cep: 'NÃO FOI POSSÍVEL CONSULTAR O CEP' }));
      }
    }
  };

  const solicitarImpressaoFormularioPia = (modo) => {
    if (!editandoId) {
      setErro('Salve o prontuário antes de imprimir o formulário PIA.');
      return;
    }
    setFormularioPiaImpressao({ modo });
  };

  const executarImpressaoFormularioPia = async ({ modo, assinaturaDigital }) => {
    const logoRelatorioDataUrl = await obterLogoRelatorioDataUrl(identidadeRelatorio);
      const html = montarHtmlFormularioPia({
      convivente: formData,
      piaPrincipal: registroPiaMaisRecente,
      origensEncaminhamento,
      listaTecnicos,
      identidadeRelatorio,
      logoRelatorioDataUrl,
      modo,
      assinaturaDigital,
      configOperacional,
      nomeProjeto,
    });

    abrirPreviewHtml({
      titulo: `Formulário PIA (${modo === 'manual' ? 'preenchimento manual' : 'completo'}) - ${formData.nome_social || formData.nome_completo || rotulosPess.singular}`,
      html,
      orientacaoInicial: 'portrait',
    });
    setFormularioPiaImpressao(null);
  };

  const solicitarImpressaoPiaEvolucao = () => {
    if (!editandoId || registrosPiaPrincipais.length === 0) {
      setErro('Nenhum PIA principal disponível para impressão.');
      return;
    }
    setPiaEvolucaoModalAberto(true);
  };

  const imprimirPiaEvolucao = async (modoCabecalho) => {
    if (!editandoId || registrosPia.length === 0) {
      setErro('Nenhum PIA disponível para impressão.');
      return;
    }

    setImprimindoPiaEvolucao(true);

    try {
      const { registrosPiaPrincipais: principais, evolucoesPorRegistroPia: evolucoes } = (
        agruparRegistrosPiaConvivente(registrosPia)
      );
      const logoRelatorioDataUrl = await obterLogoRelatorioDataUrl(identidadeRelatorio);
      const html = montarHtmlPiaCompleto({
        convivente: formData,
        registrosPiaPrincipais: principais,
        evolucoesPorRegistroPia: evolucoes,
        listaTecnicos,
        origensEncaminhamento,
        identidadeRelatorio,
        logoRelatorioDataUrl,
        modoCabecalho,
        nomeProjeto,
      });

      abrirPreviewHtml({
        titulo: `Evolução do PIA - ${formData.nome_social || formData.nome_completo || rotulosPess.singular}`,
        html,
        orientacaoInicial: 'portrait',
      });
      setPiaEvolucaoModalAberto(false);
    } catch (error) {
      console.error('Erro ao imprimir evolução do PIA', error);
      setErro('Não foi possível gerar a impressão da evolução do PIA.');
    } finally {
      setImprimindoPiaEvolucao(false);
    }
  };

  const handleChange = (e) => {
    const { name, type, checked } = e.target;
    let value = e.target.value;
    
    if (name === 'cpf') value = formatarCPF(value);
    if (name === 'telefone_celular' || name === 'contato_emergencia_telefone') value = formatarTelefone(value);
    if (name === 'numero_nis') value = formatarNumeroNIS(value);
    if (name === 'cep') { 
      value = formatarCEP(value);
      if (value.length === 9) buscarCep(value);
    }
    
    if (errosValidacao[name]) setErrosValidacao(prev => ({ ...prev, [name]: '' }));

    if (name === 'status') {
      if (value === 'Bloqueado' && value !== statusOriginal) {
        if (!editandoId) {
          setErro('Salve o cadastro antes de registrar suspensão/bloqueio.');
          return;
        }
        if (!menuOcultoNoProjeto('/conviventes/acompanhamentos/suspensoes', nomeProjeto)) {
          navigate(`/conviventes/acompanhamentos/suspensoes?convivente_id=${editandoId}`);
          return;
        }
      }

      setFormData(prev => ({
        ...prev,
        status: value,
        motivo_status: ['Saída qualificada', 'Ausência justificada'].includes(value) ? value : prev.motivo_status,
      }));
      return;
    }

    setFormData({ ...formData, [name]: type === 'checkbox' ? checked : value });
  };

  const handleBlur = (e) => {
    const { name, value } = e.target;
    setErrosValidacao(prev => ({ ...prev, [name]: validarCampoProntuario(name, value) }));
  };

  const salvarProntuario = async ({ permanecerNaFicha = false, abaDestino = null, silencioso = false } = {}) => {
    if (somenteLeitura) return null;
    setErro('');
    if (!silencioso) setSucesso('');

    const validacao = validarProntuarioAntesSalvar(formData, statusOriginal, errosValidacao, {
      ocultarCofre,
      ocultarBlocosAcolhida: projetoEhCriarETocar(nomeProjeto),
    });
    if (!validacao.valido) {
      setErrosValidacao(validacao.erros);
      setErro(validacao.mensagem);
      if (validacao.abaComErro) setAbaAtual(validacao.abaComErro);
      return null;
    }

    try {
      setSalvandoProntuario(true);
      const formDataCorrigido = corrigirDataInclusaoNoFormulario(formData);
      if (formDataCorrigido.data_inclusao !== formData.data_inclusao) {
        setFormData(formDataCorrigido);
      }
      const payload = montarPayloadProntuario(formDataCorrigido, statusOriginal);
      let conviventeSalvo = null;
      if (editandoId) {
        conviventeSalvo = await atualizarConviventeProntuario(editandoId, payload);
        if (!silencioso) setSucesso('Prontuário atualizado com sucesso!');
      } else {
        conviventeSalvo = await criarConviventeProntuario(payload);
        setEditandoId(conviventeSalvo.id);
        setStatusOriginal(conviventeSalvo.status || payload.status || 'Ativo');
        if (!silencioso) setSucesso('Prontuário salvo com sucesso!');
      }

      snapshotSalvoRef.current = JSON.stringify(payload);

      if (projetoPari && conviventeSalvo?.id && vinculoFamiliar !== vinculoFamiliarOriginal) {
        try {
          const respostaFamilia = await api.post('/api/pari/familias/vincular', {
            convivente_id: conviventeSalvo.id,
            familia_id: vinculoFamiliar && vinculoFamiliar !== 'nova' ? vinculoFamiliar : null,
            nova: vinculoFamiliar === 'nova',
          });
          setVinculoFamiliar(respostaFamilia.data.familia_id || '');
          setVinculoFamiliarOriginal(respostaFamilia.data.familia_id || '');
          const codigoFamilia = respostaFamilia.data.codigo;
          if (!silencioso) {
            setSucesso(codigoFamilia
              ? `Prontuário salvo. Vínculo familiar: ${codigoFamilia}.`
              : 'Prontuário salvo. Vínculo familiar removido.');
          }
          const listaFamilias = await api.get('/api/pari/familias');
          setFamiliasPari(listaFamilias.data.familias || []);
          setProximoCodigoFamilia(listaFamilias.data.proximo_codigo || '');
        } catch (errorFamilia) {
          setErro(obterMensagemErro(errorFamilia) || 'O prontuário foi salvo, mas o vínculo familiar não.');
          return conviventeSalvo;
        }
      }

      if (conviventeSalvo?.data_inclusao) {
        const dataInclusaoServidor = String(conviventeSalvo.data_inclusao).split('T')[0];
        const dataInclusaoForm = formDataCorrigido.data_inclusao
          ? String(formDataCorrigido.data_inclusao).split('T')[0]
          : '';
        const dataPrimeiraInteracao = conviventeSalvo.data_primeira_interacao
          ? String(conviventeSalvo.data_primeira_interacao).split('T')[0]
          : formDataCorrigido.data_primeira_interacao || '';

        if (
          dataInclusaoServidor !== dataInclusaoForm
          || (dataPrimeiraInteracao && formDataCorrigido.data_primeira_interacao !== dataPrimeiraInteracao)
        ) {
          setFormData((prev) => {
            const atualizado = {
              ...prev,
              data_inclusao: dataInclusaoServidor,
              data_primeira_interacao: dataPrimeiraInteracao || prev.data_primeira_interacao,
            };
            snapshotSalvoRef.current = JSON.stringify(
              montarPayloadProntuario(atualizado, conviventeSalvo.status || statusOriginal),
            );
            return atualizado;
          });
        }
      }

      if (conviventeSalvo?.status) {
        setStatusOriginal(conviventeSalvo.status);
      }

      if (silencioso) {
        if (conviventeSalvo) {
          const conviventeFormatado = formatarDadosConviventeParaTela(conviventeSalvo);
          setConviventes((prev) => {
            const existe = prev.some((item) => item.id === conviventeFormatado.id);
            if (existe) {
              return prev.map((item) => (item.id === conviventeFormatado.id ? conviventeFormatado : item));
            }
            return [conviventeFormatado, ...prev];
          });
        }
      } else {
        await carregarDadosIniciais();
      }

      if (permanecerNaFicha) {
        if (abaDestino) setAbaAtual(abaDestino);
      } else {
        setTelaAtual('lista');
      }

      if (!silencioso) {
        setTimeout(() => setSucesso(''), 3000);
      }
      return conviventeSalvo;
    } catch (error) {
      const mensagem = obterMensagemErro(error) || 'Erro ao salvar dados no servidor.';
      setErro(mensagem);
      if (typeof mensagem === 'string' && mensagem.includes('ocorrência(s) em aberto')) {
        setAlertaOk({
          aberto: true,
          titulo: 'Ocorrências em aberto',
          mensagem,
        });
      }
      return null;
    } finally {
      setSalvandoProntuario(false);
    }
  };

  const handleImpressaoCarteirinhaOficial = (conviventeId, resultado) => {
    const total = resultado?.impressoes_carteirinha_oficiais;
    if (typeof total !== 'number') return;

    setFormData((prev) => (
      prev.id === conviventeId || editandoId === conviventeId
        ? { ...prev, impressoes_carteirinha_oficiais: total }
        : prev
    ));
    setConviventes((prev) => prev.map((item) => (
      item.id === conviventeId
        ? { ...item, impressoes_carteirinha_oficiais: total }
        : item
    )));
    setCarteirinhaAberta((prev) => (
      prev?.id === conviventeId
        ? { ...prev, impressoes_carteirinha_oficiais: total }
        : prev
    ));
  };

  const handleSalvar = async (e) => {
    e.preventDefault();
    await salvarProntuario();
  };

  const handleExcluirConviventeSemVinculos = async () => {
    if (!editandoId || !podeExcluirConviventeSemVinculos) return;

    const nomeConvivente = formData.nome_social || formData.nome_completo || `este ${rotulosPess.singularMinusculo}`;
    const confirmou = window.confirm(
      `Excluir definitivamente o cadastro de ${nomeConvivente}?\n\n` +
      `Esta ação só será aceita se o cadastro não possuir rotina, ocorrências, PIA, documentos, ${projetoOcultaSisa(nomeProjeto) ? '' : 'SISA, '}histórico ou outros vínculos operacionais. ` +
      'Se houver qualquer vínculo, o sistema bloqueará a exclusão e você deve usar a inativação/alteração de status.'
    );

    if (!confirmou) return;

    setErro('');
    setSucesso('');

    try {
      setSalvandoProntuario(true);
      await excluirConviventeSemVinculos(editandoId);
      setSucesso('Cadastro sem vínculos excluído com sucesso.');
      setTelaAtual('lista');
      setEditandoId(null);
      setVinculoFamiliar('');
      setVinculoFamiliarOriginal('');
      setAbaAtual('pessoais');
      setFormData(estadoInicial);
      setStatusOriginal('Ativo');
      snapshotSalvoRef.current = null;
      resetarDocumentosProntuario();
      resetarHistoricoProntuario();
      resetarPia();
      await carregarDadosIniciais();
    } catch (error) {
      setErro(error.response?.data?.detail || 'Não foi possível excluir o cadastro.');
    } finally {
      setSalvandoProntuario(false);
    }
  };

  const trocarAbaComSalvamento = async (novaAba) => {
    if (novaAba === abaAtual || salvandoProntuario) return;

    if (somenteLeitura) {
      setErro('');
      setAbaAtual(novaAba);
      return;
    }

    const payloadAtual = JSON.stringify(montarPayloadProntuario(formData, statusOriginal));
    if (editandoId && snapshotSalvoRef.current === payloadAtual) {
      setErro('');
      setAbaAtual(novaAba);
      return;
    }

    const conviventeSalvo = await salvarProntuario({
      permanecerNaFicha: true,
      abaDestino: novaAba,
      silencioso: true,
    });

    if (conviventeSalvo) {
      setErro('');
    } else {
      setAbaAtual(novaAba);
    }
  };

  const obterLocalizacaoLeito = (leitoId) => {
    const rotulos = rotulosAcomodacao(nomeProjeto);
    if (!leitoId) return <span className="text-gray-400 text-xs">{rotulos.apenasDiurno}</span>;
    for (let q of quartos) {
      const leitoEncontrado = q.leitos?.find(l => l.id === leitoId);
      if (leitoEncontrado) return <span className="text-xs bg-blue-50 text-brand font-semibold px-2 py-1 rounded border border-blue-100">{q.nome} - {leitoEncontrado.identificacao}</span>;
    }
    return <span className="text-gray-400 text-xs">Carregando {rotulos.leitoMinusculo}...</span>;
  };

// === FIM DA SEÇÃO 3 ===





{/* === INÍCIO DA SEÇÃO 4: ESTRUTURA VISUAL PRINCIPAL E TELA DE LISTAGEM === */}
  const {
    conviventesFiltrados,
    conviventesVisiveis,
    exibindoApenasAtivos,
    indiceInicialConviventes,
    indiceFinalConviventes,
    paginaConviventesSegura,
    totalPaginasConviventes,
    irParaPaginaConviventes,
  } = useConviventesLista({
    conviventes,
    termoPesquisa,
    filtroStatus,
    filtroLeito,
    paginaConviventes,
    setPaginaConviventes,
    idUsuarioLogado,
    perfilUsuario,
  });
  const conviventeAtual = editandoId ? conviventes.find(c => c.id === editandoId) : null;

  return (
    <AppShell>
      <Sidebar />

      <MainShell>
        <PageHeader
          eyebrow="Assistência"
          title={rotulosPess.moduloTitulo}
          subtitle={rotulosPess.moduloSubtitulo}
          icon="◇"
        />

        <ScrollArea ref={scrollAreaRef}>
          <div className="w-full max-w-7xl mx-auto">
          {somenteLeitura && (
            <BannerSomenteLeituraGlobal modulo={rotulosPess.bannerModulo} />
          )}
          {erro && telaAtual === 'lista' && <div className="bg-red-50 text-red-600 p-4 rounded-xl text-sm mb-6 font-semibold border border-red-100 flex items-center gap-2">! {erro}</div>}
          {sucesso && telaAtual === 'lista' && <div className="bg-green-50 text-green-700 p-4 rounded-xl text-sm mb-6 font-semibold border border-green-100 flex items-center gap-2">{sucesso}</div>}

          {/* TELA DE LISTAGEM */}
          {telaAtual === 'lista' && (
            <ConviventesLista
              loading={loading}
              conviventesFiltrados={conviventesFiltrados}
              conviventesVisiveis={conviventesVisiveis}
              exibindoApenasAtivos={exibindoApenasAtivos}
              termoPesquisa={termoPesquisa}
              setTermoPesquisa={setTermoPesquisa}
              filtroStatus={filtroStatus}
              setFiltroStatus={setFiltroStatus}
              filtroLeito={filtroLeito}
              setFiltroLeito={setFiltroLeito}
              indiceInicialConviventes={indiceInicialConviventes}
              indiceFinalConviventes={indiceFinalConviventes}
              paginaConviventesSegura={paginaConviventesSegura}
              totalPaginasConviventes={totalPaginasConviventes}
              irParaPaginaConviventes={irParaPaginaConviventes}
              idUsuarioLogado={idUsuarioLogado}
              usuarioTecnico={usuarioLogadoEhTecnico}
              abrirFormulario={abrirFormulario}
              abrirParaEdicao={abrirParaEdicao}
              obterLocalizacaoLeito={obterLocalizacaoLeito}
              statusConviventeClasse={statusConviventeClasse}
              somenteLeitura={somenteLeitura}
              turmasPorAluno={turmasPorAluno}
            />
          )}
{/* === FIM DA SEÇÃO 4 === */}





{/* === INÍCIO DA SEÇÃO 5: CABEÇALHO DO FORMULÁRIO E ABA 1 (PESSOAIS E STATUS) === */}
          {telaAtual === 'form' && (
            <div className="bg-white rounded-3xl shadow-sm border border-slate-100 overflow-hidden mb-8">
              
              {editandoId && (() => {
                const atual = conviventes.find((item) => item.id === editandoId);
                const familiares = atual?.familia_codigo
                  ? conviventes.filter((item) => item.familia_codigo === atual.familia_codigo)
                  : [];
                if (familiares.length < 2) return null;
                return (
                  <div className="flex flex-wrap items-center gap-2 border-b border-slate-100 bg-slate-50 px-5 py-3">
                    <span className="text-xs font-black uppercase tracking-wide text-brand">Família {atual.familia_codigo}</span>
                    {familiares.map((familiar) => (
                      <button
                        key={familiar.id}
                        type="button"
                        onClick={() => abrirParaEdicao(familiar)}
                        className={`rounded-full px-3 py-1 text-xs font-bold ${familiar.id === editandoId ? 'bg-brand text-white' : 'bg-white text-slate-700 border border-slate-200'}`}
                      >
                        {familiar.nome_social || familiar.nome_completo}
                      </button>
                    ))}
                  </div>
                );
              })()}

              <ProntuarioCabecalho
                abaAtual={abaAtual}
                editandoId={editandoId}
                formData={formData}
                perfilUsuario={perfilUsuario}
                podeGerenciarPiaConvivente={podeGerenciarPiaConvivente}
                somenteLeitura={somenteLeitura}
                salvandoProntuario={salvandoProntuario}
                conviventeAtual={conviventeAtual}
                abrirCarteirinha={abrirCarteirinha}
                solicitarImpressaoFichaCompleta={solicitarImpressaoFichaCompleta}
                podeExcluirConviventeSemVinculos={podeExcluirConviventeSemVinculos}
                excluirConviventeSemVinculos={handleExcluirConviventeSemVinculos}
                setTelaAtual={setTelaAtual}
                trocarAbaComSalvamento={trocarAbaComSalvamento}
                abasOcultas={abasOcultas}
                ocultarCofre={ocultarCofre}
              />

              <form onSubmit={handleSalvar}>
                <fieldset disabled={somenteLeitura} className="min-w-0 border-0 p-0 m-0">
                <div className="p-5 min-h-[300px]">
                  
                  {abaAtual === 'pessoais' && (
                    <ProntuarioPessoais
                      editandoId={editandoId}
                      formData={formData}
                      fotoPerfilUrl={fotoPerfilUrl}
                      listaTecnicos={listaTecnicos}
                      origensEncaminhamento={origensEncaminhamento}
                      historicoMotivos={historicoMotivos}
                      statusOriginal={statusOriginal}
                      podeMudarStatus={podeMudarStatus}
                      errosValidacao={errosValidacao}
                      quartos={quartos}
                      podeEditarLeitoPeloProntuario={podeEditarAcomodacao}
                      handleChange={handleChange}
                      handleBlur={handleBlur}
                      handleRemoverFotoPerfil={handleRemoverFotoPerfil}
                      trocarAbaComSalvamento={trocarAbaComSalvamento}
                      setFormData={setFormData}
                      setErrosValidacao={setErrosValidacao}
                      vinculoFamiliar={projetoPari ? {
                        valor: vinculoFamiliar,
                        onChange: setVinculoFamiliar,
                        familias: familiasPari,
                        proximoCodigo: proximoCodigoFamilia,
                      } : null}
                    />
                  )}
                  {abaAtual === 'pessoais' && projetoEhCriarETocar(nomeProjeto) && (
                    <CriarAlunoResumo alunoId={editandoId} aluno={formData} />
                  )}
{/* === FIM DA SEÇÃO 5 === */}





{/* === INÍCIO DA SEÇÃO 6: DEMAIS ABAS, MODAL E FUNÇÕES AUXILIARES === */}
                  {abaAtual === 'historico' && !abasOcultas.includes('historico') && (
                    <ProntuarioHistorico
                      editandoId={editandoId}
                      formHistoricoConvivente={formHistoricoConvivente}
                      setFormHistoricoConvivente={setFormHistoricoConvivente}
                      historicoEditando={historicoEditando}
                      salvandoHistoricoConvivente={salvandoHistoricoConvivente}
                      podeCriarHistoricoConvivente={podeCriarHistoricoConvivente}
                      podeEditarHistoricoConvivente={podeEditarHistoricoConvivente}
                      loadingHistoricosConvivente={loadingHistoricosConvivente}
                      historicosConvivente={historicosConvivente}
                      totalHistoricoConvivente={totalHistoricoConvivente}
                      filtrosHistorico={filtrosHistorico}
                      setFiltrosHistorico={setFiltrosHistorico}
                      aplicarFiltrosHistorico={aplicarFiltrosHistorico}
                      restaurarFiltrosHistoricoPadrao={restaurarFiltrosHistoricoPadrao}
                      carregarMaisHistoricosConvivente={carregarMaisHistoricosConvivente}
                      carregandoMaisHistorico={carregandoMaisHistorico}
                      filtrosOcorrencias={filtrosOcorrencias}
                      setFiltrosOcorrencias={setFiltrosOcorrencias}
                      aplicarFiltrosOcorrencias={aplicarFiltrosOcorrencias}
                      restaurarFiltrosOcorrenciasPadrao={restaurarFiltrosOcorrenciasPadrao}
                      carregarMaisOcorrenciasConvivente={carregarMaisOcorrenciasConvivente}
                      carregandoMaisOcorrencias={carregandoMaisOcorrencias}
                      totalOcorrenciasConvivente={totalOcorrenciasConvivente}
                      ocorrenciasTemMais={ocorrenciasTemMais}
                      loadingOcorrencias={loadingOcorrencias}
                      ocorrencias={ocorrencias}
                      carregarHistoricosConvivente={carregarHistoricosConvivente}
                      cancelarEdicaoHistoricoConvivente={cancelarEdicaoHistoricoConvivente}
                      handleSalvarHistoricoConvivente={handleSalvarHistoricoConvivente}
                      iniciarEdicaoHistoricoConvivente={iniciarEdicaoHistoricoConvivente}
                      excluirHistoricoConvivente={excluirHistoricoConvivente}
                    />
                  )}

                  {abaAtual === 'fluxo' && (
                    <ProntuarioFluxo
                      editandoId={editandoId}
                      loadingHistoricoFluxo={loadingHistoricoFluxo}
                      historicoFluxo={historicoFluxo}
                      filtrosFluxo={filtrosFluxo}
                      setFiltrosFluxo={setFiltrosFluxo}
                      aplicarFiltrosFluxo={aplicarFiltrosFluxo}
                      restaurarFiltrosFluxoPadrao={restaurarFiltrosFluxoPadrao}
                      carregarMaisHistoricoFluxo={carregarMaisHistoricoFluxo}
                      fluxoTemMais={fluxoTemMais}
                      carregandoMaisFluxo={carregandoMaisFluxo}
                    />
                  )}

                  {abaAtual === 'pia' && podeGerenciarPiaConvivente && !abasOcultas.includes('pia') && (
                    <ProntuarioPia
                      editandoId={editandoId}
                      formPia={formPia}
                      setFormPia={setFormPia}
                      formularioPiaEdicao={formularioPiaEdicao}
                      formularioPiaEvolucao={formularioPiaEvolucao}
                      registroPiaMaisRecente={registroPiaMaisRecente}
                      registrosPia={registrosPia}
                      registrosPiaPrincipais={registrosPiaPrincipais}
                      evolucoesPorRegistroPia={evolucoesPorRegistroPia}
                      imprimirPiaEvolucao={solicitarImpressaoPiaEvolucao}
                      imprimirFormularioPia={solicitarImpressaoFormularioPia}
                      formData={formData}
                      handleChange={handleChange}
                      loadingPia={loadingPia}
                      salvandoPia={salvandoPia}
                      temasEvolucaoPia={temasEvolucaoPia}
                      prepararEdicaoPia={prepararEdicaoPia}
                      cancelarEdicaoPia={cancelarEdicaoPia}
                      prepararEvolucaoPia={prepararEvolucaoPia}
                      prepararNovoPiaPrincipal={prepararNovoPiaPrincipal}
                      handleSalvarRegistroPia={handleSalvarRegistroPia}
                      handleExcluirEvolucaoPia={handleExcluirEvolucaoPia}
                      podeExcluirEvolucaoPia={podeExcluirEvolucaoPia}
                      alertaSubtituloPia={alertaSubtituloPia}
                      fecharAlertaSubtituloPia={fecharAlertaSubtituloPia}
                      excluindoPiaId={excluindoPiaId}
                      carregarRegistrosPia={carregarRegistrosPia}
                      carregarMaisRegistrosPia={carregarMaisRegistrosPia}
                      piaTemMais={piaTemMais}
                      totalRegistrosPia={totalRegistrosPia}
                    />
                  )}

                  {abaAtual === 'social' && !abasOcultas.includes('social') && (
                    <ProntuarioSocial formData={formData} handleChange={handleChange} setFormData={setFormData} origensEncaminhamento={origensEncaminhamento} ocultarSisa={projetoOcultaSisa(nomeProjeto)} />
                  )}

                  {abaAtual === 'saude' && (
                    <ProntuarioSaude
                      formData={formData}
                      errosValidacao={errosValidacao}
                      handleChange={handleChange}
                      handleBlur={handleBlur}
                      setFormData={setFormData}
                    />
                  )}

                  {abaAtual === 'sensiveis' && !abasOcultas.includes('sensiveis') && (
                    <ProntuarioSensiveis
                      editandoId={editandoId}
                      formData={formData}
                      setFormData={setFormData}
                      documentoConsultaBnmp={documentoConsultaBnmp}
                      usuarioPodeEnviarDocumentosRestritos={usuarioPodeEnviarDocumentosRestritos}
                      usuarioPodeGerenciarDocumentosRestritos={usuarioPodeGerenciarDocumentosRestritos}
                      salvandoConsultaBnmp={salvandoConsultaBnmp}
                      handleChange={handleChange}
                      abrirConsultaBnmp={abrirConsultaBnmp}
                      enviarPdfConsultaBnmp={enviarPdfConsultaBnmp}
                      handleExcluirDocumento={handleExcluirDocumento}
                    />
                  )}

                  {abaAtual === 'documentos' && (
                    <ProntuarioDocumentos
                      editandoId={editandoId}
                      formData={formData}
                      errosValidacao={errosValidacao}
                      mostrarSenhaEmail={mostrarSenhaEmail}
                      mostrarSenhaGovbr={mostrarSenhaGovbr}
                      setMostrarSenhaEmail={setMostrarSenhaEmail}
                      setMostrarSenhaGovbr={setMostrarSenhaGovbr}
                      handleChange={handleChange}
                      handleBlur={handleBlur}
                      documentos={documentos}
                      loadingDocs={loadingDocs}
                      arquivoSelecionado={arquivoSelecionado}
                      tipoDocumentoSelecionado={tipoDocumentoSelecionado}
                      setTipoDocumentoSelecionado={setTipoDocumentoSelecionado}
                      documentoSensivelSelecionado={documentoSensivelSelecionado}
                      setDocumentoSensivelSelecionado={setDocumentoSensivelSelecionado}
                      usuarioPodeEnviarDocumentosRestritos={usuarioPodeEnviarDocumentosRestritos}
                      usuarioPodeGerenciarDocumentosRestritos={usuarioPodeGerenciarDocumentosRestritos}
                      deviceInfo={deviceInfo}
                      abrirCamera={abrirCamera}
                      setArquivoSelecionado={setArquivoSelecionado}
                      handleUploadDocumento={handleUploadDocumento}
                      handleExcluirDocumento={handleExcluirDocumento}
                      carregarMaisDocumentos={carregarMaisDocumentos}
                      documentosTemMais={documentosTemMais}
                      totalDocumentos={totalDocumentos}
                      ocultarCofre={ocultarCofre}
                    />
                  )}
                </div>
                </fieldset>

                <div className="bg-gray-100 p-4 border-t flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-4 rounded-b-xl">
                  <div className="flex-1 w-full text-left">{erro && telaAtual === 'form' && (<span className="text-red-600 font-bold text-xs bg-red-100 px-3 py-1.5 rounded flex items-center w-fit animate-pulse shadow-sm">! {erro}</span>)}</div>
                  <div className="grid w-full grid-cols-1 gap-2 sm:flex sm:w-auto sm:gap-3">
                    <button type="button" onClick={() => setTelaAtual('lista')} className="px-5 py-2 bg-white border border-gray-300 rounded-lg text-gray-700 text-sm font-semibold hover:bg-gray-50 transition-colors">
                      {somenteLeitura ? 'Voltar à lista' : 'Cancelar'}
                    </button>
                    {!somenteLeitura && (
                      <button type="submit" disabled={salvandoProntuario} className="px-6 py-2 bg-brand text-white rounded-lg text-sm font-bold hover:bg-brandDark shadow transition-all disabled:opacity-60">
                        {salvandoProntuario ? 'Salvando...' : (editandoId ? 'Atualizar prontuário' : 'Salvar prontuário')}
                      </button>
                    )}
                  </div>
                </div>
              </form>
            </div>
          )}
          </div>
        </ScrollArea>

      <ModalOpcaoCabecalhoPia
        aberto={piaEvolucaoModalAberto}
        onFechar={() => !imprimindoPiaEvolucao && setPiaEvolucaoModalAberto(false)}
        onConfirmar={imprimirPiaEvolucao}
        carregando={imprimindoPiaEvolucao}
        nomeConvivente={formData.nome_social || formData.nome_completo}
        numeroProntuario={formData.numero_institucional}
        ocultarSisa={projetoOcultaSisa(nomeProjeto)}
      />

      <ModalImpressaoFormularioPia
        aberto={Boolean(formularioPiaImpressao)}
        modo={formularioPiaImpressao?.modo || 'manual'}
        conviventeId={editandoId}
        convivente={formData}
        nomeConvivente={formData.nome_social || formData.nome_completo}
        numeroProntuario={numeroProntuarioEdicao ?? formData.numero_institucional}
        onFechar={() => setFormularioPiaImpressao(null)}
        onConfirmar={executarImpressaoFormularioPia}
      />

      <ModalFichaCompleta
        fichaPendente={fichaCompletaPendente}
        setFichaPendente={setFichaCompletaPendente}
        imprimirFichaCompleta={imprimirFichaCompleta}
        carregando={imprimindoFicha}
      />

      <ModalCarteirinha
        carteirinhaAberta={carteirinhaAberta}
        setCarteirinhaAberta={setCarteirinhaAberta}
        quartos={quartos}
        listaTecnicos={listaTecnicos}
        fotoCarteirinha={fotoCarteirinha}
        identidadeRelatorio={identidadeRelatorio}
        onImpresso={handleImpressaoCarteirinhaOficial}
      />

      <ModalCamera
        cameraAberta={cameraAberta}
        videoRef={videoRef}
        canvasRef={canvasRef}
        fecharCamera={fecharCamera}
        capturarFoto={capturarFoto}
      />

      <ModalAlertaOk
        aberto={alertaOk.aberto}
        titulo={alertaOk.titulo}
        mensagem={alertaOk.mensagem}
        onFechar={() => setAlertaOk({ aberto: false, titulo: 'Atenção', mensagem: '' })}
      />

      {sucesso && telaAtual === 'form' && (
        <div className="pointer-events-none fixed bottom-6 right-6 z-40 max-w-sm rounded-xl border border-green-100 bg-green-50 px-4 py-3 text-sm font-semibold text-green-700 shadow-lg">
          {sucesso}
        </div>
      )}
      </MainShell>
    </AppShell>
  );
}
// === FIM DO ARQUIVO ===