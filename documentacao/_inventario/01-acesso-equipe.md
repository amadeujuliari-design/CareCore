# Inventário — Primeiro acesso e administração

Documento gerado a partir do JSX em `carecore-front/src`. Campos, rótulos e botões refletem o código; não há inventário inventado.

**Fontes de rota/perfil:** `routes/AppRouter.jsx`, `routes/ProtectedRoute.jsx`, `utils/rbacUtils.js`, `Sidebar.jsx`, `utils/usuariosConstantes.js`.

**Convenção neste inventário**

- **Obrigatório:** validação no front (`required`, checagem antes de enviar) ou texto do rótulo com `*`.
- **Manutenção:** `ProtectedRoute` libera qualquer rota quando `usuario.is_manutencao === true`, mesmo se a lista `perfis` da rota não incluir Manutenção.
- **Flags `compras_modulo_ativo` / `nfp_modulo_ativo`:** checkbox só no formulário de usuário do **projeto**, para perfis `Gestor`, `Técnico`, `Administrativo` (`PERFIS_COMPRAS_MODULO_FLAG`).

---

## Mapa rápido de perfis (acesso às telas deste inventário)

| Perfil | Login/Cadastro | Dashboard | Usuários | Organização | Gestão Global | Config operacional | Suporte | Cobranças / Op. Financeira |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Global | sim | sim (rota sem lista de perfil) | sim (consulta/gestão se `is_global`/Gestor) | rota: Gestor+Global; menu: `globalOnly` | idem | ver rota | sim | não (só Manutenção na rota) |
| Gestor | sim | sim | sim (criar/editar) | rota sim; menu ONGs/Visão só se `is_global` | idem | ver/salvar | sim | não |
| Técnico | sim | sim | não (rota) | não | não | ver (não salvar) | sim | não |
| Orientador | sim | sim | não | não | não | não (rota) | sim | não |
| Administrativo | sim | sim | não | não | não | não | sim | não |
| Consulta | sim | sim | não | não | não | não | sim | não |
| Oficineiro(a) | sim | redirecionado para Atividades | não | não | não | não | só se rota Atividades… (ProtectedRoute bloqueia fora) | não |
| ADM Pedidos | sim | redirecionado Compras | não | não | não | não | bloqueado fora Compras | não |
| ADM Produção NFP | sim | redirecionado Leitura cupons | não | não | não | não | bloqueado fora leitura cupons | não |
| ADM Global NFP | sim | redirecionado NFP | sim (só escopo organização) | não | não | não | só NFP/usuários | não |
| ADM Global Compras Suprimentos / Infraestrutura | sim | redirecionado Compras | sim (escopo org Compras) | não | não | não | só Compras/usuários | não |
| Manutenção | sim | sim | sim (bypass) | sim (bypass + seção ONGs) | sim (bypass) | ver/salvar | sim | sim |

Efeitos das flags (fonte: `rbacUtils.js` + `Sidebar.jsx` + checkbox em `Usuarios.jsx`):

- **`compras_modulo_ativo === true`:** `usuarioPodeVerCompras` libera módulo Compras para o usuário do projeto; menu **Compras** (escopo projeto) fica visível; `ProtectedRoute` deixa entrar em `/compras*`.
- **`nfp_modulo_ativo === true`:** `usuarioPodeAcessarNfp` libera NFP; menu **NFP – Créditos** (escopo projeto, path `/nfp/leitura-cupons`) fica visível.
- Padrão ao mudar perfil no form: Gestor liga Compras por padrão (`comprasModuloAtivoPadrao`); Técnico/Administrativo opt-in; ao sair dos perfis da flag, ambas as flags são zeradas.

---

## 1. Login

**Arquivo:** `carecore-front/src/Login.jsx`  
**Rota:** `/` (`AppRouter.jsx`)  
**Quem acessa:** público (não autenticado). Com manutenção programada, só usuários autorizados em `config/manutencao` concluem o login.

**O que faz:** autentica com e-mail/senha ou biometria (passkey) neste aparelho e grava sessão. Após sucesso, redireciona por `rotaInicialPosLogin` (ex.: Oficineiro → `/atividades/chamada`, ADM Pedidos/Compras → `/compras`, ADM Global NFP → `/nfp`, ADM Produção → `/nfp/leitura-cupons`, demais → `/dashboard`).

### Overlay de marca (antes do formulário)

Apresentação em vídeo da marca CARECORE+ (`/brand/logo-animation.webm` / `.mp4`).

**Botões**

1. **Pular introdução** — encerra o reveal e libera o formulário.

