> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) · [Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) · [Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) · [Pitch](https://github.com/DevFalconszz/netra/blob/main/docs/PITCH.md) · [Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md)

# Scripts

Ferramentas de verificação local: `check_contracts.py` valida contrato, exemplos, fixtures e paridade; `test_api_compatibility.py` exercita o gate com `oasdiff`; `check_docs.py` verifica links locais comuns e estrutura básica de HTML, sem rede. `evaluate_codegen.py` reproduz uma [avaliação estática de gerador Kotlin](../contracts/SDK-EVALUATION.md) com JAR fornecido e verificado pelo operador; não integra o CI nem publica um SDK. Na raiz, `make help` lista os atalhos disponíveis e `make check` executa as verificações principais. O roteiro e os pré-requisitos estão em [execução local](../docs/RUNBOOK.md). Não incluir automação irrestrita ou destrutiva.

`test_mobile_integration.py` inicia um Core TLS temporário e testa o cliente Kotlin na JVM com dados e credenciais sintéticos; requer JDK, SDK Android, OpenSSL e dependências Gradle previamente baixadas. Não substitui o teste em aparelho; veja [NETRA Mobile](../apps/mobile/README.md).
