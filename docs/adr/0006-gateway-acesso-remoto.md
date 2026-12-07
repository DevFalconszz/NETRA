> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/architecture/README.md) · [Threat model](https://github.com/DevFalconszz/netra/blob/main/docs/security/THREAT-MODEL.md) · [Backlog](https://github.com/DevFalconszz/netra/blob/main/docs/TODO.md)

# ADR 0006 — Gateway reverso com TLS e auth da aplicação

- **Status:** Aceito
- **Data:** 2026-12-07
- **Decisão relacionada:** `ARCH-05`, `GATE-01`, `GATE-02`, `GATE-03`

## Contexto

O NETRA é mobile-first e precisa ser acessado fora da rede local sem expor consoles administrativos. O [threat model](../security/THREAT-MODEL.md) exige TLS, autenticação, rate limit e superfície mínima.

As opções consideradas:

1. **WireGuard** como VPN de acesso.
2. **Gateway reverso** (Caddy/NGINX) com TLS e auth da aplicação.
3. **Túnel gerenciado** (Cloudflare Tunnel, Tailscale, similar).
4. **Exposição direta** da API.

## Decisão

O [ADR 0007](0007-master-client.md) esclarece que Gateway é uma camada lógica e que o acesso local poderá usar HTTPS no Core ou um proxy. A decisão abaixo continua vigente para **acesso remoto**, não implica que exista gateway implementado nem obriga exposição pública para operação local.

Adotar **gateway reverso com TLS automático** como caminho padrão de acesso remoto, mantendo **WireGuard como opção documentada para administração**.

| Item | Decisão |
|:--|:--|
| Componente | Caddy como gateway padrão; NGINX aceitável. |
| TLS | Certificado público automático (ACME) ou certificado interno documentado. |
| Exposição | Apenas `443/tcp` para o gateway; API não escuta na internet. |
| Auth | Token da aplicação validado no Core; gateway não substitui authz. |
| Rate limit | No gateway, por IP e por rota sensível. |
| Headers | HSTS, `X-Content-Type-Options`, `Referrer-Policy`, CSP quando houver web. |
| Console administrativo | Nunca exposto; acesso via WireGuard ou rede local. |
| App | Continua usando `https://<host>`; sem VPN obrigatória. |
| Túnel gerenciado | Não é padrão; pode ser avaliado como opção de deploy. |
| mTLS | Fora do 1.0; avaliar se o risco justificar. |

**Fluxo**

```text
App → HTTPS 443 → Caddy (TLS, rate limit) → Core API (auth + authz) → dados
Admin → WireGuard → rede local → consoles administrativos
```

## Consequências

**Positivas**

- Experiência móvel simples: sem VPN para o usuário final.
- TLS automatizado e renovação menos manual.
- Superfície exposta pequena: só o gateway.
- Authz permanece no Core, testável de forma independente.
- WireGuard disponível para o caminho administrativo.

**Negativas**

- Login fica exposto à internet; exige rate limit e monitoramento.
- Gateway vira ponto de falha e de configuração crítica.
- Certificado público exige domínio e DNS corretos.
- Caddy adiciona uma peça a operar.

**Mitigações**

| Risco | Mitigação |
|:--|:--|
| Força bruta | Rate limit, atraso progressivo, alerta (`SEC-07`). |
| Configuração frouxa | Checklist de hardening e revisão (`SEC-10`). |
| Certificado expirado | Renovação automática e alerta. |
| Gateway comprometido | Container non-root, atualização e menor privilégio. |
| Exposição acidental de console | Firewall nega tudo, exceto 443. |

## Alternativas consideradas

| Alternativa | Por que não como padrão |
|:--|:--|
| **Somente WireGuard** | Mais seguro, mas exige VPN no celular e aumenta atrito para Ana. |
| **Túnel gerenciado** | Dependência de terceiro e modelo de confiança diferente. |
| **Exposição direta da API** | Superfície maior, sem camada de borda. |
| **mTLS no app** | Distribuição e renovação de certificado complicam o MVP. |

## Critérios de revisão

Reavaliar se:

- o produto exigir acesso sem domínio público;
- o risco de login exposto se mostrar inaceitável;
- mTLS ou passkeys reduzirem o atrito;
- um túnel gerenciado for requisito de clientes.

> Implementação: `GATE-01` a `GATE-10`. Testes: `QA-06`, `GATE-08`. Hardening: `SEC-10`.
