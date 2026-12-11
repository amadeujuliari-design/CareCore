# CareCore+ API — pacote Lightsail (São Paulo)

Playbook completo: **`docs/migracao-fly.md`**.

No Cursor, chamar: **migração fly**.

## Conteúdo

| Arquivo | Uso |
| --- | --- |
| `docker-compose.yml` | Serviço `api` (Dockerfile da raiz) + `caddy` |
| `Caddyfile` | HTTPS Let’s Encrypt para o hostname da API |
| `env.example` | Modelo de variáveis (copiar para `.env` na VM) |
| `setup-host.sh` | Instala Docker/Compose e UFW básico no Ubuntu |
| `deploy.sh` | Build + up na VM |

## Layout na VM (sugerido)

```text
/opt/carecore/                 # clone do repositório
/opt/carecore/deploy/lightsail/.env
```

Rodar compose a partir de `deploy/lightsail` com contexto `../..` (já configurado no compose).
