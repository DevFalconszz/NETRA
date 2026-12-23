> [!NOTE]
> **NETRA · Navegação**
> [Visão](../../README.md) · [Documentação](../../docs/README.md) · [Plano](../../docs/PLAN.md) · [Backlog](../../docs/TODO.md) · [Contratos](../../contracts/README.md) · [Segurança](../../SECURITY.md)

# NETRA Mobile · cliente experimental

Protótipo Android Kotlin com XML Views para testes sintéticos. Seleciona um Core por URL HTTPS, autentica, mostra uma visão geral e lista ativos ou incidentes em páginas de 50, com busca por nome de ativo, detalhes, métricas atuais e eventos. A visão geral consulta o total de ativos e incidentes abertos; contagens por estado e severidade abrangem somente os primeiros 200 itens de cada lista, com tamanho da amostra explícito. A resposta de saúde do processo não comprova saúde da rede; saúde geral e última coleta não são inferidas. Não escreve em equipamentos. O Core Master continua sendo o servidor; o Android nunca se conecta diretamente a equipamentos.

A interface usa a logo fornecida pelo mantenedor e uma linguagem escura com destaques verdes inspirada na referência visual. A navegação inferior dá acesso a início, ativos, incidentes e saída; o dashboard também oferece atalhos para as duas listas. A interface exibe somente dados e módulos realmente disponíveis: saúde geral e última coleta permanecem desconhecidas. O layout ainda precisa de revisão visual, testes de acessibilidade e validação em dispositivo.

**Atualização ao vivo dos dados.** *Visão geral* e *Rede* se atualizam sozinhas enquanto o app está aberto: a cada 20 s por padrão (botão **Ao vivo** alterna 20 → 30 → 60 s → desligado; a escolha fica guardada). A atualização é silenciosa (sem piscar, mantém a rolagem) e mostra *Atualizado às HH:MM:SS*; se o Core não responde, mantém a última leitura, avisa e tenta de novo com espera crescente (até 5 min). Não atualiza em segundo plano, nem enquanto há um diálogo aberto ou o resultado de uma ação está na tela. O Core guarda as leituras dos equipamentos por ~20 s, então intervalos menores não trariam dado novo. Testes de política na JVM; **comportamento em aparelho (ciclo de vida, rolagem, bateria) não validado**.

**Atualização automática do app.** Com internet, o app consulta o GitHub oficial (ao abrir e a cada 6 h; dá para desligar na tela de login ou usar *Procurar atualização agora*) e mostra uma faixa **Atualização disponível** com as notas. *Baixar e instalar* baixa o APK, confere o tamanho e o **SHA-256** publicado na mesma release e entrega ao instalador do Android, que **sempre pede a sua confirmação** e só aceita um APK com a **mesma assinatura** da versão instalada. Só versões mais novas e só URLs do repositório oficial. A consulta, o download e a conferência foram testados na JVM e **contra o GitHub real**; **a permissão de instalar, o instalador do Android e a faixa não foram validados em aparelho**. Quem tem a 0.2.0 ou anterior instala a 0.2.1 manualmente uma vez.

**Controle (modo de interação).** Quando o computador do Core liga o modo de interação e habilita ações, a aba Rede mostra o modo e **atalhos**: reiniciar serviço ou o próprio pfSense, reiniciar dispositivo UniFi e ciclar PoE de uma porta. Cada atalho mostra o **alvo e o impacto**, pede a **senha** de administrador (e, em ações de alto impacto, **digitar o nome do alvo**) e acompanha o resultado verificado pelo Core; *Histórico de ações* lista as execuções. O app não ativa o modo, não conhece as chaves dos equipamentos e envia apenas o id da ação e parâmetros. **Testado contra um Core real com pfSense e UniFi falsos; nenhum equipamento real e nenhum aparelho.** Veja [Controle e ações](../../docs/operations/ACOES.md).

**Aba Rede (pfSense e UniFi).** O app mostra o que o **Core** lê do pfSense e do UniFi Network: estado de cada conexão, cartão *Link / WAN* (gateways do pfSense: estado, latência, perda), sistema, interfaces e serviços do pfSense, dispositivos e totais de clientes do UniFi, e a lista de clientes conectados (somente administrador, sem MAC). Os módulos Firewall, Switches e Wi-Fi da tela inicial abrem essa aba e indicam "Configurar no Core" enquanto a integração não estiver conectada. **O app nunca fala com os equipamentos e não guarda credenciais deles**; a configuração é feita no computador do Core ([guia](../../docs/operations/INTEGRACOES.md)). A leitura não altera nada; os atalhos de ação dependem do modo de interação (acima). Testado na JVM e contra um Core real **sem** equipamentos conectados; o resultado com pfSense e UniFi reais ainda não foi observado.

