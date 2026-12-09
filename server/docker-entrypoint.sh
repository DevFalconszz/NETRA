#!/bin/sh
set -eu

# Aplica migrações antes de iniciar. O volume de dados precisa ser gravável
# pelo usuário sem privilégios que executa o processo.
alembic upgrade head
exec "$@"
