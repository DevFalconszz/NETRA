> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../../README.md) · [Documentação](../README.md) · [Plano](../PLAN.md) · [Backlog](../TODO.md) · [Glossário](../GLOSSARY.md) · [Arquitetura](../PROJECT.md)

# 👤 NETRA · Personas e jobs-to-be-done

Este documento define **para quem** o NETRA existe e **qual trabalho** ele precisa resolver. As personas abaixo são **hipóteses de produto**, não resultados de pesquisa validada. A validação está prevista em `PROD-08` (entrevistas) e pode ajustar prioridades e escopo.

> [!IMPORTANT]
> O MVP atende **uma instalação por vez**, com dados sintéticos e leitura somente. Personas que exigem multi-tenant, SSO empresarial ou automação irrestrita estão fora do MVP.

## Resumo

| Persona | Papel | Prioridade | Foco no MVP |
|:--|:--|:--|:--|
| **Ana Ribeiro** | Administradora de TI de PME | Primária | Diagnóstico rápido no celular e documentação mínima. |
| **Rafael Nunes** | Integrador / MSP | Secundária | Instalação repetível, leitura segura e evidência para o cliente. |
| **Camila Souza** | Homelab / entusiasta | Terciária | Baixo consumo, auto-hospedagem e aprendizado. |

## Persona primária — Ana Ribeiro

| Campo | Descrição |
|:--|:--|
| **Contexto** | Coordena a TI de uma PME com 80–150 usuários. Opera pfSense, dois switches gerenciáveis e seis APs UniFi, sem equipe dedicada de redes. |
| **Rotina** | Divide o dia entre suporte ao usuário, fornecedores e projetos. Recebe alertas por WhatsApp e planilhas desatualizadas. |
| **Dispositivo** | Android intermediário; às vezes responde incidentes pelo celular, fora do escritório. |
| **Conhecimento** | Sólido em infraestrutura geral; não decora portas, VLANs e dependências de cada serviço. |

### Dores

- Descobrir “o que está caindo” exige abrir firewall, controlador Wi-Fi, monitoramento e planilhas.
- A documentação envelhece e ninguém sabe qual versão está correta.
- Acesso remoto é improvisado, muitas vezes expondo consoles administrativos.
- Incidentes recorrentes não deixam histórico consultável.

### Objetivos

- Identificar rapidamente se o problema é internet, firewall, switch, Wi-Fi ou serviço.
- Ter uma visão única, confiável e atualizada do ambiente.
- Resolver o básico pelo celular sem abrir cinco ferramentas.
- Reduzir o tempo de triagem e o retrabalho de documentação.

### Jobs-to-be-done

1. **Quando algo parece lento ou fora do ar**, quero saber onde olhar primeiro, para não testar equipamentos aleatoriamente.
2. **Quando preciso explicar o ambiente**, quero uma visão de ativos e dependências, para não reconstruir a topologia de memória.
3. **Quando estou fora da empresa**, quero consultar o estado com segurança, para não pedir que alguém abra um console por mim.
4. **Quando um incidente se repete**, quero ver o histórico, para tratar a causa em vez do sintoma.

### Critérios de sucesso percebidos

- Chegar ao componente suspeito em menos de 2 minutos.
- Não precisar de planilha paralela para o inventário básico.
- Sentir segurança ao acessar remotamente.

### Fora do que Ana precisa no MVP

- Configurar firewall ou reiniciar equipamentos pelo app.
- Gerenciar várias empresas ou clientes na mesma instalação.
- Relatórios executivos sofisticados.

## Persona secundária — Rafael Nunes

| Campo | Descrição |
|:--|:--|
| **Contexto** | Integrador que mantém de 10 a 30 redes pequenas para clientes diferentes. Trabalha com pfSense e UniFi e precisa padronizar o atendimento. |
| **Rotina** | Alterna entre visitas, remoto e propostas. Cada cliente tem uma documentação em formato diferente. |
| **Dispositivo** | Notebook no trabalho pesado; celular para conferências rápidas. |
| **Conhecimento** | Avançado em redes e fornecedores; valoriza automação, mas desconfia de ferramentas que prometem demais. |

### Dores

- Reinstalar e redocumentar o mesmo padrão em cada cliente.
- Depender de acesso remoto frágil e pouco auditável.
- Não conseguir provar o que foi consultado ou alterado.
- Ferramentas de mercado caras ou presas a um único fornecedor.

### Objetivos

