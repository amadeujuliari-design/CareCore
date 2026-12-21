import logoCarecore from '../assets/logo.PNG';
import { API_ROOT } from '../config/apiBase';
import { obterTokenLocal } from '../services/api';
import { urlArquivoBackend } from './arquivosApi';
import { criarHeadersAutenticados, criarHeadersCareCore } from './requestIdUtils';

export async function buscarIdentidadeRelatorios() {
  const token = obterTokenLocal();

  if (!token) return null;

  try {
    const response = await fetch(`${API_ROOT}/organizacao/identidade-relatorios`, {
      headers: criarHeadersAutenticados(token),
    });

    if (!response.ok) return null;

    return await response.json();
  } catch {
    return null;
  }
}

export async function buscarIdentidadeRelatoriosOrganizacao() {
  const token = obterTokenLocal();

  if (!token) return null;

  try {
    const response = await fetch(`${API_ROOT}/organizacao/identidade-relatorios-org`, {
      headers: criarHeadersAutenticados(token),
    });

    if (!response.ok) return null;

    return await response.json();
  } catch {
    return null;
  }
}

export async function urlImagemParaDataUrl(url) {
  if (!url) return '';

  let headers = criarHeadersCareCore();
  if (url.includes('/api/arquivos/')) {
    const token = obterTokenLocal();
    headers = criarHeadersAutenticados(token);
  }

  try {
    const resposta = await fetch(url, { headers });
    if (!resposta.ok) return '';

    const blob = await resposta.blob();

    return await new Promise((resolve) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result || ''));
      reader.onerror = () => resolve('');
      reader.readAsDataURL(blob);
    });
  } catch {
    return '';
  }
}

function pixelQuaseBranco(r, g, b, a) {
  return a < 18 || (r > 246 && g > 246 && b > 246);
}

export async function recortarLogoRelatorio(dataUrl) {
  if (!dataUrl || typeof document === 'undefined') return dataUrl || '';

  return await new Promise((resolve) => {
    const imagem = new Image();
    imagem.onload = () => {
      try {
        const origem = document.createElement('canvas');
        origem.width = imagem.naturalWidth;
        origem.height = imagem.naturalHeight;
        const contexto = origem.getContext('2d');
        contexto.drawImage(imagem, 0, 0);
        const pixels = contexto.getImageData(0, 0, origem.width, origem.height);
        let minX = origem.width;
        let minY = origem.height;
        let maxX = -1;
        let maxY = -1;

        for (let y = 0; y < origem.height; y += 1) {
          for (let x = 0; x < origem.width; x += 1) {
            const indice = (y * origem.width + x) * 4;
            if (pixelQuaseBranco(pixels.data[indice], pixels.data[indice + 1], pixels.data[indice + 2], pixels.data[indice + 3])) {
              continue;
            }
            if (x < minX) minX = x;
            if (y < minY) minY = y;
            if (x > maxX) maxX = x;
            if (y > maxY) maxY = y;
          }
        }

        if (maxX < minX || maxY < minY) {
          resolve(dataUrl);
          return;
        }

        const margem = 4;
        minX = Math.max(0, minX - margem);
        minY = Math.max(0, minY - margem);
        maxX = Math.min(origem.width - 1, maxX + margem);
        maxY = Math.min(origem.height - 1, maxY + margem);
        const largura = maxX - minX + 1;
        const altura = maxY - minY + 1;

        if (largura >= origem.width * 0.94 && altura >= origem.height * 0.94) {
          resolve(dataUrl);
          return;
        }

        const recorte = document.createElement('canvas');
        recorte.width = largura;
        recorte.height = altura;
        recorte.getContext('2d').drawImage(origem, minX, minY, largura, altura, 0, 0, largura, altura);
        resolve(recorte.toDataURL('image/png'));
      } catch {
        resolve(dataUrl);
      }
    };
    imagem.onerror = () => resolve(dataUrl);
    imagem.src = dataUrl;
  });
}

export async function obterLogoRelatorioDataUrl(identidadeRelatorio = null) {
  if (!identidadeRelatorio?.relatorio_logo_url) {
    return '';
  }

  const dataUrl = await urlImagemParaDataUrl(
    urlArquivoBackend(identidadeRelatorio.relatorio_logo_url),
  );
  return await recortarLogoRelatorio(dataUrl);
}

export function obterLogoRelatorioSrc(logoRelatorioDataUrl = '') {
  return logoRelatorioDataUrl || logoCarecore;
}
