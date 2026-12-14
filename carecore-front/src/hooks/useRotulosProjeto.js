import { useMemo } from 'react';

import { useConfigOperacional } from './useConfigOperacional';
import { adaptarTextoPessoa, rotulosProjeto } from '../utils/projetoPari';

/** Vocabulário de UI por projeto (CEDESP, CDI e Criar & Tocar: Aluno / Salas). */
export function useRotulosProjeto() {
  const { nomeProjeto } = useConfigOperacional();
  return useMemo(() => {
    const rotulos = rotulosProjeto(nomeProjeto);
    return {
      ...rotulos,
      nomeProjeto,
      texto: (valor) => adaptarTextoPessoa(valor, nomeProjeto),
    };
  }, [nomeProjeto]);
}
