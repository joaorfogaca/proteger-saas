# Auditoria dos 40 itens

Índice: 1. O que se aplica · 2. Segurança (1 a 10) · 3. LGPD (11 a 20) · 4. Consumidor (21 a 30) · 5. Produção (31 a 40) · 6. Fora da lista · 7. Placar

A lista veio de um comentário de @dudumontenegro_ no Instagram, que traz só os nomes dos itens. O "passa quando" foi escrito e conferido nas fontes de `fontes.md`.

**Peso:** `Lei` = há regra que obriga. `Segurança` = proteção técnica (a LGPD, art. 46, exige medidas de segurança, mas não diz quais). `Prática` = recomendado, sem regra específica.

**Limite:** nos itens de lei você confere se a peça existe e se bate com o que o sistema faz. Não diga "está em conformidade" nem escreva o texto jurídico final: isso é de advogado.

## 1. O que se aplica

Responda antes de começar, porque metade da lista depende disso:

| Pergunta | Se não |
|---|---|
| Trata dado de pessoa (nome, telefone, e-mail, IP)? | 11 a 20 não se aplicam. Uso particular e sem fim econômico também fica fora (LGPD, art. 4º) |
| Vende ou oferece algo a quem é o usuário final? | 21 a 28 não se aplicam. Sistema interno de uma empresa cai aqui. Atenção: empresa também pode ser consumidora (CDC, art. 2º) |
| Cobra assinatura? | 24 fica só com o cancelamento de conta |
| Tem IA que fala com gente ou decide algo? | 30 não se aplica |
| O usuário é dono do sistema ou fez pra um cliente? | Em sistema de cliente, o cliente costuma ser o **controlador** (decide o que fazer com o dado) e o usuário o **operador** (executa). Os textos e as decisões são do cliente; avise o que falta |

## 2. Segurança (1 a 10)

| # | Item | Passa quando | Onde está | Peso |
|---|---|---|---|---|
| 1 | Autenticação segura | Tem limite por conta, recuperação e junção de contas sem furo, segundo fator pra admin | `contas.md` | Segurança |
| 2 | Controle de acesso | Cada rota e tabela confere no servidor quem pede e se o registro é dele | `app-web.md` 2, 3 e 6; RLS em `supabase-n8n-ia.md` | Segurança |
| 3 | Criptografia de dados | Token de terceiro e dado muito sensível cifrados na coluna, chave fora do banco, cópia de backup cifrada | `producao.md` 1 | Segurança |
| 4 | HTTPS / TLS | HTTP redireciona, HSTS ligado, webhook e painel em HTTPS, certificado nunca ignorado no código | `producao.md` 1 | Segurança |
| 5 | Hashing de senhas | Argon2id ou bcrypt (Supabase Auth já faz). Nunca MD5, SHA-1 ou SHA-256 pra senha | `contas.md` 3 | Segurança |
| 6 | SQL Injection | Toda consulta com parâmetro | `app-web.md` 12 | Segurança |
| 7 | XSS / CSRF | Texto do usuário escapado; ação que muda dado não aceita pedido vindo de outro site | `app-web.md` 1 e CSRF | Segurança |
| 8 | Rate limiting | Login, código, envio de e-mail/SMS, cadastro e chamada de IA têm teto | `contas.md` 1, `producao.md` 2 | Segurança |
| 9 | Proteção de APIs | Toda rota confere login, valida formato, limita a página e devolve só os campos usados | `producao.md` 2 | Segurança |
| 10 | Auditoria de dependências | Sem falha alta ou crítica **que dê pra explorar no uso do projeto**; lockfile no git | `producao.md` 3 | Segurança |

## 3. LGPD e privacidade (11 a 20)

