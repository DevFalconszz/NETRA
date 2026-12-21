> [!NOTE]
> **NETRA · Navegação**
> [Visão](../../README.md) · [Documentação](../README.md) · [App Android](../../apps/mobile/README.md) · [Backlog](../TODO.md) · [Segurança](../../SECURITY.md)

# Assinatura do APK de release (Android)

> [!WARNING]
> O build **sabe assinar** o release, mas **nenhuma chave de produção existe ainda** e as pré-releases publicadas são APKs **debug** (chave de desenvolvimento). A assinatura foi comprovada apenas com uma chave descartável, apagada em seguida. Isso **não** torna o app pronto para produção: validação em aparelho, revisão de segurança e política de release continuam pendentes.

## Por que a chave importa

O Android só atualiza um app se a nova versão tiver a **mesma assinatura** da instalada. Perder a chave ou trocá-la obriga a desinstalar (apagando os dados locais) e a publicar como outro aplicativo. Quem obtiver a chave consegue publicar atualizações em seu nome.

## Gerar a chave (uma vez, por você)

Faça em uma máquina de confiança e guarde o arquivo **fora do repositório**, com cópia protegida (e a senha em gerenciador de senhas):

```bash
keytool -genkeypair -keystore ~/netra-release.p12 -storetype PKCS12 -alias netra \
  -keyalg RSA -keysize 4096 -validity 9125 -dname "CN=NETRA, O=<seu nome ou organização>"
```

Anote a impressão digital (`keytool -list -v -keystore ~/netra-release.p12`) para conferir os APKs depois. **Nunca** versione o `.p12` nem as senhas.

## Compilar assinado

O Gradle lê quatro variáveis de ambiente; se qualquer uma faltar, o release sai **sem assinatura** (comportamento anterior):

```bash
cd apps/mobile
export NETRA_KEYSTORE_FILE=~/netra-release.p12 NETRA_KEY_ALIAS=netra
read -rs NETRA_KEYSTORE_PASSWORD; read -rs NETRA_KEY_PASSWORD; export NETRA_KEYSTORE_PASSWORD NETRA_KEY_PASSWORD
./gradlew :app:assembleRelease :app:testDebugUnitTest
```

Saída: `app/build/outputs/apk/release/app-release.apk`.

## Verificar antes de distribuir

```bash
$ANDROID_HOME/build-tools/<versão>/apksigner verify --verbose --print-certs app/build/outputs/apk/release/app-release.apk
sha256sum app/build/outputs/apk/release/app-release.apk
```

Confira que o `Signer #1 certificate SHA-256 digest` é o da **sua** chave (e não o `CN=Android Debug`), e publique o SHA-256 do APK junto da release.

## Diferenças entre debug e release

- O release **não** confia em CAs instaladas pelo usuário (exceção existente só no debug).
- O release **não** está minificado (`isMinifyEnabled = false`); habilitar R8 exige teste em aparelho.
- Esquema de assinatura: v2 (suficiente para `minSdk 26`).

## O que falta

Gerar e custodiar a chave de produção, decidir AAB × APK, política de versões (`DOC-07`), pipeline de release no CI com segredos protegidos, teste de atualização sobre a versão instalada e validação do release em aparelho.
