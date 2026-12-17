# Contas: login, código, senha e sequestro

Índice: 1. Tentativas de login · 2. Código de 6 dígitos · 3. Esqueci a senha · 4. Juntar contas e login com Google · 5. No Supabase Auth

## 1. Tentativas de login (força bruta)

**O ataque:** testar senhas até acertar, trocando de IP a cada tentativa ou mandando dezenas de pedidos no mesmo instante.

| Confira | Por quê |
|---|---|
| O limite conta pela **conta atacada**, e não só pelo IP | Com proxies, cada tentativa vem de um IP diferente e o limite por IP nunca enche |
| IPv6 é agrupado pelo prefixo da rede (em geral `/64`) | Uma rede só já tem mais endereços que o IPv4 inteiro |
| O IP vem do proxy confiável, não de um cabeçalho que o cliente escreve (`X-Forwarded-For`) | Senão o atacante inventa o IP que quiser |
| Somar e checar é **uma operação só** no banco ou Redis | Se lê, compara e soma depois, 30 pedidos juntos leem o mesmo número e passam todos |
| A resposta é igual pra conta que existe e que não existe | Senão dá pra descobrir quem tem cadastro |

**Cuidado com o bloqueio da conta:** travar a conta por muito tempo deixa qualquer um trancar a vítima pra fora de propósito. Prefira espera que cresce (1s, 2s, 4s...) e CAPTCHA depois de alguns erros.

Contador atômico no Postgres. A tentativa só passa se a função devolver `true`:

```sql
create schema if not exists private;

create table private.tentativas (
  chave      text primary key,          -- ex.: 'login:<id da conta>'
  total      int not null,
  janela_fim timestamptz not null
);

create function private.registrar_tentativa(p_chave text, p_limite int, p_janela interval)
returns boolean
language sql
set search_path = ''
as $$
  insert into private.tentativas as t (chave, total, janela_fim)
  values (p_chave, 1, now() + p_janela)
  on conflict (chave) do update set
    total      = case when t.janela_fim < now() then 1 else t.total + 1 end,
    janela_fim = case when t.janela_fim < now() then now() + p_janela else t.janela_fim end
  returning t.total <= p_limite;
$$;

revoke all on function private.registrar_tentativa(text, int, interval) from public;
```

Chame só do servidor. Se o navegador puder chamar, o atacante tranca a conta dos outros.

## 2. Código de 6 dígitos (e-mail, SMS, segundo fator)

São só 1 milhão de combinações, então o limite precisa ficar preso **ao código**:

- Depois de 5 erros, o código morre.
- Vale poucos minutos e uma vez só.
- Reenviar gera código novo e mata o antigo. **Limite também os reenvios**, senão cada código novo zera a contagem.
- Gerado com gerador seguro (`crypto.randomInt`), nunca `Math.random()`.
- No banco, guarde HMAC com uma chave do servidor, não SHA-256 puro: com 1 milhão de opções, o hash simples é quebrado na hora por quem tiver o banco.
- Nunca grave o código em log.

```sql
-- gasta uma tentativa; sem linha de volta = recusado
update codigos set tentativas = tentativas + 1
where id = $1 and usado_em is null and expira_em > now() and tentativas < 5
returning codigo_hmac;

-- se o código bateu, marca como usado; sem linha de volta = outro pedido usou antes
update codigos set usado_em = now() where id = $1 and usado_em is null returning id;
```

SMS é o segundo fator mais fraco (clonagem de chip). Pra dado de saúde ou dinheiro, use app autenticador ou passkey.

## 3. Esqueci a senha

Esse link troca a senha sem pedir a antiga. É uma segunda porta de entrada e precisa ser tão forte quanto a primeira.

