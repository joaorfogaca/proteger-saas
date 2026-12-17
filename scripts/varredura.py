"""Varredura de pistas de segurança. Só lê; não usa rede; nunca abre .env; mascara chaves.

Uso:  python -I varredura.py <pasta ou arquivo> [--json]
      python -I varredura.py --autoteste
"""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PULAR = {"node_modules", ".git", "dist", "build", ".next", ".expo", "coverage", "venv", ".venv",
         "__pycache__", "vendor", ".turbo", "out", ".vercel", "Pods", "playwright-report"}
CODIGO = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte", ".astro", ".py", ".cs", ".java",
          ".php", ".rb", ".go", ".dart", ".html"}
OUTROS = {".sql", ".json", ".toml", ".yml", ".yaml"}
MAX_BYTES = 2_000_000

CHAVE = re.compile(
    r"sk_live_\w{8,}|rk_live_\w{8,}|sb_secret_\w{8,}|cal_live_\w{8,}|sk-(?:ant-|proj-)?[\w-]{20,}"
    r"|AKIA[0-9A-Z]{16}|gh[pousr]_\w{30,}|github_pat_\w{30,}|xox[abpr]-[\w-]{10,}"
    r"|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")
JWT = re.compile(r"eyJ[\w-]{10,}\.(eyJ[\w-]{10,})\.[\w-]{10,}")

# (id, extensões, regex, o que conferir)
REGRAS = [
    ("segredo-com-prefixo-publico", CODIGO,
     r"\b(?:NEXT_PUBLIC|VITE|EXPO_PUBLIC|REACT_APP)_\w*(?:SECRET|SERVICE_ROLE|PRIVATE|PASSWORD|SENHA|TOKEN)\w*",
     "variável com prefixo público vai pro navegador"),
    ("html-sem-escape", CODIGO,
     r"dangerouslySetInnerHTML|\.innerHTML\s*=|insertAdjacentHTML|\bv-html\b|\{@html",
     "texto do usuário passa por aqui? (XSS)"),
    ("sql-montado-com-texto", CODIGO,
     r"(?i)[`\"'][^`\"']*\b(?:select\s.+\sfrom|insert\s+into|update\s.+\sset|delete\s+from)\b[^`\"']*(?:\$\{|[\"']\s*\+)"
     r"|\bf[\"'][^\"']*\b(?i:select\s.+\sfrom|insert\s+into|delete\s+from)\b[^\"']*\{",
     "trocar por consulta com parâmetro (SQL injection)"),
    ("filtro-supabase-com-texto", CODIGO, r"\.(?:or|filter)\(\s*`[^`]*\$\{",
     "texto do usuário pode mudar o filtro"),
    ("link-montado-com-host", CODIGO,
     r"(?i)x-forwarded-host|headers\.host\b|headers\.get\(\s*[\"']host[\"']|req\.get\(\s*[\"']host[\"']",
     "se monta link de e-mail, usar endereço fixo"),
    ("ip-de-cabecalho", CODIGO, r"(?i)x-forwarded-for|x-real-ip",
     "cliente pode inventar; confiar só no proxy"),
    ("dado-sensivel-no-storage", CODIGO,
     r"(?i)(?:local|session)Storage\.setItem\([^)]*(?:token|jwt|senha|password|cpf|email|telefone|phone)",
     "XSS lê isso"),
    ("grava-o-corpo-inteiro", CODIGO,
     r"\.(?:insert|update|upsert|create)\(\s*(?:req\.body|request\.body|body|\{\s*\.\.\.\s*(?:req\.|request\.)?body)\b",
     "lista fechada de campos (virar admin no cadastro)"),
    ("papel-em-user-metadata", CODIGO | {".sql"}, r"\buser_metadata\b|raw_user_meta_data",
     "o usuário edita esse campo; não decidir permissão com ele"),
    ("service-role-no-codigo", CODIGO, r"(?i)service_role",
     "ignora o RLS; só no servidor e conferindo quem chama"),
    ("cors-aberto", CODIGO, r"(?i)access-control-allow-origin[\"']?\s*[:,]\s*[\"']\*",
     "problema se usar cookie; com token no cabeçalho costuma ser aceitável"),
    ("source-map-em-producao", CODIGO, r"productionBrowserSourceMaps\s*:\s*true|\bsourcemap\s*:\s*true",
     "expõe o código original"),
    ("certificado-ignorado", CODIGO, r"rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED|\bverify\s*=\s*False\b",
     "qualquer um no caminho lê o tráfego"),
    ("senha-com-hash-rapido", CODIGO,
     r"(?i)^(?=.*(?:senha|password)).*(?:createHash\(|hashlib\.(?:md5|sha\d+)\(|\bmd5\()", "usar argon2 ou bcrypt"),
    ("rastreador", CODIGO, r"googletagmanager\.com|\bgtag\(|\bfbq\(|clarity\.ms|static\.hotjar\.com|posthog\.init|mixpanel\.init",
     "só carrega depois do aceite? está na política? (itens 11 e 16)"),
    ("rls-desligado", {".sql"}, r"(?i)disable\s+row\s+level\s+security", "tabela fica aberta se tiver permissão"),
    ("permissao-pro-anon", {".sql"}, r"(?i)\bgrant\b[^;]*\bto\b[^;]*\banon\b", "precisa mesmo?"),
    ("edge-function-sem-jwt", {".toml"}, r"verify_jwt\s*=\s*false", "a função confere sozinha quem chama?"),
]
REGRAS = [(i, e, re.compile(r), m) for i, e, r, m in REGRAS]
ALEATORIO = re.compile(r"Math\.random\(|\brandom\.(?:random|randint|choice)\(|new Random\(")
LOG = re.compile(r"(?i)(?:console\.(?:log|info|warn|error|debug)|\blogger\.\w+|\blogging\.\w+|\bprint)\(.*"
                 r"\b(?:senha|password|access_?token|refresh_?token|secret|authorization|cpf|req\.body)\b")
