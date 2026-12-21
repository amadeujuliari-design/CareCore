/** Textos oficiais da ficha de matrícula do Criar & Tocar (PDF do projeto). */

export const CONTRATO_CRIAR_TITULO = 'CONTRATO DE COMPROMISSO DE CONTRIBUIÇÃO MENSAL';
export const CONTRATO_CRIAR_SUBTITULO = 'PROJETO CRIAR E TOCAR';

export const TERMO_LGPD_CRIAR_TITULO = 'TERMO DE CONSENTIMENTO PARA FINS DE LGPD';
export const TERMO_LGPD_CRIAR_SUBTITULO = 'AUTORIZAÇÃO DE USO DE IMAGEM E VOZ';

export const TERMO_LGPD_CRIAR_TEXTO = `Eu abaixo mencionado AUTORIZO a AEB a fazer uso de meus elementos pessoais, característicos de minha personalidade (imagem, som ou dados biográficos dispostos em materiais impressos e/ou cinematográficos e/ou vide fonográficos e/ou fonográficos), em todas as espécies de mídia eletrônica existentes, como por exemplo, mas não se limitando a Facebook, Instagram, LinkedIn, Youtube etc., podendo a AEB, para tanto, fazer uso próprio ou licenciar terceiros a fazer este referido uso, com cunho promocional ou não, em qualquer território do Mundo, por prazo indeterminado. Fica definido, contudo, que a AEB poderá, a qualquer tempo, ceder ou transferir à terceiros, no todo ou em parte, os direitos e obrigações estabelecidas neste Termo, independentemente da minha prévia anuência. Estou ciente que o presente Termo celebrado com a AEB caracteriza o meu CONSENTIMENTO expresso na Lei Geral de Proteção de Dados - LGPD, ora definido como sendo a manifestação livre, informada e inequívoca pela qual eu, na qualidade de titular, CONCORDO com o tratamento dos meus dados pessoais e eventuais dados sensíveis coletados. No que tange ao tratamento de meus dados, estou ciente de que a AEB executará as ações em atenção aos princípios da finalidade, adequação, transparência, livre acesso, segurança, prevenção e não discriminação no tratamento dos dados. Nessa mesma linha, também estou ciente de que a AEB adota todas as medidas de segurança, técnicas e administrativas, necessárias para proteção de meus dados pessoais de acessos não autorizados e de situações acidentais ou ilícitas de destruição, perda, alteração, comunicação ou qualquer forma de tratamento inadequado ou ilícito. Diante disso, estou ciente de que a AEB manterá minhas informações pessoais em sigilo. Ademais, reconheço expressamente que a presente autorização/consentimento é emitida à AEB de forma gratuita, sendo certo que nenhuma remuneração será devida e/ou por quaisquer terceiros, em razão dos usos que vierem a ser realizados nos moldes acima indicados. Declaro, ainda, que não existe qualquer vínculo que me impeça de conceder a presente autorização, isentando a AEB em qualquer circunstância contrária a tal declaração.
Por esta ser a expressão da minha vontade, AUTORIZO e expresso meu CONSENTIMENTO para que a AEB faça o uso acima descrito, sem que nada haja a ser reclamado, a qualquer título que seja, sobre direitos à minha imagem, dados pessoais ou a qualquer outro. Para dirimir eventuais controvérsias oriundas do presente Termo, as partes elegem o foro da Comarca da Cidade de São Paulo/SP, com exclusão de qualquer outro, por mais privilegiado que seja.`;

export function marcarOpcao(marcado) {
  return marcado ? '( X )' : '(   )';
}

export function meioPagamentoEhPix(meio) {
  const texto = String(meio || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  return texto.includes('pix');
}

export function meioPagamentoEhTransferencia(meio) {
  const texto = String(meio || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  return texto.includes('transfer') || texto.includes('ted') || texto.includes('doc') || texto.includes('banco');
}

export function dataExtensoSaoPaulo(data = new Date()) {
  const partes = new Intl.DateTimeFormat('pt-BR', {
    timeZone: 'America/Sao_Paulo',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).formatToParts(data);
  const dia = partes.find((p) => p.type === 'day')?.value || '__';
  const mes = (partes.find((p) => p.type === 'month')?.value || '_______________').toUpperCase();
  const ano = partes.find((p) => p.type === 'year')?.value || '____';
  return `SÃO PAULO, ${dia} DE ${mes} DE ${ano}`;
}