**Interface (segunda rodada, alinhada à referência).** A tela inicial agora tem cabeçalho com sino (ponto quando há incidentes abertos), banner *Centro de Operações* com atalho para os ativos, cartão de status com rosca, quatro indicadores com ícones (ativos, incidentes, graves na amostra e processo do Core), radar, módulos com ícones e lista de incidentes abertos com data/hora; a barra inferior é flutuante e os blocos entram com animação curta (respeita a configuração de animações do Android). O título de status descreve só a amostra e nunca afirma que a rede está operacional; não há indicador de disponibilidade porque o Core não fornece esse dado.

**Primeira rodada.** A visão geral traz um **radar** de ativos (toque em um ponto para selecioná-lo; chips filtram por estado), uma **rosca** com o estado da amostra, atalhos, módulos do roteiro e incidentes abertos. No detalhe do ativo, as métricas atuais e um **gráfico de linha do histórico real** (CPU, memória, latência, perda de pacotes e tempo ativo; janelas de 1 h, 24 h e 7 dias), lido arrastando o dedo. No radar, o anel indica o estado (centro = maior atenção) e o ângulo é **ilustrativo**: não representa topologia nem distância. A varredura é decorativa e para quando as animações do Android estão desativadas. Módulos sem implementação (Topologia, Switches, Firewall, Wi-Fi, Diagnóstico, Sentinel) aparecem como **Planejado**, sem ação. O app continua **somente leitura**: controle de equipamentos e computadores não existe. O desenho dos gráficos e o desempenho não foram validados em aparelho.

O dashboard apresenta barras de distribuição por estado de ativos e severidade dos incidentes abertos, com valores textuais e tamanho da amostra. Não são gráficos históricos: apenas representam os itens recebidos, até 200 por lista, e podem estar desatualizados. Amostras vazias não são interpretadas como rede saudável.

> [!WARNING]
> **Não usar em produção ou com credenciais reais.** Ainda faltam vínculo/identidade de instalação, validação em aparelho do armazenamento seguro de sessão, testes em dispositivo, acessibilidade e revisão de segurança. A sessão é salva cifrada (AES-256-GCM, chave não exportável no Android Keystore) e retomada ao abrir o app; o logout e qualquer falha de renovação a apagam. **Esse armazenamento foi testado apenas na JVM** (cifra, adulteração, chave trocada, conteúdo inválido); o Keystore real ainda não foi validado em aparelho. Se o app for encerrado sem logout, a sessão no servidor pode permanecer ativa até expirar.

Ao receber `401` em uma leitura, o cliente tenta uma única renovação do refresh rotativo e repete a leitura uma vez. A renovação é serializada; se a resposta falhar ou for ambígua, o cliente descarta a sessão e exige novo login, sem reutilizar o refresh. O logout limpa o estado local mesmo quando a revogação não é confirmada. Os tokens salvos nunca ficam em texto claro nem entram em backup (`allowBackup=false`); uma sessão salva que não puder ser decifrada é descartada sem nova tentativa.

**Identidade do Core.** Para um Core com certificado autoassinado, use *Verificar identidade do Core*: o app faz só o handshake (sem enviar usuário nem senha), mostra a impressão digital SHA-256 da chave e você a compara com a exibida por `python -m app.tls_setup --show` no computador do Core ([ADR 0009](../../docs/adr/0009-identidade-core-fixacao-chave.md), [RUNBOOK](../../docs/RUNBOOK.md)). Confirmada, ela é guardada cifrada com a sessão e só essa chave é aceita depois; se mudar, o app recusa a conexão. O endereço do Core e a identidade confirmada formam um **perfil** guardado cifrado (Keystore) e separado da sessão, sem credenciais: ao sair da conta, o Core continua conhecido e a identidade não precisa ser reconfirmada; *Esquecer Core salvo* apaga o perfil. Há um único perfil por vez. **Testado na JVM e contra um Core local; fluxo na tela ainda não validado em aparelho.**

**Sem rede.** Se uma leitura falhar por perda de conexão, o app reexibe a última leitura bem-sucedida da mesma tela, guardada **apenas em memória** (até 6 h, apagada ao sair), com o horário e o aviso de que pode estar desatualizada. Erros de certificado, identidade alterada, autenticação ou resposta inválida nunca usam esses dados. Não há cache em disco.

O cliente exige HTTPS, verificação padrão de certificado e hostname e não segue redirects. A build **debug** também confia em CAs explicitamente instaladas pelo usuário no dispositivo de teste; a build release não inclui essa exceção. Não é aceite automático de certificado inválido nem prova de identidade da instalação. Nunca instale a CA de teste em dispositivo de uso pessoal ou de produção.

## Build e testes locais

Requisitos: JDK completo, Android SDK com plataforma 36, build tools compatíveis, conectividade para dependências Gradle na primeira execução. Defina `JAVA_HOME` e `ANDROID_HOME` para suas instalações. Do diretório `apps/mobile/`:

```bash
./gradlew :app:assembleDebug :app:testDebugUnitTest
```

O APK de teste é criado em `app/build/outputs/apk/debug/app-debug.apk`. O wrapper usa Gradle 8.14.3 com SHA-256 fixado; nenhum APK de release assinado é distribuído aqui. Testes JVM incluem validação de URL HTTPS, renovação rotativa serializada, login/leitura/logout com servidor HTTPS mock e rejeição de certificado não confiável. O teste opt-in com o Core usa certificado temporário e verifica o cliente Kotlin na JVM, **não a interface Android**:

O workflow Android gera um artefato debug experimental e roda os testes JVM e a integração com o Core; ele foi executado com sucesso no GitHub (ver `INFRA-05` no backlog). Isso não valida o app em dispositivo.

```bash
# Na raiz, após make install e após baixar as dependências Gradle acima:
.venv/bin/python scripts/test_mobile_integration.py
```

Ele requer `JAVA_HOME`, `ANDROID_HOME` e `keytool`; gera o certificado com `python -m app.tls_setup` e confere que a impressão digital do Python coincide com a lida pelo app e que o login fixado funciona; inicia o Core em `127.0.0.1` com banco, certificado e credenciais **descartáveis**, roda Gradle offline e encerra o processo criado. Não altera o banco configurado do operador.

## Roteiro de teste manual em dispositivo descartável

O procedimento abaixo é planejado para um emulador ou dispositivo dedicado via ADB. **Ainda não foi validado em dispositivo nesta entrega.** Usa uma CA instalada explicitamente pelo operador apenas para o APK debug e não configura acesso remoto.

1. Construa o APK. Selecione o dispositivo correto com `adb devices` e instale o debug com `adb install app/build/outputs/apk/debug/app-debug.apk` a partir de `apps/mobile/`. Se já houver instalação, não a sobrescreva sem avaliar os dados existentes.
2. Em um terminal na raiz do repositório, prepare um banco descartável e provisione o administrador sem senha padrão:

   ```bash
   umask 077
   export NETRA_DEMO_DIR="$(mktemp -d)"
   export NETRA_ENV=development
   export NETRA_DATABASE_URL="sqlite:///$NETRA_DEMO_DIR/core.db"
   cd server
   ../.venv/bin/alembic upgrade head
   ../.venv/bin/python -m app.setup_admin
   ../.venv/bin/python -m app.demo_dataset
   ```

   Crie usuário e senha **sintéticos** no terminal interativo. A carga não cria usuários nem remove dados; ela recusa banco de inventário preenchido.

3. No mesmo terminal, gere uma CA e um certificado exclusivamente locais, em diretório privado temporário. Não compartilhe as chaves e não as versione:

   ```bash
   openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj '/CN=NETRA Demo CA' \
     -addext 'basicConstraints=critical,CA:TRUE' -addext 'keyUsage=critical,keyCertSign,cRLSign' \
     -keyout "$NETRA_DEMO_DIR/ca.key" -out "$NETRA_DEMO_DIR/ca.crt"
   openssl req -new -newkey rsa:2048 -nodes -subj '/CN=localhost' \
     -keyout "$NETRA_DEMO_DIR/server.key" -out "$NETRA_DEMO_DIR/server.csr"
   printf '%s\n' 'subjectAltName=DNS:localhost' 'extendedKeyUsage=serverAuth' 'basicConstraints=CA:FALSE' > "$NETRA_DEMO_DIR/server.ext"
   openssl x509 -req -in "$NETRA_DEMO_DIR/server.csr" -CA "$NETRA_DEMO_DIR/ca.crt" \
     -CAkey "$NETRA_DEMO_DIR/ca.key" -CAcreateserial -days 1 -sha256 \
     -extfile "$NETRA_DEMO_DIR/server.ext" -out "$NETRA_DEMO_DIR/server.crt"
   ```

4. Copie **somente** `ca.crt` para o dispositivo de teste, por exemplo com `adb push "$NETRA_DEMO_DIR/ca.crt" "/sdcard/Download/$(basename "$NETRA_DEMO_DIR")-ca.crt"`, e instale-a manualmente como CA de usuário nas configurações Android. O nome e o caminho da opção variam por versão. Configure `adb reverse tcp:18443 tcp:18443` depois de confirmar que a porta não está sendo usada por outro encaminhamento. Execute o Core no mesmo terminal `server/`:

   ```bash
   ../.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 18443 --no-access-log \
     --ssl-keyfile "$NETRA_DEMO_DIR/server.key" --ssl-certfile "$NETRA_DEMO_DIR/server.crt"
   ```

5. No APK debug, informe `https://localhost:18443/api/v1` e as credenciais sintéticas criadas. Verifique ativos, métricas, incidentes, detalhes e logout. Sem CA confiável ou com hostname incorreto, a conexão deve falhar. As métricas têm datas fixas e não comprovam coleta recente.
6. Ao terminar, pare o Core, remova a CA de teste das configurações do dispositivo e a reversão ADB. O diretório indicado por `NETRA_DEMO_DIR` contém banco e chaves: preserve-o ou remova-o apenas após confirmar que é descartável e não necessário.

Para uso fora deste laboratório, TLS, identidade do Core, recuperação e política de confiança continuam pendentes conforme [ADR 0007](../../docs/adr/0007-master-client.md). Mais detalhes da API: [exemplos](../../docs/API.md).
