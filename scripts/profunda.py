"""Ponte entre a proteger-saas e o motor da Cloudflare (pasta cloudflare/, intacta).

Uso:  python -I profunda.py estimar  <projeto> [--parte <pasta> ...] [--seis-fases]
      python -I profunda.py planejar <projeto> [--parte <pasta> ...] [--saida <pasta>]
      python -I profunda.py mudanca  <projeto> [--base main] [--head HEAD|WORKTREE] [--saida <pasta>]
      python -I profunda.py --autoteste

O que ela garante antes de chamar o motor:
- arquivo de segredo (.env, .npmrc, .pem...) fica fora da leitura; só o nome é listado;
- as regras de Supabase e n8n (references/contexto-supabase-n8n.md) entram nos pacotes;
- o resultado não é gravado no projeto nem no vault, que sobem pro GitHub.
Não usa rede, não roda código do projeto e não inicia agente.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
MOTOR = SKILL / "cloudflare"
CONTEXTO = SKILL / "references" / "contexto-supabase-n8n.md"
SEGREDO = re.compile(r"(?:^|/)(?:\.env(?:\.[^/]*)?|[^/]+\.env|\.npmrc|\.pypirc|\.netrc|id_(?:rsa|ed25519|ecdsa)"
                     r"|[^/]+\.(?:pem|key|p12|pfx|jks|keystore))$", re.I)
MODELO = re.compile(r"(?:example|sample|template|exemplo)", re.I)
PULAR = {".git", "node_modules", ".venv", "venv", "__pycache__"}


def git(projeto, *args):
    r = subprocess.run(["git", "-C", str(projeto), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout if r.returncode == 0 else None


def segredos(projeto):
    """Nomes dos arquivos de segredo que o motor leria. Não abre nenhum."""
    saida = git(projeto, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if saida is not None:
        nomes = [n for n in saida.split("\0") if n]
    else:
        nomes = []
        for pasta, subs, arqs in os.walk(projeto):
            subs[:] = [s for s in subs if s not in PULAR]
            nomes += [(Path(pasta) / a).relative_to(projeto).as_posix() for a in arqs]
    return sorted({n for n in nomes if SEGREDO.search(n)})


def node(script, *args, cwd):
    if not shutil.which("node"):
        sys.exit("Falta o Node.js no PATH: o motor da Cloudflare precisa dele.")
    r = subprocess.run(["node", str(MOTOR / script), *map(str, args)], cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def pasta_de_saida(projeto, pedida):
    if pedida:
        saida = Path(pedida).resolve()
    else:
        base = Path.home() / "auditorias-seguranca" / projeto.name
        hoje = datetime.date.today().isoformat()
        saida = next(p for n in range(1, 1000) if not (p := base / f"{hoje}-{n}").exists())
    if saida == projeto or projeto in saida.parents:
        sys.exit("A saída não pode ficar dentro do projeto: o relatório lista furo aberto e iria pro git.")
    if any((p / ".obsidian").exists() for p in [saida, *saida.parents]):
        sys.exit("A saída não pode ficar no vault: ele sobe sozinho pro GitHub.")
    if saida.exists() and any(saida.iterdir()):
        sys.exit(f"A pasta {saida} já tem arquivos. Use outra, pra não misturar auditorias.")
    return saida


def filtros(projeto, partes, links):
    fora = segredos(projeto)
    for n in (n for n in fora if not MODELO.search(n)):
        versionado = git(projeto, "ls-files", "--", n)
        print(f"Fora da leitura: {n}" + ("  <- ESTÁ NO GIT: trocar as chaves" if versionado else ""))
    args = [x for p in partes for x in ("--scope", p)] + [x for n in fora for x in ("--exclude", n)]
    if links:
        args.append("--skip-symlinks" if links == "pular" else "--accept-symlinks")
    return fora, args


def estimar(projeto, partes, links, seis_fases):
    _, args = filtros(projeto, partes, links)
    codigo, texto = node("advise.cjs", "--repo", projeto, *args, *(["--request", "deep"] if seis_fases else []), cwd=projeto)
    print(texto)
    return codigo


def planejar(projeto, partes, links, pedida):
    saida = pasta_de_saida(projeto, pedida)
    fora, args = filtros(projeto, partes, links)
    codigo, texto = node("unit-review/plan-units.cjs", "--repo", projeto, "--out", saida / "plan",
                         "--org-context", CONTEXTO, *args, cwd=projeto)
    print(texto)
    if codigo:
        return codigo
    plano = json.loads((saida / "plan" / "plan.json").read_text(encoding="utf-8"))
    lidos = {(f if isinstance(f, str) else f["path"]) for u in plano["units"] for f in u["files"]}
    vazou = [f for f in lidos if SEGREDO.search(f)]
    if vazou or lidos & set(fora):
        shutil.rmtree(saida / "plan")
        sys.exit(f"PARE: arquivo de segredo entrou no plano ({', '.join(vazou)}). Plano apagado; o motor pode ter mudado.")
    (saida / "results").mkdir(exist_ok=True)
    print(f"\nAgentes da primeira passada: {len(plano['units'])} (um por pacote)"
          f"\nPacotes:   {saida / 'plan' / 'packets'}\nRespostas: {saida / 'results'}  (u001.json, u002.json...)"
          f"\nJuntar:    node \"{MOTOR / 'unit-review' / 'merge-units.cjs'}\" --plan \"{saida / 'plan' / 'plan.json'}\""
          f" --results \"{saida / 'results'}\" --out \"{saida / 'report'}\" --repo \"{projeto}\"")
    return 0


def mudanca(projeto, base, head, pedida):
    if git(projeto, "rev-parse", "HEAD") is None:
        sys.exit("A revisão de mudança precisa de um projeto com git e pelo menos um commit.")
    base = base or next((b for b in ("origin/main", "main", "origin/master", "master")
                         if git(projeto, "rev-parse", "--verify", "--quiet", b)), None)
    if not base:
        sys.exit("Não achei main nem master. Informe --base.")
    head = head or ("WORKTREE" if (git(projeto, "status", "--porcelain") or "").strip() else "HEAD")
    raiz = Path((git(projeto, "rev-parse", "--show-toplevel") or str(projeto)).strip())
    inicio = (git(raiz, "merge-base", base, "HEAD" if head == "WORKTREE" else head) or base).strip()
    mudou = git(raiz, "diff", "--name-only", "-z", inicio, *([] if head == "WORKTREE" else [head])) or ""
    if head == "WORKTREE":
        mudou += git(raiz, "ls-files", "-z", "--others", "--exclude-standard") or ""
    ruins = sorted({n for n in mudou.split("\0") if SEGREDO.search(n) and not MODELO.search(n)})
    if ruins:
        sys.exit("PARE: a mudança inclui arquivo de segredo: " + ", ".join(ruins) +
                 "\nIsso já é o furo. Tire do git, troque as chaves e rode de novo.")
    saida = pasta_de_saida(raiz, pedida)
    codigo, texto = node("diff-review/build-packet.cjs", "--repo", raiz, "--base", base, "--head", head,
                         "--org-context", CONTEXTO, "--out", saida / "review-packet.md",
                         "--meta", saida / "review-meta.json", cwd=raiz)
    print(f"Comparando {head} com {base}\n{texto}")
    if codigo == 10:
        print("Nada pra revisar: só documentação, teste, lockfile ou arquivo gerado.")
        return 0
    if codigo:
        return codigo
    print(f"\nPacote:   {saida / 'review-packet.md'}\nResposta: {saida / 'review-output.txt'}"
          f"\nConferir: node \"{MOTOR / 'diff-review' / 'gate.cjs'}\" --input \"{saida / 'review-output.txt'}\""
          f" --meta \"{saida / 'review-meta.json'}\" --repo \"{raiz}\" --markdown \"{saida / 'review-comment.md'}\"")
    return 0


def autoteste():
    agente = (SKILL / "agentes" / "seguranca-revisor.md").read_text(encoding="utf-8")
    assert re.search(r"^tools: Read, Grep, Glob$", agente, re.M), "o agente ganhou ferramenta além de leitura"
    copia = Path.home() / ".claude" / "agents" / "seguranca-revisor.md"
    assert copia.is_file() and copia.read_text(encoding="utf-8") == agente, f"copie agentes/seguranca-revisor.md pra {copia}"
    canario = "CANARIO_" + "nao_pode_aparecer"
    eu = [sys.executable, "-I", str(Path(__file__).resolve())]

    def roda(*a):
        r = subprocess.run([*eu, *map(str, a)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        return r.returncode, r.stdout + r.stderr
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        d = Path(d).resolve()
        p = d / "app"
        (p / "supabase").mkdir(parents=True)
        (p / "src").mkdir()
        (p / "supabase" / "m.sql").write_text("create table public.x (id int);\ncreate policy a on x using (true);\n", encoding="utf-8")
        (p / "src" / "a.ts").write_text("export const a = (b: string) => b;\n", encoding="utf-8")
        for nome in (".env", ".env.production", ".npmrc", "src/chave.pem"):
            (p / nome).write_text(f"X={canario}\n", encoding="utf-8")

        def g(*a):
            subprocess.run(["git", "-C", str(p), "-c", "user.name=t", "-c", "user.email=t@t.test", "-c", "core.hooksPath=",
                            "-c", "commit.gpgsign=false", *a], check=True, capture_output=True)
        for com_git in (False, True):
            if com_git:
                g("init", "-b", "main")
                g("add", "-A", "-f")
                g("commit", "-m", "x")
            saida = d / f"s{com_git}"
            c, t = roda("planejar", p, "--saida", saida)
            assert c == 0, t
            tudo = t + "".join(f.read_text(encoding="utf-8") for f in saida.rglob("*") if f.is_file())
            assert canario not in tudo, "conteúdo de segredo vazou"
            lidos = [f if isinstance(f, str) else f["path"]
                     for u in json.loads((saida / "plan" / "plan.json").read_text(encoding="utf-8"))["units"] for f in u["files"]]
            assert sorted(lidos) == ["src/a.ts", "supabase/m.sql"], lidos
            assert "RLS ligado sem nenhuma policy" in tudo, "o contexto de Supabase não entrou no pacote"
            assert ("ESTÁ NO GIT" in t) == com_git, t
        assert roda("planejar", p, "--saida", p / "x")[0] != 0, "aceitou saída no projeto"
        (d / "vault" / ".obsidian").mkdir(parents=True)
        assert roda("planejar", p, "--saida", d / "vault" / "a")[0] != 0, "aceitou saída no vault"
        (p / "src" / "a.ts").write_text("export const a = (b: string) => eval(b);\n", encoding="utf-8")
        c, t = roda("mudanca", p, "--saida", d / "m1")
        assert c == 0 and "eval(b)" in (d / "m1" / "review-packet.md").read_text(encoding="utf-8"), t
        (p / ".env").write_text(f"Y={canario}2\n", encoding="utf-8")
        c, t = roda("mudanca", p, "--saida", d / "m2")
        assert c != 0 and "PARE" in t and canario not in t and not (d / "m2").exists(), t
    print("autoteste ok")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--autoteste"]:
        autoteste()
        sys.exit()
    ap = argparse.ArgumentParser()
    ap.add_argument("etapa", choices=["estimar", "planejar", "mudanca"])
    ap.add_argument("projeto")
    ap.add_argument("--parte", action="append", default=[], help="pasta ou arquivo do projeto; pode repetir")
    ap.add_argument("--seis-fases", action="store_true", help="só no estimar")
    ap.add_argument("--saida")
    ap.add_argument("--base")
    ap.add_argument("--head")
    ap.add_argument("--links", choices=["pular", "seguir"], help="só depois de perguntar ao usuário")
    a = ap.parse_args()
    alvo = Path(a.projeto).resolve()
    if not alvo.is_dir():
        sys.exit("Informe a pasta de um projeto que exista.")
    if a.etapa == "estimar":
        sys.exit(estimar(alvo, a.parte, a.links, a.seis_fases))
    if a.etapa == "planejar":
        sys.exit(planejar(alvo, a.parte, a.links, a.saida))
    sys.exit(mudanca(alvo, a.base, a.head, a.saida))