### Formulário

**Campos (ordem visual)**

1. **E-mail** — obrigatório sim — digitar e-mail institucional (placeholder `usuario@instituicao.org`) — login do usuário cadastrado.
2. **Senha** — obrigatório sim (validação “Preencha e-mail e senha”) — digitar senha — `CampoSenha` com olho mostrar/ocultar (`components/CampoSenha.jsx`).

**Botões e links**

1. **Entrar** — `POST /api/login`; salva token/usuário; navega para rota inicial do perfil.
2. **Entrar com biometria neste aparelho** — aparece se `passkeysDisponiveis()`; exige e-mail válido; fluxo passkey (`passkeysService` + `passkeysUtils`).
3. **Criar instituição** — link para `/cadastro`.

---

## 2. Cadastro (primeiro acesso institucional / onboarding)

**Arquivo:** `carecore-front/src/Cadastro.jsx`  
**Rota:** `/cadastro`  
**Quem acessa:** público.

**O que faz:** cria organização + primeiro projeto + usuário master via `POST /api/onboarding`. O usuário master é enviado com `perfil_acesso: 'Gestor'`. Após sucesso, redireciona para `/` (login).

Indicadores de etapa: **Organização** | **Administrador**. Subtítulos: “Passo 1: Organização e Projeto” / “Passo 2: Usuário Global”.

### Etapa 1 — Organização e Projeto

**Campos (ordem visual)**

1. **Nome da Organização *** — obrigatório sim — nome fantasia da ONG — vira `organizacao.nome`.
2. **CNPJ principal (Opcional)** — obrigatório não — CNPJ mascarado — `organizacao.cnpj`; se inválido, bloqueia avanço.
3. **Telefone da Organização *** — obrigatório sim — DDD+número — `organizacao.telefone`.
4. **E-mail institucional** — obrigatório não — e-mail org — `organizacao.email` e também `projeto.email`.
5. **CEP** (placeholder; bloco “Endereço para contratos…”) — obrigatório não — 8 dígitos; busca ViaCEP — preenche logradouro/bairro/cidade/UF.
6. **Logradouro** — não — texto — endereço da organização/projeto.
7. **Número** — não.
8. **Complemento** — não.
9. **Bairro** — não.
10. **Cidade** — não.
11. **UF** — não (se preenchido, 2 letras).
12. **Essa organização terá vários projetos/unidades?** — rádios:
    - **Não, começará com apenas um projeto** (`possuiVariosProjetos=false` → `projeto_unico: true`, `tipo_projeto: 'Projeto principal'`).
    - **Sim, terá vários projetos/unidades** (`projeto_unico: false`, `tipo_projeto: 'Projeto'`).
13. **Nome do primeiro projeto** (placeholder no input; bloco “Primeiro projeto/unidade operacional *”) — obrigatório sim — nome da unidade — `projeto.nome_fantasia`.
14. **CNPJ do projeto (opcional…)** — não — se vazio, usa CNPJ da organização no payload.
15. **Telefone do projeto (opcional)** — não — se vazio, usa telefone da organização.

**Botões**

1. **Próximo passo** — valida etapa 1 e vai para etapa 2.

### Etapa 2 — Administrador

**Campos**

1. **Seu Nome Completo *** — obrigatório sim — nome do usuário master.
2. **E-mail (Seu login) *** — obrigatório sim — login futuro.
3. **Crie uma Senha *** — obrigatório sim — política: mín. 8, maiúscula, minúscula, número, especial `@$!%*?&_-#`, até 72 bytes — checklist visual na tela.

**Botões e links**

1. **Voltar** — retorna à etapa 1.
2. **Finalizar cadastro** — envia onboarding; desabilitado se senha fraca ou loading.
3. **Voltar para a tela de Login** — link `/`.

---

## 3. Dashboard

**Arquivo:** `carecore-front/src/Dashboard.jsx`  
**Rota:** `/dashboard` — `ProtectedRoute` sem lista `perfis` (qualquer autenticado que não seja redirecionado por regra especial).  
**Quem acessa na prática:** Gestor, Técnico, Orientador, Administrativo, Consulta, Global, Manutenção. Oficineiro / ADM Pedidos / ADM Compras / ADM NFP são redirecionados em `ProtectedRoute` antes de permanecer aqui.

**O que faz:** visão executiva do projeto (KPIs, gráfico de atendimentos, avisos, ocorrências e pendências por técnico). Consome APIs de dashboard/avisos do projeto atual.

### Cabeçalho

**Botões / indicadores**

