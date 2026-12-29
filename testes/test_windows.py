"""Confere uma instalação de verdade no Windows (roda no GitHub Actions, no runner windows, depois do instalar-windows.ps1).

  python testes/test_windows.py

Confere: pasta e Python do app, atalhos do Menu Iniciar e da Área de Trabalho, registro no Claude Desktop,
o servidor MCP respondendo pelo stdio exatamente como o Claude o sobe, o painel no ar (e encerrando), o segundo
plano (início com o Windows, volta depois de "desligar o computador", uma instância só) e a trava de arquivo da
fila de escritas (msvcrt). Nenhum token real, nenhuma chamada à Meta.
"""
import json, os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

ok = []


def check(nome, cond, detalhe=""):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + nome + (f"  [{str(detalhe)[:300]}]" if detalhe else ""), flush=True)
    if not cond and os.environ.get("GITHUB_ACTIONS"):
        print(f"::error title=test_windows::{nome} {str(detalhe)[:300]!r}", flush=True)


assert sys.platform.startswith("win"), "este teste é só para Windows"
INST = Path(os.environ["USERPROFILE"]) / "meta-ads-mcp"
PY = INST / ".venv" / "Scripts" / "python.exe"
check("programa instalado na pasta do usuário", (INST / "VERSAO").is_file() and (INST / "server.py").is_file(), INST)
check("Python próprio do app (.venv)", PY.is_file(), PY)
check("pythonw.exe para abrir sem janela preta", (INST / ".venv" / "Scripts" / "pythonw.exe").is_file())
check("arquivos de desenvolvimento não vão para a instalação", not (INST / "testes").exists() and not (INST / ".github").exists())

menu = Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Impera Meta MCP.lnk"
check("atalho no Menu Iniciar", menu.is_file(), menu)
desk = subprocess.run(["powershell", "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"],
                      capture_output=True, text=True).stdout.strip()
check("atalho na Área de Trabalho", (Path(desk) / "Impera Meta MCP.lnk").is_file(), desk)
alvo = subprocess.run(["powershell", "-NoProfile", "-Command",
                       f"$l=(New-Object -ComObject WScript.Shell).CreateShortcut('{menu}'); $l.TargetPath + '|' + $l.Arguments + '|' + $l.IconLocation"],
                      capture_output=True, text=True).stdout.strip()
check("atalho abre o painel com o Python do app e a logo", "pythonw.exe" in alvo and "painel.py" in alvo and "icone.ico" in alvo, alvo)

cfg_path = Path(os.environ["APPDATA"]) / "Claude" / "claude_desktop_config.json"
entrada = {}
try:
    entrada = json.loads(cfg_path.read_text(encoding="utf-8"))["mcpServers"]["meta-ads"]
except (OSError, ValueError, KeyError) as e:
    check("registro no Claude Desktop", False, e)
check("servidor meta-ads registrado no Claude Desktop", entrada.get("command", "").lower().endswith("python.exe")
      and entrada.get("args", [])[-1:] == [str(INST / "server.py")] and "-X" in entrada.get("args", []), entrada)

