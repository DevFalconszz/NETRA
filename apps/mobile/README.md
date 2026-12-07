> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) · [Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) · [Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) · [Pitch](https://github.com/DevFalconszz/netra/blob/main/docs/PITCH.md) · [Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md)

# NETRA Mobile

Aplicativo Android planejado com Kotlin e XML Views, interface leve, tratamento de offline e indicadores de status. Nenhum código executável implementado.

O NETRA Mobile será exclusivamente cliente do **Core Master** de cada instalação. Não fala diretamente com equipamentos nem recebe suas credenciais. Antes de autenticar, selecionará um Core e validará sua conexão TLS e identidade. Cadastro manual HTTPS é planejado; descoberta local autorizada e QR são opcionais, não substituem verificação de identidade. A política para primeiro vínculo, troca de certificado e recuperação de confiança ainda será especificada e testada.

Após a seleção, o app fará login no Core escolhido, renovará a sessão opaca conforme [ADR 0003](../../docs/adr/0003-autenticacao-sessao-opaca.md) e permitirá logout e tratamento offline. Perfis de múltiplos Cores manterão sessões e credenciais isoladas por instalação, sem compartilhamento automático. A interface apresentará Core, usuário, conexão, módulos e última atualização. Ver [fluxos](../../docs/product/FLOWS.md) e [ADR 0007](../../docs/adr/0007-master-client.md).