1. Badge **projeto atual** (`ProjetoAtualBadge`).
2. Botão **!** — rola até painel de avisos; badge com alertas ativos.
3. Indicadores estáticos **Hoje** e **Banco ativo**.

### KPIs (somente leitura)

1. **Conviventes ativos**
2. **Atendimentos (mês)**
3. **Atendimentos hoje**
4. **Alertas ativos**

### Bloco “Atendimentos por período”

**Campos**

1. Data início (`type="date"`) — filtro do gráfico.
2. Data fim (`type="date"`) — filtro do gráfico.

### Avisos Importantes

**Botões**

1. Clique no card do aviso — abre modal e marca como lido.
2. **Gerenciar avisos / comunicação** (botão soft no painel) — navega `/avisos`.

### Modal de aviso

**Botões**

1. **Fechar aviso** (aria-label) / fechar.
2. Gerenciar comunicação → `/avisos`.

### Ocorrências em aberto / Pendências por Técnico

**Botões / links**

1. **Ver** (por linha) → `/ocorrencias`.
2. **Ver todas as ocorrências em aberto →** → `/ocorrencias?status=Pendente`.
3. Nome do técnico / card — abre detalhe de pendências do técnico.
4. **Ver todas as pendências →** → `/ocorrencias`.

---

## 4. Usuários e Permissões

**Arquivo:** `carecore-front/src/Usuarios.jsx` (+ `components/UsuariosCampos.jsx`, `utils/usuariosConstantes.js`)  
**Rota:** `/usuarios` — perfis rota: `Gestor`, `Global`, `ADM Global NFP`, `ADM Global Compras`, `ADM Global Compras Suprimentos`, `ADM Global Compras Infraestrutura` (+ Manutenção bypass).  
**Quem opera criação/edição no projeto:** Gestor ou usuário com `is_global` (`podeGerenciar`). Global sem ser Gestor pode consultar; mensagem: criação/edição restritas ao Gestor. Escopo organização: quem passa em `usuarioPodeGerenciarAdmGlobalOrg`.

**O que faz:** lista, cria e edita usuários do projeto e/ou usuários da organização (NFP/Compras). Redefine senha e ativa/inativa.

### 4.1 Lista — abas de escopo

**Botões (quando `podeGerenciarAdmGlobal` e não `soEscopoOrganizacao`)**

1. **Usuários do projeto**
2. **Usuários da organização (NFP e Compras)** / **(Compras)** / **(NFP)** — rótulo dinâmico `rotuloAbaOrg`.

**Botão header**

1. **+ Novo usuário** ou **+ Novo usuário da organização** / **+ Novo ADM Global Compras** / **+ Novo ADM NFP** — abre formulário.
2. **Voltar** — do form para a lista.

### 4.2 Filtros da lista

**Campos (ordem)**

1. Busca (placeholder **Buscar por nome, e-mail, CPF, cargo ou setor**) — não obrigatório — filtra API.
2. Select de perfil — no projeto: **Todos os perfis** + opções `PERFIS` (Gestor, Global, ADM Produção NFP, ADM Pedidos, Técnico, Orientador, Administrativo, Consulta, Oficineiro(a)). Na organização: desabilitado; opção única com rótulo dos perfis org.
3. Status — **Todos os status** / **Ativos** / **Inativos**.

### 4.3 Ações por linha (lista)

1. **Ver/Editar** — abre formulário.
2. **Senha** — modal redefinir (só se `podeGerenciar`).
3. **Inativar** / **Ativar** — altera status.
4. Paginação: **Anterior**, números, **Próxima**.

### 4.4 Formulário — seção Acesso

**Campos (ordem visual)**

1. **Nome *** — obrigatório sim.
2. **E-mail *** — obrigatório sim — login.
3. **Perfil de acesso** — obrigatório sim (`required` no select).
   - Projeto: opções `perfisDisponiveis` (Global só se `podeGerenciarGlobais`).
   - Organização: conforme quem loga — Manutenção/Global/`is_global`: ADM Global NFP, ADM Produção NFP, ADM Global Compras Suprimentos, ADM Global Compras Infraestrutura, ADM Pedidos; ADM Compras sede: os três de Compras+Pedidos; ADM Global NFP: só os dois NFP.
