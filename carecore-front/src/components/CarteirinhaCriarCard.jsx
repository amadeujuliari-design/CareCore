import AuthenticatedImage from './AuthenticatedImage';
import QRCodeLib from 'react-qr-code';
import BarcodeLib from 'react-barcode';
import { obterCodigoCarteirinhaConvivente } from '../utils/rotinaDiariaUtils';
import { avaliarCarteirinhaConvivente } from '../utils/carteirinhaValidadeUtils';
import {
  contatoCarteirinhaCriar,
  linhasTurmaCarteirinha,
} from '../utils/carteirinhaDados';
import { formatarCPF } from '../utils/usuariosUtils';
import logoPrefeituraSp from '../assets/criar/logo-prefeitura-sp.jpg';
import logoFcl from '../assets/criar/logo-fcl.jpg';

const getValidComponent = (Lib) => {
  if (!Lib) return () => <div className="text-red-500 text-xs">Erro</div>;
  if (typeof Lib === 'function') return Lib;
  if (typeof Lib === 'object' && Lib.$$typeof) return Lib;
  if (Lib.default) return getValidComponent(Lib.default);
  return () => <div className="text-red-500 text-xs">Erro</div>;
};

const QRCode = getValidComponent(QRCodeLib);
const Barcode = getValidComponent(BarcodeLib);

const LARANJA = '#db4815';
const TEAL = '#0b6e86';
const DOURADO = '#d97706';
const DOURADO_FUNDO = '#fffbeb';
const DOURADO_BORDA = '#f59e0b';

/**
 * Carteirinha do CRIAR & TOCAR (70mm x 100mm).
 * Modelo do projeto: logo, foto, nome em destaque, CPF, turmas e
 * rodapé com logos dos parceiros (Prefeitura SP e FCL).
 * QR e código de barras permanecem porque o lanche lê a carteirinha.
 * Aluno preferencial recebe moldura e fundo dourados.
 */
export default function CarteirinhaCriarCard({
  convivente,
  quartos = [],
  fotoCaminho = null,
  identidadeRelatorio = null,
  domId,
}) {
  if (!convivente) return null;

  const logoProjeto = identidadeRelatorio?.relatorio_logo_url || null;
  const nome = convivente.nome_social || convivente.nome_completo || '-';
  const cpf = convivente.cpf ? formatarCPF(convivente.cpf) : 'Não informado';
  const turmas = linhasTurmaCarteirinha(convivente);
  const contato = contatoCarteirinhaCriar(identidadeRelatorio);
  const foto = fotoCaminho ?? convivente.foto_url ?? null;
  const codigoBarrasValor = obterCodigoCarteirinhaConvivente(convivente);
  const status = avaliarCarteirinhaConvivente(convivente, quartos);
  const preferencial = Boolean(status.preferencial);

  return (
    <div
      id={domId}
      className="relative mx-auto overflow-hidden print:border-none"
      style={{
        width: '70mm',
        height: '100mm',
        fontFamily: 'Arial, Helvetica, sans-serif',
        background: preferencial ? DOURADO_FUNDO : '#ffffff',
        border: preferencial ? `2.4px solid ${DOURADO_BORDA}` : '2px solid #e5e7eb',
        boxShadow: preferencial ? `inset 0 0 0 1.2px ${DOURADO}` : undefined,
      }}
    >
      <div
        className="absolute bottom-[17mm] left-[0.4mm] top-[1mm] flex w-[4.6mm] items-center justify-center"
        style={{ color: preferencial ? DOURADO : TEAL }}
      >
        <span
          className="text-[5.5px] font-bold tracking-[0.12em]"
          style={{ writingMode: 'vertical-rl', transform: 'rotate(180deg)' }}
        >
          {contato.site}
        </span>
      </div>

      <div className="flex h-full flex-col pl-[5.2mm] pr-[2.2mm] pt-[2mm] pb-[18.5mm]">
        <div className="flex h-[15mm] items-center justify-center">
          {logoProjeto ? (
            <AuthenticatedImage
              caminhoOuUrl={logoProjeto}
              alt="Criar & Tocar"
              className="max-h-[14.5mm] max-w-[32mm] object-contain"
            />
          ) : (
            <span className="text-[9px] font-black uppercase" style={{ color: LARANJA }}>
              Criar & Tocar
            </span>
          )}
        </div>

        {preferencial && (
          <div
            className="mx-auto mb-[0.6mm] rounded-full px-[2.2mm] py-[0.4mm] text-center text-[6.5px] font-black uppercase tracking-[0.12em] text-white"
            style={{ background: DOURADO }}
          >
            Preferencial
          </div>
        )}

        <div className="mt-[0.8mm] flex items-center justify-center gap-[2.2mm]">
          <div
            className="flex h-[24mm] w-[22mm] items-center justify-center overflow-hidden bg-gray-100"
            style={preferencial ? { border: `1.6px solid ${DOURADO_BORDA}` } : undefined}
          >
            {foto ? (
              <AuthenticatedImage
                caminhoOuUrl={foto}
                alt="Foto"
                data-carteirinha-foto="true"
                className="h-full w-full object-cover"
              />
            ) : (
              <span className="text-2xl opacity-20">○</span>
            )}
          </div>
          <div className="flex flex-col items-center">
            <QRCode value={String(convivente.id || '')} size={68} level="M" />
            <span className="mt-[1px] text-[5px] text-gray-400">Lanche</span>
          </div>
        </div>

        <h3
          className="mt-[1.8mm] px-[1mm] text-center leading-[1.1] text-gray-900"
          style={{ fontSize: '13px', fontWeight: 900, letterSpacing: '-0.01em' }}
        >
          {nome}
        </h3>
        {status.provisoria && (
          <p className="text-center text-[6.5px] font-black uppercase tracking-wide text-orange-700">Provisória</p>
        )}
        <p className="mt-[0.7mm] text-center text-[8px] font-bold text-gray-800">
          CPF: {cpf}
        </p>

        <div className="mt-[1.2mm] min-h-[12mm] px-[1.5mm] text-center text-[7px] leading-[1.35] text-gray-700">
          {turmas.length ? (
            turmas.map((linha) => <p key={linha}>{linha}</p>)
          ) : (
            <p className="text-gray-400">Turmas ainda não vinculadas</p>
          )}
        </div>

        <div className="mt-auto flex flex-col items-center pb-[0.4mm]">
          <Barcode
            value={codigoBarrasValor}
            width={1.1}
            height={18}
            margin={0}
            displayValue={false}
            background="transparent"
          />
        </div>
      </div>

      <div className="absolute bottom-0 left-0 right-0 h-[17mm]" style={{ background: TEAL }}>
        <div
          className="absolute left-0 right-0 top-0 h-[2.2mm]"
          style={{ background: LARANJA, clipPath: 'ellipse(70% 100% at 50% 0%)' }}
        />
        <div className="flex h-full items-center justify-center gap-[3.5mm] px-[3mm] pt-[2mm]">
          <img
            src={logoPrefeituraSp}
            alt="Prefeitura de São Paulo"
            data-carteirinha-parceiro="prefeitura"
            className="max-h-[11mm] max-w-[30mm] object-contain"
          />
          <img
            src={logoFcl}
            alt="Fundação Cerqueira Leite"
            data-carteirinha-parceiro="fcl"
            className="max-h-[11mm] max-w-[16mm] object-contain"
          />
        </div>
      </div>
    </div>
  );
}
