> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/architecture/README.md) · [Backlog](https://github.com/DevFalconszz/netra/blob/main/docs/TODO.md) · [Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md)

# ADR 0003 — Autenticação com sessão opaca e refresh rotativo

- **Status:** Aceito
- **Data:** 2026-12-07
- **Decisão relacionada:** `ARCH-03`, `SEC-04`, `CORE-11`, `MOB-05`

## Contexto

O MVP tem um app Android, um Core auto-hospedado e um único operador por instância. Precisamos de:

- login simples no celular;
- revogação imediata em caso de perda do aparelho;
- expiração curta sem forçar login a cada minuto;
- autorização por papel (`admin`, `viewer`);
- nenhuma dependência de provedor externo de identidade.

JWT foi considerado, mas validação offline não é necessária e revogação de JWT exige lista de bloqueio, o que reintroduz consulta ao banco.

## Decisão

O [ADR 0007](0007-master-client.md) complementa esta decisão: sessões e contas pertencem a cada Core Master; seleção e verificação TLS antecedem o login. Os prazos e a estratégia abaixo permanecem vigentes. Os endpoints HTTP existem em caráter experimental; o cliente Android guarda os tokens cifrados com chave do Keystore (testado na JVM, ainda não validado em aparelho) e ainda não tem vínculo de identidade validado.

Adotar **token de acesso opaco + refresh token rotativo**, ambos aleatórios e armazenados apenas como hash no banco.

| Item | Decisão |
|:--|:--|
| Access token | 32 bytes aleatórios, válido por **15 minutos**. |
| Refresh token | 32 bytes aleatórios, válido por **30 dias**, rotacionado a cada uso. |
| Armazenamento | SHA-256 do token em `SESSION`; token em claro só no cliente. |
| Cliente Android | Access e refresh no **Android Keystore**; nunca em `SharedPreferences` puro. |
| Transporte | `Authorization: Bearer <access>` sobre TLS (ou `localhost` em dev). |
| Revogação | `revoked_at` na sessão; logout e “sair de todos os dispositivos” revogam. |
| Senha | Argon2id com parâmetros documentados e salt por usuário. |
| Papéis | `admin` e `viewer`; autorização negada por padrão. |
| Rate limit | Login limitado por origem e usuário; atraso progressivo permanece planejado. |

**Fluxo**

```text
login → access(15m) + refresh(30d)
requisição → valida hash do access → autoriza
access expirado → POST /auth/refresh com refresh
refresh válido → rotaciona refresh e emite novo access
logout → revoga sessão
```

## Consequências

**Positivas**

- Revogação imediata e simples.
- Sem segredo de assinatura JWT para gerenciar.
- Sessão auditável no banco.
- Refresh rotativo reduz janela de reutilização de token roubado.

**Negativas**

- Toda requisição faz consulta ao banco (aceitável no MVP single-node).
- Cliente precisa implementar renovação e tratar `401`.
- Roubo de refresh token ainda é possível; mitigado por TLS, rotação e detecção de reuso.
- Não há validação offline; não é requisito do produto.

**Riscos e mitigação**

| Risco | Mitigação |
|:--|:--|
| Token em log | Nunca logar cabeçalho `Authorization`; redigir. |
| Reuso de refresh | Rotação invalida o anterior; reuso revoga a cadeia. |
| Força bruta | Rate limit, atraso progressivo e alerta. |
| Aparelho perdido | Revogação por sessão e por usuário. |

## Alternativas consideradas

| Alternativa | Por que não |
|:--|:--|
| **JWT de acesso + refresh** | Revogação exige blocklist; complexidade sem benefício no MVP. |
| **Sessão em cookie** | Funciona bem no site, mas atrito no app nativo e CSRF extra. |
| **OIDC / SSO** | Excesso para single-tenant e uma pessoa operando. |
| **API key fixa** | Sem expiração, sem revogação granular, inadequada. |

## Critérios de revisão

Reavaliar este ADR se:

- o produto passar a multi-tenant ou SSO;
- houver necessidade de validação offline;
- o volume de requisições tornar a consulta de sessão um gargalo;
- MFA entrar no escopo.

> Implementação: `CORE-11`, `CORE-12`, `SEC-05`, `MOB-05`. Testes de abuso em `SEC-07` e `QA-06`.