4. **Vínculo obrigatório: Sede ou projeto** — só org + perfil ADM Produção NFP — obrigatório sim — opções `NFP_CAPTADORES_VINCULO` / API vínculos — liga leituras/faturamento NFP (`nfp_captador_vinculo`).
5. **Projeto do ADM Pedidos** — só org + ADM Pedidos — obrigatório sim — unidades Compras (`instituicao_id`).
6. Informativo ADM Pedidos no projeto (texto, sem input) quando perfil ADM Pedidos no escopo projeto.
7. Checkbox **Liberar módulo Compras para este usuário…** — só projeto + perfil em `PERFIS_COMPRAS_MODULO_FLAG` — não obrigatório — grava `compras_modulo_ativo` — efeito: menu/API Compras.
8. Checkbox **Liberar módulo NFP para este usuário…** — mesmo escopo/perfis — grava `nfp_modulo_ativo` — efeito: menu/API NFP (leitura no projeto).
9. Informativo vínculo NFP fixo do projeto (ADM Produção no escopo projeto).
10. **Senha da assinatura eletrônica** — só perfil Gestor — obrigatória na criação e enquanto não houver senha salva; na edição, preencher só para trocar. Usada na NF de Compras.
11. **Senha inicial *** — só criação — obrigatório sim — política de senha + checklist.
12. Checkbox **Usuário global da organização** — só se `podeGerenciarGlobais` — `is_global` — pode alternar projetos da organização.

### 4.5 Formulário — Dados pessoais

1. **CPF** — não (se preenchido, valida).
2. **Telefone** — não (se preenchido, valida).
3. **Data de nascimento** — não (`type="date"`; mostra idade se preenchida).
4. **Gênero** — select `GENEROS`.
5. **RG**
6. **Órgão emissor**
7. **Estado civil** — `ESTADOS_CIVIS`
8. **Nacionalidade** — `NACIONALIDADES`
9. **Naturalidade / Cidade**
10. **Foto do usuário** (`CampoFotoUsuario`) — botões: **Abrir webcam** / **Abrir câmera**, **Enviar arquivo** / **Câmera/galeria**, **Remover foto**, **Capturar foto**, **Cancelar câmera**.

### 4.6 Formulário — Endereço

1. **CEP** — busca endereço ao validar.
2. **Logradouro**
3. **Número**
4. **Complemento**
5. **Bairro**
6. **Cidade**
7. **UF** — select `UFS`

### 4.7 Formulário — Dados profissionais

1. **Cargo**
2. **Setor**
3. **Data de admissão**
4. **Data de desligamento**
5. **Motivo do desligamento** (textarea)
6. **Observações profissionais** (textarea)

**Botões do form**

1. **Cancelar** — volta à lista.
2. **Inativar usuário** / **Reativar usuário** — se editando e pode operar.
3. **Salvar usuário** — cria/atualiza API.

### 4.8 Modal Redefinir senha

**Campos**

1. **Nova senha *** — política de senha.

**Botões**

1. **Cancelar**
2. **Redefinir** — `PATCH /api/usuarios/{id}/senha`.

### Componentes de suporte (`UsuariosCampos.jsx`)

- Badges **Ativo/Inativo**, badge de perfil (inclui rótulos ADM Global Compras Suprimentos/Infraestrutura, Oficineiro(a), etc.).
- `CampoTexto` / `CampoSelect` / olho de senha — usados no formulário acima.

---

## 5. Organização / ONGs e Projetos

**Arquivo:** `carecore-front/src/Organizacao.jsx`  
**Rota:** `/organizacao` — `perfis={['Gestor', 'Global']}` (+ Manutenção bypass).  
**Menu:** `Sidebar` item **ONGs/Projetos**, `perfis: ['Gestor', 'Global']`, **`globalOnly: true`** (só aparece se `is_global` ou Manutenção).  
**Título:** Manutenção vê `ONGs/Projetos` (`ROTULO_MENU_ORGS_PROJETOS`); demais: **Projetos da Organização**.

**O que faz:** lista projetos da organização, permite entrar em outro projeto (troca token), editar contato/endereço do projeto ou da organização, e cadastrar novo projeto. Manutenção ainda lista ONGs disponíveis e entra nelas.

### 5.1 Seção Manutenção — ONGs disponíveis

Visível só se `usuarioEhManutencao`.

**Botões**

1. **Entrar** (por ONG) — `POST /api/organizacao/organizacoes/{id}/selecionar` e redireciona `rotaInicialPosLogin`.

### 5.2 Projetos cadastrados (cards)

**Botões por projeto**

1. **Entrar neste projeto** — seleciona projeto e troca sessão (oculto se já é o ativo; badge **Projeto ativo**).
2. **Editar projeto** — abre formulário de contato do projeto.
3. **Editar organização** — carrega cadastro da org vinculada ao projeto.

