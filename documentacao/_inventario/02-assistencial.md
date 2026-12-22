# Inventário assistencial — CareCore+ (frontend)

Inventário minucioso das telas assistenciais a partir do JSX em `carecore-front/src`. Rótulos copiados do código (não inventados). Campos marcados com `*` no UI ou com `required` / `obrigatorio: true` constam como **obrigatório**.

**Rotas:** `carecore-front/src/routes/AppRouter.jsx`  
**Menu lateral:** `carecore-front/src/Sidebar.jsx`

## Menu conforme o projeto

Casas já customizadas (SIAT II Armênia, Reencontro Parí, Anhangabaú, Cruzeiro do Sul, Jabaquara e Casa Porto Seguro) mantêm o menu da casa. A Casa Porto continua sem acomodações, pertences e lavanderia de peças.

Na Sede AEB e nos demais projetos, o menu esconde Rotina Diária (e o submenu), Atividades e Convênio / SISA. Só na Sede também saem Conviventes e Acomodações. CTA 17 – Liberdade e CAE F Down Town não entram na lista de projetos.

O **CEDESP** é exceção parcial: volta a **Rotina Diária** com Registro, Histórico, Dashboard Operacional e Ajustes de Totais (sem lavanderia, pertences nem kit) — a mesma base de menu dos demais projetos com rotina. Atividades e Convênio / SISA seguem ocultos. Textos da rotina usam **Aluno**.

O **CRIAR & TOCAR** usa o mesmo vocabulário e a mesma base de Rotina do CEDESP. **Atividades** aparece. No lugar de **Salas**, o menu mostra **Mapa de turmas**. Convênio / SISA segue oculto. Nas telas de Atividades, os textos usam **Aluno**. No menu **Alunos**, permanece **Cadastro**; **Acompanhamentos** fica oculto. Na lista de alunos, a coluna **Acomodação** vira **Turmas** (instrumentos/turmas da matrícula vigente, todos os nomes quando houver mais de um) e o filtro de acomodação some. Logo abaixo de **Alunos**, o menu **Matrícula** abre o checklist (ficha → turmas → contribuição → impressão do contrato e do termo LGPD). Em seguida, o menu **Contribuintes** traz **Cadastro**, **Pagamentos** e **Relatório**. O alerta operacional de presença e de 24h sem interação não aparece. No menu **Atividades**, o submenu **Conferência SISA** fica oculto. Aparecem **Boletim** e **Calendário**. A chamada de uma turma com matrícula lista só os alunos vinculados. O projeto não afere informações no SISA da prefeitura: saem o campo **Número SISA**, o vínculo SISA no cadastro da atividade, a coluna e os indicadores de SISA em carteirinha, relatórios e histórico. Na Rotina Diária, a única interação é **Lanche**: saem entrada, saída e as demais refeições e interações. O lanche pode ser registrado em qualquer horário do dia. A carteirinha desse projeto segue o modelo próprio, com o logo Criar & Tocar. Na ficha do aluno, saem as abas **Histórico**, **Assistência social**, **PIA** e **Dados sensíveis**. Permanecem **Pessoais e status**, **Fluxo Diário**, **Saúde** e **Anexos e GED**. Em **Pessoais**, saem remanejamento TB, alocação de sala/mesa, exceção de horário na portaria, situação familiar afetivo-social (PIA) e o bloco de familiares e referências (exceto pai/mãe). Permanecem nome do pai/mãe, relação familiar (raça/cor, naturalidade, orientação sexual, identidade de gênero e religião) e, na aba **Saúde**, o contato/telefone de emergência. Nessa aba, o cofre de e-mail pessoal, senha do e-mail e senha GOV.BR não aparece. A impressão da ficha completa não oferece escolaridade e trabalho, benefícios, trajetória nem judiciário e dados sensíveis.

O **CDI - CENTRO DIA IDOSOS** também volta a essa **Rotina Diária**. O menu de pessoas permanece **Conviventes**. O módulo **Acomodações / Salas** fica oculto. **Atividades** aparece. Convênio / SISA segue oculto.

O CAE I CENTRO, o CAE F PAULICEIA, o CAE F RIVOLI, o CAE F VICTORY e a REPÚBLICA RECOMEÇAR são a exceção: voltam a Rotina Diária com Registro, Histórico, Dashboard Operacional e Ajustes de Totais (Ajustes só Gestor). As interações são Café da manhã, Almoço, Café da tarde, Jantar e Lanche noturno, sem entrada e saída. Cada refeição continua um registro próprio. A presença do dia conta 1 se houver qualquer uma dessas refeições; duas ou mais no mesmo dia não somam outra presença. Atividades e Convênio / SISA seguem ocultos.

O CAE F PAULICEIA, o CAE F RIVOLI, o CAE F VICTORY e a REPÚBLICA RECOMEÇAR também operam com **famílias** no mesmo padrão do Reencontro Pari: cada quarto é um núcleo familiar (`F001`…); no topo da ficha do convivente aparecem os demais membros para navegação; acomodações seguem os quartos da composição familiar.

O CTA 18 – CANINDÉ (Projeto Canindé) vê **Atividades** e a **Lavanderia** em agenda de horários, só lavagem (sem secagem). Registro da Rotina, demais itens da rotina e Convênio / SISA seguem ocultos.

O perfil Global consulta lavanderia, kit, pertences, ocorrências, convênio e relatórios, sem gravar. Ajustes de totais segue só com o Gestor.

---

## Destaque — projeto sem pernoite (Casa Porto)

Regra de detecção: nome do projeto contém `"casa porto"` (normalizado, sem acento).

Origens:

- `projetoOcultaAcomodacoes` / `aplicarPresetCasaPorto` — `carecore-front/src/config/configOperacionalDefaults.js`
- Ocultação de menu — `carecore-front/src/Sidebar.jsx`
- Carteirinha sem acomodação — `carecore-front/src/utils/carteirinhaDados.js` (`carteirinhaOcultaAcomodacao`)
- Campos de leito no prontuário — `carecore-front/src/components/conviventes/ProntuarioPessoais.jsx`

### O que muda na Casa Porto

| Item | Comportamento atual |
| --- | --- |
| Menu **Acomodações** (`/quartos`) | Oculto |
| Menu **Pertences Recolhidos** (`/rotina/pertences-recolhidos`) | Oculto |
| Menu **Lavanderia** (`/rotina/lavanderia` — controle de peças) | Oculto (`lavanderia_pecas: false`) |
| Lavanderia na **Rotina Diária** | Continua como interação simples rótulo **Lavanderia** (uso/bip, não tela de peças) |
| Prontuário — **Alocação de Quarto / Cama** | Não renderizado |
| Carteirinha — bloco **Acomodação Atual** | Não exibido |
| Refeições preset | **Café da manhã**, **Almoço**, **Lanche da tarde** (sem jantar/lanche noturno do padrão SIAT) |
| Interações preset | **Banho**, **Lavanderia**, **Documentos guardados**, **Documentos retirados** |

### Aviso de saída às 16h (NÃO é tela de configuração)

Não existe tela para configurar horário de saída automática. O código atual da Casa Porto avisa às **16h**:

- Banner na Rotina Diária: *“convivente(s) ainda constam dentro da Casa Porto Seguro depois das 16h.”* — `RotinaDiaria.jsx`
- Alerta global: *“ainda dentro da Casa Porto Seguro depois das 16h. Registre a saída.”* — `components/AlertaPresencaOperacional.jsx`

### Retrato diário 22:40 — Dashboard Operacional

Na rota `/rotina/dashboard`, bloco **Histórico — retrato 22:40 (São Paulo)**: um retrato por projeto/dia, com totais de dentro/fora e interações. Subtítulo da página: *“Estado ao vivo e retratos diários às 22:40 (São Paulo)…”* — `DashboardOperacional.jsx`.

---

## 1. Conviventes — lista e prontuário

### 1.1 Lista de conviventes

| | |
| --- | --- |
| **Rota** | `/conviventes` |
| **Menu** | Conviventes → Cadastro (no **CEDESP** e no **CRIAR & TOCAR**: **Alunos**) |
| **Arquivos** | `Conviventes.jsx`, `components/conviventes/ConviventesLista.jsx` |
| **Função** | Listar população acolhida; abrir novo acolhimento ou editar prontuário |

**Cabeçalho:** título **Módulo de Prontuários** · subtítulo **Cadastro, acompanhamento técnico, documentos e histórico da população acolhida.** (no **CEDESP** e no **CRIAR & TOCAR**: **Módulo de Alunos** / histórico dos alunos)

**Filtros / campos (ordem visual):**

| Rótulo | Obrig. | O que informar | Ligação |
| --- | --- | --- | --- |
| Pesquisar acolhido | não | texto (placeholder: *Pesquise por prontuário, nome, CPF ou família (F001)...*) | convivente |
| Status | não | Todos / Apenas Ativos / Em acolhimento / Ausência justificada / Inativos / saídas / Saída qualificada / Inativado / Bloqueado | convivente.status |
| Acomodação | não | Todos / Com Cama (Fixo/Trans.) / Sem Cama (Centro Dia) — oculto no **CRIAR & TOCAR** | leito |

Na tabela/lista, a coluna **Acomodação** no **CRIAR & TOCAR** vira **Turmas** (nomes das matrículas vigentes, separados por vírgula).

**Botões:** **+ Novo Acolhimento** · **Abrir** / edição na linha · paginação Anterior/Próxima.

---

### 1.2 Prontuário — cabeçalho e abas

| | |
| --- | --- |
| **Rota** | `/conviventes` (formulário no mesmo módulo; sem rota por aba) |
| **Arquivo** | `components/conviventes/ProntuarioCabecalho.jsx` |

**Títulos:** **Prontuário institucional** · **Ficha de admissão institucional**

**Abas (rótulos exatos, ordem UI):**

1. **Pessoais e status**
2. **Histórico**
3. **Assistência social**
4. **PIA** (se perfil pode gerenciar PIA ou somente leitura)
5. **Fluxo Diário**
6. **Saúde** (oculto para Orientador)
7. **Dados sensíveis** (oculto para Orientador)
8. **Anexos, GED e Cofre**

No **CRIAR & TOCAR**, as abas **Histórico**, **Assistência social**, **PIA** e **Dados sensíveis** não aparecem. A ficha do aluno fica com **Pessoais e status**, **Fluxo Diário**, **Saúde** e **Anexos e GED**.

**Botões do cabeçalho:** **Imprimir ID de acesso** · **Imprimir ficha completa** · **Excluir sem vínculos** (condicional) · **Fechar**

**Rodapé do form:** **Salvar prontuário** / **Atualizar prontuário** / **Salvando...** — `Conviventes.jsx`

---

### 1.3 Aba Pessoais e status

**Arquivo:** `components/conviventes/ProntuarioPessoais.jsx` (+ `ProntuarioFamilia.jsx`)

No **CRIAR & TOCAR**, a aba Pessoais inclui os campos da ficha de matrícula (período no projeto, escola, deficiência/neurodesenvolvimento, restrição alimentar), os responsáveis da família, o resumo de turmas e contribuintes, e atalhos para imprimir o contrato de contribuição e o termo LGPD / imagem e voz.

**Campos (ordem visual):**

| Rótulo | Obrig. | O que informar | Ligação |
| --- | --- | --- | --- |
| (foto) | — | preview; botões **Remover** / **+** (vai para anexos) | documentos |
| Carteirinhas impressas (oficial) | — | somente leitura (contagem) | carteirinha |
| Nome Civil Completo * | sim | texto | convivente |
| Nome Social | não | texto | convivente |
| Técnico de Referência | não | select (*Não Definido (Atendimento Geral)* + técnicos) | usuário |
| Vínculo familiar | não | só no Reencontro Pari. *Sem vínculo*, *Nova família (Fxxx)* ou busca por código/nome. O código é do sistema. Salvar grava o vínculo; no acolhimento seguinte, o mesmo código liga os outros integrantes | família do convivente |
| Trabalho / ocupação | não | só no Reencontro Pari. Ofício, escala (segunda a sexta, 6x1, 12x36 e demais), dias da semana e hora de início e fim da jornada | convivente |
| Parcerias | não | só no Reencontro Pari. Texto livre | convivente |
| Informações escolares | não | só no Reencontro Pari. Etapa (creche ao ensino médio, EJA, curso, concluído), turno e hora de início e fim. Curso abre texto do nome | convivente |
| Avisos/Alertas | não | só no Reencontro Pari. Texto livre para aviso da lista (não está na lista, advertência, SISA). Edita quem já tem e inclui em acolhimento novo. Apague e salve para remover. O ícone da lista mostra junto com trabalho, parcerias e escola | convivente |
| Observação operacional | não | nos outros projetos, textarea do aviso da lista | convivente |
| Situação no Abrigo * | sim | Ativo (Presente) / Em acolhimento / Ausência justificada / Inativado (Evadiu/Alta) / Saída qualificada / Bloqueado (Suspensão) | convivente.status |
| Data de cadastro no sistema * | sim | date (somente leitura após criar) | convivente |
| Origem / Encaminhado por | não | select origens + **Outros** | cadastro origens / PIA |
| Informe origem / encaminhamento | cond. | se Outros | — |
| Motivo Principal * | cond. | se status mudou (exceto Bloqueado) | — |
| Relato Detalhado * | cond. | textarea | — |
| **Histórico institucional** | | | |
| Data da primeira vinculação no projeto | não | date | presença/ausência |
| Data de inativação | não | date | status |
| Data de nova vinculação | não | date | reativação |
| Inativações no histórico | — | chips somente leitura | — |
| Prontuário da saúde | não | texto | saúde externa |
| Referência CAPS | não | texto | CAPS |
| Convivente preferencial (destaque dourado na carteirinha) | não | checkbox | carteirinha |
| CPF | não | máscara | convivente |
| RG | não | texto | convivente |
| Nascimento | não | date (+ idade calculada) | convivente |
| Estado Civil | não | Solteiro(a)… União Estável | convivente |
| Telefone / Celular | não | telefone | convivente |
| **Remanejamento TB (acomodação)** | | | (só se acomodações ativas) |
| Situação TB | não | Sem remanejamento TB / TB Suspeita / TB Confirmado | leito / modalidade quarto |
| Reservar leito fixo anterior | cond. | checkbox | leito |
| Alocação de Quarto / Cama (ou Alocação no quarto TB) | não | select leitos; opção *Apenas Convivência Diurna (Sem Pernoite)* | leito / quarto |
| **Exceção de horário na portaria** | | | |
| Motivo | não | select motivos | portaria |
| Saída até | cond. | time | portaria |
| Entrada até | cond. | time | portaria |
| **Endereço** | | | |
| CEP, Rua / Logradouro, Número, Complemento, Bairro, Cidade, UF | não | endereço | convivente |
| Nome da Mãe | não | texto | convivente |
| Nome do Pai | não | texto | convivente |