PERTO = re.compile(r"(?i)token|c[oó]digo|\bcode\b|otp|senha|password|reset|secret|convite|invite")


def mascarar(texto):
    texto = CHAVE.sub(lambda m: m.group()[:4] + "…[oculto]", texto)
    texto = JWT.sub("eyJ…[oculto]", texto)
    return texto.strip()[:140]


def sem_texto_fixo(linha):
    """Tira o texto entre aspas e deixa só as variáveis: print("senha inválida") não é vazamento, print(senha) é."""
    linha = re.sub(r"`[^`]*`", lambda m: " ".join(re.findall(r"\$\{([^}]*)\}", m.group())), linha)
    linha = re.sub(r"\b[fF](\"[^\"]*\"|'[^']*')", lambda m: " ".join(re.findall(r"\{([^}]*)\}", m.group())), linha)
    return re.sub(r"\"[^\"]*\"|'[^']*'", '""', linha)


def papel_do_jwt(miolo):
    try:
        return json.loads(base64.urlsafe_b64decode(miolo + "=" * (-len(miolo) % 4))).get("role")
    except (ValueError, AttributeError):
        return None


def arquivos(raiz):
    if raiz.is_file():
        yield raiz
        return
    for pasta, subs, nomes in os.walk(raiz):
        subs[:] = [s for s in subs if s not in PULAR]
        for nome in nomes:
            p = Path(pasta, nome)
            if nome.startswith(".env") or nome.endswith(".min.js") or nome in {"package-lock.json", "yarn.lock", "pnpm-lock.yaml"}:
                continue
            if p.suffix.lower() in CODIGO | OUTROS and p.stat().st_size <= MAX_BYTES:
                yield p