### 5.3 FormularioContato (criar projeto / editar projeto / editar organização)

Ordem visual dos campos (`FormularioContato`):

1. **Telefone *** (obrigatório no projeto; opcional na organização) — DDD+número.
2. **E-mail** — não.
3. **E-mails adicionais** — não — separados por vírgula — notificações boleto Asaas.
4. **E-mail administrativo (Compras)** — só quando `mostrarEmailAdmCompras` (criar/editar **projeto**) — não — remetente pedidos orçamento (Graph); **não** é login.
5. **CEP** — busca endereço.
6. **Logradouro**
7. **Número** / **Complemento**
8. **Cidade** / **UF**
9. **Bairro**

**Botões do painel de edição**

1. **Salvar alterações**
2. **Cancelar**

### 5.4 Adicionar projeto

**Campos adicionais além do FormularioContato**

1. **Nome do projeto *** — obrigatório sim.
2. **CNPJ do projeto** — não (valida se preenchido).

**Botões**

1. **Cadastrar projeto** — `POST /api/organizacao/projetos`.

---

## 6. Gestão Global (Visão Gerencial)

**Arquivo:** `carecore-front/src/GestaoGlobal.jsx` (+ `components/relatorios/RelatoriosPersonalizacao.jsx`)  
**Rota:** `/gestao-global` — `perfis={['Gestor', 'Global']}` (+ Manutenção).  
**Menu:** **Visão Gerencial**, `globalOnly: true`.

**O que faz:** painel gerencial consolidado da organização (KPIs, comparativos, saúde, relatórios, personalização de identidade de relatórios da sede, troca de projeto).

### Navegação interna (abas/botões)

1. **Visão Geral**
2. **Comparativos**
3. **Saúde Operacional**
4. **Relatórios Consolidados**
5. **Personalização**
6. **Projetos**

**Header**

1. **Atualizar** — recarrega resumo `GET /api/organizacao/gestao-global/resumo`.

### Filtro de período (todas as abas exceto Personalização)

1. **Início** (`type="date"`) — filtra saídas qualificadas.
2. **Fim** (`type="date"`).
3. Botão **Todo histórico** — limpa datas.

### Aba Visão Geral / Comparativos / Saúde / Relatórios

Somente leitura de indicadores (conviventes, ocupação, SISA, ocorrências, saídas qualificadas, etc.). Sem formulário de cadastro.

### Aba Projetos

**Botões**

1. **Entrar no projeto** / **Em operação** / **Entrando...** — mesma seleção de projeto da Organização.

### Aba Personalização (`RelatoriosPersonalizacao`)

Títulos na Gestão Global: **Logotipo da organização**, **Dados da AEB Sede nos relatórios**.

**Campos / ações**

1. **Enviar logotipo** (file PNG/JPEG/WebP).
2. **Remover logotipo** (se houver).
3. **Nome exibido**
4. **Rodapé linha 1**
5. **Rodapé linha 2**
6. **Telefone**
7. **E-mail**
8. **Site**

**Botões**

1. **Salvar identidade**
2. **Pré-visualizar em relatório**

Ligação: identidade usada em relatórios NFP e gerenciais da **organização** (não substitui identidade do projeto em Relatórios).

---

## 7. Configuração operacional

**Arquivo:** `carecore-front/src/RelatoriosConfigOperacional.jsx`  
**Rota:** `/relatorios/config-operacional` — `perfis={['Gestor', 'Técnico', 'Global', 'Manutenção']}`.  
**Entrada na UI:** card/link em `Relatorios.jsx` (“Configuração operacional”), não é item raiz do Sidebar.  
**Salvar:** `usuarioPodeSalvarConfigOperacionalProjeto` → **Gestor** ou **Manutenção** (Técnico/Global só visualizam; aviso na tela).

**O que faz:** configura refeições, portaria/interações da rotina, toggles de módulos do projeto e textos de termos (PIA/LGPD/bagageiro). Persistido em `/api/organizacao/config-operacional`.

### Abas

**Refeições | Portaria e Rotina | Módulos | Documentos**

### Aba Refeições

1. Toggle **Refeições na rotina diária** — liga/desliga refeições como interações.
2. Por refeição: **Nome**, **Início**, **Fim**, checkbox **Ativo**, botão **Remover**.
3. Botão **Adicionar refeição**.

### Aba Portaria e Rotina

**Horários**

1. **Saída padrão até**
2. **Entrada padrão até**
3. **Entrada após pernoite fora**
4. **Movimento após pernoite dentro**
5. **Mínimo de caracteres na justificativa** (number 10–500)

