> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) · [Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) · [Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md)

# ADR 0001 — Documentação antes do código

- **Status:** Aceito
- **Data:** 2026-12-02

## Contexto

O projeto nasceu como uma ideia de plataforma de observabilidade de redes, sem backend ou aplicativo implementados. Sem uma base documental, seria fácil prometer funcionalidades inexistentes ou construir módulos sobre premissas contraditórias.

## Decisão

Antes de implementar o MVP, o projeto mantém uma fundação documental explícita:

- visão de arquitetura e escopo do MVP;
- modelo reutilizável de documentação de redes;
- identidade visual e site estático;
- regras de segurança e diretrizes para agentes de IA;
- roadmap com critérios de saída.

Cada afirmação de estado deve ser classificada como **planejado**, **implementado** ou **validado**.

## Consequências

**Positivas**

- Expectativas alinhadas com o estado real.
- Decisões registradas antes de virarem código.
- Base para revisão técnica e contribuições.

**Negativas**

- Progresso visível é mais lento no início.
- Documentação precisa ser mantida junto do código.

## Alternativas consideradas

- **Começar pelo backend e documentar depois:** maior risco de retrabalho e de promessas inconsistentes.
- **Construir uma landing page como se o produto existisse:** rejeitado por integridade e transparência.
