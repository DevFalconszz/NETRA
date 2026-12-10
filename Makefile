.DEFAULT_GOAL := help

# Execute a partir da raiz. Sobrescreva VENV ou PYTHON quando necessário.
VENV ?= .venv
PYTHON ?= $(abspath $(VENV)/bin/python)

.PHONY: help install lint test coverage benchmark fixtures contract compatibility docs-check check

help:
	@printf '%s\n' \
	  'make install        Cria/reutiliza o ambiente virtual e instala server[dev]' \
	  'make lint           Verifica o código Python com Ruff' \
	  'make test           Executa os testes do Core' \
	  'make coverage       Testes com cobertura de linhas e ramos (mínimo provisório 85%)' \
	  'make benchmark      Medição sequencial local com 200 ativos sintéticos' \
	  'make fixtures       Valida as fixtures sintéticas' \
	  'make contract       Valida contrato, exemplos e paridade' \
	  'make compatibility  Testa o gate de compatibilidade (requer oasdiff)' \
	  'make docs-check     Verifica links locais e estrutura básica HTML' \
	  'make check          Executa lint, docs, fixtures, contrato e testes do Core'

install:
	python3 -m venv "$(VENV)"
	"$(PYTHON)" -m pip install -e './server[dev]'

lint:
	"$(PYTHON)" -m ruff check server scripts contracts/fixtures/validate.py

test:
	cd server && "$(abspath $(PYTHON))" -m pytest

coverage:
	cd server && "$(abspath $(PYTHON))" -m pytest --cov=app --cov-branch --cov-report=term-missing --cov-fail-under=85

benchmark:
	cd server && "$(abspath $(PYTHON))" -m app.qa.benchmark

fixtures:
	"$(PYTHON)" contracts/fixtures/validate.py

contract:
	"$(PYTHON)" scripts/check_contracts.py

compatibility:
	"$(PYTHON)" scripts/test_api_compatibility.py

docs-check:
	"$(PYTHON)" scripts/check_docs.py

check:
	$(MAKE) lint
	$(MAKE) docs-check
	$(MAKE) fixtures
	$(MAKE) contract
	$(MAKE) test
