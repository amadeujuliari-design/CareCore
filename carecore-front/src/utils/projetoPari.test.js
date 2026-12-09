import test from 'node:test';
import assert from 'node:assert/strict';

import {
  menuOcultoNoProjeto,
  projetoEhCaeFPauliceia,
  projetoEhCedesp,
  projetoEhCtaCaninde,
  projetoEhReencontroPari,
  projetoEhSedeAeb,
  projetoLavanderiaSemSecagem,
  projetoRotinaSoRefeicoes,
  projetoSemFluxoPortaria,
  projetoTemCustomizacaoOperacional,
  projetoUsaAgendaLavanderia,
  projetoUsaFamilias,
  rotulosAcomodacao,
} from './projetoPari.js';

test('modelo do PARI vale para Anhangabaú, Cruzeiro do Sul e Jabaquara', () => {
  assert.equal(projetoEhReencontroPari('REENCONTRO PARI'), true);
  assert.equal(projetoEhReencontroPari('REENCONTRO ANHANGABAÚ'), true);
  assert.equal(projetoEhReencontroPari('REENCONTRO CRUZEIRO DO SUL'), true);
  assert.equal(projetoEhReencontroPari('REENCONTRO JABAQUARA'), true);
  assert.equal(projetoEhReencontroPari('CASA PORTO'), false);
  assert.equal(projetoSemFluxoPortaria('REENCONTRO JABAQUARA'), false);
  assert.equal(projetoSemFluxoPortaria('REENCONTRO PARI'), true);
  assert.equal(projetoSemFluxoPortaria('REENCONTRO CRUZEIRO DO SUL'), true);
});

test('sede e projeto sem customização escondem rotina, atividades e convênio', () => {
  assert.equal(projetoEhSedeAeb('SEDE AEB'), true);
  assert.equal(projetoTemCustomizacaoOperacional('SIAT II ARMÊNIA'), true);
  assert.equal(projetoTemCustomizacaoOperacional('CASA PORTO SEGURO'), true);
  assert.equal(projetoTemCustomizacaoOperacional('CEI BELÉM'), false);

  assert.equal(menuOcultoNoProjeto('/rotina/lavanderia', 'SEDE AEB'), true);
  assert.equal(menuOcultoNoProjeto('/atividades/chamada', 'CAE I CENTRO'), true);
  assert.equal(menuOcultoNoProjeto('/rotina', 'CAE I CENTRO'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/historico', 'CAE I CENTRO'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/lavanderia', 'CAE I CENTRO'), true);
  assert.equal(menuOcultoNoProjeto('/convenio-sisa', 'CAE I CENTRO'), true);
  assert.equal(projetoSemFluxoPortaria('CAE I CENTRO'), true);
  assert.equal(projetoEhCaeFPauliceia('CAE F PAULICEIA'), true);
  assert.equal(projetoUsaFamilias('CAE F PAULICEIA'), true);
  assert.equal(projetoUsaFamilias('REENCONTRO PARI'), true);
  assert.equal(projetoUsaFamilias('CTA 18 – CANINDÉ'), true);
  assert.equal(projetoUsaFamilias('CEI BELÉM'), false);
  assert.equal(projetoRotinaSoRefeicoes('CAE F PAULICEIA'), true);
  assert.equal(menuOcultoNoProjeto('/rotina', 'CAE F PAULICEIA'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/historico', 'CAE F PAULICEIA'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/lavanderia', 'CAE F PAULICEIA'), true);
  assert.equal(menuOcultoNoProjeto('/atividades', 'CAE F PAULICEIA'), true);
  assert.equal(menuOcultoNoProjeto('/convenio-sisa', 'CAE F PAULICEIA'), true);
  assert.equal(projetoSemFluxoPortaria('CAE F PAULICEIA'), true);
  assert.equal(menuOcultoNoProjeto('/convenio-sisa', 'CEI BELÉM'), true);
  assert.equal(menuOcultoNoProjeto('/conviventes', 'SEDE AEB'), true);
  assert.equal(menuOcultoNoProjeto('/quartos', 'SEDE AEB'), true);
  assert.equal(menuOcultoNoProjeto('/conviventes', 'CAE I CENTRO'), false);
  assert.equal(menuOcultoNoProjeto('/quartos', 'CEI BELÉM'), false);
  assert.equal(menuOcultoNoProjeto('/rotina', 'SIAT II ARMÊNIA'), false);
  assert.equal(menuOcultoNoProjeto('/atividades', 'REENCONTRO PARÍ'), false);
  assert.equal(menuOcultoNoProjeto('/convenio-sisa', 'CASA PORTO SEGURO'), false);
  assert.equal(menuOcultoNoProjeto('/dashboard', 'SEDE AEB'), false);
});

test('CTA Canindé vê atividades e lavanderia sem secagem', () => {
  assert.equal(projetoEhCtaCaninde('CTA 18 – CANINDÉ'), true);
  assert.equal(projetoEhCtaCaninde('Projeto Canindé'), true);
  assert.equal(projetoLavanderiaSemSecagem('CTA 18 – CANINDÉ'), true);
  assert.equal(projetoUsaAgendaLavanderia('CTA 18 – CANINDÉ'), true);
  assert.equal(projetoUsaAgendaLavanderia('REENCONTRO PARÍ'), true);
  assert.equal(projetoUsaAgendaLavanderia('CEI BELÉM'), false);
  assert.equal(projetoEhCtaCaninde('CEI BELÉM'), false);

  assert.equal(menuOcultoNoProjeto('/atividades', 'CTA 18 – CANINDÉ'), false);
  assert.equal(menuOcultoNoProjeto('/atividades/chamada', 'Projeto Canindé'), false);
  assert.equal(menuOcultoNoProjeto('/rotina', 'CTA 18 – CANINDÉ'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/lavanderia', 'CTA 18 – CANINDÉ'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/historico', 'CTA 18 – CANINDÉ'), true);
  assert.equal(menuOcultoNoProjeto('/rotina/pertences-recolhidos', 'CTA 18 – CANINDÉ'), true);
  assert.equal(menuOcultoNoProjeto('/convenio-sisa', 'CTA 18 – CANINDÉ'), true);
});

test('CEDESP usa Salas e Mesas no vocabulário de acomodação', () => {
  assert.equal(projetoEhCedesp('CEDESP'), true);
  assert.equal(projetoEhCedesp('Projeto CEDESP'), true);
  assert.equal(projetoEhCedesp('CEI BELÉM'), false);

  const cedesp = rotulosAcomodacao('CEDESP');
  assert.equal(cedesp.menu, 'Salas');
  assert.equal(cedesp.unidade, 'Sala');
  assert.equal(cedesp.cama, 'Mesa');
  assert.equal(cedesp.leito, 'Mesa');
  assert.equal(cedesp.identificacaoPadrao(2), 'Mesa 2');

  const padrao = rotulosAcomodacao('CEI BELÉM');
  assert.equal(padrao.menu, 'Acomodações');
  assert.equal(padrao.unidade, 'Quarto');
  assert.equal(padrao.cama, 'Cama');
  assert.equal(padrao.identificacaoPadrao(1), 'Cama 1');
});
