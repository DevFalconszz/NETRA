> [!NOTE]
> **NETRA · Navegação**
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) · [Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) · [Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) · [Pitch](https://github.com/DevFalconszz/netra/blob/main/docs/PITCH.md) · [Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md)

# Changelog

Formato inspirado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/). O projeto ainda não segue versionamento semântico estrito.

## 0.4.0-dev — Definição de produto (2026-12-07)

### Adicionado

- `CLI-05` **`netra completar bash|zsh`**: autocompletar gerado dos próprios comandos (ciente de posição, pula valores de opções); testado em bash real, zsh não testado.
- `CLI-04` **`netra diagnostico`**: verifica a instalação (Central, Core, permissões das chaves, certificado, disco, backup, integrações, modo, atualizações) e orienta a correção; só lê; `--json`; atalho `[D]` no menu.
- `DOC-13`: documentação alinhada ao código (integrações, ações, marcos, segurança, versões e exemplos de `/integrations` e `/actions`); nenhum código alterado.
- **Versão 0.3.0-experimental — projeto aberto a novos sistemas** (`ADP-17`, [ADR 0012](docs/adr/0012-registro-de-integracoes.md)): **registro de integrações** (`IntegrationSpec`) que torna pfSense e UniFi apenas dois módulos do mesmo mecanismo; pacote `contrib/` com carregamento isolado de contribuições; [guia de integrações](docs/development/ADAPTERS.md), exemplo testado e **kit de contrato** que verifica identidade fixada, credencial recusada, cliente somente leitura, ausência de segredo/MAC, cache e isolamento de falhas; modelo de issue "Nova integração"; CONTRIBUTING com ambiente de desenvolvimento. Rotas tipadas do contrato OpenAPI seguem só para os sistemas embutidos; o app ainda desenha só pfSense/UniFi (`ADP-07`).
- **Banner novo** (menu real do terminal e app com dados fictícios), imagem de pré-visualização social (`assets/netra-social.png`) e fonte HTML reproduzível; README, STATUS e ROADMAP atualizados para o estado real.
- Governança do GitHub (`MOB-20`): dependências Python (15) e GitHub Actions (10) atualizadas e testadas; migração major da cadeia de build do Android adiada e ignorada no Dependabot até haver um PR próprio; branch `develop` (sem commits exclusivos) removida.
- Atualização que falha depois de parar o Core agora **religa o Core** (antes ele ficava parado); falhas antes disso (ex.: soma de verificação) não mexem em nada. Testado.
- `MOB-19` **atualização automática ("ao vivo")** no app: *Visão geral* e *Rede* se atualizam sozinhas a cada 20, 30 ou 60 s (botão *Ao vivo* alterna; também desliga), só com a tela aberta, sem piscar nem perder a rolagem, com a hora da última leitura, recuo exponencial se o Core não responde e pausa durante diálogos e resultado de ação. O Core guarda as leituras dos equipamentos por ~20 s, por isso 20 s é o menor intervalo. Testado na JVM; não validado em aparelho.
- `CLI-01/02` **NETRA no terminal** ([ADR 0011](docs/adr/0011-terminal-primeiro.md)): comando `netra` com menu ASCII colorido (setas, atalhos, submenus) e comandos categorizados (`status`, `core`, `integracao`, `rede`, `modo`, `historico`, `atualizar`, `backup`, `logs`, `painel`, `configurar`) com `--json`; usa a API local da Central; o painel web abre só por `netra painel`. Só biblioteca padrão, com alternativa sem cor/ASCII. Corrige o atualizador, que dizia "versão mais recente" quando a consulta ao GitHub falhava. Testado com teclas simuladas e em pty real; outras distribuições e Windows não validados.
- `ADP-16` **UniFi por conta local somente leitura** (para o Network self-hosted, que não oferece chave de API e cujo login pessoal exige 2FA): login por sessão só em `/api/login`, leituras `GET`, identidade fixada; Central e CLI (`--username`). Primeira leitura real no UniFi Network 10.1.89.
- `ADP-03` **validado em pfSense real** (somente leitura): pfSense CE 2.7.2 + pfrest 2.4.3 via HTTPS, chave dedicada de leitura (5 endpoints). Nota: pfrest 2.4.3 é a última v2 com pacote para pfSense 2.7.2.
- **Central com novo visual** (vidro líquido, estilo macOS, futurista): fonte maior, grade alinhada de dois cartões, barra superior translúcida, botões e campos redesenhados. Corrige estilos inline que a CSP já bloqueava (caixas de seleção ocupavam a linha inteira). Só CSS/HTML; sem mudança de comportamento. Validado por captura de tela no Firefox; não testado no Windows.
- `OPS-15`, `MOB-18` **atualização automática** na Central (PC) e no app Android (0.2.1): procuram sozinhos uma versão nova no GitHub oficial quando há internet, a identificam na tela (com notas) e instalam **por pedido do operador**, conferindo SHA-256 e tamanho; só versões mais novas, só o repositório oficial, recusa durante ação em equipamento; Linux troca a pasta com reversão, Windows usa o instalador silencioso e reabre a Central, Android usa o instalador do sistema (com confirmação). Verificação desligável; `netra-central update`. Testado na JVM/Python, com o executável real no Linux (feed local) e contra o GitHub real; Windows pelo CI; Android sem aparelho; sem assinatura de código (`SEC-16`).
- Pré-release `0.2.0-experimental`: modo de interação e motor de ações, atalhos no app e atualização segura de instalações existentes.
- `AUTO-01..09`, `ADP-15` **modo de interação e motor de ações** (experimental, desligado por padrão): catálogo T1/T2 (reiniciar dispositivo UniFi e serviço/firewall do pfSense, ciclar PoE, Wake-on-LAN pelo pfSense), modo e kill switch locais controlados só pela Central, chave de ação separada, cliente de escrita com allowlist exata e identidade fixada, pré-visualização de uso único, senha a cada execução com limite de tentativas, confirmação digitada (T2), cooldown, teto por hora, idempotência, trava por alvo, auditoria e verificação posterior; Central (modo, ações, chave de ação, histórico) e atalhos no app. Testado contra pfSense e UniFi **falsos** (inclusive app → Core real); equipamentos reais não testados.
- Atualização segura: ao iniciar, o Core aplica migrações pendentes guardando antes uma cópia do banco.
- `SEC-12/13/14`, `REL-08`: Dependabot, CodeQL e política de divulgação com relato privado habilitado; `OPS-01/02/06/09`, `DOC-07/08`, `REL-02..06`: política de release, FAQ, solução de problemas e runbooks.
- Pré-release `0.1.9-experimental`: APK Android (aba Rede) e, pela primeira vez, a **NETRA Central** para Linux e Windows (instalador de 1 clique, executável, autoteste), construída e testada pelo CI.
- `OPS-13/14` parciais: **NETRA Central de Comando** (painel local no navegador: primeiro uso, Core, celular, integrações pfSense/UniFi com relatório de compatibilidade, logs, backup), launcher portátil que reconhece Linux/Windows, executável PyInstaller, instalador Linux de 1 comando (SHA-256) e instalador Windows (Inno Setup) construídos e testados pelo CI. Pacotes não assinados; Windows validado só no CI.
- `ADP-14` parcial: aba **Rede** no app (conexões, Link/WAN, pfSense, UniFi e clientes) alimentada só pelo Core; módulos Firewall/Switches/Wi-Fi refletem o estado real da integração. Testado na JVM e contra um Core real sem equipamentos; pré-release Android `0.1.8-experimental`.
- `ADP-03/04/13`, `SEC-15` parciais: integração **somente leitura** do Core com pfSense (API pfrest) e UniFi Network (Integration API): cofre cifrado de credenciais, cliente HTTPS `GET`-only com identidade fixada antes de enviar a chave, adaptadores tolerantes, cache com cache negativo, CLI `python -m app.integrations` e rotas `/integrations` (escopos `integrations:read` e `clients:read`, auditadas, sem MAC). Testado com servidores falsos; equipamentos reais não testados.
- `ADP-12`: pesquisa e proposta de integração com pfSense e UniFi Network (APIs, painéis móveis, atalhos por camada de risco, login persistente e plano de teste); nenhum acesso a equipamento. Índice da documentação atualizado com os guias de operação.
- `MOB-13` parcial: perfil do Core (endereço e identidade confirmada, sem credenciais) guardado cifrado e separado da sessão; botão para esquecê-lo. Testado na JVM; Keystore em aparelho não validado.
- `GATE-10` parcial: guia de acesso remoto por WireGuard e ADR 0010 (proposto). Não validado em rede real; Core nunca exposto à internet.
- `MOB-13` (hoje `MOB-21`) parcial: build de release assinável por variáveis de ambiente (chave fora do repositório) e guia; comprovado com chave descartável. Não há chave de produção; as pré-releases seguem debug.
- `INFRA-09`/`OPS-03` parciais: `python -m app.backup` (create/verify/restore) com cifra AES-GCM/scrypt, manifesto SHA-256, recusa de sobrescrita e restauração com movimentação do conteúdo anterior; ensaio local sintético e guia. Sem ensaio em host real.
- `SEC-06` parcial: cabeçalhos de segurança em todas as respostas do Core; HSTS apenas sobre HTTPS.
- `MOB-02` parcial: segunda rodada visual do Android (cabeçalho, banner, cartão de status, indicadores e módulos com ícones, lista de incidentes com horário, barra inferior flutuante). Título de status limitado à amostra; testes JVM adicionados; visual em aparelho não validado.
- Pré-release Android `0.1.7-experimental` com essa interface; sem validação em dispositivo.
- Pré-release Android `0.1.6-experimental`: nova interface com radar, rosca e histórico em gráfico; sem validação em dispositivo.
- `MOB-02`/`MOB-06` parciais: interface Android refeita com radar tocável, rosca por estado, gráfico de linha do histórico real de métricas, cartões, chips e navegação com ícones; módulos sem implementação rotulados como planejados; somente leitura. Testes JVM da lógica; visual e desempenho em aparelho não validados.
- `MOB-06`: preparação da pré-release Android `0.1.5-experimental` com gráficos das amostras; APK debug não validado em dispositivo e não destinado à produção.
- `MOB-06` parcial: gráficos de barras para a distribuição da amostra de ativos e incidentes abertos, com valores textuais e tratamento de dados ausentes; não representam histórico nem saúde global. Validação visual em aparelho pendente.
- `MOB-02/03`: preparação da pré-release Android `0.1.4-experimental` com a interface reorganizada; APK debug não validado em dispositivo e não destinado à produção.
- `MOB-02/03` parciais: interface Android escura inspirada na referência visual, navegação inferior fixa e atalhos de ativos e incidentes; dados e módulos indisponíveis não são simulados. Validação visual e acessibilidade em aparelho pendentes.
- `SETUP-03` e `OPS-11` parciais: assistente recusa identidade TLS ausente em instalação inicializada e pares incompatíveis, não muda permissões de diretórios existentes e mantém o mesmo diretório de trabalho para migrações; guia e permissões do serviço ajustados. Serviço segue sem validação real.
- Pré-release Android `0.1.3-experimental`: sessão cifrada, verificação de identidade do Core, última leitura sem rede e acessibilidade; sem validação em aparelho.
- `SETUP-01` concluída e `SETUP-03/04` parciais: `python -m app.setup` configura banco (0700/0600), certificado e administrador de forma idempotente e retomável, sem rota HTTP; especificação em `docs/security/PROVISIONAMENTO.md`.
- `OPS-11` parcial: unit systemd endurecida para o Core, exemplo de ambiente e guia de instalação/upgrade/backup; orientação preliminar para Windows. Sem validação em host real.
- `MOB-09` parcial: sem rede, o app reexibe a última leitura da tela (só em memória, até 6 h, com horário e aviso); nunca em erro de identidade ou autenticação. Testado na JVM; sem validação offline em aparelho.
- `CORE`/`OPS`: `python -m app.serve --tls-dir …` inicia o Core em HTTPS e recusa certificado ausente, chave legível por outros usuários e porta inválida; testado. Execução como serviço do sistema ainda não implementada.
- `MOB-13`/`ARCH-13` parciais: o app verifica e fixa a identidade do Core pela impressão digital da chave (sonda só de handshake, confirmação do operador, pin cifrado com a sessão, recusa se a chave mudar); impressão digital do Core e do app verificada de ponta a ponta. Fluxo na tela não validado em aparelho.
- `ARCH-13` parcial: ADR 0009 (identidade do Core por fixação da chave pública) e `python -m app.tls_setup`, que gera certificado local e imprime a impressão digital; extra opcional `tls` (`cryptography`).
- `MOB-05`/`MOB-16` parciais: sessão Android cifrada (AES-256-GCM, chave no Keystore), retomada ao abrir e limpeza no logout ou falha de renovação; testada na JVM, ainda sem validação do Keystore em aparelho.
- `MOB-10` parcial: teste automatizado de contraste WCAG AA para a paleta do app, cabeçalhos para TalkBack e descrição do campo de busca; sem validação com TalkBack em aparelho.
- Site otimizado para celular: partículas na metade superior da tela, texto entrando por baixo, módulos em carrossel, botões de 54 px, área segura e menos efeitos pesados. Testado em emulação 390×844 e 360×740; aparelho físico não validado.
- Site reconstruído como experiência imersiva: partículas GLSL em R3F que mudam de forma a cada capítulo, rolagem suave, revelações GSAP e módulos em rolagem horizontal; fontes locais e fallbacks para movimento reduzido, sem JavaScript e sem WebGL. Desempenho em aparelhos físicos não validado.
- Site experimental com cena decorativa React Three Fiber, shader GLSL e transições GSAP ligadas ao scroll; fallback estático para movimento reduzido ou WebGL indisponível. Desempenho em aparelhos físicos ainda não validado.
- `WEB-03`/`WEB-06` parciais: site redesenhado com logo atual, estado experimental explícito, navegação acessível sem JavaScript e animações discretas com suporte a movimento reduzido; auditoria WCAG completa pendente.
- Pré-release Android `0.1.2-experimental`: identidade visual atualizada e avanço parcial de acessibilidade; sem validação em dispositivo ou uso de produção.
- Identidade visual: banner fornecido com referência à licença ocultada, logo no cabeçalho e no ícone Android; `MOB-10` parcial adiciona rótulos persistentes aos campos de login, sem validação TalkBack.
- `MOB-02`/`MOB-03` parciais: interface Android redesenhada, separação entre conexão e navegação autenticada e cartões de dados sintéticos; logo definitiva e validação visual pendentes.
- `MOB-07`/`MOB-08` parciais: paginação e busca só confirmam a seleção após resposta válida, evitando mudança de estado após falha; validação de UI pendente.
- `MOB-07`/`MOB-08` parciais: estados de ativos e severidade/estado de incidentes traduzidos, com testes para valores desconhecidos; validação visual pendente.
- `MOB-09` parcial: mensagens distintas para falhas comuns de rede, certificado e autorização; proteção contra mudança de página durante requisição. UI e offline ainda não validados em dispositivo.
- `ADP-06`: escopo e limites de descoberta futura definidos, sem implementar varredura; pesquisa preliminar de integração pfSense/UniFi e Core local documentada.
- `ADP-05`: avaliação offline de SNMP e teste de conversão sintética TimeTicks; adaptador real, acesso à rede e compatibilidade não implementados.
- `SENT-06` parcial: simulação local das decisões de deduplicação sobre transições do replay mock, sem silenciamento configurado ou envio de notificações.
- `SENT-05`/`SENT-09` parciais: reprodução isolada de métricas mock no avaliador de regras, com testes de transições e duplicatas; não cria incidentes nem executa coleta.
- `MOB-05`/`MOB-16` parciais: renovação de refresh opaco em memória com serialização e falha fechada em resposta ambígua; sem Keystore ou validação em dispositivo.
- `MOB-07`/`MOB-08` parciais: busca por nome de ativo e navegação paginada de ativos e incidentes; testes de UI em dispositivo pendentes.
- `MOB-06` parcial: visão geral de processo, contagem de ativos e incidentes abertos; estados limitados à primeira página, sem inferir saúde da rede.
- Protótipo Android experimental com Views, login volátil, listas e detalhes somente leitura por HTTPS; builds debug/release não assinado e cliente Kotlin contra Core sintético na JVM testados, sem validação em dispositivo ou refresh seguro. Workflow Android adicionado, execução remota pendente.
- `QA-13`: carga sintética de demonstração após setup, sem usuários de fixture, com teste de login e consultas autenticadas ao Core.
- `CON-11`: avaliação reproduzível de gerador Kotlin, com riscos de logs e tokens e decisão de adiar adoção; nenhum SDK publicado.
- `QA-07` parcial: benchmark sequencial de inventário com 200 ativos em SQLite temporário e baseline local documentado; sem teste de carga concorrente ou rede real.
- `QA-02` e `QA-10` parciais: relatório de cobertura de linhas/ramos com gate provisório de 85% e testes sintéticos de falha e recuperação de banco, timeout e retry; meta definitiva e testes reais permanecem pendentes.
- `DOC-12`: [`docs/STATUS.md`](docs/STATUS.md) resume o estado e as limitações por componente, sem representar o projeto como pronto para produção.
- `DOC-06` e `DOC-11`: guia de estilo e instruções práticas para contribuição em documentação.
- `DOC-09` e `INFRA-06` parciais: verificação offline de links locais comuns e estrutura básica HTML no CI; revisão de ortografia e cobertura completa de links/HTML permanecem pendentes.
- `SENT-10` parcial: snapshot em memória de ciclos do scheduler sintético, com contadores e último erro categorizado; sem telemetria operacional persistente.
- `SENT-06` parcial: política em memória de deduplicação de aberturas e silenciamento com prazo; sem persistência ou notificações.
- `SENT-04`: retenção manual de métricas no SQLite, com simulação por padrão, mínimo de sete dias e exclusão auditada quando confirmada; sem agendamento.
- `SENT-05`/`SENT-09` parciais e `SENT-08`: avaliador puro de regras sintéticas com histerese e testes de cenários; sem criação de incidentes ou operação periódica integrada.
- `SENT-03`: validação de nomes, unidades e faixas canônicas de métricas, com timestamps em UTC e revalidação de respostas dos adaptadores; sem tradução por fornecedor.
- `SENT-02`: scheduler experimental opt-in que executa leituras do mock com timeout, backoff e reserva por UUID no processo; não persiste dados nem coordena processos.
- `SENT-01`: política pura de polling com intervalo e timeout validados, jitter e backoff limitados; não executa coleta por si só.
- `INFRA-01`: [`docs/MONOREPO.md`](docs/MONOREPO.md) mapeia pastas, responsabilidades funcionais e revisão transversal; responsáveis pessoais não foram designados.
- `INFRA-02`: Makefile com atalhos locais para instalação, lint, fixtures, contrato, testes e compatibilidade; sem comandos de exclusão de dados.
- `CORE-18`: [`docs/RUNBOOK.md`](docs/RUNBOOK.md) reúne o passo a passo local, Docker e Compose, autenticação experimental, checagens automáticas e problemas comuns.
- `INFRA-04`: `ruff` entra em `server[dev]` com regras `E4,E7,E9,F,I` em `ruff.toml`; lint roda no workflow de contratos antes da suíte. A proteção de `main` exigindo o check continua pendente.
- `QA-01`: [`docs/QUALITY.md`](docs/QUALITY.md) define pirâmide, ferramentas, isolamento, comandos, cobertura por área e lacunas; sem meta de linha ainda (`QA-02`).
- `QA-04` e `CORE-17`: paridade contrato/exemplos/fixtures no CI e cobertura de todos os endpoints implementados por testes de API.
- `QA-11`: seed determinístico corrigido para `received_at`, com teste que compara duas bases semeadas e exige snapshots idênticos.
- `SEC-08`: logging JSON sem query string, header de autorização, mensagem de exceção ou stack trace; `httpx`/`httpcore` silenciados em INFO e redação coberta por testes.
- `SEC-05`: expiração de access e refresh, rotação com reuso revogando a cadeia, logout e bloqueio de usuário desativado validados por testes; revogação administrativa em massa segue fora do MVP.
- `CON-06`: convenção única de paginação, filtros e ordenação, com ordem fixa e desempate por `id`; paginação sem lacunas coberta por teste.
- `CON-10`: [`docs/API.md`](docs/API.md) reúne exemplos de requisição e resposta, envelope de erro e limites por endpoint, derivados do contrato e do seed sintético.
- `INFRA-03`: `compose.yaml` local com Core, volume nomeado e porta restrita a `127.0.0.1`; readiness validado.
- `CORE-16`: imagem Docker Python 3.12 sem privilégios, migrações no start, volume de dados e healthcheck; build e readiness validados localmente.
- `CORE-13`: consulta administrativa de auditoria, registro de refresh e retenção manual de 90 dias com simulação padrão; leituras de ativos, métricas e incidentes já auditadas.
- `CORE-10`: incidentes somente leitura em lista e detalhe, com prioridade, filtros, linha do tempo, escopo `incidents:read` e auditoria; `PATCH` não implementado no MVP.
- `CORE-09`: métricas atuais e série histórica somente leitura, com janela limitada, unidades canônicas, escopo `metrics:read` e auditoria; ausência de amostra não vira zero.
- `ADP-08`: executor de leituras por fonte com espera limitada, retry controlado, validação de resposta e logs seguros; thread bloqueada não é cancelada.
- `QA-03`: integração local explícita Core→mock→banco→API de inventário autenticada, sem rede e com rollback em falha.
- `CORE-08`: endpoints experimentais de inventário local com sessão, escopo de leitura, paginação, filtros e auditoria; sem conexão a equipamentos.
- `ADP-02`: adaptador mock somente leitura com fixtures sintéticas, janelas UTC e testes sem rede; ainda não conectado à API ou ao scheduler.
- `ADP-01`: interface de adaptador somente leitura, modelos canônicos e erros fechados, com testes; mock e integrações continuam pendentes.
- `CON-07`: verificação de compatibilidade OpenAPI em pull requests com oasdiff fixado e testes sintéticos; proteção de branch permanece uma configuração pendente.
- [ADR 0008](docs/adr/0008-versionamento-api.md): política de versionamento e compatibilidade da API (`ARCH-07`); automação e compatibilidade entre versões continuam pendentes.
- `CORE-13`: auditoria experimental de logout bem-sucedido e negado; revogação e evento de sucesso são atômicos.
- `CORE-13` em andamento: auditoria experimental de login bem-sucedido, negado e limitado; demais acessos ainda não auditados.
- `CORE-12`: base experimental de autorização por escopos com testes; integração às rotas de dados e auditoria permanecem pendentes.
- `SETUP-02`: comando interativo experimental de primeiro administrador em SQLite, com bloqueio persistente e testes de concorrência; assistente completo e recuperação ainda pendentes.
- `CORE-11`: endpoints experimentais de login, refresh e logout com limite persistente e testes HTTP; provisionamento seguro e auditoria continuam pendentes.
- [ADR 0007](docs/adr/0007-master-client.md): arquitetura Master–Client, Core independente, vínculo TLS e provisionamento inicial planejados; Linux e Windows ainda não validados.
- `SEC-07` em andamento: limitador interno persistente para autenticação com testes de concorrência; ainda não conectado a endpoints.
- `CORE-11` em andamento: sessões internas com rotação, revogação e detecção de reuso; migração `0002` e testes. Login HTTP ainda não está disponível.
- `CORE-11` em andamento: primitivas internas testadas de senha Argon2id e tokens opacos; login e sessões ainda não implementados.
- [Política de segredos](docs/security/SECRETS.md) (`SEC-03`); integração com cofre permanece planejada.
- Fundação modular inicial (`MOD-01`): catálogo interno estático dos módulos planejados, testes e [sequência de evolução](docs/architecture/MODULAR.md); não habilita módulos nem expõe API.
- [Personas e jobs-to-be-done](docs/product/PERSONAS.md): Ana (PME), Rafael (MSP) e Camila (homelab), com dores, objetivos, JTBD e anti-personas.
- [Escopo e non-goals](docs/product/SCOPE.md): fronteira do MVP, itens fora, MoSCoW, premissas e critérios de saída.
- [Requisitos funcionais](docs/product/REQUIREMENTS.md): 15 requisitos com prioridade, marco, rastreabilidade e critérios de aceitação.
- [Requisitos não funcionais](docs/product/NON-FUNCTIONAL.md): metas mensuráveis de desempenho, segurança, privacidade, acessibilidade e operação.
- [Métricas de sucesso](docs/product/METRICS.md): cinco métricas com definição, método e metas iniciais.
- [Fluxos de usuário](docs/product/FLOWS.md): login, dashboard, ativos, incidentes e estados offline.
- [Arquitetura C4](docs/architecture/README.md): contexto, containers, implantação e requisitos de host.
- [Modelo de dados](docs/architecture/DATA-MODEL.md): entidades, relações, índices e convenções.
- ADRs [0003](docs/adr/0003-autenticacao-sessao-opaca.md), [0004](docs/adr/0004-persistencia-sqlite.md) e [0005](docs/adr/0005-adaptadores-read-only.md).
- [Threat model STRIDE](docs/security/THREAT-MODEL.md): ativos, fronteiras, 25 ameaças e controles por marco.
- [Design de AuthN/AuthZ](docs/security/AUTHZ.md): papéis, escopos, matriz de endpoints e casos de teste.
- [Classificação de dados](docs/security/DATA-CLASSIFICATION.md): público, interno, confidencial e secreto.
- ADR [0006](docs/adr/0006-gateway-acesso-remoto.md): gateway reverso com TLS e auth da aplicação.
- [OpenAPI v0](contracts/openapi.yaml): 13 operações, 34 schemas, autenticação, erros e exemplos sintéticos.
- [Contratos da API](contracts/README.md): rotas, envelopes, compatibilidade e validação.
- [Fixtures sintéticas](contracts/fixtures/README.md): quatro cenários (saudável, degradado, fora do ar, sem telemetria) com validador.
- [Contract tests](scripts/check_contracts.py): OpenAPI 3.0.3, exemplos, fixtures e paridade com a implementação, executados no CI.
- Seed (`python -m app.seed`) que carrega as fixtures no SQLite vazio e recusa bancos com dados, sem apagá-los.
- Repositórios read-only para ativos, métricas, incidentes e auditoria, com filtros, paginação e testes sobre o seed.
- Envelope único de erro para 4xx/5xx, com código estável, `trace_id` e sem stack trace no corpo.
- [Índice de definição de produto](docs/product/README.md).
- Esqueleto executável do [NETRA Core](server/README.md) em FastAPI: `GET /api/v1/health`, `GET /api/v1/health/ready`, OpenAPI e Swagger UI.
- [Estratégia de eventos e telemetria](docs/architecture/TELEMETRY.md): polling, séries, agregação, retenção, incidentes e regras de alerta.
- Schema SQLite versionado com SQLAlchemy 2.x e Alembic: 10 tabelas do modelo canônico e migration inicial.
- Readiness agora verifica banco e migrações, retornando `200` apenas com schema aplicado.
- Logging JSON com `trace_id` por requisição, header `X-Trace-Id` e access log do Uvicorn desativado para não vazar query string.
- Configuração tipada por ambiente (`NETRA_*`) com defaults seguros e `.env.example`.
- Testes do Core (liveness, readiness honesto, OpenAPI, docs, configuração).

