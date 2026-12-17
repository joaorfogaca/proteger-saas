# proteger-saas

Skill do Claude Code que confere e corrige a segurança de SaaS, site, app e automação: furos exploráveis, auditoria de 40 itens (com LGPD e direitos do consumidor) e auditoria profunda com agentes.

As auditorias de mudança, profunda e de seis fases rodam sobre o motor da skill [security-audit](https://github.com/cloudflare/security-audit-skill), da **Cloudflare**, que vem junto e sem alteração na pasta `cloudflare/`. Veja os [Créditos](#créditos).

## Instalar

Precisa de git, Python 3 e Node.js.

Baixe este repositório (botão **Code**) e deixe a pasta em `~/.claude/skills/proteger-saas`. Com git:

```powershell
git clone <endereço deste repositório> "$HOME\.claude\skills\proteger-saas"
```

Depois copie o agente (só lê, não escreve) para a pasta de agentes do Claude Code:

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\agents"; Copy-Item "$HOME\.claude\skills\proteger-saas\agentes\seguranca-revisor.md" "$HOME\.claude\agents\"
```

## Usar

Na caixa de mensagem do Claude Code, trocando `<pasta>` pelo projeto:

| Comando | O que faz |
|---|---|
| `/proteger-saas no <pasta>` | Procura furos |
| `/proteger-saas tudo no <pasta>` | Furos, 40 itens e LGPD |
| `/proteger-saas tudo com agentes no <pasta>` | O completo, mais agentes lendo todo o código |
| `/proteger-saas mudança no <pasta>` | Revisa só o que mudou |

## Créditos

- **Cloudflare, Inc.** A pasta `cloudflare/` é a skill [security-audit](https://github.com/cloudflare/security-audit-skill), copiada sem alteração, sob licença MIT (Copyright (c) 2025-2026 Cloudflare, Inc.). Dela vêm o motor das auditorias Mudança, Profunda e Seis fases e várias ideias do passo a passo: comparar rotas irmãs, testar o caminho de erro, tentar derrubar o próprio achado e as três perguntas da gravidade. O texto da licença está em `cloudflare/LICENSE`; mais detalhes em [NOTICE.md](NOTICE.md).
- O que não é da Cloudflare (varredura, referências em português, LGPD, Supabase, n8n, agente de IA, auditoria de 40 itens) fica em `references/`, `scripts/` e `agentes/`. De onde veio cada regra: `references/fontes.md`.
- Este repositório não tem ligação oficial com a Cloudflare.
