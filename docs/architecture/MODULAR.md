# NETRA · Evolução modular

**Estado:** especificação inicial e catálogo interno; módulos, gerenciador de ciclo de vida, API de módulos e aplicativo permanecem planejados. Não é uma plataforma operacional.

O Core mantém inventário canônico, identidade, autorização, auditoria e integração por contratos versionados. O catálogo interno em `server/app/core/module_catalog.py` identifica os 11 módulos solicitados e Intelligence; não carrega código de terceiros, não habilita módulos e não é exposto por HTTP.

| Módulo | Responsabilidade planejada | Restrição essencial |
|:--|:--|:--|
| Power Manager | Estado, histórico e energia | Wake-on-LAN somente após autorização e validação em laboratório; confirmação separada da solicitação. |
| Topology | Conexões e evidências | Inferência nunca equivale a conexão física confirmada. |
| Switch Manager | Interfaces e vizinhos | Portas críticas ou desconhecidas protegidas; MVP somente leitura. |
| Firewall Manager | Saúde, interfaces e serviços | Adaptadores por fornecedor; sem comandos livres. |
| Network Diagnostics | Resultados de verificações | Destinos e testes limitados ao escopo autorizado. |
| Sentinel | Séries, alertas e incidentes | Ausência de telemetria não prova indisponibilidade. |
| Wi-Fi Manager | APs, redes e indicadores | Capacidades variam por fabricante; localização aproximada identificada. |
| Hardware Monitor | Recursos e estado de agentes | Privilégio mínimo e autenticidade de agentes. |
| Service Manager | Serviços e dependências | Diferenciar falha de ausência de dados. |
| Backup & Configuration | Registros e versões | Segredos protegidos; restauração fora do MVP. |
| Operations Center | Visão consolidada | Consumir contratos sem duplicar lógica dos módulos. |
| Intelligence | Contexto e recomendações | Somente leitura; não autoriza nem executa operações. |

## Sequência e gates

1. Fundação: contratos, catálogo e posterior gerenciador; inventário compartilhado, auth, RBAC e auditoria antes de expor dados.
2. Observabilidade sintética: Sentinel, hardware, serviços e diagnósticos, com estados desconhecidos e falhas parciais.
3. Topologia, switches e Wi-Fi somente leitura; depois firewall e registros de backup, com adaptadores autorizados.
4. Android e Operations Center: integração incremental, offline e estados indisponíveis; não armazenar credenciais de equipamentos.
5. Intelligence: somente contexto sanitizado e autorizado; nenhum provedor externo recebe segredos ou configuração completa.
6. Energia e operações: primeiro simulação; depois laboratório autorizado, executor separado, aprovação humana, limites, auditoria e recuperação. Firewall desligado requer agente e conectividade independentes previamente validados.

Cada módulo exige especificação própria, contratos, testes sintéticos, integração Core e Android, revisão de permissões e privacidade, documentação e critérios de aceitação antes de ser considerado concluído. A lista detalhada está em [TODO.md](../TODO.md); a especificação separada está em [NETRA Intelligence](../ai/README.md).

Os marcos M0–M6 existentes continuam vigentes; essas etapas detalham o escopo, sem antecipar aprovação de segurança ou operação em rede real.