# O servidor MCP, subido exatamente como o Claude Desktop sobe.
if entrada:
    p = subprocess.Popen([entrada["command"], *entrada["args"]], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, cwd=str(Path.home()))

    def send(m):
        p.stdin.write((json.dumps(m) + "\n").encode("utf-8")); p.stdin.flush()

    def recv():
        while True:
            linha = p.stdout.readline()
            if not linha:
                raise SystemExit("servidor fechou: " + p.stderr.read().decode("utf-8", "replace")[-3000:])
            m = json.loads(linha.decode("utf-8"))
            if "id" in m:
                return m

    send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                                                         "clientInfo": {"name": "teste-windows", "version": "0"}}})
    ini = recv()
    check("servidor MCP responde ao initialize", "result" in ini, ini.get("result", {}).get("serverInfo"))
    send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    send({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    tools = recv().get("result", {}).get("tools", [])
    check("servidor MCP lista as ferramentas", len(tools) >= 70, len(tools))
    send({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "listar_clientes", "arguments": {}}})
    txt = recv()["result"]["content"][0]["text"]
    check("listar_clientes funciona (acentos certos)", "Nenhum cliente configurado" in txt and "�" not in txt, txt[:120])
    p.terminate()

# Painel: sobe, responde e encerra.
env = dict(os.environ, PAINEL_SEM_JANELA="1")
r = subprocess.run([str(PY), "-X", "utf8", str(INST / "painel.py"), "--sem-janela"], capture_output=True, text=True,
                   encoding="utf-8", timeout=90, env=env, cwd=str(INST))
check("painel sobe", "Painel no ar" in r.stdout, (r.stdout + r.stderr)[-300:])
est = {}
try:
    est = json.loads((INST / ".painel.json").read_text())
    req = urllib.request.Request(f"http://127.0.0.1:{est['porta']}/api/estado", headers={"X-Painel-Chave": est["chave"]})
    with urllib.request.urlopen(req, timeout=10) as resp:
        dados = json.loads(resp.read().decode("utf-8"))
    check("painel responde e se identifica como Windows", dados.get("sistema") == "windows"
          and dados.get("versao") == (INST / "VERSAO").read_text().strip(), {k: dados.get(k) for k in ("sistema", "versao")})
    check("painel enxerga o Claude Desktop ligado", dados.get("claude", {}).get("registrado") is True, dados.get("claude"))
    check("segundo plano disponível, e desligado até a pessoa ligar", dados.get("segundo_plano_disponivel") is True
          and dados.get("segundo_plano") is False)
    req = urllib.request.Request(f"http://127.0.0.1:{est['porta']}/", headers={})
    with urllib.request.urlopen(req, timeout=10) as resp:
        html = resp.read().decode("utf-8")
    check("janela do painel carrega", "Impera" in html)
except Exception as e:  # noqa: BLE001
    check("painel responde", False, repr(e))
r = subprocess.run([str(PY), "-X", "utf8", str(INST / "painel.py"), "--encerrar"], capture_output=True, text=True,
                   encoding="utf-8", timeout=60, cwd=str(INST))
time.sleep(1)
check("painel encerra", "Painel encerrado" in r.stdout and not (INST / ".painel.json").exists(), r.stdout.strip())

# ── segundo plano de verdade: início com o Windows, sem janela, uma instância só ──
import winreg  # noqa: E402
RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"


def inicio_com_windows():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN) as k:
            return winreg.QueryValueEx(k, "Impera Meta MCP")[0]
    except FileNotFoundError:
        return None


def estado():
    try:
        return json.loads((INST / ".painel.json").read_text())
    except (OSError, ValueError):
        return None


