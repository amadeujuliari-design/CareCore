import { useEffect, useState } from 'react';
import { Navigate } from 'react-router-dom';
import Sidebar from './Sidebar';
import { AppShell, MainShell, PageHeader, ScrollArea } from './components/PremiumUI';
import api from './services/api';
import { useConfigOperacional } from './hooks/useConfigOperacional';
import { projetoEhCriarETocar } from './utils/projetoPari';

export default function CriarBoletim() {
  const { nomeProjeto } = useConfigOperacional();
  const [periodo, setPeriodo] = useState('');
  const [periodos, setPeriodos] = useState([]);
  const [itens, setItens] = useState([]);
  const [erro, setErro] = useState('');

  useEffect(() => {
    let ativo = true;
    api.get('/api/criar/boletim', { params: periodo ? { periodo } : {} })
      .then((resp) => {
        if (!ativo) return;
        setPeriodos(resp.data?.periodos || []);
        setItens(resp.data?.items || []);
        if (!periodo && resp.data?.periodo) setPeriodo(resp.data.periodo);
      })
      .catch((error) => {
        if (ativo) setErro(error.response?.data?.detail || 'Não foi possível carregar o boletim.');
      });
    return () => { ativo = false; };
  }, [periodo]);

  if (nomeProjeto && !projetoEhCriarETocar(nomeProjeto)) {
    return <Navigate to="/dashboard" replace />;
  }

  return (
    <AppShell>
      <Sidebar />
      <MainShell>
        <PageHeader title="Boletim" subtitle="Notas de instrumento, teoria, coral e orquestra por período." />
        <select className="mb-4 rounded-xl border px-3 py-2 text-sm" value={periodo} onChange={(e) => setPeriodo(e.target.value)}>
          {periodos.map((item) => <option key={item} value={item}>{item}</option>)}
        </select>
        {erro && <p className="mb-3 text-sm font-semibold text-red-700">{erro}</p>}
        <ScrollArea className="rounded-2xl border bg-white">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs uppercase text-slate-500">
                <th className="px-3 py-2">Aluno</th>
                <th className="px-3 py-2">Notas</th>
              </tr>
            </thead>
            <tbody>
              {itens.map((item) => (
                <tr key={item.id} className="border-t align-top">
                  <td className="px-3 py-2 font-semibold">{item.nome}</td>
                  <td className="px-3 py-2">
                    {(item.notas || []).map((nota) => (
                      <p key={nota.componente}>{nota.componente}: {nota.nota ?? '—'}{nota.turma ? ` · ${nota.turma}` : ''}</p>
                    ))}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </ScrollArea>
      </MainShell>
    </AppShell>
  );
}
