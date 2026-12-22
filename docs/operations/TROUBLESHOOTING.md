> [!NOTE]
> **NETRA · Navegação**
> [Visão](../../README.md) · [Documentação](../README.md) · [FAQ](../FAQ.md) · [Central](CENTRAL.md) · [Integrações](INTEGRACOES.md) · [Ações](ACOES.md) · [Backlog](../TODO.md)

# Solução de problemas (`OPS-09`)

Comece pela **Central → Logs** e pelo **relatório de compatibilidade**. Nunca cole senhas, chaves ou impressões digitais em canais públicos.

## Central e Core

| Sintoma | Causa provável | O que fazer |
|:--|:--|:--|
| A Central abre e diz "Abra a Central pelo programa" | Abriu o endereço sem o token | Feche e abra o atalho *NETRA Central* de novo (o link com o token é gerado a cada execução) |
| "A porta 8443 já está em uso" | Outro programa (ou um Core antigo) na porta | Feche o outro processo; ou pare o Core pela Central |
| Core "Parado" logo após iniciar | Falha de inicialização | Veja **Logs**; erros de certificado ausente ou de permissão da chave aparecem ali |
| "Conclua a configuração inicial" | Primeiro uso não feito | Faça o primeiro uso na Central |
| Windows: SmartScreen bloqueou | Instalador não assinado | Confira o SHA-256 e use *Mais informações → Executar assim mesmo* |
| Depois de atualizar, o banco "mudou" | Migração aplicada na inicialização | É esperado; a cópia anterior está em `backups/netra-antes-*.db` |

## Celular

| Sintoma | Causa provável | O que fazer |
|:--|:--|:--|
| Não conecta ao Core | Firewall do PC, rede diferente, IP mudou | Mesma rede Wi-Fi; libere a porta 8443 só para a rede local (a Central mostra o comando); confira o endereço mostrado na Central |
| "Identidade do Core mudou" | Certificado recriado ou outro servidor | **Não entre**; compare a impressão digital com a da Central |
| Aba Rede: "Não configurado" | Integração não conectada | Conecte em **Central → pfSense/UniFi** |
| Aba Rede mostra "Sem dados do link" | pfSense não conectado | O cartão Link/WAN depende do pfSense |
| Sem atalhos de ação | Modo somente leitura, ação não habilitada ou sem chave de ação | Central → Modo de operação; chave de ação no cartão do equipamento; só administradores veem atalhos utilizáveis |

## Integrações (estados mostrados)

| Estado | Significado | Ação |
|:--|:--|:--|
| `credential_rejected` | O equipamento recusou a chave | Gere outra chave de leitura e reconecte (o Core só tenta de novo após 1 minuto) |
| `identity_changed` | A impressão digital do equipamento mudou | Confirme no painel do equipamento por que o certificado mudou e **reconecte conferindo a nova identidade**; nunca ignore |
| `unsupported_version` | O endpoint não existe nesta versão | Gere o **relatório de compatibilidade**; pfSense: confirme o pacote REST instalado e a versão |
| `unreachable` | Sem resposta ou certificado não confiável | Endereço, firewall entre o Core e o equipamento, porta (UniFi servidor próprio costuma ser 8443) |
| `bad_response` | Formato inesperado | Relatório de compatibilidade; os campos podem diferir na sua versão |
| `vault_error` | Cofre ilegível, adulterado ou sem a chave | Restaure `integrations/` do backup do computador ou recadastre as credenciais |

## Ações

| Mensagem do Core | Significado |
|:--|:--|
| `actions_disabled` | Modo somente leitura ou ação não habilitada (Central) |
| `action_credential_missing` | Falta a **chave de ação** deste equipamento |
| `reauth_failed` / `rate_limited` | Senha incorreta; 5 negações em 5 min bloqueiam por alguns minutos |
| `confirmation_mismatch` | O nome do alvo digitado não é idêntico |
| `preview_not_found` | A pré-visualização expirou (2 min) ou já foi usada: refaça |
| `cooldown` / `hourly_limit` / `busy` | Limites de segurança da ação |
| Status `unverified` | O pedido foi aceito, mas não foi possível confirmar o resultado: confira o equipamento |
| Status `failed` | Veja o detalhe; nada foi alterado quando a causa é chave recusada ou identidade trocada |

## Atualizações

| Mensagem | O que fazer |
|:--|:--|
| "Sem conexão com o GitHub" | Normal sem internet; a Central e o app tentam de novo sozinhos. *Verificar agora* força |
| "O GitHub limitou as consultas" | Aguarde (limite por endereço de rede); tente mais tarde |
| A versão nova não aparece | A release só é oferecida quando o pacote do seu sistema e as somas já foram anexados (alguns minutos após a publicação) |
| "A soma de verificação NÃO confere" | O arquivo foi alterado ou corrompido: **nada foi instalado**. Tente de novo; se persistir, baixe manualmente e confira o SHA-256 da página de releases |
| "A atualização automática só funciona no programa instalado" | Execução a partir do código-fonte; instale pelo instalador ou `install.sh` |
| "Há uma ação em andamento em um equipamento" | A Central recusa atualizar durante uma ação; aguarde terminar |
| Android: "assinado com outra chave" | O APK novo tem assinatura diferente da instalada: desinstale e instale de novo (apaga os dados locais do app) |
| Android pede permissão para instalar | Permita *instalar apps desta fonte* para o NETRA (só serve para atualizar o próprio app) |

## Coletar informações para pedir ajuda

`netra-central self-test`, `netra-central paths`, as últimas linhas dos **Logs** (sem segredos) e o **relatório de compatibilidade**.
