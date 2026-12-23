> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) · [Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) · [Pitch](https://github.com/DevFalconszz/netra/blob/main/docs/PITCH.md) · [Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md)

# NETRA — Visão e arquitetura

## 1. Objetivo

Centralizar a observação de infraestruturas de rede autorizadas e, em fases futuras, apoiar operações de recuperação supervisionadas. Na arquitetura **NETRA Master–Client**, um Core Master auto-hospedado em Linux ou Windows é o servidor da instalação; o Android é cliente autenticado. O Master deverá operar mesmo com o app fechado. O operador mantém o controle das decisões. O NETRA não substitui firewalls, switches ou controladores.

## 2. Problema e público

| Problema | Consequência |
|:--|:--|
| Consoles isolados por fornecedor | Diagnóstico lento e dependente de memória de quem opera. |
| Documentação desatualizada | Topologia, VLANs e dependências divergem da realidade. |
| Falta de histórico | Incidentes recorrentes não geram aprendizado. |
| Acesso remoto improvisado | Risco de exposição de consoles administrativos. |

**Públicos considerados:** administradores de redes pequenas e médias, laboratórios, integradores e entusiastas de homelab que gerenciam ambientes próprios ou sob autorização explícita.

## 3. Arquitetura proposta

```text
┌─────────────────────┐
│  NETRA Mobile       │  Android · Kotlin · UI leve
│  dashboard/status   │
└──────────┬──────────┘
           │ HTTPS + identidade
┌──────────▼──────────┐
│  Gateway            │  limite de confiança, TLS, rate limit
└──────────┬──────────┘
           │
┌──────────▼──────────┐
│  NETRA Core Master  │  Linux / Windows · Python / FastAPI
│  API / authz /      │
│  inventário /       │
│  auditoria          │
└───┬────────┬────────┘
    │        │
    │        ├── Sentinel: coleta, métricas, incidentes, alertas
    │        ├── Inventário: ativos, portas, VLANs, serviços
    │        └── Automação supervisionada (fase futura)
    │
┌───▼─────────────────┐
│  Adaptadores        │  pfSense · UniFi · outros
│  somente leitura    │
└─────────────────────┘
```

### Componentes

| Componente | Responsabilidade | Estado |
|:--|:--|:--|
| **Mobile** | Dashboard, incidentes, estado da conexão. | Protótipo Android: leitura, aba Rede, atalhos de ação e sessão cifrada (testada na JVM); validação em aparelho pendente |
| **Core** | API, identidade, autorização, inventário, auditoria. | Experimental: autenticação, escopos por papel, leituras e auditoria; autorização por recurso e revisão de segurança pendentes |
| **Sentinel** | Coleta periódica, métricas, histórico e alertas. | Parcial: política de polling, scheduler de mock e regras em memória; sem integração ao Core |
| **Modules** | Adaptadores por fornecedor, testáveis com fixtures. | Mock sintético; pfSense e UniFi somente leitura, com validação real parcial ([guia](operations/INTEGRACOES.md)) |
| **Gateway** | Acesso remoto seguro, sem expor consoles. | Planejado |
| **Automation** | Ações limitadas, aprovadas e reversíveis. | Experimental e desligada por padrão; testada só com equipamentos falsos; sem rollback |
| **Hardware / Console** | Extensões opcionais. | Futuro |

## 4. Fluxo de dados (MVP)

1. O app solicita o estado dos ativos ao Core.
2. O Core lê dados sintéticos (ou fixtures) do adaptador.
3. O Sentinel calcula saúde e gera eventos fictícios.
4. O Core devolve JSON tipado conforme os contratos.
5. O app renderiza dashboard, lista de ativos e incidentes.

**Nenhuma escrita em equipamento ocorre no MVP.**

O fluxo acima é o do MVP com dados sintéticos: o trecho app → Core foi exercitado na JVM, mas não em aparelho, e o Sentinel ainda não participa. A leitura de equipamentos reais e as ações seguem rotas separadas (`/integrations` e `/actions`, ver [exemplos da API](API.md)). O app não acessa consoles nem recebe credenciais dos equipamentos. O Master usa conectividade e rotas autorizadas; não exige instalação no firewall ou uma placa por dispositivo. No uso local o Gateway pode ser HTTPS no Core ou proxy; remotamente aplica-se o [ADR 0006](adr/0006-gateway-acesso-remoto.md). Ver [ADR 0007](adr/0007-master-client.md).

## 5. Escopo do MVP

### Dentro

- API local com health check e OpenAPI.
- Contratos versionados para ativos, métricas e eventos.
- Dados sintéticos reproduzíveis.
- Dashboard Android com lista de ativos e status.
- Testes automatizados e execução local documentada.

### Fora

- Execução remota arbitrária ou shell.
- Controle físico, reinício de equipamentos ou mudança de configuração (o modo de interação experimental está [fora do MVP](operations/ACOES.md)).
- Acesso WAN direto a pfSense ou UniFi.
- Multiusuário com SSO, faturamento ou SLA.
- Coleta de redes sem autorização.

## 6. Requisitos não funcionais

| Requisito | Direção inicial |
|:--|:--|
| **Leveza** | App útil em Android modesto; baixo consumo de RAM e bateria. |
| **Segurança** | TLS, autenticação forte, autorização granular, auditoria. |
| **Portabilidade** | Core executável em Linux; SQLite no protótipo. |
| **Observabilidade** | Logs estruturados, health check e métricas do próprio serviço. |
| **Reprodutibilidade** | Ambiente local documentado e testes com fixtures. |
| **Acessibilidade** | Contraste adequado, rótulos e navegação por teclado no site. |

## 7. Modelo de segurança (resumo)

- Nenhum console administrativo exposto diretamente à internet.
- Credenciais com privilégio mínimo e armazenamento seguro.
- Operações sensíveis exigem confirmação humana, limites, timeout e rollback.
- Dados reais de instalações ficam em repositório privado.
- Testes usam mocks e dados sintéticos.

Detalhes e limites em [SECURITY.md](../SECURITY.md).

## 8. Decisões em aberto

| Decisão | Por que importa |
|:--|:--|
| Proxy confiável e autorização por recurso | Condiciona qualquer exposição além da rede local. |
| Persistência de produção | SQLite resolve o protótipo ([ADR 0004](adr/0004-persistencia-sqlite.md)); produção pode exigir PostgreSQL. |
| Gateway ou túnel | O [ADR 0006](adr/0006-gateway-acesso-remoto.md) e o [ADR 0010](adr/0010-wireguard-acesso-remoto-operador-unico.md) (proposto) ainda não foram validados. |
| Compatibilidade de equipamentos | Falta a matriz de versões suportadas (`ADP-11`). |
| Licença | Define uso e redistribuição. |
| Nome de pacote Android | Impacta publicação e identidade. |

Decisões relevantes devem virar ADRs em `docs/adr/` quando o projeto entrar em implementação.

## 9. Critérios de sucesso do protótipo

- Subir backend e app localmente seguindo apenas a documentação.
- Visualizar ativos e incidentes sintéticos de ponta a ponta.
- Reproduzir os testes em uma máquina limpa.
- Não exigir credenciais reais nem acesso à internet além das dependências.
- Manter o site e a documentação consistentes com o estado real.

## 10. Documentação relacionada

- [Definição de produto](product/README.md) — personas, escopo e requisitos.
- [Arquitetura C4](architecture/README.md) — contexto, containers e implantação.
- [Modelo de dados](architecture/DATA-MODEL.md) — entidades e relações do MVP.
- [Modelo de documentação de redes](network-site-template/README.md)
- [Roadmap](../ROADMAP.md)
- [Pitch](PITCH.md)
- [Contratos](../contracts/README.md)
- [Publicação do site](PAGES.md)