def checar_sql(textos):
    """Estado final das migrations, em ordem de nome: tabela sem RLS, regra aberta que sobrou, definer sem search_path."""
    textos = sorted(textos)
    regras = {}
    for arq, t in textos:
        for m in re.finditer(r'(?i)\b(create|drop)\s+policy\s+(?:if\s+exists\s+)?("[^"]+"|\w+)\s+on\s+'
                             r'(?:"?\w+"?\.)?"?(\w+)"?([^;]*);', t):
            chave = (m.group(3).lower(), m.group(2).strip('"'))
            regras.pop(chave, None)
            if m.group(1).lower() == "create" and re.search(r"(?i)(?:using|with\s+check)\s*\(\s*true\s*\)", m.group(4)):
                op = re.search(r"(?i)\bfor\s+(\w+)", m.group(4))
                quem = re.search(r"(?i)\bto\s+([\w, ]+?)\s*(?:using|with|$)", m.group(4))
                regras[chave] = (arq, t.count("\n", 0, m.start()) + 1, "regra-aberta",
                                 f"{chave[0]}: {op.group(1).upper() if op else 'ALL'} para "
                                 f"{quem.group(1).strip() if quem else 'todos (public)'} ({chave[1]})",
                                 "todo mundo desse grupo pode mesmo ver/alterar todas as linhas?")
    yield from regras.values()
    tudo = "\n".join(t for _, t in textos)
    ligadas = {t.lower() for t in re.findall(
        r"(?i)alter\s+table\s+(?:if\s+exists\s+)?(?:only\s+)?(?:\"?public\"?\.)?\"?(\w+)\"?\s+enable\s+row\s+level", tudo)}
    apagadas = {t.lower() for t in re.findall(
        r"(?i)drop\s+table\s+(?:if\s+exists\s+)?(?:\"?public\"?\.)?\"?(\w+)", tudo)}
    com_path = {f.lower() for f in re.findall(
        r"(?i)alter\s+function\s+(?:\"?\w+\"?\.)?\"?(\w+)\"?[^;]*set\s+search_path", tudo)}
    for arq, t in textos:
        for m in re.finditer(r"(?i)create\s+table\s+(?:if\s+not\s+exists\s+)?(?:\"?(\w+)\"?\.)?\"?(\w+)\"?\s*\(", t):
            esquema, tabela = (m.group(1) or "public").lower(), m.group(2).lower()
            if esquema == "public" and tabela not in ligadas | apagadas:
                yield arq, t.count("\n", 0, m.start()) + 1, "tabela-sem-rls", m.group(), "nenhuma migration liga o RLS"
        for m in re.finditer(r"(?is)create\s+(?:or\s+replace\s+)?function\s+(?:\"?\w+\"?\.)?\"?(\w+)\"?.*?(\$\w*\$).*?\2[^;]*;", t):
            bloco = m.group()
            if re.search(r"(?i)security\s+definer", bloco) and not re.search(r"(?i)set\s+search_path", bloco) \
                    and m.group(1).lower() not in com_path:
                yield (arq, t.count("\n", 0, m.start()) + 1, "definer-sem-search-path",
                       f"function {m.group(1)}", "fixar search_path e conferir quem chama")


