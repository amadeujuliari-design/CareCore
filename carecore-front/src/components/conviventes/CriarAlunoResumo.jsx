import { useEffect, useState } from 'react';
import api from '../../services/api';

export default function CriarAlunoResumo({ alunoId }) {
  const [resumo, setResumo] = useState(null);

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

  return (
    <section className="mt-4 rounded-2xl border border-orange-100 bg-orange-50/40 p-4">
      <h3 className="text-sm font-bold text-slate-800">Turmas e contribuição</h3>
      <div className="mt-2 grid gap-3 md:grid-cols-2 text-sm">
        <div>
          <p className="font-semibold text-slate-600">Turmas</p>
          {(resumo.turmas || []).length === 0 && <p className="text-slate-500">Nenhuma turma vinculada.</p>}
          {(resumo.turmas || []).map((turma) => (
            <p key={turma.id}>{turma.linha}</p>
          ))}
        </div>
        <div>
          <p className="font-semibold text-slate-600">Contribuintes</p>
          {(resumo.contribuintes || []).length === 0 && <p className="text-slate-500">Nenhum contribuinte vinculado.</p>}
          {(resumo.contribuintes || []).map((item) => (
            <p key={`${item.id}-${item.papel}`}>
              {item.nome} · {item.papel}
              {item.alerta_dois_meses ? ' · alerta de 2 meses' : ''}
            </p>
          ))}
        </div>
      </div>
    </section>
  );
}
