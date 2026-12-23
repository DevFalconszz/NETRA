> [!NOTE]
> **NETRA · Navegação**
> [Visão](../README.md) · [Documentação](README.md) · [Instalar](operations/INSTALAR.md) · [Central](operations/CENTRAL.md) · [Solução de problemas](operations/TROUBLESHOOTING.md) · [Segurança](../SECURITY.md)

# Perguntas frequentes (`OPS-06`)

**O NETRA está pronto para produção?** Não. É experimental: testado principalmente com dados sintéticos e equipamentos falsos (a leitura real de pfSense e UniFi é parcial), sem revisão de segurança independente e sem licença definida. Use apenas com chaves dedicadas e de menor privilégio, e entenda os riscos.

**O NETRA altera meus equipamentos?** Por padrão, **nunca**: só lê. O [modo de interação](operations/ACOES.md) é opcional, desligado por padrão e só pode ser ligado pela Central, no computador do Core.

**Preciso expor o Core à internet?** **Não** e não deve. Para usar fora de casa, veja o [acesso remoto por WireGuard](operations/ACESSO-REMOTO.md) (só uma porta UDP).

**O celular guarda a senha do pfSense/UniFi?** Não. Só o Core guarda as credenciais dos equipamentos (cofre cifrado). O app fala apenas com o Core.

**Por que o pfSense pede um pacote de terceiros?** As versões atuais do pfSense não têm API REST nativa; o adaptador usa o pacote `pfSense-pkg-RESTAPI`, que roda como root no firewall e está em manutenção. Instalar é decisão sua. A API nativa do pfSense 26.10 será avaliada quando tiver documentação pública.

**Qual a diferença entre a chave de leitura e a chave de ação?** A de leitura nunca escreve. A de ação é separada, só é usada pelas ações que você habilitou, e deve ter os poderes mínimos necessários.

**O que acontece se eu esquecer o modo de interação ligado?** As ações ainda exigem senha, confirmação e respeitam limites, mas o ideal é voltar ao somente leitura quando não precisar: Central → *Voltar ao modo somente leitura agora*.

**Perdi a senha do administrador. E agora?** A recuperação ainda não existe (`SETUP-04`). Hoje é preciso restaurar um backup ou reinstalar (os dados do Core ficam em `~/.local/share/netra` no Linux e `%LOCALAPPDATA%\NETRA` no Windows).

**Perdi o celular.** Troque a senha do administrador (revogar sessões ainda é manual) e, se usa WireGuard, remova o *peer* do aparelho.

**O Windows avisou que o app não é reconhecido.** O instalador **não é assinado** (SmartScreen). Confira o SHA-256 publicado na release e use *Mais informações → Executar assim mesmo* se confiar.

**Como atualizo o NETRA?** A Central e o app (a partir da 0.2.1) procuram sozinhos uma versão nova no GitHub oficial e a identificam na tela; você decide quando instalar (*Atualizar agora*). Nada é instalado sem o seu pedido, e o pacote só é aceito se o SHA-256 bater com o da release. Quem está na 0.2.0 ou antes instala a 0.2.1 manualmente uma vez. Detalhes: [Instalar](operations/INSTALAR.md).

**A verificação de atualização envia dados?** Só uma consulta ao GitHub, que vê o seu endereço de rede (nenhuma informação do NETRA ou da sua rede interna). Dá para desligar nas duas telas.

**Onde ficam meus dados?** Linux: `~/.local/share/netra`; Windows: `%LOCALAPPDATA%\NETRA`. Desinstalar não os apaga. `netra-central paths` mostra os caminhos.

**Posso usar em Mac ou Raspberry Pi?** Ainda não há pacote para macOS nem ARM.

**Como reporto uma falha de segurança?** Pelo relato privado do GitHub (aba *Security*); veja o [SECURITY.md](../SECURITY.md).