def checar_n8n(arq, texto):
    try:
        d = json.loads(texto)
    except ValueError:
        return
    fluxos = d if isinstance(d, list) else [d]
    for f in fluxos:
        if not isinstance(f, dict) or not isinstance(f.get("nodes"), list) or "connections" not in f:
            continue
        for no in f["nodes"]:
            tipo, nome, par = no.get("type", ""), no.get("name", "?"), no.get("parameters") or {}
            cru = json.dumps(par, ensure_ascii=False)
            if tipo.endswith(".webhook") and par.get("authentication", "none") == "none":
                yield arq, 0, "n8n-webhook-aberto", f"nó '{nome}'", "qualquer um com a URL dispara"
            for campo in re.finditer(r'"name":\s*"([^"]*)",\s*"value":\s*"([^"]+)"', cru):
                if re.search(r"(?i)api-?key|authorization|token|secret", campo.group(1)) \
                        and not campo.group(2).startswith("="):
                    yield (arq, 0, "n8n-chave-no-no", f"nó '{nome}', campo {campo.group(1)}: {campo.group(2)[:4]}…[oculto]",
                           "mover pra Credentials e trocar a chave")
            if re.search(r"(?i)httpRequestTool|toolHttpRequest", tipo) and "$fromAI" in str(par.get("url", "")):
                yield arq, 0, "n8n-url-escolhida-pela-ia", f"nó '{nome}'", "fixar a URL"
            if re.search(r"(?i)postgresTool|mySqlTool", tipo) and "$fromAI" in str(par.get("query", "")):
                yield arq, 0, "n8n-sql-escrito-pela-ia", f"nó '{nome}'", "trocar por consulta fixa com parâmetro"
            if re.search(r"(?i)\.(postgres|mySql)(Tool)?$", tipo) and "{{" in str(par.get("query", "")):
                yield arq, 0, "n8n-sql-com-texto", f"nó '{nome}'", "usar Query Parameters"
            if re.search(r"(?i)executeCommand|\.ssh$|readWriteFile", tipo):
                yield arq, 0, "n8n-no-perigoso", f"nó '{nome}'", "bloquear se não for essencial"


def checar_git(raiz):
    def git(*a):
        r = subprocess.run(["git", "-C", str(raiz), *a], capture_output=True, text=True, encoding="utf-8", errors="replace")
        return r.stdout.splitlines() if r.returncode == 0 else []
    if not raiz.is_dir():
        return
    segredo = re.compile(r"(?:^|/)\.env(?!.*(?:example|sample|template))|\.(?:pem|p12|keystore|jks)$", re.I)
    agora = {a for a in git("ls-files") if segredo.search(a)}
    for a in sorted(agora):
        yield a, 0, "segredo-versionado", a, "tirar do git e trocar as chaves"
    antes = {a for a in git("log", "--all", "--diff-filter=A", "--name-only", "--format=") if segredo.search(a)}
    for a in sorted(antes - agora):
        yield a, 0, "segredo-no-historico", a, "saiu do projeto, mas continua no histórico: trocar as chaves"


def checar_pacotes(raiz):
    """Projeto Node sem lockfile, e licença que pode obrigar a abrir o código (só o que vai pra produção)."""
    if not raiz.is_dir():
        return
    travas = ("package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml", "bun.lock", "bun.lockb")
    for pasta, subs, nomes in os.walk(raiz):
        subs[:] = [s for s in subs if s not in PULAR]
        aqui = Path(pasta)
        rel = aqui.relative_to(raiz)
        if "package.json" in nomes and not any(
                (raiz / p / t).exists() for p in [rel, *rel.parents] for t in travas):
            yield (rel / "package.json").as_posix(), 0, "sem-lockfile", "package.json", "versão muda a cada instalação (item 10)"
        if "package-lock.json" in nomes:
            try:
                pacotes = json.loads((aqui / "package-lock.json").read_text(encoding="utf-8")).get("packages", {})
            except (OSError, ValueError, AttributeError):
                continue
            for nome, d in pacotes.items():
                lic = str(d.get("license", ""))
                if nome and not d.get("dev") and re.search(r"\b(?:A?GPL|SSPL)", lic) and " OR " not in lic:
                    yield ((rel / "package-lock.json").as_posix(), 0, "licenca-que-contamina",
                           f"{nome.split('node_modules/')[-1]}: {lic}", "pode obrigar a abrir o código (item 29)")