**Interações**

1. **Nome exibido**
2. **Identificador interno**
3. **Comportamento** — Registro simples / Retirada e entrega / Bagageiro / Com observação obrigatória
4. **Ativo**
5. Se par: **Registro de retirada**, **Registro de entrega**
6. Botões **Adicionar interação**, **Remover**

### Aba Módulos (toggles exibidos no JSX)

1. **TB (indicador legado)**
2. **Convênio / SISA**
3. **Programa Operação Trabalho (POT)**
4. **Discussões hospitalares**
5. **Suspensões provisórias**
6. **Encaminhamentos e transferências**
7. **Acompanhamento tuberculose**
8. **Histórico legado**

Efeito: controla visibilidade no menu/fluxos (`moduloAtivo` / acompanhamentos no `Sidebar`).

### Aba Documentos

1. Toggle **Termo de compromisso (PIA)** + **Título**, **Texto**
2. Toggle **Termo LGPD (PIA)** + **Título**, **Subtítulo**, **Texto**
3. Toggle **Termo do bagageiro** + **Título**, itens numerados (**Adicionar item** / **×**), **Compromisso**, **Retirada — título/subtítulo/texto**, **Rótulo assinatura funcionário**

**Botões gerais**

1. **← Voltar aos relatórios** → `/relatorios`
2. **Salvar configuração**
3. **Restaurar padrão**

---

## 8. Suporte

**Arquivo:** `carecore-front/src/Suporte.jsx`  
**Rota:** `/suporte` — `ProtectedRoute` sem lista de perfis (qualquer autenticado que chegue à rota).  
**Menu:** item **Suporte** no grupo Menu (visível nos menus filtrados por perfil; Oficineiro/ADM* só veem se o item passar no filtro — na prática Oficineiro só Atividades, etc.).

**O que faz:** abre chamado pelo “mapa do sistema” e acompanha tickets; gestores/manutenção/global podem ver **Todos** e alterar status.

### Novo chamado — campos

1. **Módulo** — obrigatório na prática (validação) — opções do `MAPA_SISTEMA` (Acesso e Segurança, Cadastros e Prontuário, Rotina Diária, Comunicação, Gestão e Relatórios, Outro).
2. **Tela** — depende do módulo. No **CRIAR & TOCAR**, a lista não inclui **Convênio / SISA**.
3. **Problema** — depende da tela.
4. **Assunto** — obrigatório (trim); max 160 — placeholder “Resumo curto do problema”.
5. **Prioridade** — baixa / normal / média / alta / crítica (default normal).
6. **Relato** — obrigatório (mín. 10 caracteres).

**Botões**

1. **Abrir chamado**
2. **Atualizar chamados** (header)

### Acompanhamento

1. Select escopo (**Meus** / **Todos**) — se `isGestor` (Gestor, Global, Manutenção ou `is_master`/`is_global`/`is_manutencao`).
2. **Buscar ticket** (Enter dispara busca).
3. Clique no card do chamado — abre detalhe.
4. Select de status do ticket (gestor): Aberto, Em análise, Aguardando usuário, Em desenvolvimento, Resolvido, Cancelado.
5. Textarea resposta + **Enviar resposta**.

---

## 9. Cobranças

**Arquivo:** `carecore-front/src/Cobrancas.jsx`  
**Rota:** `/cobrancas` — **somente Manutenção** (`AppRouter` + menu Sidebar `perfis: ['Manutenção']`).  
**O que faz:** resumo do ciclo de cobrança por projeto, liga/desliga cobrança por projeto, emite boleto manual Asaas e acompanha faturas.

### Cobrança do Ciclo

**Botões**

1. **Atualizar**
2. Por projeto (Manutenção): **Ligada** / **Desligada** — alterna `cobranca_ativa`.
3. Link/botão **Gerar 2ª via / pagar** — abre URL Asaas se existir.

### Boleto manual (por CNPJ) — só Manutenção

**Campos**

1. Seleção visual de projeto cobrável (botões-card).
2. **CNPJ do boleto** (select organização ou projeto).
3. **Valor (R$)** — number.
4. **Vencimento** — date (mín. hoje).
5. **Descrição (opcional)**
6. Checkbox **Também fechar o ciclo de cobrança com este valor.**

**Botões**

1. **Emitir boleto no Asaas**
2. **Abrir boleto / 2ª via** (alerta se ciclo já tem fatura)

(Há demais seções de faturas/histórico mais abaixo no mesmo arquivo com botões de atualizar/abrir links — operação Manutenção.)

