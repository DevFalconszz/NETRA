"""Retenção explícita de auditoria; padrão é simulação sem apagar dados.

Uso (da pasta `server/`, após migrações):

    python -m app.audit_retention            # simula
    python -m app.audit_retention --apply    # remove eventos antigos
"""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db import engine
from app.models import AuditAction, AuditEvent, AuditResult

MINIMUM_DAYS = 30
MAXIMUM_DAYS = 3650


def _storage_time(value: datetime) -> datetime:
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def purge_audit_events(
    db: Session,
    *,
    retention_days: int,
    apply: bool = False,
    now: datetime | None = None,
) -> int:
    """Conta ou remove eventos anteriores à janela de retenção.

    Nunca remove eventos mais novos que o mínimo de 30 dias. A simulação é o
    padrão; `apply=True` remove os eventos e registra a manutenção na auditoria.
    """
    if isinstance(retention_days, bool) or not isinstance(retention_days, int):
        raise ValueError("retention_days deve ser inteiro.")
    if not MINIMUM_DAYS <= retention_days <= MAXIMUM_DAYS:
        raise ValueError(f"retention_days deve estar entre {MINIMUM_DAYS} e {MAXIMUM_DAYS}.")
    cutoff = _storage_time((now or datetime.now(timezone.utc)) - timedelta(days=retention_days))
    condition = AuditEvent.created_at < cutoff
    if not apply:
        return db.scalar(select(func.count()).select_from(AuditEvent).where(condition)) or 0
    removed = db.execute(delete(AuditEvent).where(condition)).rowcount
    if removed:
        db.add(AuditEvent(action=AuditAction.config_change, resource_type="audit_retention",
                          result=AuditResult.success, trace_id="audit-retention"))
    db.commit()
    return removed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Remove eventos de auditoria além da retenção.")
    parser.add_argument("--apply", action="store_true", help="confirma a remoção; sem isso apenas simula")
    parser.add_argument("--days", type=int, default=None, help="sobrescreve NETRA_AUDIT_RETENTION_DAYS")
    args = parser.parse_args(argv)
    days = args.days if args.days is not None else get_settings().audit_retention_days
    with Session(engine) as db:
        try:
            count = purge_audit_events(db, retention_days=days, apply=args.apply)
        except ValueError as exc:
            print(f"Retenção inválida: {exc}")
            return 2
    if args.apply:
        print(f"Eventos de auditoria removidos: {count}.")
    else:
        print(f"Simulação: {count} evento(s) seriam removidos. Use --apply para confirmar.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