### Alterado

- [Backlog](docs/TODO.md): `PROD-01` a `PROD-07`, `PROD-10`, `ARCH-01` a `ARCH-06`, `ARCH-08` a `ARCH-10`, `CON-01` a `CON-05`, `CON-08`, `CON-09`, `CORE-01` a `CORE-07`, `CORE-14`, `SEC-01`, `SEC-02` e `SEC-04` concluídos; próximos 10 atualizados.
- [README](README.md) e [site](docs/index.html) passaram a mostrar o Core como **esqueleto em implementação**, não como produto pronto.
- [SECURITY](SECURITY.md) passou a apontar para o threat model e a classificação de dados.
- [Índice de documentação](docs/README.md) e [PROJECT](docs/PROJECT.md) passaram a apontar para a definição de produto.
- Versão do conceito elevada para `0.4.0-dev`.

### Notas

- Personas são hipóteses até a execução de `PROD-08`.
- Nenhuma funcionalidade de produto foi implementada; o Core é apenas o esqueleto de saúde, contrato e schema.
- `GET /health/ready` responde `503` de propósito até as migrações serem aplicadas (`CORE-05`).

## 0.3.0-dev — Planejamento executável (2026-12-07)

### Adicionado

- [Plano mestre](docs/PLAN.md) com marcos M0–M6, caminho crítico, riscos, decisões abertas e definição de pronto.
- [Backlog executável](docs/TODO.md) com 16 frentes de trabalho, 188 tarefas, IDs estáveis, prioridades e dependências.
- [Glossário](docs/GLOSSARY.md) cobrindo produto, arquitetura, redes, segurança, operação e siglas.
- Regra de execução de backlog em [AGENTS.md](AGENTS.md): referenciar ID, atualizar status e exigir DoD.

