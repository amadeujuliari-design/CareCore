# Migração Fly → AWS Lightsail (São Paulo)

**Como chamar este assunto no Cursor (jan/2027):** diga exatamente

> **migração fly**

ou: *continuar migração fly / executar migração fly Lightsail*.

O agente deve ler **este arquivo** e a pasta `deploy/lightsail/` antes de qualquer ação.

---

## Por que existe este plano

- A Fly.io fecha a região **GRU (São Paulo)** em 2027 e move apps para **SJC (San Jose, EUA)**.
- A API `carecoreplus-api` roda em GRU; o Postgres fica no **Supabase (Brasil)**.
- API em SJC + banco no BR = latência ruim (já validado na operação).
- Decisão: migrar a API para **AWS Lightsail VM em `sa-east-1` (São Paulo)**, plano **~4 GB** (~US$ 24/mês, faixa do custo atual da Fly em GRU).

### Prazos Fly (referência do e-mail oficial)

| Marco | Data |
| --- | --- |
| Managed Postgres Fly | 15/01/2027 (não se aplica — banco é Supabase) |
| Demais workloads (nossa API) começam a migrar | **01/02/2027** |
| Conclusão máxima | fim de **março/2027** |

**Janela combinada:** testes a partir de **15/01/2027**, corte de produção **ainda em janeiro** (ideal até ~25–28/01), com Fly ligada como rollback.

---

## Arquitetura alvo

```
[Usuários BR]
    → Vercel (carecore-front)  app.carecoreplus.com.br
    → Lightsail SP (API Docker + Caddy HTTPS)
    → Supabase Postgres / Storage (inalterado)
```

| Hoje | Depois |
| --- | --- |
| `https://carecoreplus-api.fly.dev` | Preferir `https://api.carecoreplus.com.br` (já previsto em `.env.production.example`) |
| Fly Machine `shared-cpu-2x` / 2 GB / GRU | Lightsail Linux **4 GB** / `sa-east-1` |
| Secrets no Fly | Arquivo `.env` na VM (fora do Git) + permissões 600 |
| `fly deploy` | `deploy/lightsail/deploy.sh` (build/push ou build na VM) |

Front (Vercel) e site institucional **não mudam** de provedor neste plano.

---

## O que já está preparado no repositório

| Artefato | Função |
| --- | --- |
| `docs/migracao-fly.md` | Este playbook |
| `deploy/lightsail/docker-compose.yml` | API (Dockerfile da raiz) + Caddy |
| `deploy/lightsail/Caddyfile` | HTTPS automático Let’s Encrypt |
| `deploy/lightsail/env.example` | Lista de variáveis (sem segredos) |
| `deploy/lightsail/setup-host.sh` | Bootstrap Ubuntu: Docker, compose, firewall |
| `deploy/lightsail/deploy.sh` | Rebuild/restart na VM |
| `deploy/lightsail/README.md` | Atalhos operacionais |

**Não** estão neste pacote (só na execução em janeiro): conta AWS, instância criada, secrets reais, troca de DNS, corte de produção.

---

## Ações humanas obrigatórias (não dá para o agente sozinho)

1. Conta AWS com pagamento ativo + região São Paulo habilitada.
2. Acesso ao agente: AWS CLI configurada **ou** console + SSH, e MFA se houver.
3. Acesso ao DNS do domínio CareCore+ (criar/alterar registro da API).
4. Autorizar janela de corte (“pode apontar produção”).
5. Validação humana final (login no app, uma tela crítica por projeto).

---

## Spec Lightsail recomendada

