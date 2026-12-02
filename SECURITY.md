> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) · [Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) · [Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) · [Pitch](https://github.com/DevFalconszz/netra/blob/main/docs/PITCH.md)

# Segurança NETRA

Projeto documental, **não pronto para produção**.

- Administre apenas equipamentos próprios ou explicitamente autorizados.
- Não exponha consoles administrativos de pfSense, UniFi ou equipamentos diretamente à internet.
- Requeira TLS, autenticação forte, autorização granular e auditoria para acesso remoto.
- Ações sensíveis precisam de confirmação, limites, timeout, revisão e recuperação.
- Não versione senhas, chaves, tokens, IPs públicos, topologias reais, números de série ou MACs de produção.
- A documentação preenchida de cada local deve ficar em repositório privado e restrito.
- Use credenciais de privilégio mínimo e dados sintéticos para testes.

Falhas de segurança não devem ser divulgadas com detalhes exploráveis em issues públicas. Canal formal de disclosure ainda não definido.
