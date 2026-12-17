# De onde vieram as regras

Base: 5 reels salvos em dez/2026 e um print com 40 itens (comentário de @dudumontenegro_), conferidos em 15/12/2026 com a documentação oficial e a lei. Onde o vídeo e a fonte oficial discordam, vale a fonte.

## Reels

| Arquivo | Perfil | Assunto | Onde está |
|---|---|---|---|
| `VID_20261214_152456_726` | @ayressec | Força bruta: troca de IP, pedidos simultâneos, código de 6 dígitos | `contas.md` 1 e 2 |
| `VID_20261214_153527_663` | @marcoscoladello.dev | 14 ataques de curioso (só cita, não ensina o conserto) | `app-web.md` |
| `VID_20261215_024503_620` | @ayressec | Esqueci a senha: token, hash, validade, sessões | `contas.md` 3 |
| `VID_20261215_150038_205` | @ayressec | Sequestro de conta: link fixo, juntar contas, `sub` | `contas.md` 3 e 4 |
| `VID_20261215_150531_675` | @eugustavosextaro | Front-end: variáveis, source maps, storage, cookies | `app-web.md`, Front-end |

## O que foi corrigido

| O vídeo diz | O certo |
|---|---|
| Pôr as variáveis `NEXT_PUBLIC` na Vercel protege | O prefixo manda pro navegador de qualquer jeito. O que protege é não usar prefixo em segredo |
| Guardar o token de redefinição "criptografado" (reel de sequestro) | Guardar o **hash**. O reel de esqueci a senha diz certo |
| Nenhum token em `localStorage` | Vale como meta, mas o `supabase-js` em app só de navegador guarda lá por padrão |
| `sessionStorage` precisa ser limpo ao fechar a aba | O navegador já limpa. O risco é XSS com a aba aberta |
| CORS e CSP como proteção básica, sem explicar | CORS não protege a API; CSP reduz o estrago de XSS |
| Limite de tentativas pela conta | Certo, mas sem cuidado vira jeito de trancar a vítima pra fora |

### No print dos 40 itens

O print traz só os nomes, então não há conselho errado nele. O que precisou de ajuste:

| Item | Ajuste |
|---|---|
| 11, 16, 21 | A lei exige informar e deixar ler antes, não um documento com esse nome. Cookies: é guia da ANPD, não lei |
| 12 e 15 | Consentimento é só uma das bases. Pedir pra tudo atrapalha |
| 18 | Nem tudo pode ser apagado na hora |
| 25 | Os 7 dias são direito; a "política" não pode tirar |
| 30 | Ainda não há lei geral de IA. Vale o art. 20 da LGPD e, pra médico, a regra do CFM |
| 21 a 28 | Só valem se houver consumidor. Sistema interno fica fora |
| Faltam | Preço, cupom e pagamento falsos, segredo exposto, upload, agente de IA, público menor de idade |

## Motor da Cloudflare

