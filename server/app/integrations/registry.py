"""Registro de integrações: como o Core aprende a falar com um sistema novo sem mudar o núcleo.

Cada sistema (pfSense, UniFi, e os que vierem) é uma ``IntegrationSpec``: dizem **como ler** (cliente somente leitura e
adaptador), **como resumir** a conexão e **como gerar o relatório de compatibilidade**. O Core cuida do resto, igual para
todos: cofre cifrado de credenciais, identidade do equipamento fixada, cache curto com isolamento de falhas, estados
explícitos, Central, terminal e testes de contrato.

Regras (verificadas em ``register``):
- o identificador (``kind``) é estável, em minúsculas, e não pode terminar em ``-actions`` (reservado às chaves de ação);
- ``make_client`` devolve um cliente que **só lê** (``get_json``), nunca um que escreva;
- ações em equipamentos **não** fazem parte de um adaptador de leitura: exigem entrada no catálogo do motor de ações,
  com camada de risco, senha, limites e auditoria (veja ``docs/development/ADAPTERS.md``).
"""

import importlib
import logging
import pkgutil
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

log = logging.getLogger("netra.integrations")
KIND = re.compile(r"[a-z][a-z0-9_]{0,29}\Z")
_REGISTRY: dict[str, "IntegrationSpec"] = {}
_loaded = False


@dataclass(frozen=True)
class IntegrationSpec:
    kind: str
    label: str
    # (Entry, timeout) -> cliente somente leitura (``get_json``)
    make_client: Callable[[Any, float], Any]
    # (cliente, Entry) -> adaptador com ``detect() -> versão|None`` e ``overview() -> dict``
    make_adapter: Callable[[Any, Any], Any]
    # (adaptador, overview) -> notas de contagem **sem valores sensíveis** (mostradas ao conectar)
    summarize: Callable[[Any, dict], list[str]]
    # (cliente, Entry) -> linhas do relatório de compatibilidade (use ``report.probe``)
    report: Callable[[Any, Any], list[dict]]
    clients: bool = False          # o adaptador também implementa ``clients()`` (sem MAC)
    local_account: bool = False    # aceita conta local (usuário e senha) em vez de chave de API
    actions: bool = False          # há ações no catálogo do motor de ações para este sistema
    core_api: bool = False         # coberto pelas rotas tipadas do contrato do Core (/integrations/<kind>)
    description: str = ""


def register(spec: IntegrationSpec) -> IntegrationSpec:
    if not isinstance(spec.kind, str) or not KIND.fullmatch(spec.kind):
        raise ValueError("kind inválido: use minúsculas, números e '_' (até 30 caracteres, começando por letra).")
    if not spec.label or not isinstance(spec.label, str):
        raise ValueError("label obrigatório.")
    for name in ("make_client", "make_adapter", "summarize", "report"):
        if not callable(getattr(spec, name)):
            raise ValueError(f"{name} deve ser uma função.")
    existing = _REGISTRY.get(spec.kind)
    if existing is not None and existing is not spec:
        raise ValueError(f"Já existe uma integração registrada como '{spec.kind}'.")
    _REGISTRY[spec.kind] = spec
    return spec


def unregister(kind: str) -> None:
    """Uso em testes."""
    _REGISTRY.pop(kind, None)


def load_contrib(package: str = "app.integrations.contrib") -> list[str]:
    """Importa os módulos do pacote de contribuidores; um módulo com defeito é registrado no log e **não** derruba o Core."""
    loaded: list[str] = []
    try:
        pkg = importlib.import_module(package)
    except ImportError:
        return loaded
    for info in pkgutil.iter_modules(pkg.__path__):
        if info.name.startswith("_"):
            continue
        try:
            importlib.import_module(f"{package}.{info.name}")
            loaded.append(info.name)
        except Exception:   # noqa: BLE001 — isolamento: uma integração quebrada não afeta as demais
            log.exception("Integração de contribuidor '%s' não pôde ser carregada.", info.name)
    return loaded


def _ensure() -> None:
    global _loaded
    if _loaded:
        return
    _loaded = True
    from app.integrations import builtin  # noqa: F401  — registra pfSense e UniFi

    load_contrib()


def get(kind: str) -> IntegrationSpec | None:
    _ensure()
    return _REGISTRY.get(kind)


def require(kind: str) -> IntegrationSpec:
    spec = get(kind)
    if spec is None:
        raise KeyError(kind)
    return spec


def kinds(core_api_only: bool = False) -> tuple[str, ...]:
    _ensure()
    return tuple(k for k, s in _REGISTRY.items() if s.core_api or not core_api_only)
