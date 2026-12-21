/** Dados normalizados da carteirinha — compartilhado entre preview e impressão. */
import { avaliarCarteirinhaConvivente } from './carteirinhaValidadeUtils.js';
import { formatarDataBr } from './dataBrasilUtils.js';
import { projetoEhCriarETocar, projetoOcultaSisa, rotulosAcomodacao } from './projetoPari.js';
const CRIAR_ENDERECO = 'Estrada de Itapecerica, 7453 – Capão Redondo – São Paulo/SP';
const CRIAR_TELEFONE = '(11) 93280-2585';
const CRIAR_SITE = 'aeb-brasil.org.br';

function somenteDigitos(valor) {
  return String(valor || '').replace(/\D/g, '');
}

function formatarCpfCarteirinha(valor) {
  const digitos = somenteDigitos(valor).slice(0, 11);
  return digitos
    .replace(/^(\d{3})(\d)/, '$1.$2')
    .replace(/^(\d{3})\.(\d{3})(\d)/, '$1.$2.$3')
    .replace(/\.(\d{3})(\d)/, '.$1-$2');
}

function formatarTelefoneCarteirinha(valor) {
  const digitos = somenteDigitos(valor).slice(0, 11);
  if (digitos.length <= 10) {
    return digitos.replace(/^(\d{2})(\d)/, '($1) $2').replace(/(\d{4})(\d)/, '$1-$2');
  }
  return digitos.replace(/^(\d{2})(\d)/, '($1) $2').replace(/(\d{5})(\d)/, '$1-$2');
}

export function linhasTurmaCarteirinha(convivente) {
  const bruto = convivente?.turmas_carteirinha ?? convivente?.turmas ?? [];
  const lista = Array.isArray(bruto)
    ? bruto
    : String(bruto || '')
      .split(/\n|;/)
      .map((item) => item.trim());
  return lista
    .map((item) => String(item || '').trim())
    .filter(Boolean)
    .slice(0, 4);
}

