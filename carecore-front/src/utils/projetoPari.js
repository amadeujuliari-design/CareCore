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

/** Reencontro Pari, Pauliceia e CTA Canindé: vínculo familiar e navegação entre membros na ficha. */
export function projetoUsaFamilias(nome) {
  return projetoEhReencontroPari(nome) || projetoEhCaeFPauliceia(nome) || projetoEhCtaCaninde(nome);
}

/** CAE I Centro e CAE F Pauliceia: registro/histórico da rotina só com refeições. */
export function projetoRotinaSoRefeicoes(nome) {
  return projetoEhCaeICentro(nome) || projetoEhCaeFPauliceia(nome);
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

/** Pari, Anhangabaú, Cruzeiro, CAE I Centro e Pauliceia não bipam entrada e saída. O Jabaquara bipa. */
export function projetoSemFluxoPortaria(nome) {
  if (projetoRotinaSoRefeicoes(nome)) return true;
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
  filtroCom: 'Com Mesa (Fixo/Trans.)',
  filtroSem: 'Sem Mesa (Centro Dia)',
  semCamaCarteirinha: 'Sem Mesa (Centro Dia)',
  apenasDiurno: 'Apenas Atendimento Diurno',
  ajudaEdicaoProntuario: 'Apenas Gestor e Técnico podem alterar sala/mesa pelo módulo Salas.',
};

/** Rótulos de acomodação (CEDESP: Salas / Mesas). */
export function rotulosAcomodacao(nomeProjeto) {
  return projetoEhCedesp(nomeProjeto) ? ROTULOS_ACOMODACAO_CEDESP : ROTULOS_ACOMODACAO_PADRAO;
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
const ROTINA_VISIVEL_SO_REFEICOES = new Set(['/rotina', '/rotina/historico']);
const ROTINA_VISIVEL_CTA_CANINDE = new Set(['/rotina', '/rotina/lavanderia']);

function caminhoDoMenu(pathname) {
  return String(pathname || '').split('?')[0];
}

function caminhoCoberto(pathname, prefixos) {
  const path = caminhoDoMenu(pathname);
  return prefixos.some((prefixo) => path === prefixo || path.startsWith(`${prefixo}/`));
}

/** Rotina, Atividades e Convênio ficam só nas casas já customizadas. Na Sede, também saem Conviventes e Acomodações. CAE I Centro e Pauliceia veem só a rotina diária e o histórico. O CTA Canindé vê Atividades e Lavanderia (sem secagem). */
export function menuOcultoNoProjeto(pathname, nomeProjeto) {
  if (!String(nomeProjeto || '').trim()) return false;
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
  if (!projetoTemCustomizacaoOperacional(nomeProjeto) && caminhoCoberto(pathname, MENUS_SEM_CUSTOMIZACAO)) {
    return true;
  }
  return projetoEhSedeAeb(nomeProjeto) && caminhoCoberto(pathname, MENUS_SO_SEDE);
}