**Bloco Relação familiar e referências** (`ProntuarioFamilia.jsx`):

| Rótulo | Obrig. | O que informar |
| --- | --- | --- |
| Raça/cor | não | IBGE |
| Natural de: | não | UF + Cidade |
| Orientação sexual | não | select |
| Identidade de gênero | não | select |
| Possui religião? | não | Sim/Não |
| Qual religião? | cond. | texto |
| Situação familiar afetivo-social (PIA) | não | radios (rótulos PIA) |
| Familiares: Parentesco, Nome, Idade, telefone, endereço | não | lista (+ **+ Adicionar** / **Remover**) |

---

### 1.4 Aba Histórico

**Arquivos:** `ProntuarioHistorico.jsx`, `ProntuarioAcompanhamentos.jsx`

#### 1.4.1 Acompanhamentos técnicos (leitura no prontuário)

Seções: **Transferências e saídas** · **Discussões hospitalares** · **Tuberculose (TB)** · **POT** · **Suspensão provisória**  
Botão: **Atualizar** · **Carregar mais** por seção. Cadastro/edição fica nas rotas `/conviventes/acompanhamentos/...`.

#### 1.4.2 Histórico técnico do convivente

| Rótulo | Obrig. | O que informar |
| --- | --- | --- |
| Origem da informação * | sim | texto |
| Data de origem * | sim | date |
| Título | não | texto |
| Informação histórica * | sim | textarea |

**Filtros** (`ProntuarioFiltrosLista.jsx`): **Data inicial**, **Data final**, **Busca** · botões **Período padrão**, **Aplicar filtros**.

#### 1.4.3 Ocorrências e pareceres

Filtros iguais (Data inicial/final, Busca) + lista de ocorrências do convivente.

---

### 1.5 Aba Assistência social

**Arquivo:** `ProntuarioSocial.jsx`

| Seção / rótulo | Obrig. | Notas / ligação |
| --- | --- | --- |
| **Cadastro social (NIS / SISA / CadÚnico)** | | |
| Número NIS | não | |
| Número SISA | não | SISA. No **CRIAR & TOCAR**, o campo e o rótulo SISA do cadastro social ficam ocultos |
| Status CadÚnico | não | Atualizado / Desatualizado / Não Possui |
| **Situação escolar (PIA seção 3)** | | |
| Alfabetizado? / Interesse em EJA? / Estuda atualmente? | não | Sim/Não |
| Curso atual | não | |
| Ensino Fundamental/Médio/Superior | não | Concluído / Incompleto + série/período |
| **Trabalho e benefícios (PIA seção 4)** | | |
| Profissão | não | |
| Situações de trabalho (checkboxes) | não | lista PIA |
| Já participou de curso? / Tem certificados? / Pretende fazer curso? | não | + textareas condicionais |
| Benefícios: Bolsa Família, Aposentadoria, BPC (+ valor R$), Bilhete Único Especial, TOP Especial, Passe Livre, Outro(s) | não | |
| Possui Renda Fixa/Mensal? / Valor da Renda (R$) | não | |
| **Documentação civil (PIA seção 5)** | | Tipo / Número / Orientações · **+ Adicionar documento** |
| **Vida na rua / trajetória (PIA seção 7)** | | |
| Em situação de via pública desde | não | |
| Relato (como veio parar na rua) | não | |
| Centros / projetos anteriores | não | select equipamentos + Outros |

---

### 1.6 Aba Saúde

**Arquivo:** `ProntuarioSaude.jsx`

| Rótulo | Obrig. |
| --- | --- |
| Contato de Emergência (Nome) | não |
| Telefone de Emergência | não |
| Histórico de doença na família? / Qual? | não |
| Problema de saúde atual? / Qual? | não |
| Possui laudo médico? / CID | não |
| Trata em outro equipamento? / Onde? | não |
| Observações médicas gerais | não |
| Medicamentos: Medicamento, Há quanto tempo, Como utiliza | não · **+ Adicionar** |
| Internações: Onde, Período, Quem encaminhou | não · **+ Adicionar** |
| Substâncias: Substância, Desde quando, Quantidade | não · **+ Adicionar substância** |

---

### 1.7 Aba Dados sensíveis

**Arquivo:** `ProntuarioSensiveis.jsx`

| Rótulo / controle | Obrig. | Botões |
| --- | --- | --- |
| É Egresso Prisional? (+ Artigo / motivo, Ano) | não | |
| Usa Tornozeleira Eletrônica? | não | |
| Tem mandado de prisão? | não | **Consultar BNMP** |
| Pendência no Judiciário? / Qual? | não | |
| Pendência no Eleitoral? / Qual? | não | |
| Referência CAPS | não | |
| Acompanhamento CAPS | não | |
| Medidas Protetivas | não | |
| Uso de Substâncias Psicoativas | não | |
| Transtornos Mentais | não | |
| Comprovante da consulta BNMP (PDF) | não | **Baixar PDF** · **Remover PDF** · upload PDF |

---

### 1.8 Aba Anexos, GED e Cofre

**Arquivo:** `ProntuarioDocumentos.jsx`

**Cofre de senhas:** E-mail Pessoal · Senha E-mail (**Mostrar**/**Ocultar**) · Senha GOV.BR (**Mostrar**/**Ocultar**). No **CRIAR & TOCAR**, este cofre não aparece e a aba se chama **Anexos e GED**.

**Novo Documento ou Foto:**

| Controle | Obrig. |
| --- | --- |
| Selecione o tipo do documento | implícito no upload | opções: Foto de Perfil, RG / CPF, CadÚnico, Consulta BNMP, Termo do bagageiro, Saúde sensível, Jurídico / sigiloso, Outros |
| Documento sensível/restrito | não | checkbox |
| Arquivo / câmera | sim para upload | **Abrir câmera** / **Tirar foto (webcam)** · **Fazer upload** |

**Lista:** Arquivos do Acolhido · **Baixar** · **Excluir** · **Carregar mais documentos**

---

### 1.9 Aba PIA

**Arquivo:** `ProntuarioPia.jsx`

| Rótulo / campo | Obrig. | Botões |
| --- | --- | --- |
| Data de início do PIA | não | |
| Está em São Paulo desde | não | |
| | | **Imprimir formulário (manual)** · **Imprimir formulário (completo)** |
| Título do PIA principal / Subtítulo/tema da evolução | subtítulo obrig. na evolução (modal) | |
| Descrição / Objetivos/metas / Encaminhamentos | não | placeholders |
| Projeto de vida: Expectativas… · Destinos (SIAT III / Hotel Social / República, Moradia Autônoma, Retorno Familiar) · Explicação · Dificuldades | não | |
| Status do registro | não | Em acompanhamento / Pendente / Concluído / Revisar |

