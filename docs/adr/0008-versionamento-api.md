> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../../README.md) · [Contratos](../../contracts/README.md) · [Arquitetura](../architecture/README.md) · [Backlog](../TODO.md) · [ADRs](README.md)

# ADR 0008 — Versionamento e compatibilidade da API

- **Status:** Aceito como política de arquitetura; gate básico em pull requests implementado, política de releases ainda pendente.
- **Data:** 2026-12-07
- **Tarefa:** `ARCH-07`; implementação e verificação contínua: `CON-07`.

## Contexto

O Core Master e o Android podem ser atualizados em momentos diferentes. O contrato proposto está em `contracts/openapi.yaml`, com prefixo `/api/v1`, `info.version` `0.1.0` e formato OpenAPI `3.0.3`. Parte das operações ainda não existe; essas versões não indicam que a API esteja pronta ou tenha garantia de estabilidade de produção.

## Decisão

1. O prefixo `/api/v1` identifica a **geração principal da interface HTTP**, não a versão do aplicativo, do servidor, do schema de banco ou do formato OpenAPI. Uma quebra incompatível publicada requer uma nova geração, por exemplo `/api/v2`, salvo resposta emergencial de segurança explicitamente documentada.
2. `info.version` identifica a revisão do contrato e seguirá `MAJOR.MINOR.PATCH`: alteração incompatível, adição compatível e correção sem alteração de comportamento, respectivamente. Enquanto `0.x` for proposta em desenvolvimento, mudanças podem ocorrer sem promessa de estabilidade; sua classificação, impactos e migração ainda devem ser registrados. Não confundir `0.1.0` com o `/v1` do caminho nem com `openapi: 3.0.3`.
3. Manter OpenAPI `3.0.3` como formato do contrato atual. O gerador do FastAPI é configurado para declarar essa versão; isso **não garante por si só** que todos os schemas gerados sejam válidos em 3.0. Mudanças exigem validação do documento gerado, além do contrato manual.
4. O contrato versionado é a referência para o comportamento pretendido; uma operação só é implementada quando código e testes comprovam. O cliente deve tolerar campos desconhecidos em respostas; não deve assumir que novas propriedades são retornadas por versões antigas.

### Classificação de mudanças

| Mudança | Classificação e condições |
|:--|:--|
| Novo endpoint, sem alterar existentes | Compatível para clientes existentes. |
| Novo campo opcional em **resposta** | Compatível apenas para clientes que ignoram campos desconhecidos; manter campos existentes e seu significado. |
| Novo campo opcional em **requisição** | Compatível para clientes antigos se sua ausência preservar o comportamento anterior. Um cliente novo deve suportar servidor antigo que rejeite esse campo. |
| Campo obrigatório novo, remoção/renomeação, tipo ou semântica alterados | Incompatível. |
| Resposta ou código de erro removido ou alterado | Potencialmente incompatível; avaliar comportamento dos clientes. |
| Novo valor de enum em resposta | Potencialmente incompatível para clientes estritos; tratar como quebra salvo evolução previamente negociada e validada. |
| Restringir valores aceitos de requisição | Incompatível quando rejeita requisições antes válidas. |
| Correção documental ou de exemplo sem mudar o contrato | Compatível; revisão `PATCH`. |

## Publicação, descontinuação e emergência

- Toda mudança deve atualizar OpenAPI, exemplos, fixtures e testes relevantes no mesmo lote, descrever compatibilidade e registrar alterações no changelog. A revisão deve considerar Core e Android, inclusive combinações de versões diferentes.
- Antes de retirar uma geração publicada, documentar aviso, alternativa, prazo e procedimento de migração; o prazo será estabelecido por política de suporte antes de haver release estável. Duas gerações poderão coexistir durante a migração, mas isso ainda não está implementado.
- Correção crítica de segurança pode exigir quebra urgente: registrar impacto, justificativa, versão, instruções e aviso; não manter uma vulnerabilidade apenas por compatibilidade.
- Contratos de instalação, autenticação, autorização e limites de segurança não podem ser enfraquecidos silenciosamente por uma versão antiga.

## Consequências e alternativas

O prefixo explícito simplifica coexistência e diagnóstico, mas pode exigir manutenção temporária de duas APIs. Versionamento apenas por header foi descartado por dificultar descoberta e operação; versionar cada endpoint separadamente aumentaria a complexidade. A revisão semântica do contrato complementa, não substitui, a versão no caminho.

## Validação e pendências

Na revisão inicial, executar `.venv/bin/python scripts/check_contracts.py`, os testes do Core e validação de links. Para `CON-07`, o CI compara pull requests com o contrato da branch-base usando oasdiff fixado e testado; instruções e limites estão em [contratos](../../contracts/README.md). Isso não cobre pushes diretos sem proteção de branch, semântica arbitrária, todas as respostas reais, OpenAPI gerado ou clientes Android. Essas lacunas permanecem em `CON-09`, `QA-05` e na configuração de proteção do repositório.
