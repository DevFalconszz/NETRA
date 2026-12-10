"""Retenção manual de métricas; simulação é o padrão, nunca executa no scheduler."""

import argparse
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.db import engine
from app.models import AuditAction, AuditEvent, AuditResult, MetricSample

MIN_DAYS = 7
MAX_DAYS = 3650


def purge_metrics(db: Session, *, days: int = 7, apply: bool = False, now: datetime | None = None) -> int:
    """Conta ou remove amostras antes do corte por captured_at, com auditoria."""
    if isinstance(days, bool) or not isinstance(days, int) or not MIN_DAYS <= days <= MAX_DAYS:
        raise ValueError("Retenção deve ser de 7 a 3650 dias inteiros.")
    if not isinstance(apply, bool):
        raise ValueError("apply deve ser booleano.")
    if db.get_bind().dialect.name != "sqlite":
        raise ValueError("Retenção experimental disponível apenas para SQLite.")
    now = now if now is not None else datetime.now(timezone.utc)
    if not isinstance(now, datetime) or now.utcoffset() is None:
        raise ValueError("Horário de referência exige fuso.")
    cutoff = (now.astimezone(timezone.utc) - timedelta(days=days)).replace(tzinfo=None)
    condition = MetricSample.captured_at < cutoff
    if not apply:
        return db.scalar(select(func.count()).select_from(MetricSample).where(condition)) or 0
    try:
        count = db.execute(delete(MetricSample).where(condition)).rowcount
        db.add(AuditEvent(action=AuditAction.config_change, resource_type="metric_retention",
                          result=AuditResult.success, trace_id="metric-retention"))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return count


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Simula ou aplica retenção manual de métricas.")
    parser.add_argument("--days", type=int, default=7, help="retenção em dias (mínimo 7)")
    parser.add_argument("--apply", action="store_true", help="confirma remoção permanente")
    args = parser.parse_args(argv)
    with Session(engine) as db:
        try:
            count = purge_metrics(db, days=args.days, apply=args.apply)
        except ValueError as exc:
            print(f"Retenção inválida: {exc}")
            return 2
    print(f"{'Removidas' if args.apply else 'Simulação, seriam removidas'}: {count} amostra(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
