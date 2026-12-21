import {
  DIREITOS_RESERVADOS_TITULO,
  obterUrlDireitosReservados,
} from './direitosReservados.js';
import { formatarDataBr } from './dataBrasilUtils.js';
import { abrirPreviewHtml } from './imprimirRelatorio.js';
import {
  CONTRATO_CRIAR_SUBTITULO,
  CONTRATO_CRIAR_TITULO,
  TERMO_LGPD_CRIAR_SUBTITULO,
  TERMO_LGPD_CRIAR_TEXTO,
  TERMO_LGPD_CRIAR_TITULO,
  dataExtensoSaoPaulo,
  marcarOpcao,
  meioPagamentoEhPix,
  meioPagamentoEhTransferencia,
} from './criarMatriculaTextos.js';
import {
  obterLogoRelatorioDataUrl,
  obterLogoRelatorioSrc,
} from './relatorioIdentidadePrint.js';

function escapar(valor) {
  return String(valor || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function agoraBr() {
  return new Date().toLocaleString('pt-BR', { timeZone: 'America/Sao_Paulo' });
}

function nomeProjetoIdentidade(identidade) {
  return identidade?.relatorio_nome_exibicao || 'Criar & Tocar';
}

function logoSrcIdentidade(identidade) {
  return obterLogoRelatorioSrc(identidade?.logo_src || '');
}

function rodapeItensIdentidade(identidade) {
  return [
    identidade?.relatorio_rodape_linha1,
    identidade?.relatorio_rodape_linha2,
    identidade?.relatorio_telefone ? `Telefone: ${identidade.relatorio_telefone}` : '',
    identidade?.relatorio_email ? `E-mail: ${identidade.relatorio_email}` : '',
    identidade?.relatorio_site ? `Site: ${identidade.relatorio_site}` : '',
  ].filter(Boolean);
}

function estilosDocumento({ layoutContrato = false, layoutTermo = false } = {}) {
  const contrato = layoutContrato
    ? `
  body.layout-contrato { font-size: 12.8px; line-height: 1.5; padding: 0; }
  body.layout-contrato .pagina {
    box-sizing: border-box;
    width: 100%;
    min-height: 277mm;
    padding: 11mm 12mm 10mm;
    display: flex;
    flex-direction: column;
  }
  body.layout-contrato .pagina-quebra {
    break-after: page;
    page-break-after: always;
  }
  body.layout-contrato .pagina-conteudo {
    flex: 1 1 auto;
    display: flex;
    flex-direction: column;
    min-height: 0;
  }
  body.layout-contrato .espaco-folha { flex: 1 1 auto; min-height: 10mm; }
  body.layout-contrato .cabecalho { margin-bottom: 12px; padding-bottom: 10px; }
  body.layout-contrato .logo { width: 148px; max-height: 50px; }
  body.layout-contrato .identidade-nome { font-size: 10px; }
  body.layout-contrato .titulo-doc h1 { font-size: 14px; }
  body.layout-contrato .titulo-doc .sub { font-size: 12.5px; }
  body.layout-contrato .titulo-doc p { font-size: 10px; }
  body.layout-contrato h2 { font-size: 13px; margin: 13px 0 6px; text-transform: uppercase; }
  body.layout-contrato p { margin: 0 0 8px; text-align: justify; }
  body.layout-contrato .bloco { padding: 10px 12px; margin: 8px 0 11px; font-size: 12.8px; }
  body.layout-contrato .bloco strong { margin-bottom: 5px; font-size: 12.8px; }
  body.layout-contrato .opcoes { margin: 6px 0 9px; font-size: 12.8px; }
  body.layout-contrato .opcoes div { margin: 4px 0; }
  body.layout-contrato .campo-linha { margin: 7px 0; }
  body.layout-contrato .bloco-final { flex: 0 0 auto; margin-top: 0; }
  body.layout-contrato .data-local { margin: 0 0 8px; font-size: 13px; font-weight: 700; }
  body.layout-contrato .assinaturas { margin-top: 4px; }
  body.layout-contrato .linha-assinatura {
    margin-top: 46px;
    padding-top: 8px;
    font-size: 12.5px;
  }
  body.layout-contrato .rodape-doc { margin-top: 16px; padding-top: 8px; font-size: 10px; }
  @media print {
    body.layout-contrato .pagina {
      min-height: 0;
      height: 277mm;
      padding: 0;
      overflow: hidden;
    }
    body.layout-contrato .linha-assinatura { margin-top: 44px; }
    @page { size: A4 portrait; margin: 10mm; }
  }
`
    : '';

  const termo = layoutTermo
    ? `
  body.layout-termo { font-size: 12.6px; line-height: 1.5; padding: 10mm 11mm 8mm; }
  body.layout-termo .pagina,
  body.layout-termo .pagina-conteudo { display: block; min-height: 0; height: auto; padding: 0; }
  body.layout-termo .cabecalho { margin-bottom: 10px; padding-bottom: 8px; }
  body.layout-termo .logo { width: 140px; max-height: 48px; }
  body.layout-termo .identidade-nome { font-size: 10px; }
  body.layout-termo .titulo-doc h1 { font-size: 13.5px; }
  body.layout-termo .titulo-doc .sub { font-size: 12px; }
  body.layout-termo .titulo-doc p { font-size: 10px; }
  body.layout-termo .texto-lgpd {
    font-size: 12.4px;
    line-height: 1.5;
    margin: 0 0 12px;
  }
  body.layout-termo .bloco-final {
    margin-top: 8px;
    break-inside: avoid;
    page-break-inside: avoid;
  }
  body.layout-termo .fechamento { margin: 0; padding: 0; }
  body.layout-termo .data-local { margin: 0 0 6px; font-size: 12.5px; font-weight: 700; }
  body.layout-termo .assinaturas { margin-top: 2px; }
  body.layout-termo .linha-assinatura { margin-top: 30px; padding-top: 6px; font-size: 12px; }
  body.layout-termo .rodape-doc { margin-top: 12px; padding-top: 7px; font-size: 9.5px; }
  @media print {
    body.layout-termo { padding: 0; }
    @page { size: A4 portrait; margin: 10mm; }
  }
`
    : '';

  return `
  body { font-family: Georgia, 'Times New Roman', serif; color: #1e293b; margin: 0; padding: 18px 22px; line-height: 1.45; font-size: 12.5px; background: #fff; }
  .cabecalho { display: flex; align-items: flex-start; justify-content: space-between; gap: 18px; border-bottom: 2px solid #e5e7eb; padding-bottom: 10px; margin-bottom: 14px; }
  .logo { width: 150px; max-height: 52px; object-fit: contain; }
  .identidade-nome { margin-top: 5px; color: #374151; font-size: 10px; font-weight: 800; letter-spacing: .04em; text-transform: uppercase; font-family: Arial, sans-serif; }
  .titulo-doc { text-align: right; font-family: Arial, sans-serif; }
  .titulo-doc h1 { margin: 0; font-size: 13px; color: #111827; line-height: 1.25; text-transform: uppercase; }
  .titulo-doc .sub { margin: 3px 0 0; font-size: 12px; font-weight: 800; color: #111827; }
  .titulo-doc p { margin: 4px 0 0; color: #6b7280; font-size: 10px; }
  h2 { font-size: 12.5px; margin: 14px 0 6px; text-transform: uppercase; }
  p { margin: 0 0 8px; text-align: justify; }
  .bloco { border: 1px solid #cbd5e1; border-radius: 8px; padding: 9px 11px; margin: 8px 0 12px; }
  .bloco strong { display: block; margin-bottom: 4px; }
  .opcoes { margin: 6px 0 10px; }
  .opcoes div { margin: 3px 0; }
  .campo-linha { margin: 5px 0; }
  .assinaturas { display: grid; grid-template-columns: 1fr; gap: 8px; margin-top: 28px; }
  .linha-assinatura { border-top: 1px solid #334155; margin-top: 36px; padding-top: 6px; font-size: 11px; }
  .texto-lgpd { white-space: pre-wrap; text-align: justify; }
  .rodape-doc { margin-top: 22px; border-top: 1px solid #e5e7eb; padding-top: 8px; color: #6b7280; font-size: 9.5px; line-height: 1.4; text-align: center; font-family: Arial, sans-serif; }
  .direitos { margin-top: 5px; font-size: 9px; font-weight: 700; }
  .direitos a { color: #4f46e5; text-decoration: none; }
  ${contrato}
  ${termo}
  @media print {
    body { margin: 0; padding: 0; }
    .logo { width: 125px; max-height: 44px; }
  }
`;
}

function montarCabecalho({ identidade, titulo, subtitulo = '' }) {
  const nome = nomeProjetoIdentidade(identidade);
  const logo = logoSrcIdentidade(identidade);
  return `
  <header class="cabecalho">
    <div>
      <img class="logo" src="${logo}" alt="${escapar(nome)}" />
      <div class="identidade-nome">${escapar(nome)}</div>
    </div>
    <div class="titulo-doc">
      <h1>${escapar(titulo)}</h1>
      ${subtitulo ? `<div class="sub">${escapar(subtitulo)}</div>` : ''}
      <p>Gerado em ${escapar(agoraBr())}</p>
    </div>
  </header>`;
}

function montarRodape(identidade) {
  const itens = rodapeItensIdentidade(identidade);
  const direitosUrl = obterUrlDireitosReservados();
  return `
  <footer class="rodape-doc">
    ${itens.length ? `<div>${itens.map((item) => escapar(item)).join(' · ')}</div>` : ''}
    <div class="direitos"><a href="${escapar(direitosUrl)}" target="_blank" rel="noopener noreferrer">${escapar(DIREITOS_RESERVADOS_TITULO)}</a></div>
  </footer>`;
}

async function enriquecerIdentidade(identidade = null) {
  if (!identidade) return null;
  if (identidade.logo_src) return identidade;
  const logo_src = await obterLogoRelatorioDataUrl(identidade);
  return { ...identidade, logo_src: logo_src || undefined };
}

export function montarHtmlContratoContribuicaoCriar({
  aluno,
  contribuinte,
  identidade = null,
}) {
  const nomeAluno = aluno?.nome_social || aluno?.nome_completo || '—';
  const nasc = formatarDataBr(aluno?.data_nascimento) || '—';
  const nomeResp = contribuinte?.nome || '—';
  const valorNum = contribuinte?.valor_mensal != null ? Number(contribuinte.valor_mensal) : 55;
  const valorFmt = Number.isFinite(valorNum)
    ? valorNum.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
    : 'R$ 55,00';
  const dia = contribuinte?.dia_vencimento || 8;
  const meio = contribuinte?.meio_pagamento || '';
  const pix = meioPagamentoEhPix(meio);
  const transferencia = meioPagamentoEhTransferencia(meio);
  const apadrinha = Boolean(contribuinte?.apadrinhamento);
  const projeto = nomeProjetoIdentidade(identidade);

  return `<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8" />
<title>${escapar(CONTRATO_CRIAR_TITULO)} — ${escapar(projeto)}</title>
<style>${estilosDocumento({ layoutContrato: true })}</style></head><body class="layout-contrato">
  <section class="pagina pagina-quebra">
    <div class="pagina-conteudo">
      ${montarCabecalho({
        identidade,
        titulo: CONTRATO_CRIAR_TITULO,
        subtitulo: CONTRATO_CRIAR_SUBTITULO,
      })}
      <p>Pelo presente instrumento particular, as partes abaixo identificadas:</p>
      <div class="bloco">
        <strong>Responsável Financeiro:</strong>
        Nome: ${escapar(nomeResp)}<br/>
        CPF: ${escapar(contribuinte?.cpf || '—')}<br/>
        Telefone: ${escapar(contribuinte?.telefone || '—')}<br/>
        E-mail: ${escapar(contribuinte?.email || '—')}
      </div>
      <div class="bloco">
        <strong>Aluno(a) Beneficiário(a):</strong>
        Nome: ${escapar(nomeAluno)}<br/>
        Data de Nascimento: ${escapar(nasc)}
      </div>
      <p>Têm entre si justo e acordado o seguinte:</p>

      <h2>Cláusula 1 – Do objeto</h2>
      <p>O presente contrato tem por objeto a contribuição mensal voluntária no valor de <strong>${escapar(valorFmt)}</strong> destinada à manutenção e continuidade das atividades do Projeto Criar &amp; Tocar, no qual a criança acima identificada está matriculada.</p>

      <h2>Cláusula 2 – Da contribuição</h2>
      <p>A contribuição deverá ser efetuada mensalmente até o <strong>dia ${escapar(dia)} de cada mês</strong>, por meio de:</p>
      <div class="opcoes">
        <div>${marcarOpcao(pix)} Pix</div>
        <div>${marcarOpcao(transferencia)} Transferência Bancária</div>
      </div>
      <p>Os dados para pagamento serão fornecidos pela coordenação no ato da assinatura.</p>

      <h2>Cláusula 3 – Da adesão ao projeto de padrinhos</h2>
      <p>O responsável poderá, de forma voluntária, optar por apadrinhar outra criança, contribuindo com um valor adicional mensal no mesmo valor de <strong>${escapar(valorFmt)}</strong>, assegurando que outra criança também tenha acesso às atividades do projeto.</p>
      <div class="opcoes">
        <div>${marcarOpcao(apadrinha)} Sim, desejo apadrinhar uma criança.</div>
        <div>${marcarOpcao(!apadrinha)} Não desejo apadrinhar no momento.</div>
      </div>
      <div class="bloco">
        <strong>Dados da Criança Apadrinhada (preenchimento pela coordenação):</strong>
        <div class="campo-linha">Nome: __________________________________________</div>
        <div class="campo-linha">Data de Nascimento: _______________________________</div>
        <div class="campo-linha">Observações: _____________________________________</div>
      </div>
      <div class="espaco-folha" aria-hidden="true"></div>
    </div>
  </section>

  <section class="pagina">
    <div class="pagina-conteudo">
      <h2>Cláusula 4 – Da vigência</h2>
      <p>Este contrato entra em vigor na data de sua assinatura e permanecerá válido enquanto houver participação da criança nas atividades do projeto ou até comunicação formal de uma das partes com antecedência mínima de 30 (trinta) dias.</p>

      <h2>Cláusula 5 – Das disposições gerais</h2>
      <p>O valor da contribuição não configura mensalidade obrigatória, mas sim uma colaboração fundamental para a sustentabilidade do Projeto Criar &amp; Tocar, permitindo que as atividades sejam mantidas regularmente.</p>
      <p>O projeto não conta com verba parlamentar, pública ou institucional fixa, sendo totalmente viabilizado por meio do apoio direto dos responsáveis e da comunidade. Sem essa contribuição, infelizmente não é possível manter o funcionamento do espaço ou abrir as portas para atendimento às crianças.</p>
      <p>A contribuição é, portanto, essencial para garantir a participação contínua da criança nas aulas, atividades pedagógicas e apresentações semestrais realizadas pelo projeto.</p>

      <h2>Cláusula 6 – Do inadimplemento e desligamento</h2>
      <p>Caso o(a) aluno(a) ou seu responsável deixe de efetuar o pagamento da contribuição mensal por um período igual ou superior a 02 (dois) meses consecutivos, será caracterizado inadimplemento contratual. Nessa hipótese, o(a) aluno(a) será automaticamente desligado(a) do Projeto Criar &amp; Tocar, ficando suspenso o direito de participação em todas as atividades pedagógicas, musicais e culturais oferecidas, sem prejuízo da cobrança dos valores em aberto até a data do desligamento.</p>

      <div class="espaco-folha" aria-hidden="true"></div>
      <div class="bloco-final">
        <p class="data-local">${escapar(dataExtensoSaoPaulo())}</p>
        <div class="assinaturas">
          <div class="linha-assinatura">Assinatura do Responsável Financeiro</div>
          <div class="linha-assinatura">Assinatura do Responsável do Projeto Criar &amp; Tocar pela matrícula</div>
        </div>
        ${montarRodape(identidade)}
      </div>
    </div>
  </section>
</body></html>`;
}

export function montarHtmlTermoLgpdImagemCriar({
  aluno,
  responsavelNome = '',
  responsavelCpf = '',
  identidade = null,
}) {
  const nomeAluno = aluno?.nome_social || aluno?.nome_completo || '—';
  const projeto = nomeProjetoIdentidade(identidade);
  // Termo oficial do PDF do Criar & Tocar — não usa o texto genérico/SIAT dos demais projetos.
  const texto = TERMO_LGPD_CRIAR_TEXTO;

  return `<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8" />
<title>${escapar(TERMO_LGPD_CRIAR_TITULO)} — ${escapar(projeto)}</title>
<style>${estilosDocumento({ layoutTermo: true })}</style></head><body class="layout-termo">
  <section class="pagina">
    <div class="pagina-conteudo">
      ${montarCabecalho({
        identidade,
        titulo: TERMO_LGPD_CRIAR_TITULO,
        subtitulo: TERMO_LGPD_CRIAR_SUBTITULO,
      })}
      <div class="texto-lgpd">${escapar(texto)}</div>
      <div class="bloco-final">
        <div class="fechamento">
          <p class="data-local">${escapar(dataExtensoSaoPaulo())}</p>
          <div class="assinaturas">
            <div class="linha-assinatura">Nome completo do aluno: ${escapar(nomeAluno)}</div>
            <div class="linha-assinatura">Nome completo do responsável: ${escapar(responsavelNome || '—')}</div>
            <div class="linha-assinatura">CPF: ${escapar(responsavelCpf || '—')}</div>
          </div>
        </div>
        ${montarRodape(identidade)}
      </div>
    </div>
  </section>
</body></html>`;
}

export async function imprimirContratoContribuicaoCriar(opts) {
  const identidade = await enriquecerIdentidade(opts?.identidade || null);
  abrirPreviewHtml({
    titulo: 'Contrato de contribuição',
    html: montarHtmlContratoContribuicaoCriar({ ...opts, identidade }),
  });
}

export async function imprimirTermoLgpdImagemCriar(opts) {
  const identidade = await enriquecerIdentidade(opts?.identidade || null);
  abrirPreviewHtml({
    titulo: 'Termo LGPD / imagem e voz',
    html: montarHtmlTermoLgpdImagemCriar({ ...opts, identidade }),
  });
}