**Botões:** **Evoluir PIA atual** · **Abrir novo PIA principal** · **Criar PIA principal** / **Salvar evolução** / **Salvar alterações** · **Cancelar edição** · **Imprimir evolução do PIA** · **Atualizar** · **Editar** · **Evoluir este PIA** · **Excluir** (evolução)

Modal: **Subtítulo obrigatório** · **OK, vou preencher**

---

### 1.10 Aba Fluxo Diário

**Arquivo:** `ProntuarioFluxo.jsx`

Filtros: **Data inicial**, **Data final**, **Tipo de registro**, **Busca** · **Período padrão** · **Aplicar filtros** · **Carregar mais**. Lista de movimentos da rotina do convivente.

---

### 1.11 Modal carteirinha (ID de acesso)

| | |
| --- | --- |
| **Arquivos** | `ModalCarteirinha.jsx`, `CarteirinhaCard.jsx` |
| **Função** | Preview e impressão do crachá/ID |

**Dados exibidos (rótulos no card):** PRONT · SISA · CPF · ENTRADA · TÉCNICO · **Acomodação Atual** / Tipo (oculto na Casa Porto) · badges Provisória / Preferencial. No **CRIAR & TOCAR**, a carteirinha é o modelo do projeto: logo Criar & Tocar em destaque no topo (cerca de 20 mm de altura), foto, nome em destaque (fonte maior e negrito), CPF, turmas da matrícula vigente, site na lateral e rodapé com os logos dos parceiros (Prefeitura de São Paulo e Fundação Cerqueira Leite / FCL). Aluno preferencial recebe moldura e fundo dourados, com faixa **Preferencial**. QR e código de barras continuam para a leitura do lanche. Não mostra SISA, prontuário, entrada, técnico nem acomodação.  
**Botões:** **Cancelar** · **Imprimir RG**

---

## 2. Acompanhamentos (módulo dedicado)

Rotas sob `/conviventes/acompanhamentos/:slug` — `AcompanhamentoModulo.jsx` + `config/acompanhamentosConfig.js`.  
Perfis: Gestor, Técnico, Global.

Filtros comuns da lista: **Data início**, **Data fim**, busca convivente, filtros extras do módulo, **Incluir evoluções** (relatório).  
Botões típicos: novo registro · **Evoluções** · **Editar** · **Excluir** · imprimir/exportar.

### 2.1 Encaminhamentos, saídas e ações — `/conviventes/acompanhamentos/transferencias`

| Campo | Obrig. | Ligação |
| --- | --- | --- |
| (seleção de convivente) | sim | convivente |
| Tipo de ação | sim | destinos transferência |
| Especificar ação | se Outros | |
| Data da discussão | não | |
| Data da visita/saída (portão) | não | |
| Data da transferência/efetivação | não | |
| Observações | não | |

Filtro extra: **Tipo de ação**.

### 2.2 Discussões hospitalares — `/conviventes/acompanhamentos/discussoes-hospitalares`

| Campo | Obrig. |
| --- | --- |
| Hospital (SUS São Paulo) | sim |
| Nome do hospital | se Outros |
| Data da discussão | não |
| Previsão de entrada | não |
| Observações | não |

Modal evoluções: status Internado / Alta / Encerrado (+ data e observações) — `DiscussaoEvolucoesModal.jsx`.

### 2.3 Tuberculose (TB) — `/conviventes/acompanhamentos/tuberculose`

| Campo | Obrig. |
| --- | --- |
| Situação | não (Suspeita, Confirmado, Em tratamento, Alta) |
| Data de início / Data de alta/fim | não |
| Observações | não |

### 2.4 POT — `/conviventes/acompanhamentos/pot`

| Campo | Obrig. |
| --- | --- |
| Data de inserção | não |
| Atividade | não |
| Local | não (POT I, POT II, POT Glicério, Reviravolta, Trabalho Formal/Informal) |
| Indicação | não |
| Data de desligamento | não |
| Congelamento ativo / Início / Fim | não |
| Observações | não |

Filtros: Status do convivente, Local, Técnico de referência, Situação do POT.  
Modal **Evoluções do POT**: status Em participação / Congelamento / Desligado / Encerrado.

### 2.5 Suspensão provisória — `/conviventes/acompanhamentos/suspensoes`

| Campo | Obrig. | Ligação |
| --- | --- | --- |
| Mês de referência | sim | |
| Data do registro | sim | |
| Motivo (obrigatório) | sim | atualiza status do convivente |
| Observações | não | |

### 2.6 Resumo mensal — `/conviventes/acompanhamentos/resumo-mensal`

**Arquivo:** `AcompanhamentoResumoMensal.jsx`  
Título **Resumo mensal**. Campos: **Mês de referência**, **Data inicial**, **Data final** (opcional). Totais para relatório técnico.

---

## 3. Acomodações / quartos

| | |
| --- | --- |
| **Rota** | `/quartos` |
| **Menu** | Acomodações |
| **Arquivo** | `Quartos.jsx` |
| **Função** | Configurar quartos/leitos e mapa de ocupação |
| **Casa Porto** | Menu oculto |
| **CDI - CENTRO DIA IDOSOS** | Menu **Acomodações / Salas** oculto. O projeto não usa esse módulo. |
| **CEDESP** | Vocabulário próprio: menu **Salas**; quartos → **Salas**; camas/leitos → **Mesas** (`rotulosAcomodacao`); convivente/acolhido → **Aluno** em menus, listas, ocorrências, rotina, lavanderia e relatórios (`rotulosPessoa` / `adaptarTextoPessoa` em `projetoPari.js`). Status de API (ex.: Em acolhimento) e campos internos não mudam. |
| **CRIAR & TOCAR** | O menu **Salas** (`/quartos`) fica oculto. No lugar entra **Mapa de turmas** (`/turmas`). A rota antiga `/quartos` redireciona para o mapa. |

**Campos do formulário de quarto:**

| Rótulo | Obrig. | Opções / ligação |
| --- | --- | --- |
| Nome ou Número de Identificação * | sim | |
| Público Alvo | não | Masculino / Feminino / Misto / Famílias |
| Modalidade de Vaga | não | Fixo (Pernoite Regular) / Transitório / TB Suspeita / TB Confirmado |
| Quarto rotativo (carteirinha provisória por 7 dias ao alocar leito) | não | checkbox → carteirinha |
| Camas deste Quarto (identificação) | — | **+ Adicionar Cama** |

**Botões:** **+ Novo Quarto** · **Editar** · **Excluir** · **Salvar estrutura** · clique no leito para alocar/desalocar convivente.

### 3.1 Mapa de turmas — `/turmas`

**Arquivo:** `CriarMapaTurmas.jsx`  
Só no **CRIAR & TOCAR**. Título **Mapa de turmas**.

Filtro **Semestre** · busca por turma ou aluno. A lista pagina de 20 em 20. Cada turma aparece com o nome, o dia, o horário e o semestre, e com a quantidade de alunos. **Abrir** abre uma janela da turma, com os alunos matriculados, também de 20 em 20. **Incluir** coloca um aluno ativo na turma. **Retirar** tira o aluno daquela turma. **Remanejar** tira o aluno da turma de origem e coloca na turma de destino do mesmo semestre. As presenças já registradas permanecem na turma de origem. A chamada de uma turma sem aluno matriculado não lista a casa inteira.