def api(est, rota, corpo=None, metodo="POST"):
    req = urllib.request.Request(f"http://127.0.0.1:{est['porta']}/api/{rota}", method=metodo,
                                 data=None if metodo == "GET" else json.dumps(corpo or {}).encode(),
                                 headers={"X-Painel-Chave": est["chave"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def no_ar(est):
    try:
        return bool(est) and api(est, "ping") == {"ok": True}
    except (OSError, ValueError):
        return False


def esperar(cond, segundos=40):
    fim = time.time() + segundos
    while time.time() < fim:
        if cond():
            return True
        time.sleep(0.5)
    return False


def painel(*args, timeout=90):
    return subprocess.run([str(PY), "-X", "utf8", str(INST / "painel.py"), *args], capture_output=True, text=True,
                          encoding="utf-8", timeout=timeout, env=env, cwd=str(INST))


SEM_CONSOLE = 0x08000000
servir = [str(PY), "-X", "utf8", str(INST / "painel.py"), "--servir", "--reaproveitar"]
try:
    check("sem ligar o segundo plano, nada inicia com o Windows", inicio_com_windows() is None, inicio_com_windows())
    painel("--sem-janela"); e1 = estado()
    api(e1, "segundo-plano", {"ativo": True})
    comando = inicio_com_windows() or ""
    check("ligar registra o painel para iniciar com o Windows, sem janela preta", "pythonw.exe" in comando and str(INST / "painel.py") in comando
          and len(comando) <= 260 and "SEGUNDO_PLANO=1" in (INST / ".env").read_text(encoding="utf-8"), comando)
    check("ligar não derruba o painel aberto", no_ar(e1) and api(e1, "estado", metodo="GET")["segundo_plano"] is True)

    # O computador desliga (o processo morre sem se despedir) e liga de novo: o Windows roda o comando registrado.
    subprocess.run(["taskkill", "/F", "/PID", str(e1["pid"])], capture_output=True)
    check("computador desligado: painel fora do ar", esperar(lambda: not no_ar(e1), 20))
    subprocess.Popen(comando, cwd=str(Path.home()), env={k: v for k, v in os.environ.items() if k != "PYTHONUTF8"})
    voltou = esperar(lambda: (estado() or {}).get("pid") not in (None, e1["pid"]) and no_ar(estado())); e2 = estado() or {}
    check("ao entrar no Windows, o painel volta sozinho, na mesma porta", voltou and e2.get("porta") == e1["porta"], {k: e2.get(k) for k in ("porta", "pid")})
    subprocess.run(comando, cwd=str(Path.home()), timeout=60)
    painel("--sem-janela")
    check("abrir o app usa o painel que já estava em segundo plano", estado() == e2 and no_ar(e2))

    # Uma porta, um painel: no Windows, SO_REUSEADDR deixaria dois escutarem juntos.
    p2 = subprocess.Popen(servir, cwd=str(INST), creationflags=SEM_CONSOLE)
    time.sleep(4)
    check("um painel novo espera o antigo soltar a porta", estado() == e2 and p2.poll() is None, estado())
    api(e2, "encerrar")
    assumiu = esperar(lambda: (estado() or {}).get("pid") not in (None, e2["pid"]) and no_ar(estado())); e3 = estado() or {}
    check("e assume a mesma porta e chave (a janela aberta continua valendo)", assumiu and (e3["porta"], e3["chave"]) == (e2["porta"], e2["chave"]))
    painel("--encerrar")

    # Fechar a janela: sem segundo plano o painel se encerra por ociosidade; com ele, não.
    p3 = subprocess.Popen(servir + ["--ocioso", "2"], cwd=str(INST), creationflags=SEM_CONSOLE)
    esperar(lambda: no_ar(estado())); e4 = estado(); time.sleep(14)
    check("com a janela fechada, o painel continua ativo", p3.poll() is None and no_ar(e4))
    api(e4, "segundo-plano", {"ativo": False})
    check("desligar tira o painel do início do Windows", inicio_com_windows() is None and "SEGUNDO_PLANO=0" in (INST / ".env").read_text(encoding="utf-8"))
    check("e, sem janela, o painel se encerra", esperar(lambda: p3.poll() is not None, 30))
    subprocess.run(comando, cwd=str(Path.home()), timeout=60)
    check("com segundo plano desligado, o comando de início não sobe nada", not no_ar(estado()))

    # Reinstalar por cima com segundo plano ligado corrige o comando de início.
    sys.path.insert(0, str(INST)); import painel as modulo  # noqa: E402
    modulo.configurar.gravar_env(modulo.configurar.ENV, {"SEGUNDO_PLANO": "1"})
    painel("--pos-atualizacao")
    check("atualizar com segundo plano ligado mantém o início com o Windows", (inicio_com_windows() or "").lower() == comando.lower(), inicio_com_windows())
    aviso = modulo._notificar_windows("Versão 9.9.9 disponível. Abra o app e clique em Atualizar agora.")
    check("aviso de versão nova aparece como notificação do Windows", aviso == "", aviso)
    descricao = subprocess.run(["powershell", "-NoProfile", "-Command", f"(Get-Item '{PY.with_name('pythonw.exe')}').VersionInfo.FileDescription"],
                               capture_output=True, text=True).stdout.strip()
    print(f"::notice title=nome no Gerenciador de Tarefas::{descricao or '(sem descrição: aparece o nome do arquivo)'}", flush=True)
except Exception as e:  # noqa: BLE001
    check("segundo plano", False, repr(e))
finally:
    if "--manter-inicio" not in sys.argv:  # o teste de desinstalação precisa do registro ligado
        painel("--sem-janela")
        try:
            api(estado(), "segundo-plano", {"ativo": False})
        except Exception as e:  # noqa: BLE001
            check("limpeza do segundo plano", False, repr(e))
    painel("--encerrar")

# Trava de arquivo da fila de escritas (no Windows, msvcrt em vez de fcntl).
r = subprocess.run([str(PY), "-X", "utf8", "-c", (
    "import sys, tempfile; sys.path.insert(0, sys.argv[1]); import protecao as p; d = tempfile.mkdtemp();"
    "a = p._reservar_vaga(d, 'k'); b = p._reservar_vaga(d, 'k');"
    "import json, pathlib; j = json.loads((pathlib.Path(d) / p.ARQUIVO_RITMO).read_text());"
    "print('ok' if b >= a + p.INTERVALO_ESCRITA - 0.01 and 'k' in j else 'ruim', a, b)"), str(INST)],
    capture_output=True, text=True, timeout=60)
check("fila de escritas com trava de arquivo funciona no Windows", r.stdout.startswith("ok"), (r.stdout + r.stderr)[-300:])

print(f"\n{sum(ok)}/{len(ok)} verificações passaram")
sys.exit(0 if all(ok) else 1)
