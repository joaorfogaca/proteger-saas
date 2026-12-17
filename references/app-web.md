# App e API: os 14 ataques de curioso, e o front-end

A regra por trás de quase tudo: **o navegador é do usuário.** Tudo que roda nele pode ser lido, mudado ou pulado. Esconder botão é aparência; proteção é a checagem no servidor ou no banco.

## Os 14 ataques

| # | O que a pessoa tenta | O furo | Conserto | Como conferir |
|---|---|---|---|---|
| 1 | Pôr `<script>` no nome | Texto do usuário vira código na tela de outro (XSS) | Deixar o React escapar. Se precisar de HTML, passar por DOMPurify | Procurar `dangerouslySetInnerHTML`, `innerHTML`, `v-html`. E-mail e PDF gerados também contam |
| 2 | Trocar o ID na URL | Servidor busca pelo ID sem ver de quem é (IDOR) | Buscar com o dono junto: `where id = $1 and user_id = <da sessão>`, ou RLS | Entrar com a conta A e pedir o registro da B. UUID dificulta, mas não substitui a checagem |
| 3 | Abrir `/admin` | Só o menu está escondido | Checar o papel no servidor em **cada** rota e função de admin | Chamar a API de admin com token de usuário comum |
| 4 | Achar a chave da API no navegador | Segredo foi junto no código do front | Segredo só no servidor; o front chama o servidor | Ver a seção Front-end |
| 5 | Mandar a IA ignorar as regras | O prompt é a única trava | Permissão fora do modelo | `supabase-n8n-ia.md`, parte do agente |
| 6 | Se cadastrar como admin | O cadastro grava tudo que veio (`...req.body`) | Lista fechada de campos; papel definido pelo servidor | Mandar `role: "admin"` ou `is_admin: true` no cadastro e na edição de perfil |
| 7 | Editar o preço | Servidor confia no preço enviado | Receber só produto e quantidade; buscar o preço no banco | Alterar o preço no pedido |
| 8 | Fingir que pagou | Pedido vira "pago" pela tela de sucesso ou por chamada sem prova | Só o webhook do provedor confirma, com **assinatura verificada** no corpo bruto. Conferir valor, moeda e pedido | Chamar a rota de confirmação na mão. Evento repetido não pode liberar duas vezes: guarde o ID do evento |
| 9 | Usar o cupom 100 vezes | Lê "já usou?" e grava depois | Índice único `(cupom_id, user_id)` e baixa do saldo num `update ... where restantes > 0 returning` | Disparar 20 pedidos juntos |
| 10 | Comprar -1 item | Quantidade negativa gera crédito | Validar no servidor (inteiro, mínimo 1, máximo razoável) **e** `check (quantidade > 0)` no banco | Mandar `-1`, `0`, `1.5`, `999999999` |
| 11 | Chutar o código de login | Sem limite por código | `contas.md`, parte 2 | Errar 6 vezes o mesmo código |
| 12 | Puxar o banco pela busca | SQL montado com o texto digitado | Consulta com parâmetro. Nome de coluna e ordenação, por lista permitida | Procurar `${` ou f-string dentro de SQL. No Supabase, ver também `.or()` e `.filter()` montados com texto |
| 13 | Achar o `.env` no Git | Segredo versionado | `.gitignore`, **trocar todas as chaves** que estiveram lá e só então limpar o histórico | `git log --all --oneline -- .env` |
| 14 | Subir arquivo que não é foto | Servidor confia no nome ou no tipo enviado | Lista de extensões, conferir o conteúdo real, renomear, limitar tamanho, guardar fora do site. SVG pode levar script | Subir `.html` renomeado pra `.jpg` |

Os itens 2, 3, 6, 7 e 8 são os que mais dão prejuízo. Comece por eles.

## Front-end

**Variável com prefixo público vai pro navegador.** `NEXT_PUBLIC_`, `VITE_`, `EXPO_PUBLIC_` e `REACT_APP_` são copiadas pra dentro do JavaScript no build. Guardar na Vercel **não** esconde: o que decide é o prefixo.
- Pode ter prefixo: URL do Supabase, chave `anon` ou `sb_publishable_` (feitas pra isso, desde que o RLS esteja certo).
- Nunca: `service_role`, `sb_secret_`, chave da OpenAI/Anthropic, Stripe `sk_`, Evolution, Cal.com.
- App Expo: o mesmo vale pro APK. Qualquer um abre e lê.

**Source maps.** Expõem o código original em produção. No Next já vêm desligados (`productionBrowserSourceMaps`); no Vite, conferir `build.sourcemap`. É reforço: sem eles o código continua legível com paciência, então não guarde segredo contando com isso.

**Onde guardar o login.**
- Melhor: cookie `HttpOnly`, `Secure` e `SameSite`, que o JavaScript não lê.
- Exceção comum: o `supabase-js` num app só de navegador (Vite/React) guarda a sessão em `localStorage`, e cookie `HttpOnly` não funciona bem ali. Não marque como furo sozinho. Marque como **baixo** e redobre a atenção no XSS, que é o que roubaria o token.
- CPF, telefone, e-mail e dado de saúde não ficam em `localStorage` nem `sessionStorage`. O `sessionStorage` some ao fechar a aba, mas um XSS lê enquanto ela está aberta.

**CORS não protege a API.** Ele só diz quais sites o navegador deixa ler a resposta. `curl` e robô ignoram. Furo real: aceitar qualquer origem **junto com** cookie de login. `*` em API pública com token no cabeçalho é aceitável.

**CSRF** (outro site faz o navegador da vítima mandar um pedido já logado). Só existe quando o login vai em **cookie**, porque o navegador manda sozinho. Com token no cabeçalho `Authorization`, que é o caso comum do `supabase-js`, não se aplica.
- Cookie com `SameSite=Lax` ou `Strict`, e nenhuma ação que muda dado em `GET`.
- Em ação importante, some o token anti-CSRF do framework ou confira o cabeçalho `Origin` no servidor. `SameSite` é reforço, não a única trava.
- Como conferir: de uma página em outro domínio, enviar um formulário pra rota com a vítima logada. Tem que ser negado.

**CSP** (lista de onde a página pode carregar script) reduz o estrago de um XSS. Comece em `Content-Security-Policy-Report-Only`, veja o que quebra e depois ligue. Evite `unsafe-inline` em `script-src`.

**Cabeçalhos rápidos de ligar:** `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `frame-ancestors 'none'` no CSP.

**Mensagem de erro:** em produção, nada de stack trace, SQL ou nome de tabela na resposta.

**Produto pago:** liberar o conteúdo é decisão do servidor. Se o dado pago já foi pro navegador e a tela só esconde, está de graça.