---

## 10. Operação Financeira (admin cobranças)

**Arquivo:** `carecore-front/src/CobrancasAdmin.jsx`  
**Rota:** `/admin/cobrancas` — Manutenção.  
**Menu:** **Operação Financeira**.

**O que faz:** painel cross-organização de status financeiro, alertas, bloqueios e liberações temporárias.

### Filtros / KPIs

KPIs somente leitura: Organizações, Em dia, Pendentes, Alertas, Bloqueadas, Liberadas.

**Campos**

1. Select filtro: **Todos os status**, Em dia, Pendente, Perto do vencimento, Em alerta, Bloqueada, Liberada temporariamente.

**Botões**

1. **Atualizar**
2. Por organização: **Liberar 7 dias**, **Liberar 15 dias** — `prompt` de motivo.
3. **Revogar** — se houver liberação ativa — `prompt` de motivo.

---

## 11. Sidebar — menu, modais de conta

**Arquivo:** `carecore-front/src/Sidebar.jsx`  
**Escopo:** presente em todas as telas autenticadas.

### Grupos e itens (definição estática; filtrados por perfil/flag/feature)

#### Grupo Menu

| Item | Path | Perfis / condição |
| --- | --- | --- |
| Dashboard | `/dashboard` | geral (exceto menus restritos Oficineiro/ADM*) |
| Conviventes (+ filhos config) | `/conviventes` | Gestor, Técnico, Orientador, Administrativo, Global; no **CEDESP** e no **CRIAR & TOCAR** o menu aparece como **Alunos**; no **CRIAR & TOCAR** o submenu **Acompanhamentos** fica oculto e **Cadastro** permanece |
| Acomodações | `/quartos` | mesmos; oculto se módulo/acomodações off, projeto Casa Porto, **CDI - CENTRO DIA IDOSOS** ou **CRIAR & TOCAR**; no **CEDESP** o menu aparece como **Salas** (camas/leitos = Mesas) |
| Mapa de turmas | `/turmas` | só no **CRIAR & TOCAR**; mesmos perfis de Acomodações |
| Comunicação → Ocorrências / Avisos | `/ocorrencias`, `/avisos` | Gestor…Administrativo; Global tem Avisos separado `globalOnly` |
| Rotina Diária (+ filhos) | `/rotina`… | Gestor…Global; Ajustes de Totais só Gestor; lavanderia/pertences dependem módulo; no **CEDESP**, no **CDI - CENTRO DIA IDOSOS** e no **CRIAR & TOCAR** só Registro, Histórico, Dashboard e Ajustes; no **CRIAR & TOCAR** a rotina registra só o **Lanche** |
| Atividades (+ filhos) | `/atividades`… | inclui Oficineiro(a); visível no **CDI - CENTRO DIA IDOSOS** e no **CRIAR & TOCAR**; no **CRIAR & TOCAR** o submenu **Conferência SISA** fica oculto e as telas desse projeto não mostram referências ao SISA |
| Convênio / SISA | `/convenio-sisa` | Gestor, Técnico, Administrativo; módulo `sisa` |
| Relatórios (+ Cadastros novos, Presença e ausência) | `/relatorios`… | geral operacional |
| Histórico Legado (+ filhos) | `/historico-legado`… | feature `historicoLegado` ativa |
| Compras (projeto) | `/compras` + abas | `feature: compras` + `compras_modulo_ativo` / ADM Pedidos; filhos: Pedidos e cotações, Pedidos concluídos, Catálogo, Categorias, Fornecedores |
| NFP – Créditos (projeto) | `/nfp/leitura-cupons` | `escopoNfp: projeto` + `nfp_modulo_ativo` (ou ADM NFP/Manutenção/Global conforme RBAC) |
| Usuários | `/usuarios` | Gestor, Global, ADM Global NFP, ADM Compras sede |
| Suporte | `/suporte` | geral no grupo Menu |

#### Grupo Gestão Global

| Item | Path | Condição |
| --- | --- | --- |
| Compras (sede) | `/compras` + filhos incl. Aguardando assinatura, NFs a pagar, Concluídos Infraestrutura, Usuários ADM Global Compras | Global / ADM Compras sede / Manutenção; filas NF/concluídos só Infraestrutura |
| NFP – Créditos (sede) | `/nfp` + Dashboard, Cadastro (Agentes/Doadores/CNPJs), Leitura, Envio SEFAZ, Conferência, Usuários ADM NFP, Metas, Relatórios | Global, ADM Global NFP, ADM Produção (menu pai), Manutenção; filhos SEFAZ/conferência/usuários NFP com perfis extras |
| Visão Gerencial | `/gestao-global` | Gestor+Global **e** `globalOnly` |
| ONGs/Projetos | `/organizacao` | idem |
| Cobranças | `/cobrancas` | Manutenção |
| Operação Financeira | `/admin/cobrancas` | Manutenção |