---

## 4. Ocorrências

| | |
| --- | --- |
| **Rota** | `/ocorrencias` |
| **Menu** | Comunicação → Ocorrências / Minhas Ocorrências |
| **Arquivo** | `CentralOcorrencias.jsx` |

**Filtros:** Data inicial, Data final, Buscar, Técnico responsável · **Período padrão (7 dias)** · **Buscar** · **Incluir texto original** (relatório).

**Novo chamado (campos na ordem UI):**

| Rótulo | Obrig. | Ligação |
| --- | --- | --- |
| 1. Selecione o Acolhido * | sim | convivente (+ ler carteirinha) |
| 2. Funcionário(s) envolvido(s) | não | usuário |
| Funcionário citado * | cond. | usuário |
| Assinatura digital do convivente * | cond. (termo) | convivente |
| Método de validação | — | |
| Tipo de Evento | não | |
| Título Resumido * | sim | |
| Relato Completo * | sim | |
| Prioridade * | sim | |
| Requer Atenção do Técnico? | não | técnico |
| Copiar equipe (@Menções) | não | usuário |
| Encerrar Chamado (Dar Parecer Técnico) | não | |

**Botões / ações:** abrir chamado · interações · baixa em lote · relatório · **Ler carteirinha** · **Usar este código**.

---

## 5. Avisos

| | |
| --- | --- |
| **Rota** | `/avisos` |
| **Arquivo** | `Avisos.jsx` |
| **Função** | Comunicação interna |

**Novo aviso:** Título · Mensagem · Classificação · Prioridade · Destino (**Enviar para todos** / **Usuários específicos**) · Destinatários · Válido até.

**Filtros ativos:** Início, Fim, Classificação, Prioridade, Buscar, Somente não lidos · **Aplicar filtros** · **Período padrão (7 dias)** · **Limpar**.

**Histórico:** Status, Classificação, Buscar, Início, Fim.

---

## 6. Rotina diária — Registro

| | |
| --- | --- |
| **Rota** | `/rotina` |
| **Menu** | Rotina Diária → Registro da Rotina |
| **Arquivo** | `RotinaDiaria.jsx` |
| **Título** | Controle de Fluxo Diário |

**Modos de bip automático:** **Entrada/Saída** · **Interação**

**SIAT:** a câmera da rotina usa **QR Code** (e inserção manual), como nos demais projetos. O reconhecimento facial por foto cadastrada existe no código (`SIAT_RECONHECIMENTO_FACIAL_HABILITADO`), mas está **desligado**; se religar, a mesma câmera volta a reconhecer o rosto na Entrada/Saída (correspondência forte registra sozinha; moderada pede confirmação; mesmo convivente não registra de novo em menos de 7 s).  
**Ações por convivente:** **Entrada** · **Saída** · botões de refeição/interação configuráveis · lista **Últimas Leituras**.

**Campos / modais:**

| Rótulo | Obrig. | Uso |
| --- | --- | --- |
| Leitor de pistola ou digitação manual | — | prontuário/CPF/QR |
| Tipo de interação | sim (modo interação) | banho, lavanderia, bagageiro, docs… |
| Relato / observação | cond. | documentos, horário fora do padrão, movimento rápido |
| Confirmar refeição extra | — | modal |

**Casa Porto:** banner após 16h se houver conviventes dentro (texto fixo 16h — ver destaque no topo).

**Reencontro Pari, Anhangabaú, Cruzeiro do Sul e Jabaquara:** a rotina oferece só **Café da manhã**, **Almoço**, **Café da tarde** e **Jantar**. Não entram lanche noturno, banho, cobertor, toalha, bagageiro nem documentos. Pari, Anhangabaú e Cruzeiro não têm botões de Entrada/Saída, status Dentro/Saiu nem totais de presentes. **REENCONTRO JABAQUARA** mantém essas quatro refeições e também controla Entrada/Saída, com status Dentro/Saiu e totais de presentes. Lavanderia OMO e kit seguem o mesmo modelo nos quatro (seções 7 e 7.1). O cadastro de cada projeto continua separado.

**CRIAR & TOCAR:** a rotina oferece só **Lanche**. Não entram entrada, saída, café, almoço, jantar, lanche noturno, banho, cobertor, toalha, bagageiro nem documentos. O registro do lanche vale em qualquer horário do dia.

---

## 7. Lavanderia (peças)

| | |
| --- | --- |
| **Rota** | `/rotina/lavanderia` |
| **Arquivo** | `Lavanderia.jsx` |
| **Título** | Lavanderia |
| **Subtítulo** | Controle de peças deixadas para lavagem/secagem, prazo de 48h e retirada conferida. |
| **Casa Porto** | Menu oculto (módulo `lavanderia_pecas` false). Uso de lavanderia fica só na Rotina Diária. |
| **CTA 18 – CANINDÉ** | Agenda de 45 minutos só com lavagem. Sem grade de secagem. |
| **Reencontro Pari, Anhangabaú, Cruzeiro do Sul e Jabaquara** | Duas grades de 45 minutos, lavagem e secagem. No topo da tela o projeto define a manhã e a tarde. O padrão do Pari é das 5h20 às 12h e das 14h às 0h30. Anhangabaú, Cruzeiro do Sul e Jabaquara começam das 7h às 12h15 e das 14h às 18h30. Só entra o uso que cabe inteiro no período. Se a nova grade deixaria de fora um agendamento ainda pendente, o sistema lista a pessoa, a etapa e o horário e não grava até que esse uso termine ou seja cancelado e remanejado. Agendamento já encerrado não impede a mudança. A pessoa marca a lavagem; a secagem entra no primeiro horário livre que começa quando essa lavagem acaba. Arrastar a lavagem recalcula a secagem. Cancelar lavagem ou secagem cancela o par. Abaixo da grade: listas de confirmados e de realizados, com período, por página, botões para mostrar só uma delas, ordenação ao clicar na coluna, **Exportar** e **Imprimir**. Não usa controle de peças. |

**Registrar entrega:** Convivente · Peças · Observação. A busca da entrega lista só quem está Ativo.  
**Retirada / cancelamento:** quantidade, observação, motivo. A retirada do dia a dia exige a carteirinha.  
**Baixa administrativa:** botão na lista. Mostra só conviventes inativados, bloqueados ou com saída qualificada que ainda têm peça pendente. Dá para marcar um, vários ou todos e confirmar com motivo, sem carteirinha. O mesmo motivo vale para o lote. Status resultante: **Baixa administrativa**.  
**Filtros:** busca · status · **Filtrar** · **Padrão** · exportar/imprimir relatório.

---

## 7.1 Kit mensal da Família (Reencontro Pari)

| | |
| --- | --- |
| **Rota** | `/rotina/kit-higiene` |
| **Arquivo** | `PariKitHigiene.jsx` |
| **Menu** | Kit mensal da Família, no Reencontro Pari e nos projetos do mesmo modelo (Anhangabaú, Cruzeiro do Sul e Jabaquara) |

**Retirada do kit:** primeiro bloco da tela. Busca por família ou pessoa, leitura de carteirinha ou prontuário. Cada pessoa da família tem nascimento, sexo e **Salvar idade**. **Registrar retirada** grava o kit do mês. A lista **Retiradas deste projeto** mostra as últimas famílias. A segunda retirada da mesma família no mês é recusada.