export function contatoCarteirinhaCriar(identidadeRelatorio = null) {
  const siteBruto = String(identidadeRelatorio?.relatorio_site || CRIAR_SITE)
    .replace(/^https?:\/\//i, '')
    .replace(/\/$/, '');
  const telefone = identidadeRelatorio?.relatorio_telefone
    ? formatarTelefoneCarteirinha(identidadeRelatorio.relatorio_telefone)
    : CRIAR_TELEFONE;
  const enderecoRelatorio = String(identidadeRelatorio?.relatorio_rodape_linha1 || '').trim();
  return {
    endereco: enderecoRelatorio || CRIAR_ENDERECO,
    enderecoLinhas: enderecoRelatorio && !enderecoRelatorio.includes('Estrada de Itapecerica')
      ? [enderecoRelatorio]
      : ['Estrada de Itapecerica, 7453 – Capão Redondo', 'São Paulo/SP · CEP 05858-003'],
    telefone,
    site: siteBruto || CRIAR_SITE,
  };
}

/** Casa Porto não usa acomodação na carteirinha. */
export function carteirinhaOcultaAcomodacao(nomeProjeto) {
  const texto = String(nomeProjeto || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/\s+/g, ' ');
  return texto.includes('casa porto');
}

export function resolverDadosCarteirinha(
  convivente,
  quartos = [],
  tecnicos = [],
  fotoCaminho = null,
  nomeProjeto = '',
) {
  if (!convivente) return null;

  const rotulos = rotulosAcomodacao(nomeProjeto);
  let nomeAcomodacao = rotulos.semCamaCarteirinha;
  let tipoAcomodacao = '-';

  if (convivente.leito_id) {
    for (const q of quartos) {
      const leito = q.leitos?.find((l) => l.id === convivente.leito_id);
      if (leito) {
        nomeAcomodacao = `${q.nome} - ${leito.identificacao}`;
        tipoAcomodacao = q.modalidade === 'Transitorio' ? 'Transitório' : 'Fixo';
        break;
      }
    }
  }

  const carteirinhaStatus = avaliarCarteirinhaConvivente(convivente, quartos);

  const codigoBarrasValor = convivente.numero_institucional
    ? String(convivente.numero_institucional)
    : convivente.cpf
      ? convivente.cpf.replace(/\D/g, '')
      : String(convivente.id || '').substring(0, 8);

  // Não usar new Date('AAAA-MM-DD'): vira UTC e atrasa 1 dia em America/Sao_Paulo.
  const dataEntradaFormatada = convivente.data_entrada
    ? (formatarDataBr(convivente.data_entrada) || 'Não informada')
    : 'Não informada';

  const tecnicoResponsavel = tecnicos.find((tec) => tec.id === convivente.tecnico_id);

  return {
    nome: convivente.nome_social || convivente.nome_completo || '-',
    prontuario: convivente.numero_institucional || 'S/N',
    sisa: convivente.numero_sisa || 'S/N',
    cpf: convivente.cpf || 'Não inf.',
    entrada: dataEntradaFormatada,
    tecnico: tecnicoResponsavel?.nome || 'Não vinculado',
    nomeAcomodacao,
    tipoAcomodacao,
    acomodacaoTransitoria: tipoAcomodacao === 'Transitório',
    codigoBarrasValor,
    qrValue: String(convivente.id || ''),
    foto: fotoCaminho ?? convivente.foto_url ?? null,
    provisoria: carteirinhaStatus.provisoria,
    preferencial: carteirinhaStatus.preferencial,
    rotuloProvisoria: carteirinhaStatus.provisoria ? 'PROVISÓRIA' : null,
    rotuloPreferencial: carteirinhaStatus.preferencial ? 'PREFERENCIAL' : null,
    turmas: linhasTurmaCarteirinha(convivente),
  };
}

function escaparHtml(valor) {
  return String(valor ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

/** Evita que o CSS da 1ª carteirinha do lote sobrescreva cores das demais. */
export function prefixarEstiloCarteirinha(css, escopoClasse) {
  if (!css || !escopoClasse) return css;

  const prefix = `.${escopoClasse}`;

  return css.replace(/(^|})\s*([^@{}][^{]*)\{/g, (match, fechamento, seletores) => {
    const lista = seletores
      .split(',')
      .map((sel) => {
        const limpo = sel.trim();
        if (!limpo) return limpo;
        return `${prefix} ${limpo}`;
      })
      .join(', ');
    return `${fechamento} ${lista} {`;
  });
}

/**
 * HTML autocontido 70×100 mm — não depende de Tailwind nem do layout da app.
 */
export function gerarHtmlCarteirinhaUnitaria(
  dados,
  {
    fotoDataUrl = '',
    qrSvgHtml = '',
    barcodeSvgHtml = '',
    logoProjetoDataUrl = '',
    logoCarecoreDataUrl = '',
    logoPrefeituraDataUrl = '',
    logoFclDataUrl = '',
    nomeProjeto = 'Projeto',
    identidadeRelatorio = null,
  } = {},
) {
  if (projetoEhCriarETocar(nomeProjeto)) {
    return gerarHtmlCarteirinhaCriar(dados, {
      fotoDataUrl,
      qrSvgHtml,
      barcodeSvgHtml,
      logoProjetoDataUrl,
      logoPrefeituraDataUrl,
      logoFclDataUrl,
      identidadeRelatorio,
    });
  }

  const d = dados;
  const cabecalhoCor = d.provisoria ? '#ea580c' : (d.preferencial ? '#d97706' : '#0ea5e9');
  const boxAcom = d.provisoria
    ? 'background:#fff7ed;border:1px solid #fdba74;'
    : (d.preferencial
      ? 'background:#fffbeb;border:1px solid #fcd34d;'
      : (d.acomodacaoTransitoria
        ? 'background:#fffbeb;border:1px solid #fde68a;'
        : 'background:#eff6ff;border:1px solid #dbeafe;'));
  const tituloAcom = d.provisoria ? 'color:#c2410c;' : (d.preferencial ? 'color:#b45309;' : (d.acomodacaoTransitoria ? 'color:#b45309;' : 'color:#0ea5e9;'));
  const tipoAcom = d.provisoria ? 'color:#c2410c;' : (d.preferencial ? 'color:#b45309;' : (d.acomodacaoTransitoria ? 'color:#b45309;' : 'color:#2563eb;'));
  const seloHtml = [
    d.rotuloProvisoria ? `<div style="margin-top:4px;font-size:8px;font-weight:900;letter-spacing:0.12em;color:#c2410c;">${escaparHtml(d.rotuloProvisoria)}</div>` : '',
    d.rotuloPreferencial ? `<div style="margin-top:2px;font-size:8px;font-weight:900;letter-spacing:0.12em;color:#b45309;">${escaparHtml(d.rotuloPreferencial)}</div>` : '',
  ].filter(Boolean).join('');

  const fotoBloco = fotoDataUrl
    ? `<img src="${fotoDataUrl}" alt="" style="width:100%;height:100%;object-fit:cover;display:block;" />`
    : '<span style="font-size:22px;opacity:0.25;">○</span>';

  const qrBloco = qrSvgHtml
    || `<img src="https://api.qrserver.com/v1/create-qr-code/?size=64x64&data=${encodeURIComponent(d.qrValue)}" width="64" height="64" alt="QR" />`;

  return `<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <title>Carteirinha CareCore+</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      width: 70mm;
      height: 100mm;
      overflow: hidden;
      background: #fff;
      font-family: Arial, Helvetica, sans-serif;
    }
    @page { size: 70mm 100mm; margin: 0; }
    .card {
      width: 70mm;
      height: 100mm;
      border: 1px solid #000;
      overflow: hidden;
      display: flex;
      flex-direction: column;
      background: #fff;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }
    .head {
      background: ${cabecalhoCor};
      color: #fff;
      text-align: center;
      padding: 4px 6px 3px;
    }
    .logos {
      display: flex;
      gap: 6px;
      align-items: center;
      justify-content: space-between;
    }
    .logo-box {
      height: 10.5mm;
      flex: 1;
      border-radius: 4px;
      background: rgba(255, 255, 255, 0.95);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 2px 4px;
      overflow: hidden;
    }
    .logo-box img {
      max-width: 100%;
      max-height: 9mm;
      object-fit: contain;
      display: block;
    }
    .logo-text {
      color: #0ea5e9;
      font-size: 8px;
      font-weight: 900;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .head p {
      font-size: 5px;
      opacity: 0.85;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      margin-top: 2px;
    }
    .body {
      flex: 1;
      padding: 8px 10px;
      display: flex;
      flex-direction: column;
    }
    .top {
      display: flex;
      gap: 8px;
      margin-bottom: 6px;
    }
    .foto {
      width: 22mm;
      height: 28mm;
      border: 1px solid #d1d5db;
      border-radius: 4px;
      overflow: hidden;
      display: flex;
      align-items: center;
      justify-content: center;
      background: #f3f4f6;
      flex-shrink: 0;
    }
    .qr {
      flex: 1;
      border: 1px solid #e5e7eb;
      border-radius: 4px;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      padding: 4px;
    }
    .qr span {
      font-size: 6px;
      color: #9ca3af;
      font-family: monospace;
      margin-top: 2px;
    }
    .nome {
      font-size: 11.5px;
      font-weight: 900;
      text-transform: uppercase;
      line-height: 1.15;
      margin-bottom: 4px;
      color: #111827;
    }
    .grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 3px;
      font-size: 8px;
      font-family: monospace;
      color: #374151;
      background: #f9fafb;
      border: 1px solid #f3f4f6;
      border-radius: 4px;
      padding: 5px 6px;
      margin-bottom: 6px;
    }
    .grid .full { grid-column: 1 / -1; }
    .grid b { color: #6b7280; font-weight: 700; }
    .acom {
      padding: 5px 6px;
      border-radius: 4px;
      font-size: 7.5px;
      margin-bottom: 6px;
      ${boxAcom}
    }
    .acom .t1 {
      font-weight: 800;
      text-transform: uppercase;
      margin-bottom: 2px;
      ${tituloAcom}
    }
    .acom .t2 {
      font-size: 8.5px;
      font-weight: 600;
      color: #1f2937;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .acom .t3 {
      font-weight: 800;
      text-transform: uppercase;
      margin-top: 2px;
      ${tipoAcom}
    }
    .bar {
      margin-top: auto;
      text-align: center;
    }
    .bar .lbl {
      font-size: 6px;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: #9ca3af;
      font-weight: 700;
      margin-bottom: 3px;
    }
    .bar svg { display: block; margin: 0 auto; }
    .bar .num {
      font-size: 7px;
      letter-spacing: 2px;
      font-family: monospace;
      color: #374151;
      margin-top: 2px;
    }
  </style>
</head>
<body>
  <div class="card">
    <div class="head">
      <div class="logos">
        <div class="logo-box">
          ${
            logoProjetoDataUrl
              ? `<img src="${logoProjetoDataUrl}" alt="${escaparHtml(nomeProjeto)}" />`
              : `<span class="logo-text">${escaparHtml(nomeProjeto)}</span>`
          }
        </div>
        <div class="logo-box">
          ${
            logoCarecoreDataUrl
              ? `<img src="${logoCarecoreDataUrl}" alt="CareCore+" />`
              : '<span class="logo-text">CareCore+</span>'
          }
        </div>
      </div>
      <p>Identidade Institucional</p>
    </div>
    <div class="body">
      <div class="top">
        <div class="foto">${fotoBloco}</div>
        <div class="qr">${qrBloco}<span>Escanear ID</span></div>
      </div>
      <div class="nome">${escaparHtml(d.nome)}</div>
      ${seloHtml}
      <div class="grid">
        <div><b>PRONT:</b> #${escaparHtml(d.prontuario)}</div>
        ${projetoOcultaSisa(nomeProjeto) ? '' : `<div><b>SISA:</b> ${escaparHtml(d.sisa)}</div>`}
        <div class="full"><b>CPF:</b> ${escaparHtml(d.cpf)}</div>
        <div class="full"><b>ENTRADA:</b> ${escaparHtml(d.entrada)}</div>
        <div class="full"><b>TÉCNICO:</b> ${escaparHtml(d.tecnico)}</div>
      </div>
      ${carteirinhaOcultaAcomodacao(nomeProjeto)
        ? `<div class="acom" style="text-align:center;padding:8px 6px;"><div class="t1" style="margin:0;font-size:9px;letter-spacing:0.04em;">${escaparHtml(nomeProjeto)}</div></div>`
        : `<div class="acom">
        <div class="t1">Acomodação Atual</div>
        <div class="t2">${escaparHtml(d.nomeAcomodacao)}</div>
        <div class="t3">Tipo: ${escaparHtml(d.tipoAcomodacao)}</div>
      </div>`}
      <div class="bar">
        <div class="lbl">Identificação de Acesso</div>
        ${barcodeSvgHtml ? `<div style="display:flex;justify-content:center;line-height:0;">${barcodeSvgHtml}</div>` : ''}
        <div class="num">${escaparHtml(d.codigoBarrasValor)}</div>
      </div>
    </div>
  </div>
</body>
</html>`;
}

function gerarHtmlCarteirinhaCriar(
  dados,
  {
    fotoDataUrl = '',
    qrSvgHtml = '',
    barcodeSvgHtml = '',
    logoProjetoDataUrl = '',
    logoPrefeituraDataUrl = '',
    logoFclDataUrl = '',
    identidadeRelatorio = null,
  } = {},
) {
  const d = dados;
  const contato = contatoCarteirinhaCriar(identidadeRelatorio);
  const turmas = Array.isArray(d.turmas) ? d.turmas : [];
  const cpf = d.cpf && d.cpf !== 'Não inf.' ? formatarCpfCarteirinha(d.cpf) : 'Não informado';
  const preferencial = Boolean(d.preferencial);
  const seloProvisorio = d.rotuloProvisoria
    ? `<div class="selo provisoria">${escaparHtml(d.rotuloProvisoria)}</div>`
    : '';
  const seloPreferencial = preferencial
    ? '<div class="faixa-preferencial">Preferencial</div>'
    : '';
  const fotoBloco = fotoDataUrl
    ? `<img src="${fotoDataUrl}" alt="" />`
    : '<span class="foto-vazia">○</span>';
  const qrBloco = qrSvgHtml
    || `<img src="https://api.qrserver.com/v1/create-qr-code/?size=68x68&data=${encodeURIComponent(d.qrValue)}" width="68" height="68" alt="QR" />`;
  const turmasHtml = turmas.length
    ? turmas.map((linha) => `<p>${escaparHtml(linha)}</p>`).join('')
    : '<p class="vazio">Turmas ainda não vinculadas</p>';
  const logoHtml = logoProjetoDataUrl
    ? `<img src="${logoProjetoDataUrl}" alt="Criar & Tocar" />`
    : '<span class="logo-texto">Criar & Tocar</span>';
  const parceirosHtml = [
    logoPrefeituraDataUrl
      ? `<img class="parceiro prefeitura" src="${logoPrefeituraDataUrl}" alt="Prefeitura de São Paulo" />`
      : '',
    logoFclDataUrl
      ? `<img class="parceiro fcl" src="${logoFclDataUrl}" alt="Fundação Cerqueira Leite" />`
      : '',
  ].filter(Boolean).join('');

  return `<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <title>Carteirinha Criar & Tocar</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      width: 70mm;
      height: 100mm;
      overflow: hidden;
      background: #fff;
      font-family: Arial, Helvetica, sans-serif;
    }
    @page { size: 70mm 100mm; margin: 0; }
    .card {
      position: relative;
      width: 70mm;
      height: 100mm;
      overflow: hidden;
      background: ${preferencial ? '#fffbeb' : '#fff'};
      border: ${preferencial ? '2.4px solid #f59e0b' : 'none'};
      box-shadow: ${preferencial ? 'inset 0 0 0 1.2px #d97706' : 'none'};
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }
    .site {
      position: absolute;
      left: 0.4mm;
      top: 1mm;
      bottom: 17mm;
      width: 4.6mm;
      color: ${preferencial ? '#d97706' : '#0b6e86'};
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 5.5px;
      font-weight: 700;
      letter-spacing: 0.12em;
      writing-mode: vertical-rl;
      transform: rotate(180deg);
    }
    .corpo {
      height: 100%;
      padding: 2mm 2.2mm 18.5mm 5.2mm;
      display: flex;
      flex-direction: column;
      align-items: center;
    }
    .logo {
      height: 15mm;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .logo img { max-height: 14.5mm; max-width: 32mm; object-fit: contain; }
    .logo-texto { color: #db4815; font-size: 9px; font-weight: 900; text-transform: uppercase; }
    .faixa-preferencial {
      margin: 0 auto 0.6mm;
      padding: 0.4mm 2.2mm;
      border-radius: 999px;
      background: #d97706;
      color: #fff;
      font-size: 6.5px;
      font-weight: 900;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      text-align: center;
    }
    .topo { margin-top: 0.8mm; display: flex; align-items: center; justify-content: center; gap: 2.2mm; }
    .foto {
      width: 22mm;
      height: 24mm;
      background: #f3f4f6;
      overflow: hidden;
      display: flex;
      align-items: center;
      justify-content: center;
      ${preferencial ? 'border: 1.6px solid #f59e0b;' : ''}
    }
    .foto img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .foto-vazia { font-size: 22px; opacity: 0.2; }
    .qr { display: flex; flex-direction: column; align-items: center; }
    .qr span { font-size: 5px; color: #9ca3af; margin-top: 1px; }
    .nome {
      margin-top: 1.8mm;
      padding: 0 1mm;
      text-align: center;
      font-size: 13px;
      font-weight: 900;
      letter-spacing: -0.01em;
      line-height: 1.1;
      color: #111827;
    }
    .selo.provisoria {
      text-align: center;
      font-size: 6.5px;
      font-weight: 900;
      letter-spacing: 0.04em;
      text-transform: uppercase;
      color: #c2410c;
    }
    .cpf { margin-top: 0.7mm; text-align: center; font-size: 8px; font-weight: 700; color: #1f2937; }
    .turmas {
      margin-top: 1.2mm;
      min-height: 12mm;
      padding: 0 1.5mm;
      text-align: center;
      font-size: 7px;
      line-height: 1.35;
      color: #374151;
    }
    .turmas .vazio { color: #9ca3af; }
    .bar { margin-top: auto; line-height: 0; }
    .rodape {
      position: absolute;
      left: 0;
      right: 0;
      bottom: 0;
      height: 17mm;
      background: #0b6e86;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 3.5mm;
      padding: 2mm 3mm 0;
    }
    .onda {
      position: absolute;
      left: 0;
      right: 0;
      top: 0;
      height: 2.2mm;
      background: #db4815;
      clip-path: ellipse(70% 100% at 50% 0%);
    }
    .parceiro { object-fit: contain; display: block; }
    .parceiro.prefeitura { max-height: 11mm; max-width: 30mm; }
    .parceiro.fcl { max-height: 11mm; max-width: 16mm; }
  </style>
</head>
<body>
  <div class="card">
    <div class="site">${escaparHtml(contato.site)}</div>
    <div class="corpo">
      <div class="logo">${logoHtml}</div>
      ${seloPreferencial}
      <div class="topo">
        <div class="foto">${fotoBloco}</div>
        <div class="qr">${qrBloco}<span>Lanche</span></div>
      </div>
      <div class="nome">${escaparHtml(d.nome)}</div>
      ${seloProvisorio}
      <div class="cpf">CPF: ${escaparHtml(cpf)}</div>
      <div class="turmas">${turmasHtml}</div>
      <div class="bar">${barcodeSvgHtml || ''}</div>
    </div>
    <div class="rodape">
      <div class="onda"></div>
      ${parceirosHtml}
    </div>
  </div>
</body>
</html>`;
}
