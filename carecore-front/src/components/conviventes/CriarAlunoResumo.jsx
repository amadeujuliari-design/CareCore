import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../../services/api';
import { useConfigOperacional } from '../../hooks/useConfigOperacional';
import {
  imprimirContratoContribuicaoCriar,
  imprimirTermoLgpdImagemCriar,
} from '../../utils/criarMatriculaPrint';
import {
  buscarIdentidadeRelatorios,
} from '../../utils/relatorioIdentidadePrint';

export default function CriarAlunoResumo({ alunoId, aluno = null }) {
  const { config: configOperacional } = useConfigOperacional();
  const [resumo, setResumo] = useState(null);
  const [identidade, setIdentidade] = useState(null);

  useEffect(() => {
    buscarIdentidadeRelatorios().then(setIdentidade);
  }, []);

  useEffect(() => {
    if (!alunoId) {
      setResumo(null);
      return undefined;
    }
    let ativo = true;
    api.get(`/api/criar/alunos/${alunoId}/resumo`)
      .then((resp) => { if (ativo) setResumo(resp.data); })
      .catch(() => { if (ativo) setResumo(null); });
    return () => { ativo = false; };
  }, [alunoId]);

  if (!alunoId || !resumo) return null;

  const contribuinte = (resumo.contribuintes || [])[0] || null;
  const responsavel = contribuinte;

  function imprimirContrato() {
    void imprimirContratoContribuicaoCriar({
      aluno: aluno || { nome_completo: 'Aluno', data_nascimento: null },
      contribuinte: contribuinte || { nome: '', valor_mensal: 55, meio_pagamento: 'PIX', dia_vencimento: 8 },
      identidade,
    });
  }

  function imprimirLgpd() {
    void imprimirTermoLgpdImagemCriar({
      aluno: aluno || { nome_completo: 'Aluno' },
      responsavelNome: responsavel?.nome || '',
      responsavelCpf: responsavel?.cpf || '',
      configOperacional,
      identidade,
    });
  }

  return (
    <section className="mt-4 space-y-3 rounded-2xl border border-orange-100 bg-orange-50/40 p-4">
      <h3 className="text-sm font-bold text-slate-800">Matrícula Criar & Tocar — turmas, contribuição e documentos</h3>
      <div className="grid gap-3 text-sm md:grid-cols-2">
        <div>
          <p className="font-semibold text-slate-600">Turmas</p>
          {(resumo.turmas || []).length === 0 && (
            <p className="text-slate-500">
              Nenhuma turma vinculada.{' '}
              <Link className="font-bold text-brand underline" to="/turmas">Abrir mapa de turmas</Link>
            </p>
          )}
          {(resumo.turmas || []).map((turma) => (
            <p key={turma.id}>{turma.linha}</p>
          ))}
        </div>
        <div>
          <p className="font-semibold text-slate-600">Contribuintes</p>
          {(resumo.contribuintes || []).length === 0 && (
            <p className="text-slate-500">
              Nenhum contribuinte vinculado.{' '}
              <Link className="font-bold text-brand underline" to="/conviventes/contribuintes">Cadastrar contribuinte</Link>
            </p>
          )}
          {(resumo.contribuintes || []).map((item) => (
            <p key={`${item.id}-${item.papel}`}>
              {item.nome} · {item.papel}
              {item.alerta_dois_meses ? ' · alerta de 2 meses' : ''}
            </p>
          ))}
        </div>
      </div>
      <div className="flex flex-wrap gap-2 border-t border-orange-100 pt-3">
        <button
          type="button"
          onClick={imprimirContrato}
          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-700 hover:bg-slate-50"
        >
          Imprimir contrato de contribuição
        </button>
        <button
          type="button"
          onClick={imprimirLgpd}
          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-700 hover:bg-slate-50"
        >
          Imprimir termo LGPD / imagem e voz
        </button>
        <Link
          to={`/conviventes/matricula-criar?aluno=${encodeURIComponent(alunoId)}`}
          className="rounded-xl bg-slate-900 px-3 py-2 text-xs font-bold text-white hover:bg-slate-800"
        >
          Abrir checklist de matrícula
        </Link>
      </div>
    </section>
  );
}
