"""Scheduler experimental em memória para leitura sintética de inventário.

Não é iniciado pela aplicação, não persiste resultados nem coordena processos.
"""

import logging
import random
import threading
from uuid import UUID

from app.adapters.contracts import AdapterAuthError, AdapterError
from app.adapters.mock import MockAdapter
from app.adapters.runner import AdapterRunner
from app.sentinel.polling import PollingPolicy

_logger = logging.getLogger("netra.sentinel")
_registry_lock = threading.Lock()
_registry: dict[UUID, "SyntheticScheduler"] = {}


class SyntheticScheduler:
    """Um worker por fonte mock; exclusão por identificador no processo atual.

    A instância é de uso único. Após parada com chamada bloqueada, a reserva
    permanece até a thread do adaptador terminar; não cancela E/S bloqueada.
    """

    def __init__(self, source_id: UUID, adapter: MockAdapter, policy: PollingPolicy = PollingPolicy()):
        if not isinstance(source_id, UUID) or not isinstance(adapter, MockAdapter) or not isinstance(policy, PollingPolicy):
            raise ValueError("Fonte UUID, adaptador mock e política válidos são obrigatórios.")
        self._source_id = source_id
        self._policy = policy
        self._runner = AdapterRunner(adapter)
        self._stop = threading.Event()
        self._lifecycle = threading.Lock()
        self._thread: threading.Thread | None = None
        self._started = False

    def start(self) -> None:
        """Reserva a fonte no processo e inicia o primeiro ciclo imediatamente."""
        with self._lifecycle, _registry_lock:
            if self._started:
                raise RuntimeError("Scheduler já iniciado ou encerrado.")
            for key, entry in list(_registry.items()):
                if entry._thread is not None and not entry._thread.is_alive() and not entry._runner.busy:
                    del _registry[key]
            previous = _registry.get(self._source_id)
            if previous is not None:
                raise RuntimeError("Fonte já reservada neste processo.")
            self._thread = threading.Thread(target=self._run, name="netra-synthetic-scheduler", daemon=True)
            _registry[self._source_id] = self
            self._started = True
            try:
                self._thread.start()
            except BaseException:
                del _registry[self._source_id]
                self._runner.close()
                raise

    def _run(self) -> None:
        failures = 0
        try:
            while not self._stop.is_set():
                try:
                    self._runner.run("list_assets", timeout_seconds=self._policy.timeout_seconds)
                except AdapterAuthError:
                    _logger.warning("synthetic_cycle_auth_paused", extra={"event": "synthetic_cycle_auth_paused"})
                    break
                except AdapterError:
                    failures += 1
                    _logger.warning("synthetic_cycle_failed", extra={"event": "synthetic_cycle_failed"})
                except Exception:
                    _logger.error("synthetic_scheduler_failed", extra={"event": "synthetic_scheduler_failed"})
                    break
                else:
                    failures = 0
                    _logger.info("synthetic_cycle_ok", extra={"event": "synthetic_cycle_ok"})
                delay = self._policy.next_delay_seconds(consecutive_failures=failures, jitter_sample=random.random())
                if self._stop.wait(delay):
                    break
        finally:
            self._runner.close()

    def stop(self, *, timeout_seconds: float = 1) -> bool:
        """Solicita parada; True se o worker terminou (não garante fim de E/S bloqueada)."""
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)) or not 0 <= timeout_seconds <= 300:
            raise ValueError("timeout_seconds deve estar entre 0 e 300.")
        with self._lifecycle:
            self._stop.set()
            thread = self._thread
            if thread is None:
                self._started = True
                self._runner.close()
                return True
        thread.join(timeout=timeout_seconds)
        return not thread.is_alive()