| Confira | Certo |
|---|---|
| Token | 32 bytes de gerador seguro: `crypto.randomBytes(32)` ou `secrets.token_urlsafe(32)`. Nunca ID, data, pedaço de e-mail ou `Math.random()` |
| No banco | Só o hash SHA-256 do token. Aqui o SHA-256 serve porque o token é longo e aleatório (pra **senha** não serve: use Argon2id com pelo menos 19 MiB e 2 iterações, ou bcrypt com custo 10 ou mais) |
| Validade | 15 a 30 minutos, uso único, apagado ao trocar a senha |
| Endereço do link | Fixo na configuração do servidor. Nunca montado com `Host` ou `X-Forwarded-Host` do pedido |
| Depois de trocar | Encerrar todas as sessões, invalidar outros links pendentes e avisar o dono por e-mail |
| Resposta da tela | Sempre "se existir conta, mandamos o e-mail", no mesmo tempo de resposta |
| Pedidos | Limitados por conta, senão viram spam na caixa da vítima |
| Segundo fator | Se o login pede, a recuperação também pede |

**Por que o endereço fixo importa:** o atacante pede a redefinição pra vítima mandando um `Host` falso. O e-mail sai do seu sistema, verdadeiro, mas o link aponta pro servidor dele. Basta um clique, ou o antivírus abrir o link, e ele fica com o token.

**Uso único:** apague e leia numa operação só (`delete ... where token_hash = $1 and expira_em > now() returning user_id`).

A página do link deve ter `Referrer-Policy: no-referrer`, pra não entregar o token a outro site.

## 4. Juntar contas e login com Google

- **Junte conta com senha + conta Google só se o e-mail estiver verificado dos dois lados.** Sem isso: o atacante se cadastra antes com o e-mail da vítima, espera ela entrar com o Google, as contas se juntam e os dois ficam dentro.
- Quando um e-mail for confirmado, apague as sessões abertas antes da confirmação.
- **Identifique a pessoa pelo código fixo do provedor (`sub`), não pelo e-mail.** E-mail muda de dono: quem compra o domínio de uma empresa que fechou recria os e-mails e entra na conta dos ex-funcionários.
- **Convite, pedido aprovado e primeiro acesso também precisam provar que o e-mail é da pessoa.** Se a tela aceita "e-mail aprovado + senha nova" sem mandar um link, quem souber o e-mail cria a senha antes do dono e fica com o cargo dele. No Supabase: `inviteUserByEmail` em vez de `createUser` com `email_confirm: true`.
- Trocar e-mail pede a senha (ou segundo fator) e avisa o endereço antigo.
- Conta antiga de empresa: peça pra confirmar o e-mail de novo antes de ação sensível.

## 5. No Supabase Auth

O Supabase já cuida do token de recuperação e da senha com bcrypt. Falta conferir:

| Item | Como é | O que fazer |
|---|---|---|
| Limite de login e de verificação | Por **IP**, 30 pedidos a cada 5 min por padrão | Ligar CAPTCHA em Auth. Pra código de 6 dígitos em app sensível, preferir link ou autenticador |
| Reenvio e recuperação | 1 por minuto por usuário | Costuma bastar |
| Link de recuperação | Usa Site URL e a lista de Redirect URLs | Conferir se a lista não tem curinga amplo (`**`) em produção |
| Juntar contas | Junta pelo mesmo e-mail e remove identidades não confirmadas | Manter a confirmação de e-mail **ligada** |
| Sair de todos os aparelhos | `signOut()` já é `global` no JavaScript; `{ scope: 'others' }` mantém só a atual | Chamar depois de trocar a senha |
| Token de acesso já emitido | **Continua valendo até vencer** (padrão 1h), mesmo depois do sign out | Em ação crítica, conferir se o `session_id` do token ainda existe em `auth.sessions` |
| Senhas vazadas | Bloqueio existe no plano Pro | Ligar se tiver; senão, mínimo de 8 caracteres |

Essas telas ficam no painel. Se você não tem acesso, marque como **não verificado** e diga o caminho.
