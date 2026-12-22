> [!NOTE]
> **NETRA · Navegação**
> [Visão](../../README.md) · [Documentação](../README.md) · [Central](CENTRAL.md) · [Integrações](INTEGRACOES.md) · [Pesquisa](../architecture/INTEGRACAO-PFSENSE-UNIFI.md) · [AuthZ](../security/AUTHZ.md) · [Backlog](../TODO.md) · [Segurança](../../SECURITY.md)

# Controle de pfSense e UniFi: modo de interação e ações (`AUTO-01..08`)

> [!WARNING]
> **Experimental e testado apenas contra pfSense e UniFi falsos** (servidores de teste com dados sintéticos): do aplicativo ao Core real, com TLS, até as escritas recebidas pelos equipamentos falsos. **Nunca foi executado em um equipamento real.** Os formatos de pedido ao pfSense (pacote REST de terceiros) ainda **não foram confirmados** na sua versão e estão marcados "não validado". Use primeiro em horário seguro, com acesso físico ao equipamento e um alvo de pouco impacto.

O NETRA começa e continua em **somente leitura**. O **modo de interação** é uma segunda camada, **desligada por padrão**, que só o computador do Core pode ligar.

## As camadas de defesa (todas precisam passar)

1. **Modo de interação ligado** na [Central de Comando](CENTRAL.md), neste computador (arquivo local `mode.json`; a API do Core e o app **não** conseguem alterá-lo). Qualquer erro de leitura do arquivo vale como somente leitura, e a variável `NETRA_FORCE_READ_ONLY=1` força somente leitura.
2. **Ação habilitada**, uma a uma, na Central (nenhuma vem ligada).
3. **Chave de ação** configurada no Core, **separada** da chave de leitura (esta nunca escreve). Escritas usam um cliente próprio que só aceita o **caminho e o corpo exatos** de cada ação, com a identidade do equipamento fixada.
4. **Conta administradora** (`actions:execute`); o `viewer` só enxerga o estado.
5. **Pré-visualização**: o Core resolve o alvo (somente leitura), checa pré-condições e descreve o impacto. O `preview_id` é de **uso único**, dura 2 minutos e vale só para o mesmo usuário e o mesmo alvo.
6. **Reautenticação**: a **senha** do administrador a cada execução. Cinco tentativas negadas em 5 minutos bloqueiam novas tentativas.
7. **Confirmação digitada** nas ações de alto impacto (**T2**): digitar o nome exato do alvo.
8. **Limites**: *cooldown* por alvo, teto por hora por ação, **uma execução por vez** por alvo e **idempotência** (repetir a mesma chave não executa de novo).
9. **Auditoria**: toda execução (e toda negação) fica registrada, sem senha, chave ou corpo. O app e a Central mostram o histórico.
10. **Verificação posterior**, quando possível, em segundo plano: o resultado passa de `sent` para `verified` ou `unverified`.

## Catálogo atual

| Ação | Camada | Cooldown / limite por hora | Verificação | Observação |
|:--|:--|:--|:--|:--|
| Reiniciar dispositivo UniFi | **T2** | 10 min / 3 | uptime reiniciado | Derruba o que depende dele por ~1 min |
| Ciclar PoE de uma porta (UniFi) | T1 | 2 min / 10 | não | Religa o equipamento alimentado pela porta |
| Reiniciar serviço do pfSense (`dhcpd`, `unbound`, `ntpd`, `dpinger`, `syslogd`) | T1 | 2 min / 10 | serviço em execução | **Não validada** no equipamento |
| Enviar Wake-on-LAN pelo pfSense | T1 | 1 min / 20 | não | Formato confirmado na documentação do pacote; base para o religamento de máquinas |
| Reiniciar o pfSense (firewall) | **T2** | 1 h / 2 | volta a responder | **Toda a rede cai**; **não validada** |

**Nunca existirão:** comando livre ou shell, desligar (`halt`), restaurar configuração, criar ou editar regras livres, gerenciar usuários ou chaves, resetar de fábrica, adotar ou remover dispositivos. Um teste falha se o catálogo ganhar algo parecido.

## Como usar

1. **Chave de ação** (Central → cartão do equipamento → *Guardar chave de ação*): crie no UniFi/pfSense uma chave com os poderes **mínimos** para as ações que pretende usar. Ela só é lida pelo motor de ações.
2. **Central → Modo de operação**: marque **só** as ações desejadas e ative o modo de interação (a Central pede confirmação). O botão **Voltar ao modo somente leitura agora** é o *kill switch*: vale imediatamente, sem reiniciar o Core, inclusive entre a pré-visualização e a execução.
3. **No app → aba Rede**: o banner mostra o modo. Com o modo ativo, aparecem atalhos: *Reiniciar serviço* e *Reiniciar pfSense* no cartão do pfSense; *Reiniciar* e *Ciclar PoE…* em cada dispositivo UniFi online.
4. Toque em um atalho → leia o **alvo e o impacto** → digite a **senha** (e, em T2, o **nome do alvo**) → *Executar* → acompanhe o resultado no topo da tela. *Histórico de ações* lista as anteriores.

## Garantias testadas (sem equipamento real)

`test_actions.py` e `test_console.py` (Core), `ActionModelsTest` (app) e o ponta a ponta `scripts/test_actions_e2e.py` cobrem: modo padrão somente leitura e falha fechada; ação não habilitada; kill switch entre preview e execução; senha errada negada, auditada e limitada sem escrever nada; preview de uso único, de outro usuário e expirado; confirmação T2; alvo inexistente/offline; serviço fora da lista; MAC e porta inválidos (sem coerção de tipos); *cooldown*, limite por hora, idempotência e alvo ocupado; chave de ação ausente; chave revogada e identidade trocada registradas como falha sem vazar nada; cliente de escrita recusando qualquer caminho/corpo fora da regra; ausência de senha e chaves em logs e respostas.

## Limites e o que falta

- **Não validado em equipamento real**; formatos do pfSense a confirmar com o relatório de compatibilidade da Central.
- Sem biometria (`MOB-17`): a reautenticação é a senha.
- Sem notificação ao operador depois de cada ação (`AUTO-06`), sem reversão automática (as ações atuais voltam sozinhas ou não têm o que desfazer; ações com reversão, como bloqueio de endereço, não existem), sem janela de manutenção agendada.
- Ligar computadores pelo próprio Core (inventário de máquinas, Wake-on-LAN direto na rede local e verificação de que ligaram) é a **próxima etapa**; hoje só existe o envio pelo pfSense.
- Sem revisão de segurança independente (`AUTO-10`).