Base: [Lightsail pricing](https://aws.amazon.com/lightsail/pricing/) e [get started](https://docs.aws.amazon.com/lightsail/latest/userguide/get-started-with-amazon-lightsail.html).

| Item | Valor sugerido | Confirmar no console em jan/2027 |
| --- | --- | --- |
| Região | `sa-east-1` (São Paulo) | AZ `sa-east-1a` (ou a disponível) |
| Blueprint | Ubuntu 24.04 LTS (ou 22.04) | imagem “OS only” |
| Bundle | **4 GB RAM** / 2 vCPU / ~80 GB SSD (~US$ 24/mês) | ID tipicamente `large_3_0` ou `general-4gb` — **validar** com `get-bundles` |
| Transfer | SP tem **metade** do allowance listado no site global (~2 TB no plano 4 GB) | [Pricing](https://aws.amazon.com/lightsail/pricing/) |
| Rede | IP estático Lightsail + firewall | Abrir **22** (SSH restrito), **80**, **443** (TCP; UDP 443 opcional p/ HTTP/3) |
| Snapshot | Automático diário | [Automatic snapshots](https://docs.aws.amazon.com/lightsail/latest/userguide/amazon-lightsail-configuring-automatic-snapshots.html) |

Firewall Lightsail (console):

- SSH `22` — só IPs da operação (não `0.0.0.0/0` se possível)
- HTTP `80` — `0.0.0.0/0` (Let’s Encrypt + redirect)
- HTTPS `443` — `0.0.0.0/0`

**Importante:** só o Caddy publica 80/443. A API fica em `expose: 8080` na rede Docker (não abrir 8080 no firewall). Não usar `docker compose down -v` sem backup do volume `caddy_data` (certificados).

---

## Variáveis de ambiente a copiar da Fly

Obter **sem colar no chat** (na máquina do operador):

```bash
fly ssh console -a carecoreplus-api -C "printenv"
```

Espelhar em `/opt/carecore/deploy/lightsail/.env` na VM (ver `env.example`).

Mínimo crítico (lista — valores só na VM):

- `DATABASE_URL` / pooler Supabase
- `SECRET_KEY` (ou equivalente JWT)
- `CREDENCIAIS_CONVIVENTE_KEY` (se em uso)
- Demais secrets já setados na Fly (Sentry, storage, e-mail, etc.)
- `APP_ENV=production`
- `CARECORE_AUTO_CREATE_TABLES=false`
- `CARECORE_CORS_ORIGINS` — mesmos domínios do `fly.toml` + qualquer preview necessário
- Pool SQLAlchemy — manter os mesmos defaults já usados em produção (`SQLALCHEMY_*` do `fly.toml`)

Após o corte, se o front usar `VITE_API_BASE_URL` fixo no build Vercel, atualizar para o novo host HTTPS e **redeploy** do front.

Fallback atual no código: `carecore-front/src/config/apiBase.js` usa `https://carecoreplus-api.fly.dev` se não houver env — **obrigatório** alinhar Vercel/`apiBase` no go-live.

---

## Fases de execução (janeiro)

### Fase 0 — Pré-voo (pode ser antes de 15/01)

- [ ] Confirmar conta AWS + billing
- [ ] Reservar nome da instância (ex. `carecoreplus-api-sp`)
- [ ] Decidir FQDN definitivo (`api.carecoreplus.com.br` recomendado)
- [ ] Revisar este doc + `deploy/lightsail/*` (IDs de bundle podem mudar)

### Fase 1 — Subir paralelo (sem cortar tráfego)

- [ ] Criar instância Lightsail 4 GB em `sa-east-1`
- [ ] Anexar **IP estático**
- [ ] SSH + rodar `setup-host.sh`
- [ ] Copiar `deploy/lightsail` + código (git clone ou rsync) para `/opt/carecore`
- [ ] Preencher `.env` a partir da Fly (sem expor no chat)
- [ ] `docker compose up -d` / `deploy.sh`
- [ ] Testar: `curl -fsS https://<ip-ou-host-temporario>/api/health` (ou HTTP interno `:8080`)
- [ ] Ativar snapshots automáticos

### Fase 2 — DNS de teste (opcional)

- [ ] Registro A de staging (ex. `api-staging.carecoreplus.com.br` → IP Lightsail)
- [ ] Caddy emite certificado; validar health e login contra staging
- [ ] Comparar latência login/listagens vs Fly GRU

### Fase 3 — Corte (ainda em janeiro)

- [ ] Congelar deploys Fly por algumas horas
- [ ] Apontar DNS de produção da API para o IP Lightsail (TTL baixo antes)
- [ ] Atualizar CORS / `VITE_API_BASE_URL` / `apiBase.js` se necessário + deploy Vercel
- [ ] Smoke: health, login gestor, 1 prontuário, 1 rota autenticada
- [ ] Manter Fly **ligada** 3–7 dias (rollback = reverter DNS)

### Fase 4 — Encerrar Fly

- [ ] Confirmar estabilidade
- [ ] `fly scale count 0` ou destroy app (só após ok explícito)
- [ ] Atualizar `docs/operacao-producao.md`, `checklist-entrega.md`, regra `carecore-deploy.mdc` (trocar `fly deploy` pelo fluxo Lightsail)
- [ ] Remover referências default a `*.fly.dev` no front

---

## Rollback rápido

1. DNS da API de volta para o destino Fly (ou CNAME/A anterior).
2. Confirmar `https://carecoreplus-api.fly.dev/api/health`.
3. Se o front já apontava para o host novo, reverter `VITE_API_BASE_URL` e redeploy Vercel **ou** manter dual CORS até estabilizar.

Não apagar a VM Lightsail no primeiro rollback — só tirar do DNS.

---

## Comandos úteis (rascunho AWS CLI)

Validar IDs reais no dia (bundles mudam):

```bash
aws lightsail get-bundles --region sa-east-1 --query "bundles[?ramSizeInGb==\`4\` && supportedPlatforms[0]==\`LINUX_UNIX\`].[bundleId,name,price,ramSizeInGb,cpuCount]" --output table

aws lightsail get-blueprints --region sa-east-1 --query "blueprints[?contains(blueprintId, 'ubuntu')].[blueprintId,name]" --output table
```

Criar instância (exemplo — **ajustar** blueprint/bundle/AZ):

```bash
aws lightsail create-instances \
  --region sa-east-1 \
  --availability-zone sa-east-1a \
  --blueprint-id ubuntu_24_04 \
  --bundle-id large_3_0 \
  --instance-name carecoreplus-api-sp \
  --key-pair-name SEU_KEYPAIR
```

IP estático + attach: ver docs [Lightsail static IP](https://docs.aws.amazon.com/lightsail/latest/userguide/lightsail-create-static-ip.html).

---

## Riscos e mitigações

| Risco | Mitigação |
| --- | --- |
| Bundle/ID mudou no console | Sempre `get-bundles` no dia |
| Certificado Let’s Encrypt falha | DNS já no IP; portas 80/443 abertas; hostname no `Caddyfile` |
| Esquecer secret da Fly | Checklist `printenv` vs `.env` lado a lado (local operador) |
| Front ainda no `fly.dev` | Atualizar Vercel + `apiBase.js` no mesmo corte |
| Disco/IO na VM | Monitorar; snapshot automático; upgrade de disco Lightsail se preciso |

---

## Referências

- Fly changelog (GRU → SJC, prazos): https://fly.io/changelog/2027-region-consolidation/
- Fly FAQ consolidação: https://fly.io/docs/reference/region-consolidation/ (se o path mudar, buscar “2027 Region Consolidation”)
- Lightsail overview: https://docs.aws.amazon.com/lightsail/latest/userguide/get-started-with-amazon-lightsail.html  
- Lightsail pricing (SP = metade do transfer): https://aws.amazon.com/lightsail/pricing/  
- Lightsail firewall: https://docs.aws.amazon.com/lightsail/latest/userguide/understanding-firewall-and-port-mappings-in-amazon-lightsail.html  
- Automatic snapshots: https://docs.aws.amazon.com/lightsail/latest/userguide/amazon-lightsail-configuring-automatic-snapshots.html  
- CareCore deploy atual: `docs/operacao-producao.md`, `docs/checklist-entrega.md`, `fly.toml`, `Dockerfile`
- Pacote VM: `deploy/lightsail/` + regra Cursor `.cursor/rules/carecore-migracao-fly.mdc`

---

## Histórico de decisão

| Data (SP) | Decisão |
| --- | --- |
| 2026-12-11 | Plano documentado: Lightsail VM 4 GB SP; testes ~15/01/2027; corte ainda em janeiro; chamar no chat por **migração fly**. |