def varrer(raiz):
    achados, sqls = [*checar_git(raiz), *checar_pacotes(raiz)], []
    for p in arquivos(raiz):
        try:
            texto = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = p.relative_to(raiz).as_posix() if raiz.is_dir() else p.name
        ext = p.suffix.lower()
        if ext == ".sql":
            sqls.append((rel, texto))
        if ext == ".json":
            achados += checar_n8n(rel, texto)
        linhas = texto.splitlines()
        for n, linha in enumerate(linhas, 1):
            if CHAVE.search(linha):
                achados.append((rel, n, "chave-no-codigo", linha, "trocar a chave e mover pro servidor"))
            for m in JWT.finditer(linha):
                if papel_do_jwt(m.group(1)) == "service_role":
                    achados.append((rel, n, "chave-service-role", linha, "ignora o RLS: trocar já"))
            for ident, exts, rx, msg in REGRAS:
                if ext in exts and rx.search(linha):
                    achados.append((rel, n, ident, linha, msg))
            if ext in CODIGO and LOG.search(sem_texto_fixo(linha)):
                achados.append((rel, n, "segredo-no-log", linha, "tirar do log (item 32)"))
            # na mesma linha, ou dentro de uma função com nome de token/código logo acima
            acima = [x for x in linhas[max(0, n - 4):n - 1] if re.search(r"function|=>|\bdef\b", x)]
            if ext in CODIGO and ALEATORIO.search(linha) and PERTO.search("\n".join([linha, *acima])):
                achados.append((rel, n, "aleatorio-fraco", linha, "gerador previsível perto de token/código/senha"))
    achados += checar_sql(sqls)
    return [dict(arquivo=a, linha=n, regra=r, trecho=mascarar(t), conferir=c) for a, n, r, t, c in achados]


def mostrar(achados):
    if not achados:
        print("Nenhuma pista. Isso não prova que está seguro: falta conferir as checagens que deveriam existir.")
        return
    grupos = {}
    for a in achados:
        grupos.setdefault(a["regra"], []).append(a)
    print(f"{len(achados)} pistas em {len(grupos)} tipos. Pista não é furo: abra e confirme.\n")
    for regra, itens in sorted(grupos.items(), key=lambda g: len(g[1])):
        print(f"## {regra} ({len(itens)}): {itens[0]['conferir']}")
        for a in itens[:15]:
            print(f"  {a['arquivo']}{':' + str(a['linha']) if a['linha'] else ''}  {a['trecho']}")
        if len(itens) > 15:
            print(f"  ... e mais {len(itens) - 15} (use --json pra ver tudo)")
        print()


