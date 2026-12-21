/** Extrai o nome da turma/instrumento a partir da linha usada na carteirinha. */
export function nomeTurmaDeLinha(linha) {
  const texto = String(linha || '').trim();
  if (!texto) return '';
  return texto.split(/\s*[·|]\s*/)[0].split(/\s+-\s+/)[0].trim();
}

/** Lista única de turmas/instrumentos do aluno, na ordem recebida. */
export function nomesTurmasDeLinhas(linhas = []) {
  const nomes = [];
  const vistos = new Set();
  for (const linha of linhas) {
    const nome = nomeTurmaDeLinha(linha);
    if (!nome) continue;
    const chave = nome.toLocaleLowerCase('pt-BR');
    if (vistos.has(chave)) continue;
    vistos.add(chave);
    nomes.push(nome);
  }
  return nomes;
}

export function rotuloTurmasAluno(linhas = []) {
  const nomes = nomesTurmasDeLinhas(linhas);
  return nomes.length ? nomes.join(', ') : '';
}