**Itens:** nome do que pode entrar no kit de cada pessoa. A quantidade fica no perfil.  
**Itens da família:** nome e quantidade entregues uma vez por família. O número não muda com a quantidade de pessoas e o item não entra em perfil nenhum.  
**Perfis:** Bebê (0 a 1 ano, qualquer sexo), Criança (2 a 10 anos, qualquer sexo), Adolescente masculino e feminino (11 a 16 anos), Homem e Mulher (17 anos ou mais). Cada cartão lista os itens e a quantidade do mês. A faixa etária do tipo é salva em **Salvar idade**. Uma idade não pode caber em dois perfis de base.

Nos quatro projetos, o perfil de base continua um só por pessoa. Os complementos somam no kit e podem cruzar a mesma idade. A equipe cria outros complementos e define itens e quantidades. Os complementos iniciais são Fralda (até completar 3 anos), Sabonete infantil (até completar 2 anos) e Leite (dos 6 meses até completar 6 anos). Absorvente íntimo não usa idade: a opção **Absorvente íntimo?** no acolhido, com sexo feminino, inclui o absorvente. Ela não aparece para o sexo masculino. Salvar a idade do acolhido também grava essa opção.

Quem está sem data, sem sexo na faixa que separa masculino e feminino, ou sem perfil aparece em **Fora do kit** e bloqueia **Registrar retirada**.

---

## 8. Pertences recolhidos

| | |
| --- | --- |
| **Rota** | `/rotina/pertences-recolhidos` |
| **Arquivo** | `PertencesRecolhidos.jsx` |
| **Casa Porto** | Menu oculto |
| **Reencontro Pari** | Menu oculto. A rota volta para a Rotina Diária. |

**Campos:** Quarto · Itens recolhidos · Observação · (retirada) convivente + quantidade · baixa administrativa (destino/motivo).  
**Botões:** **Filtrar** · **Padrão** · **Confirmar retirada** · **Confirmar baixa** · **Baixa administrativa em lote** · seleção em lote.

---

## 9. Dashboard operacional

| | |
| --- | --- |
| **Rota** | `/rotina/dashboard` |
| **Arquivo** | `DashboardOperacional.jsx` |
| **Título** | Dashboard Operacional |

**Função:** estado ao vivo + histórico de **retratos 22:40 (São Paulo)**.

**Cards / listas:** Dentro do projeto · Fora do projeto · Entradas · Saídas · interações do dia · Sem interação 24h · Ausentes · abas de lista **Dentro do projeto** / **Fora do projeto** / **Sem interação 24h** / **Ausentes**.

**Reencontro Pari:** sem portaria. Os cards e o gráfico mostram **Ativos** e **Inativos** do cadastro (status Ativo e Inativado). Some Dentro/Fora, Entradas/Saídas e Ausentes. A lista fica em **Sem interação 24h**.

**Histórico retrato 22:40:** seleção de período · métricas no gráfico · clicar dia · **Imprimir retratos** · exportar · **Fechar retrato**.  
Retrato aberto mostra: Dentro/Fora · Entradas/Saídas · Ativos · Interações · Sem interação 24h · Ausentes · refeições · interações por tipo · aviso se há ajuste manual.

**Botão:** **Atualizar**.

---

## 10. Histórico da rotina

| | |
| --- | --- |
| **Rota** | `/rotina/historico` |
| **Arquivo** | `RotinaHistorico.jsx` |
| **Título** | Histórico Geral da Rotina |
| **Subtítulo** | Entradas, saídas, refeições, enxoval, bagagem, documentos e eventos de auditoria. |

**Reencontro Pari:** cards **Ativos** e **Inativos** no lugar de Entradas/Saídas. O filtro Tipo de registro lista só as interações do PARI. **Casa Porto:** o mesmo filtro usa as interações da Casa Porto (mantém Entrada e Saída). O SIAT continua com a lista completa.

**Filtros:** Busca · Data Inicial · Data Final · Tipo de registro · Por técnico · Status · Auditoria · **Limpar** · paginação.

**Impressão e XLSX:** a coluna **N SISA** fica ao lado do prontuário. No **CRIAR & TOCAR**, essa coluna não entra. No impresso, os dados da tabela saem em 10px.

**Modal editar:** Novo Tipo · Motivo da Edição · **Salvar**  
**Modal cancelar:** Motivo do Cancelamento · **Confirmar Cancelamento**

---

## 11. Ajustes de totais

| | |
| --- | --- |
| **Rota** | `/rotina/ajustes-totais` |
| **Arquivo** | `RotinaAjustesTotais.jsx` |
| **Perfis** | Gestor (menu); rota também Manutenção |
| **Função** | Complementar totais diários da rotina (ajuste manual no retrato/relatórios) |

**Campos:** **Dia a ajustar** · complementos por tipo de registro · **Justificativa do ajuste (mín. caracteres)** (mín. 30).  
Salva ajustes que entram na leitura do retrato 22:40.

**Reencontro Pari:** a tabela não lista Entrada/Saída nem interações de outro projeto. **Casa Porto:** lista Entrada/Saída e as interações da Casa Porto. No **CRIAR & TOCAR**, o subtítulo e o aviso do dia não citam SISA.

---

## 12. Atividades

### 12.1 Cadastro — `/atividades`

**Arquivo:** `AtividadesCadastro.jsx`  
Título **Atividades do projeto**.

**Lista:** filtro **Mês para gerar sessões** · **Nova atividade** · **Editar** · **Gerar sessões do mês** · **Excluir**. No **CRIAR & TOCAR**, cada linha e cada escolha de atividade mostram o nome, o dia, o horário e o semestre, porque a mesma turma se repete em horários e períodos diferentes.

**Modal Nova/Editar atividade:**

| Rótulo | Obrig. | Ligação |
| --- | --- | --- |
| Nome | sim (envio) | atividade |
| Máx. sessões/mês | não | |
| Vigência início / Vigência fim | não | |
| Categoria | não | |
| Frequência | não | |
| Responsável | não | usuário (*Sem responsável definido*) |
| Dias da semana (botões) | cond. | |
| Somente dias úteis (segunda a sexta) | não | |
| Atividade ativa | não | |
| Esta atividade pontua para brindes | não | pontos |
| Vínculo SISA (descrição, tema e horário) | não | conferência SISA; oculto no **CRIAR & TOCAR** |

### 12.2 Chamada de presença — `/atividades/chamada`

**Arquivo:** `AtividadesChamada.jsx`

Seletores: atividade · mês · sessão. No **CRIAR & TOCAR**, a atividade aparece com o nome, o dia, o horário e o semestre.  
Busca: *Buscar convivente elegível...* (no **CRIAR & TOCAR**: *Buscar aluno elegível...*)  
Botões: **Ler carteirinha** · **Marcar presente** · **Desfazer** · **Encerrar sessão** / **Reabrir sessão**.

### 12.3 Grade mensal — `/atividades/grade`

**Arquivo:** `AtividadesGrade.jsx`  
Seletores atividade + mês · células presença · exportação. Subtítulo: só conviventes com ≥1 presença no mês (no **CRIAR & TOCAR**: alunos). No **CRIAR & TOCAR**, a atividade aparece com o nome, o dia, o horário e o semestre.