| # | Item | Passa quando | Regra | Peso |
|---|---|---|---|---|
| 11 | Política de privacidade | Página fácil de achar, com finalidade, por quanto tempo, quem é o responsável e contato, com quem compartilha e os direitos da pessoa. **E bate com o código**: compare com tabelas, rastreadores e serviços externos | LGPD, art. 9º. A lei exige a informação, não o nome "política" | Lei |
| 12 | Bases legais | Cada uso de dado tem um motivo da lista da lei | Art. 7º; dado de saúde e outros sensíveis têm lista própria, sem "legítimo interesse" (art. 11) | Lei |
| 13 | Minimização | Cada campo do cadastro tem uso real. Campo que ninguém lê sai | Art. 6º, III | Lei |
| 14 | Finalidades documentadas | Existe um registro simples: dado, pra quê, base legal, onde fica, quem acessa, quando apaga | Arts. 6º, I, e 37. Pequeno porte pode simplificar | Lei |
| 15 | Gestão de consentimento | Onde a base **é** consentimento: caixa desmarcada, um pedido por finalidade, guarda quem, quando e qual texto aceitou, e revogar é tão simples quanto aceitar | Art. 8º: a prova é do controlador, autorização genérica é nula | Lei |
| 16 | Política de cookies | Só os necessários carregam antes do aceite, e o primeiro aviso tem "rejeitar" tão visível quanto "aceitar". Sem cookie além do necessário, não precisa de banner | Guia de cookies da ANPD (orientação, não lei) | Prática |
| 17 | Direitos dos titulares | Há um canal e alguém que responde: ver, corrigir, levar, apagar, revogar | Art. 18. Declaração completa em até 15 dias (art. 19) | Lei |
| 18 | Exclusão de dados | Apagar a conta apaga de verdade: tabelas, arquivos, n8n, planilhas, memória do agente e fornecedores. O que fica tem motivo escrito | Arts. 16 e 18, VI | Lei |
| 19 | Retenção | Cada tipo de dado tem prazo e uma rotina que apaga. "Pra sempre" não é prazo | Arts. 15 e 16 | Lei |
| 20 | Contratos com operadores | Lista de quem recebe dado (Supabase, Vercel, provedor de IA, WhatsApp, e-mail), com o termo de dados de cada um aceito e guardado. Servidor fora do Brasil precisa de base pra transferência | Arts. 33 e 39 | Lei |

**Erros comuns aqui:**
- **Pedir consentimento pra tudo.** Dado necessário pra entregar o que a pessoa contratou usa a base "contrato" (art. 7º, V). Consentimento pode ser revogado a qualquer hora, então usar onde não precisa cria um problema.
- **"Apagar" que só esconde.** Coluna `deleted_at` não é exclusão se nada apaga depois.
- **Apagar tudo na hora.** Pode haver obrigação de guardar. Exemplo: empresa com app de fim econômico guarda registro de acesso (IP, data e hora) por 6 meses (Marco Civil, art. 15).
- **Encarregado (DPO):** obrigatório em regra (art. 41). Pequeno porte fica dispensado, mas precisa de um canal de contato (Resolução CD/ANPD 2/2022, art. 11). O benefício cai em tratamento de **alto risco**, e dado de saúde, de criança ou de idoso é um dos critérios (arts. 3º e 4º).

## 4. Consumidor e negócio (21 a 30)

| # | Item | Passa quando | Regra | Peso |
|---|---|---|---|---|
| 21 | Termos de uso | Dá pra ler antes de contratar, o que limita direito está em destaque, o aceite fica gravado com a versão, e a pessoa recebe uma cópia | CDC, arts. 46 e 54; Decreto 7.962/2013, art. 4º | Lei |
| 22 | Transparência de preços | Preço total antes de pagar, com taxa e extra separados | Decreto 7.962, art. 2º, IV e V; CDC, art. 31 | Lei |
| 23 | Cobranças transparentes | Valor, data e renovação claros antes do cartão. Fim do teste grátis avisado. Nada cobrado sem pedido | CDC, arts. 39, III, e 42: cobrança indevida paga volta em dobro, salvo engano justificável | Lei |
| 24 | Cancelamento | Cancela pela internet, sem ligar pra ninguém, recebe confirmação na hora e a cobrança **para no provedor de pagamento** | Decreto 7.962, art. 4º, V e VI, resposta em até 5 dias | Lei |
| 25 | Política de reembolso | Desistência em 7 dias devolve tudo, pelo mesmo meio usado pra contratar. A política pode dar mais, nunca menos | CDC, art. 49; Decreto 7.962, art. 5º | Lei |
| 26 | Identificação do fornecedor | Nome, CNPJ ou CPF, endereço físico e e-mail em lugar visível | Decreto 7.962, art. 2º, I e II | Lei |
| 27 | Publicidade transparente | Anúncio tem cara de anúncio, e toda promessa tem prova guardada. O que foi prometido vale como contrato | CDC, arts. 30, 36 e 37 | Lei |
| 28 | Depoimentos autênticos | São de clientes reais, com autorização pra usar nome e foto, e o original guardado. Depoimento inventado, inclusive o de exemplo do template, é propaganda enganosa | CDC, arts. 36 e 37 | Lei |
| 29 | Licenças de uso | Bibliotecas, fontes, imagens e ferramentas permitem o uso comercial. O contrato diz quem fica com o código | Licença de cada peça | Lei |
| 30 | Transparência sobre IA | O robô se apresenta como robô e dá caminho pra humano. Decisão só automática pode ser revista e explicada | LGPD, art. 20 (revisão). Avisar que é robô é prática, salvo regra do setor | Lei / Prática |

