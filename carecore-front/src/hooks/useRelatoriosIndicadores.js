import { useMemo } from 'react';

import {
  contar,
  FILTRO_TECNICO_SEM_VINCULADO,
  normalizarPrioridade,
  porcentagem,
  tecnicoIdEspecificoRelatorios,
} from '../utils/relatoriosUtils';
import { mapearResumoPeriodoHistorico } from '../utils/rotinaHistoricoUtils';
import { projetoEhCriarETocar, projetoOcultaSisa, rotulosAcomodacao, rotulosPessoa } from '../utils/projetoPari';

export function useRelatoriosIndicadores({
  aba,
  avisosFiltrados,
  conviventesFiltrados,
  historicoRotinaFiltrado,
  idsConviventesFiltrados,
  leitosAcomodacoesFiltrados,
  ocorrenciasFiltradas,
  registrosPiaFiltrados = [],
  resumoRotinaPeriodo = null,
  quartos,
  resumoAvisos,
  resumoOcorrencias,
  rotinaOperacional,
  tecnicoId,
  tecnicos,
  equipe = [],
  semFluxoPortaria = false,
  estoqueCadastro = null,
  nomeProjeto = '',
}) {
  const rotulos = rotulosAcomodacao(nomeProjeto);
  const pessoa = rotulosPessoa(nomeProjeto);
  const ocultarSisa = projetoOcultaSisa(nomeProjeto);
  const projetoCriar = projetoEhCriarETocar(nomeProjeto);
  const dados = useMemo(() => {
    const totalConviventes = conviventesFiltrados.length;
    const ativos = contar(conviventesFiltrados, (c) => c.status === 'Ativo');
    const ausenciasJustificadas = contar(conviventesFiltrados, (c) => c.status === 'Ausência justificada');
    const inativos = contar(conviventesFiltrados, (c) => c.status === 'Inativado');
    const saidasQualificadas = contar(conviventesFiltrados, (c) => c.status === 'Saída qualificada');
    const bloqueados = contar(conviventesFiltrados, (c) => c.status === 'Bloqueado');
    const semTecnico = contar(conviventesFiltrados, (c) => !c.tecnico_id);
    const semLeitoAtivo = contar(conviventesFiltrados, (c) => c.status === 'Ativo' && !c.leito_id);
    const semFoto = contar(conviventesFiltrados, (c) => !c.foto_url);
    const semCpf = contar(conviventesFiltrados, (c) => !c.cpf);
    const semSisa = contar(conviventesFiltrados, (c) => !c.numero_sisa);
    const semNis = contar(conviventesFiltrados, (c) => !c.numero_nis);

    const leitos = quartos.flatMap((q) => q.leitos || []);
    const totalLeitos = leitos.length;
    const leitosOcupados = contar(leitos, (l) => idsConviventesFiltrados.has(l.convivente_id));
    const leitosLivres = contar(leitos, (l) => l.status === 'Livre');
    const quartosAcomodacoes = new Set(leitosAcomodacoesFiltrados.map(({ quarto }) => quarto.id)).size;
    const leitosAcomodacoesOcupados = contar(
      leitosAcomodacoesFiltrados,
      ({ leito }) => leito.status === 'Ocupado',
    );
    const leitosAcomodacoesLivres = contar(
      leitosAcomodacoesFiltrados,
      ({ leito }) => (leito.status || 'Livre') === 'Livre',
    );

    const totalOcorrencias = resumoOcorrencias?.total ?? ocorrenciasFiltradas.length;
    const ocorrenciasPendentes = resumoOcorrencias?.pendentes ?? contar(ocorrenciasFiltradas, (o) => o.status_resolucao !== 'Resolvido');
    const ocorrenciasResolvidas = resumoOcorrencias?.resolvidas ?? contar(ocorrenciasFiltradas, (o) => o.status_resolucao === 'Resolvido');
    const ocorrenciasAltaCritica = resumoOcorrencias?.altaCriticaPendentes ?? contar(
      ocorrenciasFiltradas,
      (o) => ['Alta', 'Crítica'].includes(normalizarPrioridade(o.prioridade)) && o.status_resolucao !== 'Resolvido',
    );
    const piaPrincipais = contar(registrosPiaFiltrados, (registro) => !registro.registro_pai_id);
    const piaEvolucoes = contar(registrosPiaFiltrados, (registro) => Boolean(registro.registro_pai_id));
    const piaEmAcompanhamento = contar(registrosPiaFiltrados, (registro) => registro.status === 'Em acompanhamento');
    const piaPendentesOuRevisar = contar(registrosPiaFiltrados, (registro) => ['Pendente', 'Revisar'].includes(registro.status));

    const rotinaResumo = rotinaOperacional?.resumo || {};
    const resumoHistoricoApi = mapearResumoPeriodoHistorico(resumoRotinaPeriodo);
    const rotinaFiltradaResumo = resumoHistoricoApi || {
      total: historicoRotinaFiltrado.length,
      entradas: contar(historicoRotinaFiltrado, (r) => r.tipo_registro === 'Entrada'),
      saidas: contar(historicoRotinaFiltrado, (r) => r.tipo_registro === 'Saída'),
      almocos: contar(historicoRotinaFiltrado, (r) => r.tipo_registro === 'Almoço'),
      retornosRapidos: contar(historicoRotinaFiltrado, (r) => r.retorno_rapido),
      editados: contar(historicoRotinaFiltrado, (r) => r.foi_editado),
      cancelados: contar(historicoRotinaFiltrado, (r) => r.cancelado),
      temAjusteManual: false,
      totalComplementoAjuste: 0,
    };
    const tecnicosComCasos = new Set(
      conviventesFiltrados
        .map((convivente) => convivente.tecnico_id)
        .filter(Boolean),
    ).size;

    return {
      totalConviventes,
      ativos,
      ausenciasJustificadas,
      inativos,
      saidasQualificadas,
      bloqueados,
      semTecnico,
      semLeitoAtivo,
      semFoto,
      semCpf,
      semSisa,
      semNis,
      quartos: quartos.length,
      totalLeitos,
      leitosOcupados,
      leitosLivres,
      taxaOcupacao: porcentagem(leitosOcupados, totalLeitos),
      quartosAcomodacoes,
      leitosAcomodacoesTotal: leitosAcomodacoesFiltrados.length,
      leitosAcomodacoesOcupados,
      leitosAcomodacoesLivres,
      taxaOcupacaoAcomodacoes: porcentagem(leitosAcomodacoesOcupados, leitosAcomodacoesFiltrados.length),
      totalOcorrencias,
      ocorrenciasPendentes,
      ocorrenciasResolvidas,
      ocorrenciasAltaCritica,
      tecnicos: tecnicoIdEspecificoRelatorios(tecnicoId)
        ? 1
        : (tecnicoId === FILTRO_TECNICO_SEM_VINCULADO ? 0 : tecnicos.length),
      equipe: equipe.length,
      tecnicosComCasos,
      piaTotal: registrosPiaFiltrados.length,
      piaPrincipais,
      piaEvolucoes,
      piaEmAcompanhamento,
      piaPendentesOuRevisar,
      rotinaResumo,
      rotinaFiltradaResumo,
      auditoriaRotinaTotal: rotinaFiltradaResumo.editados + rotinaFiltradaResumo.cancelados + rotinaFiltradaResumo.retornosRapidos,
      avisosTotal: avisosFiltrados.length || resumoAvisos?.total_visiveis || 0,
      avisosNaoLidos: contar(avisosFiltrados, (a) => !a.lido),
    };
  }, [avisosFiltrados, conviventesFiltrados, equipe.length, historicoRotinaFiltrado, idsConviventesFiltrados, leitosAcomodacoesFiltrados, ocorrenciasFiltradas, quartos, registrosPiaFiltrados, resumoAvisos, resumoOcorrencias, resumoRotinaPeriodo, rotinaOperacional, tecnicoId, tecnicos]);

  const relatoriosPorAba = useMemo(() => {
    const relatoriosAlunos = projetoCriar
      ? [
        {
          titulo: pessoa.relatorioTitulo,
          descricao: 'Status, técnico responsável, turmas da matrícula e dados cadastrais relevantes.',
          status: 'pronto',
          metricas: [
            { label: 'Total', valor: dados.totalConviventes },
            { label: 'Ativos', valor: dados.ativos },
            { label: 'Ausências justificadas', valor: dados.ausenciasJustificadas },
            { label: 'Inativos', valor: dados.inativos },
            { label: 'Sem técnico', valor: dados.semTecnico },
          ],
        },
        {
          titulo: 'Situação cadastral',
          descricao: 'Ativos, inativos, ausências justificadas e pendência de vínculo técnico no recorte atual.',
          status: 'pronto',
          metricas: [
            { label: 'Ativos', valor: dados.ativos },
            { label: 'Ausências justificadas', valor: dados.ausenciasJustificadas },
            { label: 'Inativados', valor: dados.inativos },
            { label: 'Sem técnico', valor: dados.semTecnico },
            { label: 'Bloqueados', valor: dados.bloqueados },
          ],
        },
      ]
      : [
        {
          titulo: pessoa.relatorioTitulo,
          descricao: `Status, técnico responsável, ${rotulos.leitoMinusculo}, origem e dados cadastrais relevantes.`,
          status: 'pronto',
          metricas: [
            { label: 'Total', valor: dados.totalConviventes },
            { label: 'Ativos', valor: dados.ativos },
            { label: 'Ausências justificadas', valor: dados.ausenciasJustificadas },
            { label: 'Inativos', valor: dados.inativos },
            { label: 'Saídas qualificadas', valor: dados.saidasQualificadas },
          ],
        },
        {
          titulo: 'Relatório de permanência',
          descricao: 'Tempo médio na instituição, entradas, saídas, altas, transferências e evasões por período.',
          status: 'pronto',
          metricas: [
            { label: 'Ativos', valor: dados.ativos },
            { label: 'Ausências justificadas', valor: dados.ausenciasJustificadas },
            { label: 'Inativados', valor: dados.inativos },
            { label: 'Saídas qualificadas', valor: dados.saidasQualificadas },
            { label: 'Bloqueados', valor: dados.bloqueados },
          ],
        },
      ];

    return {
      conviventes: relatoriosAlunos,
      escola: projetoCriar
        ? [
          {
            titulo: 'Relatório de atividades',
            descricao: 'Presenças e participação por turma, período e responsável.',
            status: 'pronto',
            link: '/atividades/relatorios',
            metricas: [
              { label: 'Alunos', valor: dados.totalConviventes },
              { label: 'Ativos', valor: dados.ativos },
            ],
          },
          {
            titulo: 'Boletim',
            descricao: 'Períodos, lançamento por turma e relatório em grade do aluno.',
            status: 'pronto',
            link: '/atividades/boletim',
            metricas: [
              { label: 'Alunos', valor: dados.ativos },
            ],
          },
          {
            titulo: 'Calendário escolar',
            descricao: 'Agenda letiva em mês, semana e ano: feriados, recessos, provas e compromissos.',
            status: 'pronto',
            link: '/atividades/calendario',
            metricas: [
              { label: 'Visões', valor: 'Mês / Semana / Ano' },
            ],
          },
          {
            titulo: 'Relatório de pagamentos',
            descricao: 'Competências pagas, em aberto e em atraso dos contribuintes vinculados.',
            status: 'pronto',
            link: '/conviventes/contribuintes/relatorio',
            metricas: [
              { label: 'Alunos', valor: dados.ativos },
            ],
          },
          {
            titulo: 'Mapa de turmas',
            descricao: 'Turmas do semestre, alunos matriculados, inclusão, retirada e remanejamento.',
            status: 'pronto',
            link: '/turmas',
            metricas: [
              { label: 'Alunos ativos', valor: dados.ativos },
            ],
          },
        ]
        : [],
      rotina: [
        {
          titulo: 'Histórico da rotina',
          descricao: semFluxoPortaria
            ? 'Interações do projeto, edições e cancelamentos por filtros.'
            : 'Entradas, saídas, almoços, edições, cancelamentos e retornos rápidos por filtros.',
          status: 'pronto',
          link: '/rotina/historico',
          metricas: semFluxoPortaria
            ? [
              { label: 'Registros', valor: dados.rotinaFiltradaResumo.total },
              { label: 'Ativos', valor: estoqueCadastro?.ativos || 0 },
              { label: 'Inativos', valor: estoqueCadastro?.inativos || 0 },
              { label: 'Almoços', valor: dados.rotinaFiltradaResumo.almocos },
            ]
            : [
              { label: 'Registros', valor: dados.rotinaFiltradaResumo.total },
              { label: 'Entradas', valor: dados.rotinaFiltradaResumo.entradas },
              { label: 'Saídas', valor: dados.rotinaFiltradaResumo.saidas },
              { label: 'Almoços', valor: dados.rotinaFiltradaResumo.almocos },
            ],
        },
        {
          titulo: 'Dashboard operacional',
          descricao: semFluxoPortaria
            ? 'Ativos, inativos e interações do dia.'
            : `Situação atual dos ${pessoa.pluralMinusculo} dentro/fora, sem movimento e auditoria do dia.`,
          status: 'pronto',
          link: '/rotina/dashboard',
          metricas: semFluxoPortaria
            ? [
              { label: 'Ativos', valor: estoqueCadastro?.ativos || 0 },
              { label: 'Inativos', valor: estoqueCadastro?.inativos || 0 },
              { label: 'Editados', valor: dados.rotinaFiltradaResumo.editados },
              { label: 'Cancelados', valor: dados.rotinaFiltradaResumo.cancelados },
            ]
            : [
              { label: 'Retornos', valor: dados.rotinaFiltradaResumo.retornosRapidos },
              { label: 'Editados', valor: dados.rotinaFiltradaResumo.editados },
              { label: 'Cancelados', valor: dados.rotinaFiltradaResumo.cancelados },
              { label: 'Presentes agora', valor: dados.rotinaResumo.presentes_agora || 0 },
            ],
        },
      ],
      ocorrencias: [
        {
          titulo: 'Relatório de ocorrências',
          descricao: 'Fila de chamados, pendências técnicas, criticidade, tipos e responsáveis.',
          status: 'pronto',
          link: '/ocorrencias',
          metricas: [
            { label: 'Total visível', valor: dados.totalOcorrencias },
            { label: 'Pendentes', valor: dados.ocorrenciasPendentes },
            { label: 'Resolvidas', valor: dados.ocorrenciasResolvidas },
            { label: 'Alta/Crítica', valor: dados.ocorrenciasAltaCritica },
          ],
        },
        {
          titulo: 'Relatório técnico por profissional',
          descricao: 'Casos do técnico, pendências, resoluções no período e tempo médio de atendimento.',
          status: 'pronto',
          metricas: [
            { label: 'Técnicos', valor: dados.tecnicos },
            { label: 'Pendências', valor: dados.ocorrenciasPendentes },
            { label: 'Resolvidas', valor: dados.ocorrenciasResolvidas },
            { label: 'Críticas', valor: dados.ocorrenciasAltaCritica },
          ],
        },
      ],
      pia: [
        {
          titulo: 'Relatório de PIA',
          descricao: 'Planos individuais, evoluções, objetivos, encaminhamentos e status de acompanhamento.',
          status: 'pronto',
          metricas: [
            { label: 'Registros', valor: dados.piaTotal },
            { label: 'PIA principal', valor: dados.piaPrincipais },
            { label: 'Evoluções', valor: dados.piaEvolucoes },
            { label: 'Pendentes/Revisar', valor: dados.piaPendentesOuRevisar },
          ],
        },
      ],
      acomodacoes: [
        {
          titulo: `Relatório de ${rotulos.menu.toLowerCase()}`,
          descricao: `${rotulos.unidades}, ${rotulos.leitosMinusculo}, ocupação, vagas livres e distribuição.`,
          status: 'pronto',
          link: '/quartos',
          metricas: [
            { label: rotulos.unidades, valor: dados.quartosAcomodacoes },
            { label: rotulos.leitos, valor: dados.leitosAcomodacoesTotal },
            { label: 'Ocupados', valor: dados.leitosAcomodacoesOcupados },
            { label: 'Livres', valor: dados.leitosAcomodacoesLivres },
          ],
        },
      ],
      documentacao: [
        {
          titulo: 'Pendências de prontuário',
          descricao: pessoa.relatorioDescricaoDoc,
          status: 'pronto',
          metricas: [
            { label: 'Sem foto', valor: dados.semFoto },
            { label: 'Sem CPF', valor: dados.semCpf },
            ...(ocultarSisa ? [] : [{ label: 'Sem SISA', valor: dados.semSisa }]),
            { label: 'Sem NIS', valor: dados.semNis },
          ],
        },
      ],
      equipe: [
        {
          titulo: 'Relatório de equipe',
          descricao: 'Usuários ativos do projeto por perfil, carga de casos e estrutura institucional.',
          status: 'pronto',
          metricas: [
            { label: 'Equipe', valor: dados.equipe },
            { label: pessoa.plural, valor: dados.totalConviventes },
            { label: 'Sem técnico', valor: dados.semTecnico },
            { label: 'Técnicos c/ casos', valor: dados.tecnicosComCasos },
          ],
        },
      ],
      auditoria: [
        {
          titulo: 'Relatório de auditoria',
          descricao: 'Eventos auditáveis da rotina: edições, cancelamentos e retornos rápidos com operador e justificativa.',
          status: 'pronto',
          metricas: [
            { label: 'Eventos', valor: dados.auditoriaRotinaTotal },
            { label: 'Editados', valor: dados.rotinaFiltradaResumo.editados },
            { label: 'Cancelados', valor: dados.rotinaFiltradaResumo.cancelados },
            { label: 'Retornos rápidos', valor: dados.rotinaFiltradaResumo.retornosRapidos },
          ],
        },
      ],
      evolucao: [
        {
          titulo: 'Evolução institucional',
          descricao: 'Gráficos leves para apresentação, impressão e análise executiva dos principais indicadores.',
          status: 'pronto',
          metricas: [
            { label: 'Atendimentos', valor: dados.rotinaFiltradaResumo.total },
            { label: semFluxoPortaria ? 'Ativos' : 'Entradas', valor: semFluxoPortaria ? (estoqueCadastro?.ativos || 0) : dados.rotinaFiltradaResumo.entradas },
            { label: 'Ocorrências', valor: dados.totalOcorrencias },
            { label: 'Novos', valor: dados.totalConviventes },
          ],
        },
      ],
    };
  }, [dados, estoqueCadastro, ocultarSisa, pessoa, projetoCriar, rotulos, semFluxoPortaria]);

  const relatoriosAtuais = relatoriosPorAba[aba] || [];

  const cardsTopo = useMemo(() => {
    const cardsConviventes = projetoCriar
      ? [
        { label: pessoa.relatorioFiltrados, valor: dados.totalConviventes, detalhe: `${dados.ativos} ativos` },
        { label: 'Sem técnico', valor: dados.semTecnico, detalhe: 'Pendência de vínculo técnico' },
        { label: 'Sem foto', valor: dados.semFoto, detalhe: 'Cadastro sem foto no prontuário' },
        { label: 'Sem CPF', valor: dados.semCpf, detalhe: 'Cadastro incompleto' },
      ]
      : [
        { label: pessoa.relatorioFiltrados, valor: dados.totalConviventes, detalhe: `${dados.ativos} ativos` },
        { label: 'Saídas qualificadas', valor: dados.saidasQualificadas, detalhe: 'Conclusão positiva do processo' },
        { label: 'Sem técnico', valor: dados.semTecnico, detalhe: 'Pendência de vínculo técnico' },
        { label: 'Centro dia / sem leito', valor: dados.semLeitoAtivo, detalhe: 'Ativos sem acomodação fixa' },
        ...(ocultarSisa ? [] : [{ label: 'Sem SISA', valor: dados.semSisa, detalhe: 'Cadastro incompleto para convênio' }]),
      ];

    const cardsPorAba = {
      conviventes: cardsConviventes,
      rotina: semFluxoPortaria
        ? [
          { label: 'Registros filtrados', valor: dados.rotinaFiltradaResumo.total, detalhe: 'Histórico da rotina' },
          { label: 'Ativos', valor: estoqueCadastro?.ativos || 0, detalhe: `${estoqueCadastro?.inativos || 0} inativos` },
          { label: 'Almoços', valor: dados.rotinaFiltradaResumo.almocos, detalhe: 'Registros de alimentação' },
          { label: 'Auditoria', valor: dados.rotinaFiltradaResumo.editados + dados.rotinaFiltradaResumo.cancelados, detalhe: 'Editados e cancelados' },
        ]
        : [
          { label: 'Registros filtrados', valor: dados.rotinaFiltradaResumo.total, detalhe: 'Histórico da rotina' },
          { label: 'Entradas', valor: dados.rotinaFiltradaResumo.entradas, detalhe: `${dados.rotinaFiltradaResumo.saidas} saídas` },
          { label: 'Almoços', valor: dados.rotinaFiltradaResumo.almocos, detalhe: 'Registros de alimentação' },
          { label: 'Auditoria', valor: dados.auditoriaRotinaTotal, detalhe: 'Editados, cancelados e retornos' },
        ],
      ocorrencias: [
        { label: 'Ocorrências filtradas', valor: dados.totalOcorrencias, detalhe: 'Conforme filtros atuais' },
        { label: 'Pendentes', valor: dados.ocorrenciasPendentes, detalhe: `${dados.ocorrenciasAltaCritica} alta/crítica` },
        { label: 'Resolvidas', valor: dados.ocorrenciasResolvidas, detalhe: 'Com baixa técnica' },
        { label: 'Técnicos', valor: dados.tecnicos, detalhe: `${dados.tecnicosComCasos} com casos vinculados` },
      ],
      pia: [
        { label: 'Registros PIA', valor: dados.piaTotal, detalhe: `${dados.piaPrincipais} principais` },
        { label: 'Evoluções', valor: dados.piaEvolucoes, detalhe: 'Vinculadas a PIA principal' },
        { label: 'Em acompanhamento', valor: dados.piaEmAcompanhamento, detalhe: 'Status atual' },
        { label: 'Pendentes/Revisar', valor: dados.piaPendentesOuRevisar, detalhe: 'Demandam atenção técnica' },
      ],
      acomodacoes: [
        { label: `${rotulos.unidades} filtrados(as)`, valor: dados.quartosAcomodacoes, detalhe: 'Conforme modalidade/público' },
        { label: `${rotulos.leitos} filtrados(as)`, valor: dados.leitosAcomodacoesTotal, detalhe: `${dados.leitosAcomodacoesOcupados} ocupados` },
        { label: 'Livres', valor: dados.leitosAcomodacoesLivres, detalhe: 'Vagas disponíveis' },
        { label: 'Ocupação', valor: `${dados.taxaOcupacaoAcomodacoes}%`, detalhe: `No recorte de ${rotulos.menu.toLowerCase()}` },
      ],
      documentacao: [
        { label: 'Sem foto', valor: dados.semFoto, detalhe: 'Prontuários filtrados' },
        { label: 'Sem CPF', valor: dados.semCpf, detalhe: 'Cadastro incompleto' },
        ...(ocultarSisa ? [] : [{ label: 'Sem SISA', valor: dados.semSisa, detalhe: 'Número SISA não informado' }]),
        { label: 'Sem NIS', valor: dados.semNis, detalhe: 'Número NIS não informado' },
      ],
      equipe: [
        { label: 'Equipe', valor: dados.equipe, detalhe: 'Ativos, sem Global/Manutenção' },
        { label: 'Com casos', valor: dados.tecnicosComCasos, detalhe: `Técnicos vinculados a ${pessoa.pluralMinusculo}` },
        { label: pessoa.plural, valor: dados.totalConviventes, detalhe: 'No recorte atual' },
        { label: 'Sem técnico', valor: dados.semTecnico, detalhe: 'Aguardam vinculação' },
      ],
      auditoria: [
        { label: 'Eventos auditáveis', valor: dados.auditoriaRotinaTotal, detalhe: 'No recorte da rotina' },
        { label: 'Editados', valor: dados.rotinaFiltradaResumo.editados, detalhe: 'Registros corrigidos' },
        { label: 'Cancelados', valor: dados.rotinaFiltradaResumo.cancelados, detalhe: 'Cancelamentos lógicos' },
        { label: 'Retornos rápidos', valor: dados.rotinaFiltradaResumo.retornosRapidos, detalhe: 'Entradas após saída recente' },
      ],
      evolucao: [
        { label: 'Atendimentos', valor: dados.rotinaFiltradaResumo.total, detalhe: 'Registros da rotina no recorte' },
        ...(semFluxoPortaria
          ? [
            { label: 'Ativos', valor: estoqueCadastro?.ativos || 0, detalhe: `${estoqueCadastro?.inativos || 0} inativos` },
          ]
          : [
            { label: 'Entradas', valor: dados.rotinaFiltradaResumo.entradas, detalhe: `${dados.rotinaFiltradaResumo.saidas} saídas` },
          ]),
        { label: 'Ocorrências', valor: dados.totalOcorrencias, detalhe: `${dados.ocorrenciasResolvidas} resolvidas` },
        { label: pessoa.novosAcolhimentos, valor: dados.ativos, detalhe: 'Veja a evolução diária no gráfico' },
      ],
    };

    return cardsPorAba[aba] || cardsPorAba.conviventes;
  }, [aba, dados, estoqueCadastro, ocultarSisa, pessoa, projetoCriar, rotulos, semFluxoPortaria]);

  return {
    cardsTopo,
    dados,
    relatoriosAtuais,
    relatoriosPorAba,
  };
}