### 12.4 Conteúdo das sessões — `/atividades/conteudo`

**Arquivo:** `AtividadesConteudo.jsx`  
Campo **Ações realizadas** (textarea). Salvar por sessão. No **CRIAR & TOCAR**, a atividade aparece com o nome, o dia, o horário e o semestre.

### 12.5 Relatórios — `/atividades/relatorios`

**Arquivo:** `AtividadesRelatorios.jsx`  
Filtros: **Início**, **Fim**, **Agrupamento**, **Atividade**, **Responsável**. A lista pagina de 20 em 20, com **Exibindo**, **Anterior**, **Página** e **Próxima**. **Exportar XLSX** e **Imprimir** usam o resultado inteiro do filtro. **Imprimir** abre a prévia no padrão dos relatórios do CareCore+, com o cabeçalho e o rodapé da personalização do projeto em cada folha. No **CRIAR & TOCAR**, o filtro e as linhas do relatório mostram o nome, o dia, o horário e o semestre.

### 12.6 Conferência SISA — `/atividades/conferencia-sisa`

**Arquivo:** `AtividadesConferenciaSisa.jsx`  
Importar planilha SISA · comparar presenças CareCore+ · **Mostrar só sem vínculo** · vincular **Atividade CareCore+** · salvar/reprocessar conferência. No **CRIAR & TOCAR**, este submenu fica oculto e a rota volta ao Dashboard.

### 12.6.1 Matrícula — `/conviventes/matricula-criar`

**Arquivo:** `CriarMatricula.jsx`  
Só no **CRIAR & TOCAR**. Checklist prático alinhado à ficha papel: escolher o aluno já cadastrado, imprimir termo LGPD e, com contribuinte vinculado, o contrato (texto oficial do PDF do projeto, valor padrão R$ 55, opções Pix/transferência e apadrinhamento). O termo LGPD/imagem usa o texto do documento do Criar & Tocar (não o texto genérico/SIAT dos demais projetos). Turmas e dados de período/escola são complementares e não bloqueiam as impressões. A ficha do aluno (`?abrir=`) abre direto a partir do checklist.

### 12.7 Contribuintes — `/conviventes/contribuintes`

**Arquivo:** `CriarContribuintes.jsx`  
Só no **CRIAR & TOCAR**, no menu **Contribuintes**, logo abaixo de **Matrícula**. A lista segue o padrão do cadastro de alunos: pesquisa, filtro de status (**Apenas Ativos** por padrão, **Inativos** ou **Todos**), origem 2026 ou histórico 2023, e paginação **no servidor** (20 por página). O formulário abre em **+ Novo contribuinte** ou em **Abrir**; a lista de alunos para vínculo carrega só ao abrir a ficha (busca de ativos). Campos: nome, CPF, telefone, e-mail (opcional), meio, dia de vencimento, valor, status, bolsa, apadrinhamento e vínculo com um ou mais alunos. O dia de vencimento é o dia de cada mês; quando não informado, vale o dia 10. O alerta de dois meses em aberto não inativa o aluno. A ficha mostra as competências já lançadas, só para consulta. A rota antiga `/atividades/contribuintes` redireciona para esta.

### 12.7.1 Pagamentos — `/conviventes/contribuintes/pagamentos`

**Arquivo:** `CriarContribuintePagamentos.jsx`  
Só no **CRIAR & TOCAR**, submenu de **Contribuintes**. O usuário escolhe o contribuinte e vê o dia de vencimento, o valor e o meio. A tela separa competências **Em atraso**, **Do mês**, **Próximas** e **Pagas**. Próximas inclui os meses seguintes, inclusive a virada do ano. Em cada mês em aberto, **Pago** grava a competência com o valor informado. **Desfazer** reabre a competência.

### 12.7.2 Relatório de pagamentos — `/conviventes/contribuintes/relatorio`

**Arquivo:** `CriarContribuinteRelatorioPagamentos.jsx`  
Filtros: competência inicial e final, situação (**Todos**, **Pago**, **Não pago**, **Em atraso**), status, origem, tipo (**Pagantes**, **Bolsa**, **Apadrinhamento**) e busca por contribuinte ou aluno. Totais: pagos, não pagos, em atraso, valor pago e valor em aberto. A lista pagina de 20 em 20. **Exportar** gera a planilha. **Imprimir** abre a prévia no padrão dos relatórios do CareCore+, com a personalização do projeto, e reparte o resultado em folhas A4.

### 12.8 Boletim — `/atividades/boletim`

**Arquivo:** `CriarBoletim.jsx`  
Só no **CRIAR & TOCAR**. Três abas: **Períodos** (gera mensal, bimestral, trimestral ou semestral no ano), **Lançar** (escolhe período e turma; o componente — instrumento, teoria, coral ou orquestra — vem do nome da turma) e **Relatório** (filtros de período, semestre, turma e busca por aluno; paginação; Exportar e Imprimir no padrão dos relatórios).

### 12.9 Calendário — `/atividades/calendario`

**Arquivo:** `CriarCalendario.jsx`  
Só no **CRIAR & TOCAR**. Calendário letivo no estilo agenda (visões **Mês**, **Semana** e **Ano**), com o dia atual destacado. Incluir, editar e excluir compromissos (feriados, recesso, provas, reuniões etc.), com tipo rápido, cor e intervalo de datas na inclusão.

### 12.10 Pontos e brindes — `/atividades/pontos-brindes`

**Arquivo:** `AtividadesPontosBrindes.jsx`  
**Resgate de brinde:** Pontos a utilizar · Descrição do brinde (opcional) · confirmação com carteirinha (*Código da carteirinha*). Ranking e últimos resgates.

---

## 13. Convênio / SISA

| | |
| --- | --- |
| **Rota** | `/convenio-sisa` |
| **Arquivo** | `ConvenioSisa.jsx` |
| **Título** | Convênio / SISA |
| **Menu** | ocultável se módulo `sisa` desativado na config |

**Abas:** Relatório de presenças · Importações SISA.

**Filtros/campos:** Data inicial · Data final · Tipo / presença · Planilha exportada do SISA · conviventes SISA na prévia.

**Botões:** **Atualizar período** · **Hoje** · **Ontem** · **Este mês** · **Mês anterior** · **Atualizar histórico** · **Fechar mês** · **Reabrir mês** · observações do fechamento.

**Reencontro Pari:** o relatório não mostra Entradas, Saídas nem Ausentes (saída de ontem). Saída qualificada do cadastro continua nos outros módulos.

---

## 14. Relatórios

### 14.1 Central de relatórios — `/relatorios`

**Arquivo:** `Relatorios.jsx` + `utils/relatoriosUtils.js` (`ABAS_RELATORIOS`)

**Abas:** Conviventes · Rotina · Ocorrências · PIA · Acomodações · Documentação · Carteirinhas · Equipe · Auditoria · Evolução · Personalização.

Filtros comuns por aba (período, status, técnico, busca, prioridade de ocorrência etc.).  
Ações: imprimir · exportar · link para **Configuração operacional** (`/relatorios/config-operacional`).  
Aba **Evolução**: cards Atendimentos, Média diária, Pendências técnicas, Novos acolhimentos · opção **Incluir gráficos no relatório?**