### Alterado

- [Roadmap](ROADMAP.md) reescrito como visão por fases alinhada a M0–M6 e conectado ao plano e ao backlog.
- [Índice de documentação](docs/README.md) e [README](README.md) passaram a destacar planejamento, backlog e glossário.
- Versão do conceito elevada para `0.3.0-dev`.

### Notas

- Nenhuma funcionalidade de produto foi implementada nesta entrada; trata-se de planejamento e documentação.
- O status real por componente continua explícito: backend, app e integrações seguem planejados.

## 0.2.0-dev — Nova identidade visual (2026-12-02)

### Alterado

- Paleta oficial substituída por preto profundo (`#080F0D`), verde-escuro (`#11221D`), verde esmeralda (`#00C896`), verde terminal (`#45E0A1`), cinza metálico (`#263B35`), branco frio (`#E8F4EF`) e laranja de alerta (`#F6A623`).
- Todos os SVGs da marca recoloridos: símbolo, logo, banner, arquitetura, favicon e capa social.
- Landing page, componentes, badges, página 404 e documentação de identidade alinhados à nova paleta.
- Botão primário com texto escuro sobre gradiente verde para manter contraste legível.
- Versão do conceito elevada para `0.2.0-dev`.

### Adicionado

- Tokens semânticos `--emerald`, `--terminal` e `--alert` no CSS.
- Tabela oficial da paleta em [docs/branding/IDENTITY.md](docs/branding/IDENTITY.md).
- Laranja de alerta aplicado a estados de atenção, como o badge “futuro” na landing page.

