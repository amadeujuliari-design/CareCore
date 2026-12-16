import api from './api';

export async function docsAssinaturaAcesso() {
  const { data } = await api.get('/api/documentos-assinatura/me/acesso');
  return data;
}

export async function docsAssinaturaResumo() {
  const { data } = await api.get('/api/documentos-assinatura/resumo');
  return data;
}

export async function docsAssinaturaListar(status) {
  const params = {};
  if (status) params.status = status;
  const { data } = await api.get('/api/documentos-assinatura', { params });
  return data;
}

export async function docsAssinaturaCriar({ titulo, descricao, precisaRubrica, arquivo }) {
  const form = new FormData();
  form.append('titulo', titulo);
  form.append('descricao', descricao || '');
  form.append('precisa_rubrica', precisaRubrica ? 'true' : 'false');
  form.append('arquivo', arquivo);
  const { data } = await api.post('/api/documentos-assinatura', form);
  return data;
}

export async function docsAssinaturaAplicarRubrica(documentoId, todasPaginas = true) {
  const form = new FormData();
  form.append('todas_paginas', todasPaginas ? 'true' : 'false');
  const { data } = await api.post(`/api/documentos-assinatura/${documentoId}/aplicar-rubrica`, form);
  return data;
}

export async function docsAssinaturaGovbr(documentoId, arquivo) {
  const form = new FormData();
  form.append('arquivo', arquivo);
  const { data } = await api.post(`/api/documentos-assinatura/${documentoId}/assinado-govbr`, form);
  return data;
}

export async function docsAssinaturaCancelar(documentoId, motivo = '') {
  const form = new FormData();
  form.append('motivo', motivo || '');
  const { data } = await api.post(`/api/documentos-assinatura/${documentoId}/cancelar`, form);
  return data;
}

export function docsAssinaturaUrlArquivo(documentoId, versao = 'atual') {
  const base = api.defaults?.baseURL || '';
  const token = localStorage.getItem('@CareCore:token') || localStorage.getItem('token') || '';
  const q = new URLSearchParams({ versao });
  if (token) q.set('token', token);
  return `${base}/api/documentos-assinatura/${documentoId}/arquivo?${q.toString()}`;
}

export async function docsAssinaturaCiencia(documentoId) {
  const { data } = await api.post(`/api/documentos-assinatura/${documentoId}/ciencia`);
  return data;
}

export async function docsAssinaturaAbrirBlob(documentoId, versao = 'atual') {
  const { data, headers } = await api.get(`/api/documentos-assinatura/${documentoId}/arquivo`, {
    params: { versao },
    responseType: 'blob',
  });
  const tipo = String(headers?.['content-type'] || data?.type || 'application/pdf').split(';')[0];
  const blob = data instanceof Blob ? data : new Blob([data], { type: tipo });
  return {
    url: URL.createObjectURL(blob),
    contentType: tipo,
    tamanho: blob.size,
  };
}

export async function docsAssinaturaBaixar(documentoId, nomeArquivo, versao = 'atual') {
  const { data } = await api.get(`/api/documentos-assinatura/${documentoId}/arquivo`, {
    params: { versao },
    responseType: 'blob',
  });
  const url = URL.createObjectURL(data);
  const a = document.createElement('a');
  a.href = url;
  a.download = nomeArquivo || 'documento.pdf';
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
