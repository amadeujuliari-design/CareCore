import test from 'node:test';
import assert from 'node:assert/strict';

import {
  adaptarTextoPessoa,
  abasOcultasProntuario,
  menuOcultoNoProjeto,
  projetoEhCaeFPauliceia,
  projetoEhCaeFRivoli,
  projetoEhCaeFVictory,
  projetoEhRepublicaRecomecar,
  projetoEhCdiArteDeViver,
  projetoEhCedesp,
  projetoEhCriarETocar,
  projetoOcultaCofreSenhas,
  projetoOcultaSisa,
  projetoUsaPerfilCedesp,
  projetoEhCtaCaninde,
  projetoEhReencontroPari,
  projetoEhSedeAeb,
  projetoLavanderiaSemSecagem,
  projetoRotinaSoRefeicoes,
  projetoSemFluxoPortaria,
  projetoTemCustomizacaoOperacional,
  projetoUsaAgendaLavanderia,
  projetoUsaFamilias,
  secoesOcultasFichaCompleta,
  rotulosAcomodacao,
  rotulosPessoa,
  rotulosProjeto,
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
  assert.equal(menuOcultoNoProjeto('/atividades/contribuintes', 'CDI - CENTRO DIA IDOSOS'), true);
  assert.equal(menuOcultoNoProjeto('/conviventes/contribuintes', 'CDI - CENTRO DIA IDOSOS'), true);
  assert.equal(menuOcultoNoProjeto('/conviventes/contribuintes', 'CEDESP'), true);
  assert.equal(menuOcultoNoProjeto('/conviventes/contribuintes/pagamentos', 'CEDESP'), true);
  assert.equal(menuOcultoNoProjeto('/conviventes/contribuintes/relatorio', 'CEDESP'), true);
  assert.equal(menuOcultoNoProjeto('/atividades/boletim', 'CTA 18 – CANINDÉ'), true);
  assert.equal(menuOcultoNoProjeto('/rotina', 'CAE I CENTRO'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/historico', 'CAE I CENTRO'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/dashboard', 'CAE I CENTRO'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/ajustes-totais', 'CAE I CENTRO'), false);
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
  assert.equal(menuOcultoNoProjeto('/rotina/dashboard', 'CAE F PAULICEIA'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/ajustes-totais', 'CAE F PAULICEIA'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/lavanderia', 'CAE F PAULICEIA'), true);
  assert.equal(menuOcultoNoProjeto('/atividades', 'CAE F PAULICEIA'), true);
  assert.equal(menuOcultoNoProjeto('/convenio-sisa', 'CAE F PAULICEIA'), true);
  assert.equal(projetoSemFluxoPortaria('CAE F PAULICEIA'), true);
  assert.equal(projetoEhCaeFRivoli('CAE F RIVOLI'), true);
  assert.equal(projetoRotinaSoRefeicoes('CAE F RIVOLI'), true);
  assert.equal(menuOcultoNoProjeto('/rotina', 'CAE F RIVOLI'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/historico', 'CAEF Rivoli'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/dashboard', 'CAE F RIVOLI'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/ajustes-totais', 'CAE F RIVOLI'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/lavanderia', 'CAE F RIVOLI'), true);
  assert.equal(menuOcultoNoProjeto('/atividades', 'CAE F RIVOLI'), true);
  assert.equal(menuOcultoNoProjeto('/convenio-sisa', 'CAE F RIVOLI'), true);
  assert.equal(projetoSemFluxoPortaria('CAE F RIVOLI'), true);
  assert.equal(projetoUsaFamilias('CAE F RIVOLI'), true);
  assert.equal(projetoEhCaeFVictory('CAE F VICTORY'), true);
  assert.equal(projetoRotinaSoRefeicoes('CAE F VICTORY'), true);
  assert.equal(menuOcultoNoProjeto('/rotina', 'CAE F VICTORY'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/historico', 'CAE F VICTORY'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/dashboard', 'CAE F VICTORY'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/ajustes-totais', 'CAE F VICTORY'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/lavanderia', 'CAE F VICTORY'), true);
  assert.equal(menuOcultoNoProjeto('/atividades', 'CAE F VICTORY'), true);
  assert.equal(menuOcultoNoProjeto('/convenio-sisa', 'CAE F VICTORY'), true);
  assert.equal(projetoSemFluxoPortaria('CAE F VICTORY'), true);
  assert.equal(projetoUsaFamilias('CAE F VICTORY'), true);
  assert.equal(projetoEhRepublicaRecomecar('REPUBLICA RECOMEÇAR'), true);
  assert.equal(projetoRotinaSoRefeicoes('REPUBLICA RECOMEÇAR'), true);
  assert.equal(menuOcultoNoProjeto('/rotina', 'REPUBLICA RECOMEÇAR'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/historico', 'República Recomeçar'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/dashboard', 'REPUBLICA RECOMEÇAR'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/ajustes-totais', 'REPUBLICA RECOMEÇAR'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/lavanderia', 'REPUBLICA RECOMEÇAR'), true);
  assert.equal(menuOcultoNoProjeto('/atividades', 'REPUBLICA RECOMEÇAR'), true);
  assert.equal(menuOcultoNoProjeto('/convenio-sisa', 'REPUBLICA RECOMEÇAR'), true);
  assert.equal(projetoSemFluxoPortaria('REPUBLICA RECOMEÇAR'), true);
  assert.equal(projetoUsaFamilias('REPUBLICA RECOMEÇAR'), true);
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

test('CEDESP vê Rotina Diária (registro/histórico/dashboard/ajustes), sem Atividades nem Convênio', () => {
  assert.equal(menuOcultoNoProjeto('/rotina', 'CEDESP'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/historico', 'Projeto CEDESP'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/dashboard', 'CEDESP'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/ajustes-totais', 'CEDESP'), false);
  assert.equal(menuOcultoNoProjeto('/rotina/lavanderia', 'CEDESP'), true);
  assert.equal(menuOcultoNoProjeto('/rotina/pertences-recolhidos', 'CEDESP'), true);
  assert.equal(menuOcultoNoProjeto('/atividades', 'CEDESP'), true);
  assert.equal(menuOcultoNoProjeto('/convenio-sisa', 'CEDESP'), true);
  assert.equal(menuOcultoNoProjeto('/conviventes', 'CEDESP'), false);
  assert.equal(menuOcultoNoProjeto('/conviventes/acompanhamentos', 'CEDESP'), false);
  assert.equal(menuOcultoNoProjeto('/quartos', 'CEDESP'), false);
  assert.equal(menuOcultoNoProjeto('/turmas', 'CEDESP'), true);
  assert.equal(menuOcultoNoProjeto('/conviventes/matricula-criar', 'CEDESP'), true);
  assert.equal(projetoSemFluxoPortaria('CEDESP'), false);
});

test('Criar & Tocar repete o vocabulário do CEDESP e mostra Atividades', () => {
  for (const nome of ['CRIAR & TOCAR', 'Criar e Tocar']) {
    assert.equal(projetoUsaPerfilCedesp(nome), true);
    assert.equal(menuOcultoNoProjeto('/rotina', nome), false);
    assert.equal(menuOcultoNoProjeto('/rotina/historico', nome), false);
    assert.equal(menuOcultoNoProjeto('/rotina/dashboard', nome), false);
    assert.equal(menuOcultoNoProjeto('/rotina/ajustes-totais', nome), false);
    assert.equal(menuOcultoNoProjeto('/rotina/lavanderia', nome), true);
    assert.equal(menuOcultoNoProjeto('/rotina/pertences-recolhidos', nome), true);
    assert.equal(projetoSemFluxoPortaria(nome), true);
    assert.equal(projetoOcultaSisa(nome), true);
    assert.equal(projetoOcultaCofreSenhas(nome), true);
    assert.deepEqual(abasOcultasProntuario(nome), ['historico', 'social', 'pia', 'sensiveis']);
    assert.deepEqual(secoesOcultasFichaCompleta(nome), ['escolaridade_trabalho', 'beneficios', 'trajetoria', 'judiciario']);
    assert.equal(rotulosPessoa(nome).relatorioDescricaoDoc.includes('SISA'), false);
    assert.equal(menuOcultoNoProjeto('/atividades', nome), false);
    assert.equal(menuOcultoNoProjeto('/atividades/chamada', nome), false);
    assert.equal(menuOcultoNoProjeto('/atividades/grade', nome), false);
    assert.equal(menuOcultoNoProjeto('/atividades/conteudo', nome), false);
    assert.equal(menuOcultoNoProjeto('/atividades/relatorios', nome), false);
    assert.equal(menuOcultoNoProjeto('/atividades/pontos-brindes', nome), false);
    assert.equal(menuOcultoNoProjeto('/atividades/conferencia-sisa', nome), true);
    assert.equal(menuOcultoNoProjeto('/atividades/contribuintes', nome), false);
    assert.equal(menuOcultoNoProjeto('/conviventes/contribuintes', nome), false);
    assert.equal(menuOcultoNoProjeto('/conviventes/contribuintes/pagamentos', nome), false);
    assert.equal(menuOcultoNoProjeto('/conviventes/contribuintes/relatorio', nome), false);
    assert.equal(menuOcultoNoProjeto('/atividades/boletim', nome), false);
    assert.equal(menuOcultoNoProjeto('/atividades/calendario', nome), false);
    assert.equal(menuOcultoNoProjeto('/turmas', nome), false);
    assert.equal(menuOcultoNoProjeto('/conviventes/matricula-criar', nome), false);
    assert.equal(menuOcultoNoProjeto('/quartos', nome), true);
    assert.equal(menuOcultoNoProjeto('/convenio-sisa', nome), true);
    assert.equal(menuOcultoNoProjeto('/conviventes', nome), false);
    assert.equal(menuOcultoNoProjeto('/conviventes/acompanhamentos', nome), true);
    assert.equal(menuOcultoNoProjeto('/conviventes/acompanhamentos/suspensoes', nome), true);
    assert.equal(rotulosPessoa(nome).menu, 'Alunos');
    assert.equal(rotulosAcomodacao(nome).menu, 'Salas');
    assert.equal(rotulosAcomodacao(nome).cama, 'Mesa');
    assert.match(adaptarTextoPessoa('Selecione o Acolhido', nome), /Aluno/);
  }
  assert.equal(projetoEhCriarETocar('CRIAR & TOCAR'), true);
  assert.equal(projetoUsaPerfilCedesp('CEI BELÉM'), false);
  assert.equal(projetoOcultaSisa('CEDESP'), false);
  assert.equal(projetoOcultaCofreSenhas('CEDESP'), false);
  assert.equal(projetoOcultaCofreSenhas('CDI - CENTRO DIA IDOSOS'), false);
  assert.deepEqual(abasOcultasProntuario('CEDESP'), []);
  assert.deepEqual(abasOcultasProntuario('CDI - CENTRO DIA IDOSOS'), []);
  assert.deepEqual(secoesOcultasFichaCompleta('CEDESP'), []);
  assert.equal(projetoOcultaSisa('CDI - CENTRO DIA IDOSOS'), false);
  assert.equal(rotulosPessoa('CEDESP').relatorioDescricaoDoc.includes('SISA'), true);
});

test('CDI volta a conviventes, esconde Salas e mostra Atividades', () => {
  for (const nome of ['CDI - CENTRO DIA IDOSOS', 'CDI - ARTE DE VIVER', 'CENTRO DIA IDOSOS']) {
    assert.equal(projetoEhCdiArteDeViver(nome), true);
    assert.equal(projetoUsaPerfilCedesp(nome), false);
    assert.equal(menuOcultoNoProjeto('/rotina', nome), false);
    assert.equal(menuOcultoNoProjeto('/rotina/historico', nome), false);
    assert.equal(menuOcultoNoProjeto('/rotina/dashboard', nome), false);
    assert.equal(menuOcultoNoProjeto('/rotina/ajustes-totais', nome), false);
    assert.equal(menuOcultoNoProjeto('/rotina/lavanderia', nome), true);
    assert.equal(menuOcultoNoProjeto('/rotina/pertences-recolhidos', nome), true);
    assert.equal(menuOcultoNoProjeto('/atividades', nome), false);
    assert.equal(menuOcultoNoProjeto('/atividades/chamada', nome), false);
    assert.equal(menuOcultoNoProjeto('/atividades/conferencia-sisa', nome), false);
    assert.equal(menuOcultoNoProjeto('/convenio-sisa', nome), true);
    assert.equal(menuOcultoNoProjeto('/conviventes', nome), false);
    assert.equal(menuOcultoNoProjeto('/quartos', nome), true);
    assert.equal(menuOcultoNoProjeto('/turmas', nome), true);
    assert.equal(rotulosPessoa(nome).menu, 'Conviventes');
    assert.equal(adaptarTextoPessoa('Selecione o Acolhido', nome), 'Selecione o Acolhido');
  }
  assert.equal(projetoEhCdiArteDeViver('CEI BELÉM'), false);
  assert.equal(projetoEhCedesp('CDI - CENTRO DIA IDOSOS'), false);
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

test('CEDESP usa Aluno no vocabulário de pessoa; demais projetos mantêm Convivente', () => {
  const cedesp = rotulosPessoa('CEDESP');
  assert.equal(cedesp.menu, 'Alunos');
  assert.equal(cedesp.singular, 'Aluno');
  assert.equal(cedesp.plural, 'Alunos');
  assert.equal(cedesp.dashboardAtivos, 'Alunos ativos');
  assert.equal(cedesp.novoBotao, '+ Novo aluno');
  assert.equal(cedesp.relatorioTitulo, 'Relatório de alunos');

  const padrao = rotulosPessoa('CEI BELÉM');
  assert.equal(padrao.menu, 'Conviventes');
  assert.equal(padrao.singular, 'Convivente');
  assert.equal(padrao.dashboardAtivos, 'Conviventes ativos');
  assert.equal(padrao.novoBotao, '+ Novo Acolhimento');

  const projeto = rotulosProjeto('Projeto CEDESP');
  assert.equal(projeto.pessoa.menu, 'Alunos');
  assert.equal(projeto.acomodacao.menu, 'Salas');
});

test('adapta somente textos de UI do CEDESP e preserva status técnico', () => {
  assert.match(adaptarTextoPessoa('Selecione o Acolhido', 'CEDESP'), /Aluno/);
  assert.equal(adaptarTextoPessoa('Em acolhimento', 'CEDESP'), 'Em acolhimento');
  assert.equal(
    adaptarTextoPessoa('Comportamental / Convivência', 'CEDESP'),
    'Comportamental / Disciplina',
  );
  assert.equal(
    adaptarTextoPessoa('Selecione o Acolhido', 'CEI BELÉM'),
    'Selecione o Acolhido',
  );
});
