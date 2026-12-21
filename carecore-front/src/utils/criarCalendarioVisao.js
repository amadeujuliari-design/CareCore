/** Grade visual do calendário letivo (Criar & Tocar) — calendário operacional SP. */

const DIAS_CURTOS = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'];
const MESES_PT = [
  'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
  'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro',
];

export function hojeOperacionalIso(agora = new Date()) {
  return new Intl.DateTimeFormat('en-CA', {
    timeZone: 'America/Sao_Paulo',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(agora);
}

export function partesDeIso(iso) {
  const texto = String(iso || '').slice(0, 10);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(texto)) return null;
  const [ano, mes, dia] = texto.split('-').map(Number);
  return { ano, mes, dia, iso: texto };
}

export function isoDePartes(ano, mes, dia) {
  const pad = (n) => String(n).padStart(2, '0');
  return `${ano}-${pad(mes)}-${pad(dia)}`;
}

export function rotuloMesAno(ano, mes) {
  return `${MESES_PT[mes - 1] || mes} ${ano}`;
}

export function diasSemanaRotulos() {
  return [...DIAS_CURTOS];
}

export function mesesRotulos() {
  return [...MESES_PT];
}

/** Grade mensal com domingo na 1ª coluna (padrão Outlook/Google). */
export function montarGradeMes(ano, mes, { hojeIso } = {}) {
  const primeiro = new Date(ano, mes - 1, 1);
  const offset = primeiro.getDay();
  const total = new Date(ano, mes, 0).getDate();
  const celulas = [];
  for (let i = 0; i < offset; i += 1) {
    celulas.push({ key: `vazio-${i}`, vazio: true });
  }
  for (let dia = 1; dia <= total; dia += 1) {
    const iso = isoDePartes(ano, mes, dia);
    celulas.push({
      key: iso,
      iso,
      dia,
      vazio: false,
      ehHoje: Boolean(hojeIso && iso === hojeIso),
      foraMes: false,
    });
  }
  while (celulas.length % 7 !== 0) {
    celulas.push({ key: `vazio-fim-${celulas.length}`, vazio: true });
  }
  return celulas;
}

/** Semana (dom–sáb) que contém a data ISO. */
export function montarGradeSemana(isoRef, { hojeIso } = {}) {
  const partes = partesDeIso(isoRef) || partesDeIso(hojeOperacionalIso());
  const base = new Date(partes.ano, partes.mes - 1, partes.dia);
  const inicio = new Date(base);
  inicio.setDate(base.getDate() - base.getDay());
  const celulas = [];
  for (let i = 0; i < 7; i += 1) {
    const dia = new Date(inicio);
    dia.setDate(inicio.getDate() + i);
    const iso = isoDePartes(dia.getFullYear(), dia.getMonth() + 1, dia.getDate());
    celulas.push({
      key: iso,
      iso,
      dia: dia.getDate(),
      mes: dia.getMonth() + 1,
      ano: dia.getFullYear(),
      vazio: false,
      ehHoje: Boolean(hojeIso && iso === hojeIso),
      foraMes: false,
    });
  }
  return celulas;
}

export function inicioSemanaIso(isoRef) {
  const grade = montarGradeSemana(isoRef);
  return grade[0]?.iso || isoRef;
}

export function fimSemanaIso(isoRef) {
  const grade = montarGradeSemana(isoRef);
  return grade[6]?.iso || isoRef;
}

export function avancarMes(ano, mes, delta) {
  const data = new Date(ano, mes - 1 + delta, 1);
  return { ano: data.getFullYear(), mes: data.getMonth() + 1 };
}

export function avancarSemana(isoRef, deltaDias) {
  const partes = partesDeIso(isoRef) || partesDeIso(hojeOperacionalIso());
  const data = new Date(partes.ano, partes.mes - 1, partes.dia + deltaDias);
  return isoDePartes(data.getFullYear(), data.getMonth() + 1, data.getDate());
}

export function agruparEventosPorDia(itens = []) {
  const mapa = new Map();
  itens.forEach((item) => {
    const iso = String(item?.data || '').slice(0, 10);
    if (!iso) return;
    if (!mapa.has(iso)) mapa.set(iso, []);
    mapa.get(iso).push(item);
  });
  return mapa;
}

export function contarEventosNoMes(itens, ano, mes) {
  const prefixo = `${ano}-${String(mes).padStart(2, '0')}`;
  return (itens || []).filter((item) => String(item.data || '').startsWith(prefixo)).length;
}

export function corPrincipalDoDia(eventosDoDia = []) {
  const comCor = (eventosDoDia || []).find((item) => item?.cor);
  return comCor?.cor || (eventosDoDia?.[0]?.cor) || null;
}

export function filtrarEventosDaVista(itens = [], { vista, ano, mes, diaFoco } = {}) {
  const lista = [...(itens || [])].sort((a, b) => String(a.data || '').localeCompare(String(b.data || '')));
  if (vista === 'ano') {
    const prefixo = `${ano}-`;
    return lista.filter((item) => String(item.data || '').startsWith(prefixo));
  }
  if (vista === 'mes') {
    const prefixo = `${ano}-${String(mes).padStart(2, '0')}`;
    return lista.filter((item) => String(item.data || '').startsWith(prefixo));
  }
  const inicio = inicioSemanaIso(diaFoco);
  const fim = fimSemanaIso(diaFoco);
  return lista.filter((item) => {
    const data = String(item.data || '').slice(0, 10);
    return data >= inicio && data <= fim;
  });
}