A pasta `cloudflare/` é a skill [security-audit](https://github.com/cloudflare/security-audit-skill), copiada sem alteração em 15/12/2026. Os 82 arquivos batem com o repositório oficial no commit `8304034`. Licença MIT, Copyright (c) 2025-2026 Cloudflare, Inc.; o `LICENSE` fica dentro da pasta.

Vieram dela pro `SKILL.md`: comparar rotas irmãs, testar o caminho de erro, tentar derrubar o próprio achado, procurar a mesma causa em outros lugares, as três perguntas da gravidade e os modos Mudança e Profunda. O que ela não tem (Supabase, n8n, WhatsApp, LGPD, consumidor) continua vindo das referências em português; `contexto-supabase-n8n.md` leva um resumo disso pros agentes dela.

## Documentação

- OWASP: [Forgot Password](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html) · [Authentication](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html) · [MFA](https://cheatsheetseries.owasp.org/cheatsheets/Multifactor_Authentication_Cheat_Sheet.html) · [IDOR](https://cheatsheetseries.owasp.org/cheatsheets/Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.html) · [Mass Assignment](https://cheatsheetseries.owasp.org/cheatsheets/Mass_Assignment_Cheat_Sheet.html) · [File Upload](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) · [HTML5](https://cheatsheetseries.owasp.org/cheatsheets/HTML5_Security_Cheat_Sheet.html) · [Prompt Injection](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)
- Supabase: [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security) · [Chaves](https://supabase.com/docs/guides/api/api-keys) · [Limites do Auth](https://supabase.com/docs/guides/auth/rate-limits) · [Sessões](https://supabase.com/docs/guides/auth/sessions) · [Identidades](https://supabase.com/docs/guides/auth/identities) · [Redirect URLs](https://supabase.com/docs/guides/auth/redirect-urls)
- n8n: [Checklist de produção](https://docs.n8n.io/deploy/host-n8n/configure-n8n/security/security-checklist) · [Auditoria](https://docs.n8n.io/deploy/host-n8n/configure-n8n/security/run-security-audits)
- Front: [Variáveis no Next](https://nextjs.org/docs/app/guides/environment-variables) · [Variáveis no Expo](https://docs.expo.dev/guides/environment-variables/) · [Google OpenID](https://developers.google.com/identity/openid-connect/openid-connect) · [Webhooks da Stripe](https://docs.stripe.com/webhooks)
- Produção: [Senhas](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) · [CSRF](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html) · [Logs](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) · [Dependências](https://cheatsheetseries.owasp.org/cheatsheets/Vulnerable_Dependency_Management_Cheat_Sheet.html) · [Backup do Supabase](https://supabase.com/docs/guides/platform/backups) · [Licença do n8n](https://docs.n8n.io/n8n-community-license/community-license/license-faq)

## Lei

Artigos citados na skill, lidos em 15/12/2026:
- [LGPD, Lei 13.709/2018](https://normas.leg.br/api/public/binario/8ea729ac-a1ea-43ca-af58-5422a6b0d459/texto) · [CDC, Lei 8.078/1990](https://legis.senado.leg.br/norma/549954/publicacao/34619932) · [Decreto 7.962/2013, comércio eletrônico](https://goias.gov.br/procon/decreto-no-7-962-de-15-de-marco-de-2013-dispoe-sobre-a-contratacao-no-comercio-eletronico/) · [Decreto 13.135/2026, SAC](https://legis.senado.leg.br/norma/44154496/publicacao/44157502) · [Marco Civil, art. 15](https://modeloinicial.com.br/lei/27460/marco-civil-internet/art-15)
- [Resolução CD/ANPD 2/2022, pequeno porte](https://www.normasbrasil.com.br/norma/resolucao-2-2022_426801.html) · [Resolução CD/ANPD 15/2024, incidentes](https://www.legisweb.com.br/legislacao/?id=458235) · [Resolução CFM 2.454/2026, IA](https://www.legisweb.com.br/legislacao/?id=491437) (lida em parte)

Só por fonte secundária, conferir antes de citar como certo:
- Guia de cookies da ANPD: lido por resumos, como o da [Migalhas](https://www.migalhas.com.br/depeso/376525/as-orientacoes-da-anpd-para-o-uso-de-cookies).
- [ECA Digital, Lei 15.211/2025](https://www12.senado.leg.br/noticias/materias/2026/03/17/eca-digital-para-protecao-on-line-de-criancas-e-adolescentes-entra-em-vigor): só a vigência.
- Ainda **projeto**: [PL 4734/24, assinaturas](https://www.agenciatocantins.com.br/noticia/113954/camara-aprova-direito-do-consumidor-ao-cancelamento-imediato-de-contratos-com-renovacao-automatica) (no Senado em 09/12/2026) e [PL 2338/2023, IA](https://confidata.com.br/blog/pl-2338-camara-o-que-ja-obriga-uso-de-ia) (na Câmara em 28/11/2026).

O site do Planalto recusou a conexão nesse dia; por isso os links são de outras publicações do texto.

Limites, preços, padrões de painel e leis mudam. Antes de afirmar um número ou uma regra, abra o link.