**Reencontro Pari:** a aba Rotina e o gráfico de fluxo mostram **Ativos** e **Inativos** do cadastro no lugar de Entradas e Saídas.

**CRIAR & TOCAR:** as abas **PIA**, **Salas** e **Auditoria** ficam ocultas. Entra a aba **Escola** (após Alunos), com atalhos para relatório de atividades, boletim, calendário escolar, relatório de pagamentos e mapa de turmas. Nos cards de Alunos, saem “saídas qualificadas” e “centro dia / sem leito”; entram pendências de foto e CPF. A tabela de alunos não mostra coluna de leito/mesa. A aba Personalização usa o logo do projeto, o nome **Criar & Tocar**, o endereço da Estrada de Itapecerica e o telefone do projeto. A aba Carteirinhas imprime o modelo próprio desse projeto.

### 14.2 Cadastros novos — `/relatorios/cadastros-novos`

**Arquivo:** `RelatorioCadastrosNovos.jsx`  
Critério (novas inclusões / vinculações) · status · **Data inicial** · **Data final** · **Técnico** · **Busca**.

### 14.3 Avaliação mensal — `/relatorios/avaliacao-mensal`

**Arquivo:** `RelatorioAvaliacaoMensal.jsx`  
Menu só nas quatro Vilas Reencontro. O morador responde sem login em `/avaliacao`: escolhe a vila, informa o número de prontuário e, se ainda não respondeu naquele mês, preenche as 18 perguntas e as sugestões. Cada pergunta mostra uma ilustração na parte de baixo. Uma segunda resposta no mesmo mês fica bloqueada até o mês seguinte.

**Filtros:** Data inicial · Data final · Técnico responsável · Convivente (nome ou prontuário) · Pergunta · Tipo de resposta · Sugestões · Situação no cadastro.

**Botões:** **Gerar relatório** · **Exportar** (XLSX) · **Imprimir** (totais e quem respondeu, com a personalização do projeto) · **Para assinatura** (pesquisa completa de cada morador, com data em branco e assinatura do convivente). Na linha, **Assinatura** imprime só aquela pessoa. Marcar várias imprime só as marcadas. **Formulário para preencher à mão:** busca o morador ativo e **Imprimir formulário** gera a folha só com a identificação, as perguntas e as opções em branco.

### 14.4 Presença e ausência — `/relatorios/presenca-ausencia`

**Arquivo:** `RelatorioPresencaAusencia.jsx`  
**Data inicial** · **Data final** · **Técnico** · **Busca** (Nome, prontuário ou SISA; no **CRIAR & TOCAR**: Nome ou prontuário) · filtro de situação.

### 14.5 Configuração operacional — `/relatorios/config-operacional`

**Arquivo:** `RelatoriosConfigOperacional.jsx`  
**Não** é tela de horário de saída automática Casa Porto.

**Abas:**

1. **Refeições** — toggle refeições · Nome / Início / Fim / Ativo · **Adicionar item**
2. **Portaria e Rotina** — **Saída padrão até** · **Entrada padrão até** · **Entrada após pernoite fora** · **Movimento após pernoite dentro** · mín. caracteres justificativa · interações (Nome exibido, Identificador interno, Comportamento, Ativo, tipos retirada/entrega)
3. **Módulos** (rótulos UI): TB (indicador legado) · Convênio / SISA · POT · Discussões hospitalares · Suspensões provisórias · Encaminhamentos e transferências · Acompanhamento tuberculose · Histórico legado. No **CRIAR & TOCAR**, o toggle **Convênio / SISA** não aparece.  
   *(acomodações / pertences / lavanderia_pecas existem no preset Casa Porto no código, mas não como toggles nesta lista de rótulos)*
4. **Documentos** — termos (compromisso, LGPD, bagageiro) editáveis

---

## 15. Histórico legado

Feature `historicoLegado` / módulo `historico_legado`.

### 15.1 Ocorrências/Rotina e Rotina Legada — `/historico-legado` e `/historico-legado/rotina`

**Arquivo:** `HistoricoLegado.jsx`  
Título **Histórico Legado SIAT**.

**Validação / registro:** Convivente * · Origem da informação * · Data de origem * · Título · Histórico *  
Filtros de busca e paginação.

### 15.2 Presenças legado — `/historico-legado/rotina/presencas`

**Arquivo:** `components/historico-legado/RelatorioPresencaLegado.jsx`  
Título **Presenças no legado**. Filtros: Data inicial · Data final · Busca (Nome, SISA ou prontuário). Matriz só com dias que têm registro (não calcula ausências).

---

## Mapa rápido rota → arquivo principal

| Rota | Arquivo |
| --- | --- |
| `/conviventes` | `Conviventes.jsx` + `components/conviventes/*` |
| `/conviventes/acompanhamentos/:slug` | `AcompanhamentoModulo.jsx` |
| `/conviventes/acompanhamentos/resumo-mensal` | `AcompanhamentoResumoMensal.jsx` |
| `/quartos` | `Quartos.jsx` |
| `/turmas` | `CriarMapaTurmas.jsx` |
| `/conviventes/matricula-criar` | `CriarMatricula.jsx` |
| `/ocorrencias` | `CentralOcorrencias.jsx` |
| `/avisos` | `Avisos.jsx` |
| `/rotina` | `RotinaDiaria.jsx` |
| `/rotina/lavanderia` | `Lavanderia.jsx` |
| `/rotina/kit-higiene` | `PariKitHigiene.jsx` |
| `/rotina/pertences-recolhidos` | `PertencesRecolhidos.jsx` |
| `/rotina/dashboard` | `DashboardOperacional.jsx` |
| `/rotina/historico` | `RotinaHistorico.jsx` |
| `/rotina/ajustes-totais` | `RotinaAjustesTotais.jsx` |
| `/atividades` | `AtividadesCadastro.jsx` |
| `/atividades/chamada` | `AtividadesChamada.jsx` |
| `/atividades/grade` | `AtividadesGrade.jsx` |
| `/atividades/conteudo` | `AtividadesConteudo.jsx` |
| `/atividades/relatorios` | `AtividadesRelatorios.jsx` |
| `/atividades/conferencia-sisa` | `AtividadesConferenciaSisa.jsx` |
| `/atividades/pontos-brindes` | `AtividadesPontosBrindes.jsx` |
| `/convenio-sisa` | `ConvenioSisa.jsx` |
| `/relatorios` | `Relatorios.jsx` |
| `/avaliacao` | `AvaliacaoMensalPublica.jsx` |
| `/relatorios/cadastros-novos` | `RelatorioCadastrosNovos.jsx` |
| `/relatorios/avaliacao-mensal` | `RelatorioAvaliacaoMensal.jsx` |
| `/relatorios/presenca-ausencia` | `RelatorioPresencaAusencia.jsx` |
| `/relatorios/config-operacional` | `RelatoriosConfigOperacional.jsx` |
| `/historico-legado` · `/historico-legado/rotina` | `HistoricoLegado.jsx` |
| `/historico-legado/rotina/presencas` | `components/historico-legado/RelatorioPresencaLegado.jsx` |

---

*Gerado por leitura do JSX em `carecore-front/src`. Não documenta tela inexistente de configuração de saída automática.*
