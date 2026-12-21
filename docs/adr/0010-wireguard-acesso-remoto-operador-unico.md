> [!NOTE]
> **NETRA · Navegação**
> [Visão](../../README.md) · [Documentação](../README.md) · [ADRs](README.md) · [ADR 0006](0006-gateway-acesso-remoto.md) · [Acesso remoto](../operations/ACESSO-REMOTO.md) · [Segurança](../../SECURITY.md)

# ADR 0010 — WireGuard como acesso remoto inicial de operador único

- **Status:** Proposto (depende de confirmação do mantenedor)
- **Data:** 2026-12-21
- **Decisão relacionada:** `GATE-01`, `GATE-10`, [ADR 0006](0006-gateway-acesso-remoto.md), [ADR 0009](0009-identidade-core-fixacao-chave.md)

## Contexto

O operador quer usar o app fora da rede local, hoje com **um único operador e um único Core**. O ADR 0006 define como caminho padrão um gateway reverso (Caddy/NGINX) com TLS público, exposto em `443/tcp`, o que exige domínio, certificado público, rate limit e monitoramento de um login exposto à internet.

## Decisão

Enquanto houver **um operador e um Core**, adotar **WireGuard** como acesso remoto inicial: o Core nunca é exposto; apenas `51820/udp` é encaminhado. O endereço do túnel entra no certificado local, e a identidade do Core continua fixada por chave pública (ADR 0009). O gateway reverso do ADR 0006 permanece o caminho para múltiplos usuários ou para quando o login precisar ser público.

## Consequências

**Positivas:** superfície exposta mínima (uma porta UDP que não responde sem chave), sem domínio nem certificado público, reaproveita a identidade e o login existentes.

**Negativas:** exige VPN ativa no celular, IP público alcançável (sem CGNAT) e gestão de chaves de peers; perder o aparelho exige revogar o peer. Não escala bem para muitos usuários.

**Pendências:** validação real, revogação documentada em runbook (`OPS-04`) e varredura de portas (`GATE-05`).
