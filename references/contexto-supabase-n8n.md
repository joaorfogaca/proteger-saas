# Contexto de segurança: projetos com Supabase, n8n e agente de IA

<!--
Entra nos pacotes do motor da Cloudflare por --org-context (scripts/profunda.py já passa). Ensina aos revisores o que
a skill deles não cobre. Cada tópico precisa da linha Signals:, só com a-z, 0-9 e _. Cada pacote recebe no máximo 2 KB,
então mantenha curto. O detalhe está em supabase-n8n-ia.md, contas.md e app-web.md.
-->

## Supabase: banco e RLS
Signals: row_level, policy, security_definer, search_path, create_table, grant, security_invoker
- O navegador fala direto com o banco: RLS é a proteção principal. Tabela em `public` sem RLS é aberta. RLS ligado sem nenhuma policy é FECHADO, não é defeito.
- `insert` e `update` têm `with check`? O usuário consegue mudar a própria coluna de papel, plano ou saldo? RLS libera a linha inteira, não a coluna.
- A policy ou a função decide com `user_metadata`? O próprio usuário edita esse campo.
- `security definer` confere quem chamou e fixa `search_path`? View sem `security_invoker=true` pula o RLS.
- Uma migration posterior pode apagar ou trocar a policy: vale o estado final, na ordem dos nomes.

## Supabase: Edge Function e chave de serviço
Signals: service_role, deno, create_client, verify_jwt, auth_admin, create_user
- `service_role` ignora o RLS: a função precisa conferir sozinha quem pede, o papel e se o registro é dele.
- `verify_jwt` só prova que o token é válido, não que a pessoa é admin.
- `createUser` com `email_confirm: true` sem mandar link deixa quem sabe o e-mail ficar com a conta.

## Supabase: navegador
Signals: supabase, anon_key, publishable, vite, next_public, expo_public
- Chave `anon` ou publishable no navegador é normal. `service_role`, `sb_secret_` e chave de IA ou pagamento não são.
- Esconder botão ou rota na tela não protege: qual policy ou função barra a mesma ação chamada direto?
- Preço, desconto, papel e status de pago vêm do navegador ou do banco?

## n8n, WhatsApp e agente de IA
Signals: n8n, webhook, evolution, whatsapp, from_ai, remote_jid
- O webhook confere assinatura ou segredo, e ignora evento repetido?
- A identidade vem do telefone do evento autenticado, nunca do texto nem de campo que o modelo preenche.
- A ferramenta do agente aceita SQL, URL ou ID escolhidos pelo modelo? O fluxo confere o dono antes de cancelar ou alterar?
