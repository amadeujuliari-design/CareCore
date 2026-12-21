const MARCADORES_MODELO_PARI = [
  'reencontro pari',
  'reencontro anhangabau',
  'reencontro cruzeiro do sul',
  'reencontro jabaquara',
];

function textoProjeto(nome) {
  return String(nome || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase();
}

export function projetoEhReencontroPari(nome) {
  const texto = textoProjeto(nome);
  return MARCADORES_MODELO_PARI.some((marcador) => texto.includes(marcador));
}

export function projetoEhJabaquara(nome) {
  return textoProjeto(nome).includes('reencontro jabaquara');
}

export function projetoEhCaeICentro(nome) {
  return textoProjeto(nome).includes('cae i centro');
}

/** CAE F Pauliceia — mesma rotina só-refeições do CAE I Centro. */
export function projetoEhCaeFPauliceia(nome) {
  return textoProjeto(nome).includes('pauliceia');
}

/** CAE F Rivoli — rotina só-refeições (mesmo padrão do Pauliceia / CAE I Centro). */
export function projetoEhCaeFRivoli(nome) {
  return textoProjeto(nome).includes('rivoli');
}

/** CAE F Victory — mesmo padrão operacional do Rivoli (rotina só-refeições + famílias). */
export function projetoEhCaeFVictory(nome) {
  return textoProjeto(nome).includes('victory');
}

/** República Recomeçar — mesmo padrão operacional do Rivoli/Victory. */
export function projetoEhRepublicaRecomecar(nome) {
  return textoProjeto(nome).includes('recomecar');
}

/** Reencontro Pari, Pauliceia, Rivoli, Victory, República Recomeçar e CTA Canindé. */
export function projetoUsaFamilias(nome) {
  return (
    projetoEhReencontroPari(nome) ||
    projetoEhCaeFPauliceia(nome) ||
    projetoEhCaeFRivoli(nome) ||
    projetoEhCaeFVictory(nome) ||
    projetoEhRepublicaRecomecar(nome) ||
    projetoEhCtaCaninde(nome)
  );
}

/** CAE I Centro, Pauliceia, Rivoli, Victory e República Recomeçar: rotina só com refeições. */
export function projetoRotinaSoRefeicoes(nome) {
  return (
    projetoEhCaeICentro(nome) ||
    projetoEhCaeFPauliceia(nome) ||
    projetoEhCaeFRivoli(nome) ||
    projetoEhCaeFVictory(nome) ||
    projetoEhRepublicaRecomecar(nome)
  );
}

/** CTA 18 – CANINDÉ / Projeto Canindé: Atividades e lavanderia de peças, sem secagem. */
export function projetoEhCtaCaninde(nome) {
  const texto = textoProjeto(nome);
  return texto.includes('caninde');
}

export function projetoLavanderiaSemSecagem(nome) {
  return projetoEhCtaCaninde(nome);
}

export function projetoUsaAgendaLavanderia(nome) {
  return projetoEhReencontroPari(nome) || projetoEhCtaCaninde(nome);
}

/** Pari, Anhangabaú, Cruzeiro, Centro, Pauliceia, Rivoli, Victory, República Recomeçar e CRIAR & TOCAR não bipam. O Jabaquara bipa. */
export function projetoSemFluxoPortaria(nome) {
  if (projetoRotinaSoRefeicoes(nome) || projetoEhCriarETocar(nome)) return true;
  return projetoEhReencontroPari(nome) && !projetoEhJabaquara(nome);
}

export function projetoEhSedeAeb(nome) {
  const texto = textoProjeto(nome);
  return texto === 'sede' || texto === 'sede aeb' || texto.startsWith('sede ');
}

/** CEDESP: acomodações viram salas; camas/leitos viram mesas. */
export function projetoEhCedesp(nome) {
  return textoProjeto(nome).includes('cedesp');
}

/** CDI - CENTRO DIA IDOSOS. Aceita os nomes antigos durante a unificação. */
export function projetoEhCdiArteDeViver(nome) {
  const texto = textoProjeto(nome);
  return (
    texto.includes('centro dia idosos') ||
    texto.includes('arte de viver') ||
    (texto.includes('cdi') && texto.includes('arte'))
  );
}

/** CRIAR & TOCAR. */
export function projetoEhCriarETocar(nome) {
  const texto = textoProjeto(nome);
  return texto.includes('criar') && texto.includes('tocar');
}

/** CRIAR & TOCAR não afere informações no SISA da prefeitura. */
export function projetoOcultaSisa(nome) {
  return projetoEhCriarETocar(nome);
}

/** Abas da ficha que o Criar & Tocar não usa com os alunos. */
export function abasOcultasProntuario(nome) {
  if (!projetoEhCriarETocar(nome)) return [];
  return ['historico', 'social', 'pia', 'sensiveis'];
}

/** Seções da ficha impressa que saem junto com as abas ocultas do Criar. */
export function secoesOcultasFichaCompleta(nome) {
  if (!projetoEhCriarETocar(nome)) return [];
  return ['escolaridade_trabalho', 'beneficios', 'trajetoria', 'judiciario'];
}

/** Criar & Tocar não guarda e-mail pessoal nem senhas na ficha do aluno. */
export function projetoOcultaCofreSenhas(nome) {
  return projetoEhCriarETocar(nome);
}

/** CEDESP: alunos, salas e mesas. CRIAR & TOCAR: alunos; o mapa de turmas substitui Salas. O CDI usa conviventes. */
export function projetoUsaPerfilCedesp(nome) {
  return projetoEhCedesp(nome) || projetoEhCriarETocar(nome);
}

const ROTULOS_ACOMODACAO_PADRAO = {
  menu: 'Acomodações',
  moduloTitulo: 'Módulo de Acomodações',
  moduloSubtitulo: 'Configuração de quartos, leitos e mapa de ocupação da instituição.',
  bannerModulo: 'acomodações (mapa de quartos e leitos)',
  mapaTitulo: 'Mapa de Quartos',
  novoUnidade: '+ Novo Quarto',
  unidade: 'Quarto',
  unidades: 'Quartos',
  unidadeMinusculo: 'quarto',
  unidadesMinusculo: 'quartos',
  leito: 'Leito',
  leitos: 'Leitos',
  leitoMinusculo: 'leito',
  leitosMinusculo: 'leitos',
  cama: 'Cama',
  camas: 'Camas',
  camaMinusculo: 'cama',
  camasMinusculo: 'camas',
  disposicaoCamas: 'Disposição das Camas',
  camasDesteUnidade: 'Camas deste Quarto',
  adicionarCama: '+ Adicionar Cama',
  identificacaoPadrao: (n) => `Cama ${n}`,
  alocacaoCampo: 'Alocação de Quarto / Cama',
  alocacaoCampoTb: 'Alocação no quarto TB',
  camaAtual: '(Cama Atual)',
  filtroLabel: 'Acomodação',
  filtroCom: 'Com Cama (Fixo/Trans.)',
  filtroSem: 'Sem Cama (Centro Dia)',
  semCamaCarteirinha: 'Sem Cama (Centro Dia)',
  apenasDiurno: 'Apenas Atendimento Diurno',
  ajudaEdicaoProntuario: 'Apenas Gestor e Técnico podem alterar quarto/cama pelo módulo Acomodações.',
};

const ROTULOS_ACOMODACAO_CEDESP = {
  menu: 'Salas',
  moduloTitulo: 'Módulo de Salas',
  moduloSubtitulo: 'Configuração de salas, mesas e mapa de ocupação da instituição.',
  bannerModulo: 'salas (mapa de salas e mesas)',
  mapaTitulo: 'Mapa de Salas',
  novoUnidade: '+ Nova Sala',
  unidade: 'Sala',
  unidades: 'Salas',
  unidadeMinusculo: 'sala',
  unidadesMinusculo: 'salas',
  leito: 'Mesa',
  leitos: 'Mesas',
  leitoMinusculo: 'mesa',
  leitosMinusculo: 'mesas',
  cama: 'Mesa',
  camas: 'Mesas',
  camaMinusculo: 'mesa',
  camasMinusculo: 'mesas',
  disposicaoCamas: 'Disposição das Mesas',
  camasDesteUnidade: 'Mesas desta Sala',
  adicionarCama: '+ Adicionar Mesa',
  identificacaoPadrao: (n) => `Mesa ${n}`,
  alocacaoCampo: 'Alocação de Sala / Mesa',
  alocacaoCampoTb: 'Alocação na sala TB',
  camaAtual: '(Mesa Atual)',
  filtroLabel: 'Sala / Mesa',
  filtroCom: 'Com Mesa',
  filtroSem: 'Sem Mesa',
  semCamaCarteirinha: 'Sem Mesa',
  apenasDiurno: 'Sem mesa alocada',
  ajudaEdicaoProntuario: 'Apenas Gestor e Técnico podem alterar sala/mesa pelo módulo Salas.',
};

/** Rótulos de acomodação (perfil CEDESP: Salas / Mesas). */
export function rotulosAcomodacao(nomeProjeto) {
  return projetoUsaPerfilCedesp(nomeProjeto) ? ROTULOS_ACOMODACAO_CEDESP : ROTULOS_ACOMODACAO_PADRAO;
}

const ROTULOS_PESSOA_PADRAO = {
  menu: 'Conviventes',
  singular: 'Convivente',
  plural: 'Conviventes',
  singularMinusculo: 'convivente',
  pluralMinusculo: 'conviventes',
  artigo: 'o',
  artigoPlural: 'os',
  deste: 'deste',
  desta: 'desta',
  neste: 'neste',
  nesta: 'nesta',
  novoBotao: '+ Novo Acolhimento',
  listaTitulo: 'População Acolhida',
  listaVazia: 'Nenhum registro encontrado com estes filtros.',
  listaCarregando: 'Carregando acolhimentos...',
  pesquisarLabel: 'Pesquisar acolhido',
  pesquisarPlaceholder: 'Pesquise por prontuário, nome, CPF ou família (F001)...',
  moduloTitulo: 'Módulo de Prontuários',
  moduloSubtitulo: 'Cadastro, acompanhamento técnico, documentos e histórico da população acolhida.',
  bannerModulo: 'prontuários e cadastros',
  dashboardAtivos: 'Conviventes ativos',
  dashboardNovos: 'Novos conviventes',
  preferencial: 'Convivente preferencial (destaque dourado na carteirinha)',
  selecionadoAlocacao: 'Convivente selecionado para alocação.',
  alocadoSucesso: 'Convivente alocado com sucesso.',
  alocadoTooltip: 'Convivente alocado',
  carregandoAtivos: 'Carregando conviventes ativos...',
  nenhumAtivo: 'Nenhum convivente ativo encontrado.',
  relatorioTitulo: 'Relatório de conviventes',
  relatorioFiltrados: 'Conviventes filtrados',
  relatorioDescricaoDoc: 'Acolhidos sem foto, CPF, número SISA, NIS ou documentação essencial.',
  statusFiltro: 'Status convivente',
  nenhumComPia: 'Nenhum convivente com PIA foi encontrado nos filtros atuais.',
  nenhumEncontrado: 'Nenhum convivente encontrado com os filtros atuais.',
  novosAcolhimentos: 'Novos acolhimentos',
  ocupadaDetalhe: 'Ocupada (Acolhido Deitado)',
  liberarVinculo: 'remove apenas o vínculo de acomodação. O convivente permanece ativo no sistema.',
};

const ROTULOS_PESSOA_CEDESP = {
  menu: 'Alunos',
  singular: 'Aluno',
  plural: 'Alunos',
  singularMinusculo: 'aluno',
  pluralMinusculo: 'alunos',
  artigo: 'o',
  artigoPlural: 'os',
  deste: 'deste',
  desta: 'desta',
  neste: 'neste',
  nesta: 'nesta',
  novoBotao: '+ Novo aluno',
  listaTitulo: 'Alunos',
  listaVazia: 'Nenhum aluno encontrado com estes filtros.',
  listaCarregando: 'Carregando alunos...',
  pesquisarLabel: 'Pesquisar aluno',
  pesquisarPlaceholder: 'Pesquise por prontuário, nome, CPF ou família (F001)...',
  moduloTitulo: 'Módulo de Alunos',
  moduloSubtitulo: 'Cadastro, acompanhamento técnico, documentos e histórico dos alunos.',
  bannerModulo: 'alunos e cadastros',
  dashboardAtivos: 'Alunos ativos',
  dashboardNovos: 'Novos alunos',
  preferencial: 'Aluno preferencial (destaque dourado na carteirinha)',
  selecionadoAlocacao: 'Aluno selecionado para alocação.',
  alocadoSucesso: 'Aluno alocado com sucesso.',
  alocadoTooltip: 'Aluno alocado',
  carregandoAtivos: 'Carregando alunos ativos...',
  nenhumAtivo: 'Nenhum aluno ativo encontrado.',
  relatorioTitulo: 'Relatório de alunos',
  relatorioFiltrados: 'Alunos filtrados',
  relatorioDescricaoDoc: 'Alunos sem foto, CPF, número SISA, NIS ou documentação essencial.',
  statusFiltro: 'Status aluno',
  nenhumComPia: 'Nenhum aluno com PIA foi encontrado nos filtros atuais.',
  nenhumEncontrado: 'Nenhum aluno encontrado com os filtros atuais.',
  novosAcolhimentos: 'Novos alunos',
  ocupadaDetalhe: 'Ocupada',
  liberarVinculo: 'remove apenas o vínculo de sala. O aluno permanece ativo no sistema.',
};

/** Rótulos de pessoa (perfil CEDESP: Aluno). */
export function rotulosPessoa(nomeProjeto) {
  const base = projetoUsaPerfilCedesp(nomeProjeto) ? ROTULOS_PESSOA_CEDESP : ROTULOS_PESSOA_PADRAO;
  if (!projetoOcultaSisa(nomeProjeto)) return base;
  return {
    ...base,
    relatorioDescricaoDoc: projetoUsaPerfilCedesp(nomeProjeto)
      ? 'Alunos sem foto, CPF, NIS ou documentação essencial.'
      : 'Acolhidos sem foto, CPF, NIS ou documentação essencial.',
  };
}

/**
 * Adapta texto de UI para o vocabulário do projeto (perfil CEDESP: aluno).
 * Não altera valores de API/status — só o que a pessoa lê na tela.
 * Protege o status "Em acolhimento".
 */
export function adaptarTextoPessoa(texto, nomeProjeto) {
  if (texto == null) return texto;
  if (!projetoUsaPerfilCedesp(nomeProjeto)) return texto;
  const original = String(texto);
  if (!original) return original;

  const protecoes = [];
  let saida = original.replace(/\bEm acolhimento\b/gi, (match) => {
    const token = `\u0000P${protecoes.length}\u0000`;
    protecoes.push(match);
    return token;
  });

  const trocas = [
    [/Comportamental\s*\/\s*Convivência/gi, 'Comportamental / Disciplina'],
    [/Reclamação do convivente/gi, 'Reclamação do aluno'],
    [/Termo de reclamação do convivente/gi, 'Termo de reclamação do aluno'],
    [/Autor convivente/gi, 'Autor aluno'],
    [/Novos acolhimentos/gi, 'Novos alunos'],
    [/população acolhida/gi, 'alunos'],
    [/População Acolhida/g, 'Alunos'],
    [/Conviventes/g, 'Alunos'],
    [/conviventes/g, 'alunos'],
    [/Convivente/g, 'Aluno'],
    [/convivente/g, 'aluno'],
    [/Acolhidos/g, 'Alunos'],
    [/acolhidos/g, 'alunos'],
    [/Acolhido/g, 'Aluno'],
    [/acolhido/g, 'aluno'],
    [/Acolhimentos/g, 'Cadastros'],
    [/acolhimentos/g, 'cadastros'],
    [/Acolhimento/g, 'Cadastro'],
    [/acolhimento/g, 'cadastro'],
    [/Convivência/g, 'Disciplina'],
    [/convivência/g, 'disciplina'],
  ];

  for (const [padrao, substituto] of trocas) {
    saida = saida.replace(padrao, substituto);
  }

  protecoes.forEach((valor, indice) => {
    saida = saida.replace(`\u0000P${indice}\u0000`, valor);
  });

  return saida;
}

/** Vocabulário completo do projeto (pessoa + acomodação). */
export function rotulosProjeto(nomeProjeto) {
  return {
    pessoa: rotulosPessoa(nomeProjeto),
    acomodacao: rotulosAcomodacao(nomeProjeto),
    texto: (valor) => adaptarTextoPessoa(valor, nomeProjeto),
  };
}

/** Casas que já têm rotina, atividades e convênio próprios. */
export function projetoTemCustomizacaoOperacional(nome) {
  const texto = textoProjeto(nome);
  if (projetoEhReencontroPari(nome)) return true;
  if (texto.includes('casa porto')) return true;
  return texto.includes('siat') || texto.includes('armenia');
}

const MENUS_SEM_CUSTOMIZACAO = ['/rotina', '/atividades', '/convenio-sisa'];
const MENUS_SO_SEDE = ['/conviventes', '/quartos'];
/** Base da Rotina Diária em todos os projetos que a têm: registro, histórico, dashboard e ajustes. */
const ROTINA_VISIVEL_BASE = new Set([
  '/rotina',
  '/rotina/historico',
  '/rotina/dashboard',
  '/rotina/ajustes-totais',
]);
const ROTINA_VISIVEL_SO_REFEICOES = ROTINA_VISIVEL_BASE;
const ROTINA_VISIVEL_CTA_CANINDE = new Set(['/rotina', '/rotina/lavanderia']);
/** Perfil CEDESP: mesma base da rotina; sem lavanderia/pertences/kit por enquanto. */
const ROTINA_VISIVEL_CEDESP = ROTINA_VISIVEL_BASE;
/** CDI: mesma base da rotina, sem o módulo de salas/acomodações. */
const MENUS_OCULTOS_CDI = ['/quartos'];

function caminhoDoMenu(pathname) {
  return String(pathname || '').split('?')[0];
}

function caminhoCoberto(pathname, prefixos) {
  const path = caminhoDoMenu(pathname);
  return prefixos.some((prefixo) => path === prefixo || path.startsWith(`${prefixo}/`));
}

/** Rotina, Atividades e Convênio ficam só nas casas já customizadas. Na Sede, também saem Conviventes e Acomodações. CAE I Centro, Pauliceia, Rivoli, Victory, República Recomeçar, CEDESP, CDI - CENTRO DIA IDOSOS e CRIAR & TOCAR veem Rotina (registro, histórico, dashboard e ajustes). O CDI e o CRIAR & TOCAR veem Atividades. O CDI não vê Acomodações/Salas. O CRIAR & TOCAR não vê Acompanhamentos, Conferência SISA nem referências ao SISA. O CTA Canindé vê Atividades e Lavanderia (sem secagem). */
const MENUS_SO_CRIAR = [
  '/conviventes/contribuintes',
  '/conviventes/matricula-criar',
  '/atividades/contribuintes',
  '/atividades/boletim',
  '/atividades/calendario',
  '/turmas',
];

export function menuOcultoNoProjeto(pathname, nomeProjeto) {
  if (!String(nomeProjeto || '').trim()) return false;
  if (!projetoEhCriarETocar(nomeProjeto) && caminhoCoberto(pathname, MENUS_SO_CRIAR)) return true;
  if (projetoRotinaSoRefeicoes(nomeProjeto)) {
    const path = caminhoDoMenu(pathname);
    if (caminhoCoberto(path, ['/atividades', '/convenio-sisa'])) return true;
    if (path === '/rotina' || path.startsWith('/rotina/')) {
      return !ROTINA_VISIVEL_SO_REFEICOES.has(path);
    }
    return false;
  }
  if (projetoEhCtaCaninde(nomeProjeto)) {
    const path = caminhoDoMenu(pathname);
    if (caminhoCoberto(path, ['/atividades'])) return false;
    if (caminhoCoberto(path, ['/convenio-sisa'])) return true;
    if (path === '/rotina' || path.startsWith('/rotina/')) {
      return !ROTINA_VISIVEL_CTA_CANINDE.has(path);
    }
    return false;
  }
  if (projetoEhCdiArteDeViver(nomeProjeto)) {
    const path = caminhoDoMenu(pathname);
    if (caminhoCoberto(path, MENUS_OCULTOS_CDI)) return true;
    if (caminhoCoberto(path, ['/atividades'])) return false;
    if (caminhoCoberto(path, ['/convenio-sisa'])) return true;
    if (path === '/rotina' || path.startsWith('/rotina/')) {
      return !ROTINA_VISIVEL_CEDESP.has(path);
    }
    return false;
  }
  if (projetoUsaPerfilCedesp(nomeProjeto)) {
    const path = caminhoDoMenu(pathname);
    if (projetoEhCriarETocar(nomeProjeto) && caminhoCoberto(path, ['/atividades/conferencia-sisa'])) return true;
    if (projetoEhCriarETocar(nomeProjeto) && caminhoCoberto(path, ['/quartos'])) return true;
    if (projetoEhCriarETocar(nomeProjeto) && caminhoCoberto(path, ['/atividades'])) return false;
    if (projetoEhCriarETocar(nomeProjeto) && caminhoCoberto(path, ['/conviventes/acompanhamentos'])) return true;
    if (caminhoCoberto(path, ['/atividades', '/convenio-sisa'])) return true;
    if (path === '/rotina' || path.startsWith('/rotina/')) {
      return !ROTINA_VISIVEL_CEDESP.has(path);
    }
    return false;
  }
  if (!projetoTemCustomizacaoOperacional(nomeProjeto) && caminhoCoberto(pathname, MENUS_SEM_CUSTOMIZACAO)) {
    return true;
  }
  return projetoEhSedeAeb(nomeProjeto) && caminhoCoberto(pathname, MENUS_SO_SEDE);
}
