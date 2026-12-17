# Produção: o que segura o sistema depois que ele está no ar

Índice: 1. Criptografia e HTTPS · 2. API e limites · 3. Dependências · 4. Backup · 5. Logs · 6. Monitoramento · 7. Admin · 8. Rotina

## 1. Criptografia e HTTPS

- **Disco cifrado pelo provedor não basta.** Protege contra roubo do disco. Quem entra pela API ou pelo SQL lê tudo aberto.
- **Cifre na coluna** o que seria grave vazar e o banco não precisa buscar: token do Google, chave de cliente, observação de saúde. A chave fica fora do banco (variável do servidor ou Supabase Vault). Use biblioteca pronta com AES-GCM; nunca invente a cifra.
- **Senha não se cifra**, se faz hash (`contas.md`).
- **HTTPS:** `curl -sI http://dominio` tem que responder 301 ou 308 pra `https://`, e `curl -sI https://dominio` deve mostrar `strict-transport-security`. Confira também o painel do n8n e a API do WhatsApp.
- **Certificado ignorado no código é furo:** `rejectUnauthorized: false`, `NODE_TLS_REJECT_UNAUTHORIZED=0`, `verify=False`.

## 2. API e limites

Toda rota, Edge Function e RPC responde sim a estas perguntas:

| Confira | Se faltar |
|---|---|
| Exige login, ou é pública de propósito? | Qualquer um chama |
| Valida tipo, tamanho e formato no servidor (Zod, Pydantic)? | Valor estranho quebra ou passa |
| Tem máximo por página? | `?limit=1000000` copia a base |
| Devolve só os campos que a tela usa? | `select *` entrega hash, custo, telefone |
| Tem teto de uso? | Robô gasta seu dinheiro |

**Onde o teto importa mais:** login e código (`contas.md`), envio de e-mail ou SMS, cadastro, busca pesada e **qualquer chamada de IA**. Conte por usuário logado; por IP só quando não há login. Responda `429`.

Contador em variável do código não funciona em Vercel ou Edge Function, porque cada instância tem a sua memória. Use o banco (função de `contas.md`), Redis ou o firewall do provedor. E ponha **limite de gasto** no painel do provedor de IA: é a trava que sobra quando o resto falha.

## 3. Dependências

```bash
npm audit --omit=dev                              # Node (envia a lista de pacotes pro registro do npm)
pip-audit                                         # Python
dotnet list package --vulnerable --include-transitive   # C#
```

Falha listada é pista. Antes de dar a gravidade, responda: **o projeto usa a parte com defeito, com dado que vem de fora?**
- Exemplo: o `xlsx` do npm tem falha alta ao **ler** planilha. Projeto que só **gera** planilha não é atingido; projeto que abre arquivo do usuário é.
- Falha em ferramenta de build pesa menos do que em pacote que roda no servidor ou no navegador.
- Pacote sem conserto no registro: troque, ou isole o uso.

**Consertar:** `npm audit fix` e rodar os testes. **Não use `--force` sem ok:** ele troca versão principal e pode quebrar o app.

Lockfile vai pro git, e o deploy instala por ele (`npm ci`). Pacote novo: confira nome, downloads e dono antes, porque nome quase igual ao famoso é golpe comum.

## 4. Backup

| Confira | Detalhe |
|---|---|
| Existe e roda sozinho | Supabase: diário nos planos pagos (Pro guarda 7 dias). No **gratuito**, a recomendação é você mesmo exportar com `supabase db dump` |
| Inclui os arquivos | Backup do banco do Supabase **não** leva o Storage, só a lista dos arquivos |
| Tem cópia fora | Apagar o projeto no Supabase apaga os backups junto |
| Já foi restaurado | Backup nunca testado é esperança. Restaure num projeto de teste e anote quanto tempo levou |
| Está protegido | O arquivo tem todos os dados: cifrado, com acesso restrito e prazo pra apagar |
| n8n | Fluxos **e** `N8N_ENCRYPTION_KEY`. Sem a chave, as credenciais não abrem |

Pergunte ao usuário: quanto de dado dá pra perder, e quanto tempo dá pra ficar fora? Isso decide a frequência.

## 5. Logs

**Registre:** login certo e errado, acesso negado, troca de senha e e-mail, mudança de papel, exportação, exclusão, pagamento e ação de admin. Com data, quem, o quê e de onde.

**Nunca registre:** senha, código, token, `Authorization`, corpo inteiro do pedido, cartão, dado de saúde. Precisa ligar eventos? Use o ID do usuário.

- Só admin lê, e quem usa o app não altera nem apaga.
- Tem prazo pra apagar. Empresa com app de fim econômico guarda o registro de acesso por 6 meses (Marco Civil, art. 15).
- Confira quanto tempo o plano do Supabase ou da Vercel guarda. Em plano básico, o log some antes de você perceber o ataque.
- Serviço de gravação de tela e captura de erro também é log: oculte os campos.

## 6. Monitoramento

Comece com quatro alertas que chegam no celular ou no e-mail:
1. O site caiu.
2. Erros 5xx ou falha de fluxo do n8n em série.
3. Muito login errado ou muito `403`, na mesma conta ou no total.
4. Gasto de IA, SMS ou nuvem acima do normal.

Passa quando alguém **provocou** o alerta e ele chegou. Painel que ninguém abre não conta.

## 7. Admin

- Liste quem é admin no app, no Supabase, na Vercel, no GitHub, no n8n, no domínio e no provedor de pagamento. Alguém sobrando?
- Um login por pessoa, com segundo fator. Conta dividida não diz quem fez.
- O e-mail que recupera tudo (dono do domínio e da nuvem) é o alvo mais valioso: segundo fator forte e código de reserva guardado.
- Trabalho do dia a dia não usa conta de admin nem a chave `service_role`.
- Saiu da equipe ou acabou o contrato: corta o acesso no mesmo dia e troca as chaves que a pessoa via.
- O último admin não consegue se apagar, e ninguém se promove sozinho.

## 8. Rotina

| Quando | O quê |
|---|---|
| A cada mudança em login, permissão, pagamento ou migration | Revisão antes de subir e teste do ataque ligado àquela peça |
| Toda semana | Dependências e alertas |
| Todo mês | Lista de admins, gasto, avisos de segurança do Supabase |
| A cada 6 meses, ou ao mudar dado, pagamento ou fornecedor | Restaurar um backup e refazer os 40 itens |

Prazo sugerido pra corrigir: crítico no mesmo dia (ou desliga a função), alto em 7 dias, médio em 30. É sugestão da skill, não norma. Cada falha tem **um** responsável.