- Padronizar inventário, diagnóstico e evidências entre clientes.
- Instalar rapidamente em ambiente auto-hospedado.
- Manter leitura segura e trilha de auditoria.
- Evoluir para operações supervisionadas sem trocar de plataforma.

### Jobs-to-be-done

1. **Quando assumo uma rede existente**, quero levantar ativos e dependências, para entregar diagnóstico sem semanas de arqueologia.
2. **Quando atendo um cliente remotamente**, quero acesso controlado e auditável, para reduzir risco e retrabalho.
3. **Quando o cliente pergunta o que aconteceu**, quero histórico e evidência, para justificar a ação técnica.
4. **Quando repito a instalação**, quero um procedimento único, para reduzir erro e tempo.

### Critérios de sucesso percebidos

- Instalar e validar uma instância em menos de uma hora.
- Reutilizar o mesmo modelo de documentação em todos os clientes.
- Nenhuma credencial de cliente no repositório ou em log.

### Limite importante

O MVP é **single-tenant**. A gestão multi-cliente é um requisito pós-MVP e depende de decisão explícita de arquitetura. Rafael pode usar instâncias separadas por cliente, sem que isso seja tratado como multi-tenant no produto.

## Persona terciária — Camila Souza

| Campo | Descrição |
|:--|:--|
| **Contexto** | Entusiasta de homelab e auto-hospedagem. Administra a própria rede, servidores e serviços domésticos. |
| **Rotina** | Testa ferramentas novas, prefere dados locais e evita dependência de nuvem. |
| **Dispositivo** | Celular Android e servidor caseiro. |
| **Conhecimento** | Intermediário a avançado; tolera configuração, mas valoriza documentação clara. |

### Dores

- Ferramentas de monitoramento pesadas para uma rede pequena.
- Dados enviados para nuvem sem necessidade.
- Falta de uma visão simples de ativos e serviços.

### Objetivos

- Monitorar o próprio laboratório com baixo consumo.
- Manter tudo local e reproduzível.
- Aprender sobre a própria rede sem uma plataforma corporativa.

### Jobs-to-be-done

1. **Quando um serviço caseiro falha**, quero ver o estado dos ativos, para não testar tudo manualmente.
2. **Quando mudo a rede**, quero atualizar a documentação, para não esquecer o que conectei.
3. **Quando avalio uma ferramenta**, quero instalar sem nuvem obrigatória, para manter controle dos dados.

### Critérios de sucesso percebidos

- Rodar em hardware modesto.
- Não exigir conta externa.
- Instalação documentada e reversível.

## Anti-personas

| Anti-persona | Por que não é foco |
|:--|:--|
| **Grande empresa / SOC** | Exige escala, SSO, multi-tenant, SIEM e SLA enterprise fora do escopo do 1.0. |
| **Atacante ou curioso sem autorização** | O NETRA só opera redes sob administração autorizada. |
| **Usuário que quer shell remoto** | O produto não executa comandos arbitrários nem substitui acesso administrativo. |
| **Cliente que quer configuração automática irrestrita** | Automação é supervisionada, com allowlist, aprovação, limite e rollback. |

## Premissas a validar

| Premissa | Como validar | Impacto se falsa |
|:--|:--|:--|
| O celular é usado em incidentes reais. | Entrevistas (`PROD-08`) e teste de uso. | Reduz prioridade do app; foco em web responsiva. |
| Inventário + telemetria no mesmo lugar resolve dor real. | Entrevistas e protótipo. | Revisar proposta de valor. |
| Leitura somente já entrega valor. | Demonstração com dados reais autorizados. | Antecipar operações supervisionadas, com mais risco. |
| Auto-hospedagem é preferência forte. | Entrevistas com as três personas. | Reavaliar modelo de deploy. |
| Uma instalação por cliente é aceitável no MVP. | Conversa com Rafael. | Multi-tenant sobe de prioridade. |

## Relação com o backlog

| Persona | Tarefas relacionadas |
|:--|:--|
| Ana | `PROD-06` fluxos, `MOB-06` dashboard, `MOB-07` ativos, `MOB-08` incidentes. |
| Rafael | `OPS-01` instalação, `SEC-08` auditoria, `ADP-03/04` adaptadores, `OPS-03` backup. |
| Camila | `INFRA-03` compose local, `OPS-01` instalação, `WEB-07` analytics opcional. |

> Próximo passo: validar estas hipóteses com 3–5 entrevistas (`PROD-08`) antes de congelar requisitos de interface.
