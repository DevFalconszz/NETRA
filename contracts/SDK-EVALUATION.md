> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../README.md) · [Contratos](README.md) · [Exemplos da API](../docs/API.md) · [Backlog](../docs/TODO.md) · [AuthN/AuthZ](../docs/security/AUTHZ.md)

# CON-11 · Avaliação de cliente gerado

**Decisão:** adiar a adoção de um SDK gerado até existir cliente Android e serem testados ciclo de sessão, segurança e compatibilidade. Esta entrega conclui a **avaliação**, não implementa nem publica um SDK. O contrato é experimental e o Core não está pronto para produção.

## Experimento e evidência

Em 10/12/2026, com OpenJDK 17, foi executado OpenAPI Generator CLI **7.12.0**, gerador `kotlin`, biblioteca `jvm-retrofit2` e serialização Moshi, sobre [`openapi.yaml`](openapi.yaml) versão `0.1.0`. O resultado foi gerado em diretório temporário descartável e inspecionado estaticamente; não foi incorporado ao repositório.

| Verificação estática | Resultado observado |
|:--|:--|
| Arquivos de API | 6 |
| Operações geradas | 13, incluindo `PATCH /incidents/{incident_id}` **não implementado no Core** |
| Bearer | Interceptor adiciona cabeçalho `Authorization`; não demonstra refresh automático nem armazenamento seguro. |
| Logs | `ApiClient` configura `HttpLoggingInterceptor.Level.BODY`. O logger é nulo inicialmente, mas conectá-lo pode expor corpos e credenciais; não habilitar essa configuração em produção. |
| Modelos sensíveis | `TokenPair` é `data class` com tokens em `String`; a implementação gerada observada não sobrescreve `toString`, portanto sua representação padrão pode expor os campos. O mesmo risco deve ser revisto em outros modelos sensíveis. |
| Cliente | Interfaces Retrofit retornam `Call`; geração não demonstra coroutines, ciclo de vida Android ou tratamento de `ErrorEnvelope`. |

**Não foram executados:** compilação Gradle, testes Kotlin ou Android, avaliação de dependências, testes de rede, TLS, armazenamento de tokens, compatibilidade de versões, concorrência do refresh ou revisão de segurança. A existência de um enum `unknown` no modelo não prova tratamento de valores novos do protocolo. A geração não transforma endpoints planejados em implementados.

## Reproduzir a inspeção

Requer Python 3.10+, Java e o JAR oficial da versão indicada. Baixe para um diretório descartável fora do repositório. O script confere o SHA-256 antes de executar o JAR; o checksum foi registrado a partir do artefato obtido via HTTPS do Maven Central, cuja soma SHA-1 publicada também coincidiu. Isso detecta mudança posterior, **não substitui verificação de assinatura ou análise da cadeia de suprimentos**.

```bash
# Na raiz, após obter o JAR em local escolhido pelo operador:
python3 scripts/evaluate_codegen.py /caminho/openapi-generator-cli-7.12.0.jar
```

Origem do artefato: `https://repo.maven.apache.org/maven2/org/openapitools/openapi-generator-cli/7.12.0/openapi-generator-cli-7.12.0.jar`  
SHA-256 observado: `33e7dfa7a1f04d58405ee12ae19e2c6fc2a91497cf2e56fa68f1875a95cbf220`.

O script gera em pasta temporária e relata contagens e características observáveis. Ele não compila o código nem verifica se os resultados conferem com esta tabela; mudanças de contrato devem ser avaliadas pelo mantenedor. Testes unitários da inspeção usam arquivos sintéticos e não exigem Java ou rede. A geração real não roda no CI.

## Alternativas consideradas

| Opção | Vantagem | Limites |
|:--|:--|:--|
| Gerar Kotlin a partir do OpenAPI | Reduz repetição de modelos e mantém operações ligadas ao contrato. | Inclui operações planejadas, exige adaptação de sessão/segurança e adiciona dependências e versão do gerador. |
| Cliente Kotlin manual | Controle explícito de escopo, logs e ciclo de vida. | Maior risco de divergência; exige contract tests e manutenção por operação. |
| Adiar decisão | Evita fixar dependências sem app ou validação. | Não entrega cliente agora; mantém trabalho necessário em `MOB` e `QA-05`. |

## Condições antes de adotar

1. Compilar e testar em Android suportado com dependências e gerador fixados e revisados; definir atualização reproduzível e política para código gerado.
2. Impedir exposição de senha e tokens em logs, exceções e representações de objetos; revisar e desabilitar logs de corpo, além de verificar armazenamento seguro.
3. Implementar e testar sessão opaca conforme [ADR 0003](../docs/adr/0003-autenticacao-sessao-opaca.md): access de 15 minutos, refresh rotativo de 30 dias, logout, revogação e concorrência de refresh. Não trocar o mecanismo sem novo ADR.
4. Validar TLS e identidade do Core, perfis por instalação, timeout/cancelamento, erros e comportamento offline quando aplicáveis; nenhum dado de equipamento real em fixtures.
5. Restringir a superfície do MVP às operações implementadas e somente leitura; não expor o `PATCH` planejado. Verificar respostas reais e regras de evolução de [ADR 0008](../docs/adr/0008-versionamento-api.md), incluindo campos desconhecidos e novos valores de enum.

Essas condições pertencem às tarefas de cliente, segurança e integração; não são concluídas por `CON-11`.