### Rodapé (todos os usuários com Sidebar)

**Botões / links**

1. **Alterar senha** — abre modal.
2. **Acesso biométrico** — abre `PasskeysModal`.
3. Link direitos reservados (título de `direitosReservados`).
4. **Sair** — limpa sessão e vai `/`.

### Modal Alterar minha senha (`Sidebar.jsx`)

**Campos**

1. **Senha atual** — obrigatório na validação.
2. **Nova senha** — política.
3. **Confirmar nova senha** — deve conferir.

**Botões:** **Cancelar**, **Alterar senha** (`PATCH /api/usuarios/me/senha/alterar`).

### Modal Acesso biométrico (`components/PasskeysModal.jsx`)

**Botões**

1. **Fechar**
2. **Ativar neste aparelho**
3. Remover (ícone lixeira) por aparelho autorizado.

Sem campos de texto de formulário além da lista de aparelhos.

---

## 12. Perfis — referência de constantes e efeitos

**Fonte lista projeto:** `utils/usuariosConstantes.js` → `PERFIS`:

1. Gestor  
2. Global  
3. ADM Produção NFP  
4. ADM Pedidos  
5. Técnico  
6. Orientador  
7. Administrativo  
8. Consulta  
9. Oficineiro(a)

**Perfis só organização (não estão em `PERFIS` do projeto):** ADM Global NFP, ADM Global Compras Suprimentos, ADM Global Compras Infraestrutura (e legado `ADM Global Compras` em RBAC).

**Manutenção:** não aparece no select de criação de usuário comum; sessão especial (`is_manutencao` / perfil Manutenção).

### Onde o checkbox das flags aparece

Somente em `Usuarios.jsx`, escopo **Usuários do projeto**, quando o perfil selecionado é **Gestor**, **Técnico** ou **Administrativo**:

- texto Compras: “Liberar módulo Compras para este usuário (acumula com os demais módulos do perfil)…” (+ nota específica Gestor vs Técnico/Administrativo).
- texto NFP: “Liberar módulo NFP para este usuário… Entra desmarcado. O perfil ADM Produção NFP continua sendo o usuário só de NFP deste projeto.”

### Efeito operacional resumido

| Flag / perfil | Menu Compras projeto | Menu NFP projeto | Módulos operacionais (Dashboard, rotina…) |
| --- | --- | --- | --- |
| Flag Compras on (Gestor/Técnico/Administrativo) | sim | — | sim |
| Flag NFP on | — | sim (leitura) | sim |
| ADM Pedidos | sim (só Compras) | não | não (`usuarioPodeAcessarModuloOperacional` false) |
| ADM Compras sede | Compras sede | não | não |
| ADM Produção NFP | não | leitura cupons | não |
| ADM Global NFP | não | NFP completo + usuários | não |
| Global puro | conforme flags/menus global | NFP gestão leitura | Dashboard sim; edição operacional limitada (`usuarioEhGlobalPuro`) |

---

## 13. Arquivos citados por bloco

| Bloco | Arquivo(s) |
| --- | --- |
| Rotas | `routes/AppRouter.jsx`, `routes/ProtectedRoute.jsx` |
| RBAC / flags / rota pós-login | `utils/rbacUtils.js` |
| Constantes usuários / flags default | `utils/usuariosConstantes.js` |
| Login | `Login.jsx`, `components/CampoSenha.jsx` |
| Cadastro onboarding | `Cadastro.jsx` |
| Dashboard | `Dashboard.jsx` |
| Usuários | `Usuarios.jsx`, `components/UsuariosCampos.jsx` |
| Organização | `Organizacao.jsx` |
| Gestão Global | `GestaoGlobal.jsx`, `components/relatorios/RelatoriosPersonalizacao.jsx` |
| Config operacional | `RelatoriosConfigOperacional.jsx` (entrada em `Relatorios.jsx`) |
| Suporte | `Suporte.jsx` |
| Cobranças | `Cobrancas.jsx`, `CobrancasAdmin.jsx` |
| Menu / senha / biometria | `Sidebar.jsx`, `components/PasskeysModal.jsx` |

---

*Fim do inventário 01 — acesso e equipe.*
