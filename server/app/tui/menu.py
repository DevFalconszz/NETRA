"""Menu ASCII colorido do NETRA: setas ou números, atalho de uma tecla por item, ``Esc``/``q`` volta ou sai."""

from types import SimpleNamespace

from app.tui import commands as cmd
from app.tui.ansi import Ui, clear, read_key
from app.tui.client import CentralClient, CliError
from app.version import VERSION

LOGO = [r" _   _ _____ _____ ____      _    ", r"| \ | | ____|_   _|  _ \    / \   ", r"|  \| |  _|   | | | |_) |  / _ \  ",
        r"| |\  | |___  | | |  _ <  / ___ \ ", "|_| \\_|_____| |_| |_| \\_\\/_/   \\_\\"]
GRADIENT = ("ok", "acc", "sky", "violet", "violet")


class Menu:
    def __init__(self, client: CentralClient, ui: Ui, out, keys=read_key, ask=input):
        self.client, self.ui, self.out, self.keys, self.ask = client, ui, out, keys, ask

    # ---- desenho ----
    def _write(self, lines: list[str]) -> None:
        self.out.write("\n".join(lines) + "\n")
        self.out.flush()

    def _header(self) -> list[str]:
        ui = self.ui
        lines = [ui.paint(row, "bold", GRADIENT[i]) for i, row in enumerate(LOGO)] if ui.width >= 60 else [ui.paint("NETRA", "bold", "acc")]
        lines.append(ui.paint(f"Central de Comando no terminal · {VERSION}", "grey"))
        return lines

    def _status_line(self) -> str:
        try:
            d = cmd.data_status(self.client, None)
        except CliError as error:
            return self.ui.dot("bad") + " " + str(error)
        core, mode = d["state"]["core"], d["mode"]["mode"]
        parts = [f"{self.ui.dot('ok' if core['healthy'] else 'warn')} Core " + ("ligado" if core["running"] else "parado")]
        parts += [f"{self.ui.dot(cmd._level(r['state']))} {r['name']}" for r in d["integrations"]]
        parts.append(f"{self.ui.dot('warn' if mode == 'interactive' else 'ok')} " + ("INTERAÇÃO" if mode == "interactive" else "somente leitura"))
        if d["update"]["available"]:
            parts.append(f"{self.ui.dot('warn')} atualização {d['update']['latest']['version']}")
        return "   ".join(parts)

    def _items(self, items, selected: int) -> list[str]:
        mark = "›" if self.ui.unicode else ">"
        rows = []
        for index, (key, label, _) in enumerate(items):
            row = f"{self.ui.paint('[' + key.upper() + ']', 'bold', 'acc')} " + (self.ui.paint(label, "bold", "white") if index == selected else label)
            rows.append((" " + self.ui.paint(mark, "bold", "ok") + " " + row) if index == selected else "   " + row)
        return rows

    def _show(self, title: str, lines: list[str], wait: bool = True) -> None:
        if self.ui.color:
            clear(self.out)
        self._write(self.ui.framed(lines, title))
        if wait:
            self.out.write(self.ui.paint("\nPressione uma tecla para voltar…", "grey") + "\n")
            self.out.flush()
            self.keys()

    # ---- ações ----
    def _do(self, name: str, **kwargs):
        args = SimpleNamespace(**kwargs)
        data_fn, text_fn = cmd.COMMANDS[name]
        try:
            self._show(name.capitalize(), text_fn(self.ui, data_fn(self.client, args)))
        except CliError as error:
            self._show("Erro", [self.ui.paint(str(error), "bad")])

    def _connect(self, kind: str) -> None:
        url = self.ask(f"Endereço do {kind} (https://IP:PORTA): ").strip()
        user = self.ask("Usuário da conta local somente leitura (vazio = chave de API): ").strip() if kind == "unifi" else ""
        self._do("integracao", acao="conectar", tipo=kind, url=url, usuario=user or None, pin=None, site=None, segredo_env=None, sim=False)

    def _interaction(self) -> None:
        try:
            catalog = self.client.call("GET", "/api/mode")["actions"]
        except CliError as error:
            return self._show("Erro", [str(error)])
        self._show("Ações disponíveis", [f"{a['id']}  [{a['tier']}]  {a['title']}" for a in catalog], wait=False)
        self.out.write(self.ui.paint("O modo de interação permite ALTERAR equipamentos (com senha, confirmação e limites).\n", "warn"))
        chosen = self.ask("IDs das ações a habilitar (separados por espaço; vazio cancela): ").split()
        if not chosen:
            return
        if self.ask("Digite ENTENDI para ativar o modo de interação: ").strip() != "ENTENDI":
            return self._show("Cancelado", ["Nada foi alterado."])
        self._do("modo", acao="interacao", acao_id=chosen, confirmo=True)

    def _sub(self, title: str, items) -> None:
        self._loop(title, items + [("0", "Voltar", None)], root=False)

    def _loop(self, title: str, items, root: bool) -> int:
        selected = 0
        while True:
            if self.ui.color:
                clear(self.out)
            lines = self._header() if root else [self.ui.paint(title, "bold", "acc")]
            if root:
                lines += ["", self._status_line()]
            lines += ["", *self._items(items, selected), "", self.ui.paint("↑/↓ ou letra · Enter escolhe · Esc " + ("sai" if root else "volta"), "grey")]
            self._write(lines)
            key = self.keys()
            if key in ("q", "esc") or (not root and key == "0"):
                return 0
            if key == "up":
                selected = (selected - 1) % len(items)
            elif key == "down":
                selected = (selected + 1) % len(items)
            else:
                picked = next((i for i, (k, _, _) in enumerate(items) if k == key), None) if key != "enter" else selected
                if picked is None:
                    continue
                selected = picked
                action = items[picked][2]
                if action is None:
                    return 0
                if action == "quit":
                    return 0
                try:
                    action()
                except (EOFError, KeyboardInterrupt):
                    return 0

    def run(self) -> int:
        d = self._do
        core = [("i", "Iniciar", lambda: d("core", acao="iniciar")), ("p", "Parar", lambda: d("core", acao="parar")),
                ("r", "Reiniciar", lambda: d("core", acao="reiniciar")), ("s", "Ver estado", lambda: d("core", acao="status"))]
        integ = [("l", "Listar", lambda: d("integracao", acao="listar", tipo=None)), ("t", "Testar todas", lambda: d("integracao", acao="testar", tipo=None)),
                 ("f", "Conectar pfSense", lambda: self._connect("pfsense")), ("u", "Conectar UniFi", lambda: self._connect("unifi")),
                 ("o", "Relatório pfSense", lambda: d("integracao", acao="relatorio", tipo="pfsense")),
                 ("w", "Relatório UniFi", lambda: d("integracao", acao="relatorio", tipo="unifi"))]
        mode = [("v", "Ver modo e ações", lambda: d("modo", acao="ver")), ("k", "Voltar ao somente leitura (kill switch)", lambda: d("modo", acao="leitura")),
                ("a", "Ativar modo de interação…", self._interaction), ("h", "Histórico de ações", lambda: d("historico"))]
        update = [("v", "Verificar agora", lambda: d("atualizar", acao="verificar", sim=False)),
                  ("i", "Instalar versão nova", lambda: d("atualizar", acao="instalar", sim=False)),
                  ("l", "Ligar verificação automática", lambda: d("atualizar", acao="auto-ligar", sim=False)),
                  ("d", "Desligar verificação automática", lambda: d("atualizar", acao="auto-desligar", sim=False))]
        backup = [("c", "Criar backup cifrado", lambda: d("backup", acao="criar", senha_env=None, sem_tls=False)), ("l", "Listar backups", lambda: d("backup", acao="listar"))]
        root = [("s", "Status geral", lambda: d("status")), ("r", "Rede ao vivo", lambda: d("rede")),
                ("c", "Core  ▸", lambda: self._sub("Core", core)), ("i", "Integrações  ▸", lambda: self._sub("Integrações", integ)),
                ("m", "Modo de operação  ▸", lambda: self._sub("Modo de operação", mode)),
                ("a", "Atualizações  ▸", lambda: self._sub("Atualizações", update)), ("b", "Backup  ▸", lambda: self._sub("Backup", backup)),
                ("d", "Diagnóstico da instalação", lambda: d("diagnostico")), ("l", "Logs do Core", lambda: d("logs", linhas=40)), ("p", "Abrir painel web (visual)", lambda: d("painel", sem_abrir=False)),
                ("q", "Sair", "quit")]
        return self._loop("NETRA", root, root=True)

