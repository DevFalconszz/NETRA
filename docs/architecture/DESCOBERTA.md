# ADP-06 — Escopo de descoberta de equipamentos

**Estado:** escopo definido; descoberta automática não implementada. A conclusão desta tarefa não autoriza varredura, configuração de rede ou acesso a equipamentos. A primeira integração deverá usar cadastro manual de fontes explicitamente autorizadas.

## Limites obrigatórios para implementação futura

1. Desativada por padrão e iniciada somente por operador autenticado e autorizado, com confirmação para cada execução. Nenhuma sondagem em inicialização, instalação ou login.
2. O operador informa uma lista explícita de destinos e protocolos aprovados; nenhum alcance é inferido de interface, rede local, DNS, vizinhos, histórico ou nuvem. Bloquear destinos fora da lista inclusive após resolução DNS e redirecionamento. DNS e redirecionamentos precisam de tratamento seguro contra mudanças de resolução antes de uso.
3. Nenhuma rede pública, faixa inteira, domínio ou destino de terceiros é incluído automaticamente. Endereços e autorização específicos permanecem privados e fora do repositório.
4. Apenas operações de leitura de protocolos previamente implementados e aprovados. Não tentar credenciais padrão, portas arbitrárias, acesso a consoles, comandos remotos ou operações de escrita; não utilizar descoberta por força bruta.
5. Cada execução futura exige limites configurados antes do início para número de destinos, taxa, concorrência, tempo por operação, tentativas e duração total; os valores seguros e limites máximos precisam de validação em laboratório antes da implementação. Cancelamento deve impedir novas tentativas, sem prometer cancelar E/S já bloqueada.
6. Resultados são candidatos, não identidade nem permissão. Confirmação humana e validação de identidade/TLS ou mecanismo equivalente antecedem armazenamento de credenciais e integração. Indisponibilidade não prova que um equipamento esteja desligado.
7. Registrar autor, escopo aprovado, horário e resultado categorizado em auditoria; não registrar segredos, payloads ou inventário completo em logs. Falha na auditoria impede início; retenção e acesso seguem as políticas de dados.
8. Testar primeiro com fixtures e transporte simulado: fora do escopo, DNS alterado, cancelamento, timeouts, limite de taxa, erros de autenticação, falha de auditoria e ausência de efeitos de escrita. Somente depois planejar testes em equipamentos expressamente autorizados.

## Evidência e pendências

Esta entrega define política, não implementa scanner, interface, autorização ou auditoria de execução. A implementação só pode avançar após revisão de segurança e definição de limites testáveis, fontes e mecanismos de confiança. Veja [spike SNMP](SNMP-SPIKE.md) e [pesquisa das integrações](INTEGRACOES-FUTURAS.md).
