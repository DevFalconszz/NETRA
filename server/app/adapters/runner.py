"""Execução controlada de leituras síncronas de um adaptador experimental.

O deadline limita a espera do chamador, não interrompe uma thread bloqueada.
Enquanto uma chamada expirada ainda executa, novas leituras desse executor são
recusadas. Cada instância deve corresponder a uma única fonte.
"""

import logging
import math
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout

from app.adapters.contracts import (
    AdapterAuthError,
    AdapterCapabilities,
    AdapterDataError,
    AdapterHealth,
    AdapterTimeout,
    AdapterUnavailable,
    AdapterUnsupported,
    Asset,
    Incident,
    MetricSample,
    ReadOnlyAdapter,
)

_OPERATIONS = frozenset({"health", "capabilities", "list_assets", "get_asset", "read_metrics", "list_incidents"})
_SAFE_ERRORS = (AdapterUnavailable, AdapterAuthError, AdapterTimeout, AdapterDataError, AdapterUnsupported)
_logger = logging.getLogger("netra.adapters")


def _number(value, *, minimum: float, maximum: float) -> bool:
    return (not isinstance(value, bool) and isinstance(value, (float, int))
            and math.isfinite(value) and minimum <= value <= maximum)


def _valid_result(operation: str, result) -> bool:
    if operation == "health":
        return isinstance(result, AdapterHealth)
    if operation == "capabilities":
        return isinstance(result, AdapterCapabilities)
    if operation == "get_asset":
        return result is None or isinstance(result, Asset)
    expected = {"list_assets": Asset, "read_metrics": MetricSample, "list_incidents": Incident}[operation]
    return isinstance(result, list) and all(isinstance(item, expected) for item in result)


class AdapterRunner:
    """Serializa uma fonte e limita espera total e tentativas.

    `timeout_seconds` é o orçamento total, incluindo backoff. Somente
    AdapterUnavailable concluído é repetido. Timeout nunca é repetido, pois a
    chamada original pode continuar ativa. Não cria adaptadores nem os conecta.
    """

    def __init__(self, adapter: ReadOnlyAdapter, *, max_attempts: int = 2, backoff_seconds: float = 0.1):
        if not isinstance(adapter, ReadOnlyAdapter):
            raise TypeError("Adaptador deve implementar ReadOnlyAdapter.")
        if isinstance(max_attempts, bool) or not isinstance(max_attempts, int) or not 1 <= max_attempts <= 3:
            raise ValueError("max_attempts deve estar entre 1 e 3.")
        if not _number(backoff_seconds, minimum=0, maximum=5):
            raise ValueError("backoff_seconds deve estar entre 0 e 5.")
        self._adapter = adapter
        self._attempts = max_attempts
        self._backoff = backoff_seconds
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="netra-adapter")
        self._lock = threading.Lock()
        self._closed = False

    def run(self, operation: str, *args, timeout_seconds: float):
        if operation not in _OPERATIONS:
            raise ValueError("Operação de leitura desconhecida.")
        if not _number(timeout_seconds, minimum=0.001, maximum=300):
            raise ValueError("timeout_seconds deve estar entre 0,001 e 300.")
        if not self._lock.acquire(blocking=False):
            _logger.warning("adapter_busy", extra={"event": "adapter_busy"})
            raise AdapterUnavailable()
        deferred_release = False
        try:
            if self._closed:
                raise RuntimeError("Executor encerrado.")
            deadline = time.monotonic() + timeout_seconds
            for attempt in range(self._attempts):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    _logger.warning("adapter_timeout", extra={"event": "adapter_timeout"})
                    raise AdapterTimeout()
                future = self._executor.submit(getattr(self._adapter, operation), *args, timeout_seconds=remaining)
                try:
                    result = future.result(timeout=remaining)
                except FutureTimeout:
                    # A tarefa pode continuar: não liberar a fonte até terminar.
                    deferred_release = True
                    future.add_done_callback(lambda _: self._lock.release())
                    _logger.warning("adapter_timeout", extra={"event": "adapter_timeout"})
                    raise AdapterTimeout() from None
                except AdapterUnavailable:
                    if attempt + 1 >= self._attempts:
                        _logger.warning("adapter_unavailable", extra={"event": "adapter_unavailable"})
                        raise AdapterUnavailable() from None
                    delay = self._backoff * (2 ** attempt)
                    if delay >= deadline - time.monotonic():
                        _logger.warning("adapter_timeout", extra={"event": "adapter_timeout"})
                        raise AdapterTimeout() from None
                    _logger.info("adapter_retry", extra={"event": "adapter_retry"})
                    time.sleep(delay)
                except _SAFE_ERRORS as exc:
                    _logger.warning("adapter_failure", extra={"event": "adapter_failure"})
                    raise type(exc)() from None
                except Exception:
                    # Nunca registrar mensagem, argumentos, traceback ou payload do fornecedor.
                    _logger.warning("adapter_data_error", extra={"event": "adapter_data_error"})
                    raise AdapterDataError() from None
                else:
                    if not _valid_result(operation, result):
                        _logger.warning("adapter_data_error", extra={"event": "adapter_data_error"})
                        raise AdapterDataError()
                    if operation == "read_metrics":
                        try:
                            # model_copy/model_construct podem contornar validadores.
                            result = [MetricSample.model_validate(item.model_dump()) for item in result]
                        except Exception:
                            _logger.warning("adapter_data_error", extra={"event": "adapter_data_error"})
                            raise AdapterDataError() from None
                    _logger.info("adapter_success", extra={"event": "adapter_success"})
                    return result
            raise AdapterUnavailable()
        finally:
            if not deferred_release:
                self._lock.release()

    def close(self) -> None:
        """Não cancela uma operação já em execução; chame após interromper o uso."""
        self._closed = True
        self._executor.shutdown(wait=False, cancel_futures=True)

    @property
    def busy(self) -> bool:
        """Indica chamada em andamento, inclusive após timeout do chamador."""
        return self._lock.locked()