## 0.1.1-dev — Publicação e metadados (2026-12-02)

### Adicionado

- Publicação ativa no GitHub Pages em https://devfalconszz.github.io/NETRA/.
- Workflow de deploy dividido em `build` e `deploy`, com validação de arquivos estáticos e `enablement: true`.
- Imagem de compartilhamento `docs/assets/cover.png` (1200 × 630) e metadados Open Graph/Twitter.
- Seções de status, princípios, quickstart e mapa de documentação no README.
- Guias ampliados de publicação (`docs/PAGES.md`) e metadados (`docs/REPOSITORY.md`).
- Índice de documentação por perfil de leitor e convenções de escrita.

### Alterado

- About do repositório: descrição, homepage e 16 topics aplicados via API.
- Sitemap com data de atualização e página 404 alinhada ao site.
- Roadmap com critérios de saída por fase.

### Corrigido

- Falha `Get Pages site failed ... Not Found` no passo **Configure Pages**: o Pages agora é habilitado automaticamente na primeira execução.
- Links e metadados sociais que apontavam para caminhos inconsistentes.

## 0.1.0-dev — Fundação

- Documentação de arquitetura, segurança e diretrizes de agentes.
- Modelo fictício de documentação de rede local.
- Identidade visual e landing page estática.

Nenhum serviço ou aplicativo executável foi lançado.