**Detalhes que pegam:**
- **24, o que ainda não é lei:** o PL 4734/24 (cancelar pelo mesmo canal e aviso antes de cobrar o teste grátis) passou na Câmara em 8/12/2026 e foi pro Senado. O Decreto 13.135/2026, do SAC, vale pra setor regulado e serviço financeiro digital, não pra todo SaaS. Confira a situação antes de citar.
- **24, teste de verdade:** apagar a conta no app sem cancelar no Stripe/Asaas/Mercado Pago continua cobrando. Siga o código até a chamada do provedor.
- **29, n8n:** a licença gratuita deixa cobrar pra criar e manter fluxos, e rodar fluxos de cliente na própria instância, desde que o **cliente não crie nem edite** fluxo ali. Oferecer n8n como serviço ou sem a marca exige licença comercial.
- **29, GPL e AGPL:** a GPL pesa quando você **entrega** o programa pra alguém (instalador, APK, código pro cliente); a AGPL pesa também quando só deixa usar pela internet. Uso interno, sem entregar, costuma estar liberado. A varredura lista as que aparecem no `package-lock.json`; confira a licença do pacote antes de concluir.
- **30, lei de IA:** o PL 2338/2023 ainda estava na Câmara em 28/11/2026. Não cite como lei sem conferir.
- **30, saúde:** a Resolução CFM 2.454/2026, em vigor desde agosto de 2026, dá ao paciente o direito de saber quando a IA é apoio relevante no cuidado e proíbe deixar a IA comunicar diagnóstico sem mediação humana. Ela obriga o **médico**. Agente que só marca consulta é uso administrativo.

## 5. Produção e responsabilidade (31 a 40)

| # | Item | Passa quando | Onde está | Peso |
|---|---|---|---|---|
| 31 | Backups automatizados | Roda sozinho, tem cópia fora do provedor, inclui os **arquivos**, e alguém já restaurou uma vez | `producao.md` 4 | Segurança |
| 32 | Logs seguros | Registra quem fez o quê e quando, sem senha, token nem dado de saúde, com acesso restrito | `producao.md` 5 | Segurança |
| 33 | Monitoramento | Um alerta **chega em alguém** quando há erro em série, muito login errado ou gasto fora do normal | `producao.md` 6 | Segurança |
| 34 | Resposta a incidentes | Existe um passo a passo escrito, com quem decide e como desligar | `supabase-n8n-ia.md` 4 | Segurança |
| 35 | Notificação de incidentes | Sabe quem avisa, em que prazo, e guarda o registro por 5 anos, mesmo do que não foi comunicado | `supabase-n8n-ia.md` 4 | Lei |
| 36 | Testes de segurança | Os ataques das referências foram repetidos em local ou homologação, e os dos itens críticos viraram teste automático | `app-web.md`, agente em `supabase-n8n-ia.md` 3 | Segurança |
| 37 | Revisão de código | Mudança em login, permissão, pagamento e migration é revisada antes de subir | `producao.md` 8 | Prática |
| 38 | Privilégios administrativos | Lista de admins em dia, um login por pessoa, segundo fator, acesso cortado na saída, ação de admin registrada | `producao.md` 7 | Segurança |
| 39 | Gestão de vulnerabilidades | Falha achada tem dono e prazo, e a checagem se repete | `producao.md` 3 e 8 | Segurança |
| 40 | Auditoria de conformidade | Esta lista tem data, resultado e próxima data, e é refeita quando muda dado, pagamento ou fornecedor | Esta página | Prática |

## 6. Fora da lista

A lista é boa, mas não cobre tudo. Confira também, se existir no projeto:
- **Regra de negócio:** mudar preço, cupom repetido, pagamento falso (`app-web.md` 7 a 10). É o que mais dá prejuízo e não aparece nos 40.
- **Segredo no navegador ou no git** (`app-web.md` 4 e 13).
- **Upload** (`app-web.md` 14).
- **Agente de IA enganado** (`supabase-n8n-ia.md` 3).
- **Criança ou adolescente como público:** LGPD, art. 14, e o ECA Digital (Lei 15.211/2025), em vigor desde 17/03/2026. Encaminhe pra advogado.

## 7. Placar

Use quando pedirem a auditoria dos 40 ou "tudo". Preencha os 40, sem pular nenhum, com o status do `SKILL.md`. Nos itens sem ataque (11 a 30 e os de rotina), use **Falta** no lugar de "Furo".

```
**Placar:** X protegidos · X furos/faltas · X não verificados · X não se aplicam

| # | Item | Status | Prova ou onde conferir |
|---|---|---|---|
```

Depois do placar, liste só as 5 coisas que o usuário deve fazer primeiro: furo explorável antes de documento, e item de `Lei` antes de `Prática`. **Não dê nota em porcentagem:** 38 de 40 com o banco aberto é reprovado.
