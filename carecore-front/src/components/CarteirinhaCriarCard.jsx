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

/**
 * Carteirinha do CRIAR & TOCAR (70mm x 100mm).
 * Segue o modelo do projeto: logo, foto, nome, CPF e turmas.
 * QR e código de barras permanecem porque o lanche lê a carteirinha.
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

  return (
    <div
      id={domId}
      className="relative mx-auto overflow-hidden border-2 border-gray-200 bg-white print:border-none"
      style={{ width: '70mm', height: '100mm', fontFamily: 'Arial, Helvetica, sans-serif' }}
    >
      <div
        className="absolute bottom-[15mm] left-[0.4mm] top-[1mm] flex w-[4.6mm] items-center justify-center"
        style={{ color: TEAL }}
      >
        <span
          className="text-[5.5px] font-bold tracking-[0.12em]"
          style={{ writingMode: 'vertical-rl', transform: 'rotate(180deg)' }}
        >
          {contato.site}
        </span>
      </div>

      <div className="flex h-full flex-col pl-[5.2mm] pr-[2.2mm] pt-[2mm] pb-[16.5mm]">
        <div className="flex h-[16mm] items-center justify-center">
          {logoProjeto ? (
            <AuthenticatedImage
              caminhoOuUrl={logoProjeto}
              alt="Criar & Tocar"
              className="max-h-[15.5mm] max-w-[32mm] object-contain"
            />
          ) : (
            <span className="text-[9px] font-black uppercase" style={{ color: LARANJA }}>
              Criar & Tocar
            </span>
          )}
        </div>

        <div className="mt-[1mm] flex items-start justify-center gap-[2mm]">
          <div className="flex h-[26mm] w-[22mm] items-center justify-center overflow-hidden bg-gray-100">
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
            <QRCode value={String(convivente.id || '')} size={52} level="M" />
            <span className="mt-[1px] text-[5px] text-gray-400">Lanche</span>
          </div>
        </div>

        <h3 className="mt-[1.6mm] px-[1mm] text-center text-[10px] font-black leading-tight text-gray-900">
          {nome}
        </h3>
        {status.provisoria && (
          <p className="text-center text-[6.5px] font-black uppercase tracking-wide text-orange-700">Provisória</p>
        )}
        {status.preferencial && (
          <p className="text-center text-[6.5px] font-black uppercase tracking-wide text-amber-700">Preferencial</p>
        )}
        <p className="mt-[0.6mm] text-center text-[8px] font-bold text-gray-800">
          CPF: {cpf}
        </p>

        <div className="mt-[1.2mm] min-h-[14mm] px-[1.5mm] text-center text-[7px] leading-[1.35] text-gray-700">
          {turmas.length ? (
            turmas.map((linha) => <p key={linha}>{linha}</p>)
          ) : (
            <p className="text-gray-400">Turmas ainda não vinculadas</p>
          )}
        </div>

        <div className="mt-auto flex flex-col items-center pb-[0.6mm]">
          <Barcode
            value={codigoBarrasValor}
            width={1.15}
            height={22}
            margin={0}
            displayValue={false}
            background="transparent"
          />
        </div>
      </div>

      <div className="absolute bottom-0 left-0 right-0 h-[15mm]" style={{ background: TEAL }}>
        <div
          className="absolute left-0 right-0 top-0 h-[2.2mm]"
          style={{ background: LARANJA, clipPath: 'ellipse(70% 100% at 50% 0%)' }}
        />
        <div className="flex h-full flex-col items-center justify-center px-[2.5mm] pt-[1.6mm] text-center text-white">
          {contato.enderecoLinhas.map((linha) => (
            <p key={linha} className="text-[5.4px] font-semibold leading-[1.25]">{linha}</p>
          ))}
          <p className="mt-[0.4mm] text-[6.2px] font-bold">{contato.telefone}</p>
        </div>
      </div>
    </div>
  );
}