def autoteste():
    def jwt(papel):
        return "eyJhbGciOiJIUzI1NiJ9." + base64.urlsafe_b64encode(
            json.dumps({"role": papel, "iss": "supabase"}).encode()).decode().rstrip("=") + ".assinaturafalsa123"
    falsa = "sk_live_" + "a1B2c3D4e5F6"
    ruim = {
        "a.ts": f'const k = "{falsa}";\nconst s = "{jwt("service_role")}";\nfunction gerarCodigo() {{\n  return Math.random();\n}}\n'
                'const u = process.env.VITE_OPENAI_SECRET;\nel.innerHTML = nome;\ndb.query(`select * from t where n = ${nome}`);\n'
                'await sb.from("p").insert(req.body);\nconst l = req.headers.host;\nlocalStorage.setItem("token", t);\n'
                'console.log("entrou", user.password);\nconst h = createHash("sha256").update(senha);\n'
                'console.log(`t ${senha}`);\nprint(f"cpf {cpf}")\n'
                'const ag = new Agent({ rejectUnauthorized: false });\ngtag("config", "G-1");\n',
        "package.json": "{}",
        "sub/package-lock.json": json.dumps({"packages": {
            "": {"license": "GPL-3.0"}, "node_modules/ruim": {"license": "AGPL-3.0"},
            "node_modules/dupla": {"license": "(MIT OR GPL-3.0)"}, "node_modules/leve": {"license": "LGPL-3.0"},
            "node_modules/so-dev": {"license": "GPL-2.0", "dev": True}}}),
        "m.sql": "create table public.aberta (id int);\ncreate table public.certa (id int);\n"
                 "alter table public.certa enable row level security;\n"
                 "create function f() returns int language sql security definer as $$ select 1 $$;\n"
                 "create policy x on certa using (true);\ncreate policy y on certa using (true);\n"
                 "drop policy y on certa;\n",
        "fluxo.json": json.dumps({"connections": {}, "nodes": [
            {"name": "Entrada", "type": "n8n-nodes-base.webhook", "parameters": {"path": "x"}},
            {"name": "Envia", "type": "n8n-nodes-base.httpRequest", "parameters": {
                "headerParameters": {"parameters": [{"name": "apikey", "value": "SEGREDO12345"}]}}}]}),
        ".env": "NAO_PODE_LER=" + falsa,
    }
    boa = {
        "b.ts": f'const s = "{jwt("anon")}";\nconst token = crypto.randomBytes(32);\nconst cor = Math.random();\n'
                'db.query("select * from t where n = $1", [nome]);\n'
                'console.error("Erro ao trocar a senha");\nconsole.log("password reset sent", user.id);\n'
                'print("Usuário e senha são obrigatórios: senha vazia vira login anônimo")\n'
                'const soma = createHash("sha256").update(arquivo);\n',
        "package.json": "{}", "package-lock.json": json.dumps({"packages": {"node_modules/x": {"license": "MIT"}}}),
        "app/package.json": "{}", "lib.min.js": "el.innerHTML = x; console.log(password)",
        "ok.sql": "create table private.x (id int);\ncreate function g() returns int language sql security definer "
                  "set search_path = '' as $$ select 1 $$;\n",
        "ok.json": json.dumps({"connections": {}, "nodes": [
            {"name": "E", "type": "n8n-nodes-base.webhook", "parameters": {"authentication": "headerAuth"}}]}),
    }
    esperado = {"chave-no-codigo", "chave-service-role", "aleatorio-fraco", "segredo-com-prefixo-publico", "html-sem-escape",
                "sql-montado-com-texto", "grava-o-corpo-inteiro", "link-montado-com-host", "dado-sensivel-no-storage",
                "tabela-sem-rls", "definer-sem-search-path", "regra-aberta", "n8n-webhook-aberto", "n8n-chave-no-no",
                "segredo-no-log", "senha-com-hash-rapido", "certificado-ignorado", "rastreador", "sem-lockfile",
                "licenca-que-contamina"}
    for conteudo, quer in ((ruim, esperado), (boa, set())):
        with tempfile.TemporaryDirectory() as d:
            for nome, texto in conteudo.items():
                Path(d, nome).parent.mkdir(exist_ok=True)
                Path(d, nome).write_text(texto, encoding="utf-8")
            achados = varrer(Path(d))
            regras = {a["regra"] for a in achados}
            assert regras == quer, f"faltou {quer - regras}, sobrou {regras - quer}"
            saida = json.dumps(achados)
            assert falsa not in saida and "SEGREDO12345" not in saida, "vazou chave na saída"
            assert not any(a["arquivo"] == ".env" for a in achados), "abriu o .env"
            assert sum(a["regra"] == "tabela-sem-rls" for a in achados) == (1 if quer else 0)
            assert sum(a["regra"] == "regra-aberta" for a in achados) == (1 if quer else 0), "contou regra já apagada"
            assert sum(a["regra"] == "licenca-que-contamina" for a in achados) == (1 if quer else 0), "licença contada errado"
            assert sum(a["regra"] == "segredo-no-log" for a in achados) == (3 if quer else 0), "log contado errado"
    print("autoteste ok")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("alvo", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--autoteste", action="store_true")
    args = ap.parse_args()
    if args.autoteste:
        autoteste()
    elif not args.alvo or not Path(args.alvo).exists():
        sys.exit("Informe uma pasta ou arquivo que exista.")
    else:
        resultado = varrer(Path(args.alvo).resolve())
        print(json.dumps(resultado, ensure_ascii=False, indent=1)) if args.json else mostrar(resultado)
