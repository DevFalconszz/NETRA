"""Repositórios read-only do Core.

Consultas puras: recebem uma `Session` e filtros, não conhecem HTTP. A camada de
API valida parâmetros e converte para os schemas do contrato.
"""
