import { useEffect, useMemo, useState } from 'react';
import { Navigate } from 'react-router-dom';
import Sidebar from './Sidebar';
import { AppShell, MainShell, PageHeader, ScrollArea } from './components/PremiumUI';
import api from './services/api';
import { useConfigOperacional } from './hooks/useConfigOperacional';
import { projetoEhCriarETocar } from './utils/projetoPari';
import { formatarDataBr } from './utils/dataBrasilUtils';

export default function CriarCalendario() {
  const { nomeProjeto } = useConfigOperacional();
  const [itens, setItens] = useState([]);
  const [erro, setErro] = useState('');

  useEffect(() => {
    api.get('/api/criar/calendario')
      .then((resp) => setItens(resp.data?.items || []))
      .catch((error) => setErro(error.response?.data?.detail || 'Não foi possível carregar o calendário.'));
  }, []);

  const grupos = useMemo(() => {
    const mapa = new Map();
    itens.forEach((item) => {
      const chave = String(item.data || '').slice(0, 7);
      if (!mapa.has(chave)) mapa.set(chave, []);
      mapa.get(chave).push(item);
    });
    return [...mapa.entries()];
  }, [itens]);

  if (nomeProjeto && !projetoEhCriarETocar(nomeProjeto)) {
    return <Navigate to="/dashboard" replace />;
  }

  return (
    <AppShell>
      <Sidebar />
      <MainShell>
        <PageHeader title="Calendário letivo" subtitle="Feriados, provas, reuniões, concertos e início das aulas do Criar & Tocar." />
        {erro && <p className="mb-3 text-sm font-semibold text-red-700">{erro}</p>}
        <ScrollArea className="rounded-2xl border bg-white p-4 space-y-4">
          {grupos.map(([mes, eventos]) => (
            <section key={mes}>
              <h2 className="mb-2 text-sm font-bold text-slate-700">{mes}</h2>
              {eventos.map((item) => (
                <p key={item.id} className="flex items-center gap-2 text-sm py-1">
                  <span className="inline-block h-3 w-3 rounded-full" style={{ background: item.cor || '#db4815' }} />
                  <span className="font-semibold">{formatarDataBr(item.data)}</span>
                  <span>{item.titulo}</span>
                </p>
              ))}
            </section>
          ))}
          {!itens.length && !erro && <p className="text-sm text-slate-500">Nenhum evento carregado.</p>}
        </ScrollArea>
      </MainShell>
    </AppShell>
  );
}
