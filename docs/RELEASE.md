> [!NOTE]
> **NETRA · Navegação**
> [Visão](../README.md) · [Documentação](README.md) · [Instalar](operations/INSTALAR.md) · [Assinatura Android](operations/ASSINATURA-ANDROID.md) · [Changelog](../CHANGELOG.md) · [Backlog](TODO.md)

# Política de versões e checklist de release (`DOC-07`, `DOC-08`, `REL-02`, `REL-03`, `REL-04`)

## Versões

- Formato `MAJOR.MINOR.PATCH-experimental` ([SemVer](https://semver.org/lang/pt-BR/) com sufixo de pré-release). Enquanto o sufixo `-experimental` existir, **qualquer versão pode mudar de forma incompatível** e nenhuma é recomendada para produção.
- `MINOR` sobe quando entra uma capacidade nova (por exemplo, a aba Rede, a Central, o modo de interação); `PATCH`, para correções.
- A mesma versão vale para os três artefatos: **Core/Central** (`server/app/version.py`), **app Android** (`versionName` e `versionCode` em `apps/mobile/app/build.gradle.kts`) e a **tag** `vX.Y.Z-experimental`. O CI do desktop **falha** se a tag diferir de `app/version.py`.
- Todas as releases são **pré-releases** no GitHub. Só a mais recente é considerada suportada ([SECURITY.md](../SECURITY.md)). Não há licença definida; uma versão 1.0 depende de `REL-01`.
- Contrato da API: versionado separadamente (`/api/v1`, [ADR 0008](adr/0008-versionamento-api.md)); mudanças só aditivas dentro de `v1`.

### Por que há números diferentes

| Número | Onde aparece | O que versiona |
|:--|:--|:--|
| `0.2.5-experimental` | `server/app/version.py`, app Android, tag e release | O produto distribuído (Core/Central e app). |
| `0.1.0` | `contracts/openapi.yaml`, `GET /health` | O contrato da API. |
| `0.1.0` | `server/pyproject.toml` | O pacote Python `netra-core`; não acompanha as releases. |
| `0.4.0-dev` | `CHANGELOG.md` | A numeração do conceito e da documentação, anterior às pré-releases. |

## Checklist de release

Responsável: o mantenedor. Cada item exige evidência (saída de comando ou link).

1. **Escopo**: todo item do `CHANGELOG` tem ID de tarefa; o [backlog](TODO.md) reflete o estado real (sem ✅ por documentação parcial).
2. **Versão** atualizada em `app/version.py` e no Android; `CHANGELOG` com a seção da versão.
3. **Testes** locais: `ruff check`, `pytest` (Core), `scripts/check_contracts.py`, `scripts/check_docs.py`, Gradle (`assembleDebug assembleRelease testDebugUnitTest`) e `scripts/test_mobile_integration.py` e `scripts/test_actions_e2e.py`. Anotar as contagens.
4. **CI** verde no commit da release (Core, Android, docs, CodeQL).
5. **Autoteste do executável**: `netra-central self-test` (o workflow Desktop faz isso em Linux e Windows).
6. **Segurança**: nenhum segredo no diff (`git diff`), `SECURITY.md` e avisos "experimental" coerentes; alertas do Dependabot/CodeQL avaliados.
7. **Publicar** o release como **pré-release** com a tag; o workflow *Desktop* anexa o instalador do Windows, o `.zip`, o pacote Linux, `install.sh` e `SHA256SUMS-desktop.txt`. Anexar o APK e `SHA256SUMS.txt`.
8. **Conferir**: os 7 arquivos presentes; `install.sh` baixando do release e verificando o SHA-256 (o CI e este roteiro o fazem); `NETRA-Central-Setup.exe` com o SHA-256 publicado.
9. **Atualização automática**: a release nova deve ser identificada pela versão anterior (o autoteste do CI cobre a troca de arquivos no Linux e no Windows com um feed local).
10. **Notas** seguindo o modelo abaixo, com **o que foi e o que não foi validado**.

## Modelo de notas

```markdown
## NETRA X.Y.Z — pré-release experimental
### Novidades        (por capacidade, com o ID da tarefa)
### Como instalar    (Windows, Linux, Android; SmartScreen; SHA-256)
### O que foi validado   (testes automatizados, CI, o que foi ensaiado e onde)
### O que NÃO foi validado   (aparelho, equipamentos reais, Windows interativo…)
### Limites e avisos   (somente leitura ou modo de interação, sem assinatura, não usar em produção)
SHA-256 do APK: ...
```

## Atualizar uma instalação existente

- **Windows:** execute o novo `NETRA-Central-Setup.exe` por cima. **Linux:** rode `install.sh` de novo. **Android:** instale o APK novo (a assinatura de debug é a mesma entre versões; trocar de chave exige desinstalar e apaga os dados locais).
- Ao iniciar, o Core **aplica as migrações pendentes** e, se o banco já existia, guarda antes uma cópia `netra-antes-<revisão>-<data>.db` na pasta `backups/`. Para voltar atrás, restaure essa cópia com a versão anterior (migrações não têm rebaixamento).
- **Automático (0.2.1+):** a Central e o app identificam a versão nova e oferecem instalá-la ([como funciona](operations/INSTALAR.md#atualizações-automáticas-a-partir-da-021)). Só aparece quando a release está **completa** (pacotes do desktop e `SHA256SUMS-desktop.txt`, ou o APK e `SHA256SUMS.txt`); por isso o workflow *Desktop* anexa os arquivos depois da publicação e a Central só oferece a versão quando eles existem. Só versões **mais novas** são oferecidas; o nome do APK deve começar com `NETRA-` e terminar em `.apk`.
- Faça um [backup cifrado](operations/BACKUP.md) antes de atualizar, principalmente se o modo de interação estiver em uso. O cofre de credenciais e o modo (`mode.json`) são preservados.
