# Pesquisa preliminar — conexões futuras do NETRA

**Pesquisa em 11 de dezembro de 2026.** Plano genérico, sem topologia real, credenciais ou acesso à rede. A disponibilidade de recursos depende de edição, versão, implantação e permissões efetivas; na data desta pesquisa não havia adaptadores reais (estado atual no [guia de integrações](../operations/INTEGRACOES.md)).

> [!NOTE]
> **Atualização de 21/12/2026:** a pesquisa detalhada, com APIs, painéis, atalhos por risco e plano de teste, está em [Integração pfSense e UniFi](INTEGRACAO-PFSENSE-UNIFI.md). Ela corrige um ponto desta página: o pacote REST de terceiros do pfSense entrou em modo de manutenção e a API nativa do pfSense 26.10 ainda não está documentada publicamente; por isso o primeiro passo recomendado para o pfSense é leitura por SNMP.

## Desenho pretendido

O usuário pretende hospedar o Core neste computador. O Android será cliente autenticado por HTTPS do Core; o Core poderá consultar fontes autorizadas na rede de gerenciamento. Não se presume que o computador que abre o painel pfSense seja o firewall, nem que o servidor UniFi e o firewall sejam hosts distintos: isso precisa ser confirmado privadamente. O aplicativo não recebe credenciais dos equipamentos.

```text
Android -- HTTPS autenticado --> Core Master neste computador
                                      |-- leitura autorizada --> firewall pfSense
                                      |-- leitura autorizada --> UniFi Network Server
                                      +-- futuramente --> hosts autorizados
```

O protótipo atual permanece experimental. Vínculo de identidade do Core, armazenamento seguro, instalação como serviço e validação Android ainda faltam. A operação não deve depender de manter o celular aberto, mas depende do computador do Core ligado e de conectividade.

## Candidatos de integração

| Fonte | Caminho a investigar | Limitações |
|:--|:--|:--|
| pfSense | A [documentação oficial de SNMP](https://docs.netgate.com/pfsense/en/latest/services/snmp.html) descreve métricas de sistema e rede; a [lista de pacotes](https://docs.netgate.com/pfsense/en/latest/packages/list.html) menciona net-snmp com SNMPv3. | Confirmar edição, versão, pacote e capacidades instaladas. SNMPv1/v2c não cifra a comunidade; não pressupor SNMPv3 no serviço padrão. Não ativar serviço nem criar regras sem aprovação. |
| pfSense Plus | [Netgate Nexus](https://docs.netgate.com/pfsense/en/latest/nexus/index.html) documenta API REST para Plus 25.07 e posteriores. | Não presumir Nexus disponível em CE ou na instalação do usuário; verificar operações e permissões somente leitura na versão efetiva. Não confundir com API de TNSR. |
| UniFi Network | A [API oficial Network](https://developer.ui.com/network/v11.1.61/gettingstarted) descreve integração local e endpoints de leitura de sites, dispositivos e clientes. | Confirmar versão, instalação em servidor próprio, URL, identidade TLS e escopos reais da chave. A API também oferece ações de escrita: uso de GET não prova que a credencial tenha permissão exclusivamente de leitura. |
| Computadores | Inventário/status poderá vir de fonte autorizada, ou futuramente de agente ou telemetria apropriada ao sistema operacional. | UniFi pode informar clientes conectados, mas isso não comprova que o sistema esteja íntegro ou que um serviço esteja funcionando. Nenhum agente ou acesso aos hosts foi implementado. |

Para Android fora da rede local, estudar VPN ou gateway autenticado após revisão; não expor interfaces administrativas ou servidores diretamente à internet. Acesso móvel de leitura é o primeiro objetivo; operações de controle exigem projeto e autorização separados, com escopos, aprovação, auditoria e reversão.

## Informações necessárias antes de planejar testes

- Edição e versão do pfSense e se o firewall é físico ou virtual.
- Versão do UniFi Network e sistema operacional/tipo de instalação do servidor.
- Sistema operacional do computador do Core e se ficará ligado continuamente.
- Quais máquinas são apenas estações que abrem painéis e quais executam os serviços; funções dos demais computadores.
- Quais dados de leitura se deseja acompanhar e se o acesso móvel será local ou também remoto.
- Autorização explícita, limites de alvos e janela de testes; detalhes reais e inventário devem ficar em local privado. **Não enviar senhas, chaves, tokens ou topologia sensível no chat ou repositório público.**

Não foram feitos scans, conexões, alterações de firewall ou testes com equipamento real nesta pesquisa.
