#!/bin/sh
# Instalador do NETRA Central para Linux (sem root). Uso:
#   curl -fsSL https://raw.githubusercontent.com/DevFalconszz/NETRA/main/scripts/install.sh | sh
# Opções: --version TAG | --from-file ARQUIVO.tar.gz [--sums ARQUIVO] | --no-launch | --uninstall
# Windows: use o instalador NETRA-Central-Setup.exe da página de releases.
set -eu

REPO="DevFalconszz/NETRA"
PREFIX="${NETRA_PREFIX:-$HOME/.local/opt/netra-central}"
BIN="${NETRA_BIN:-$HOME/.local/bin}"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
DATA="${NETRA_HOME:-${XDG_DATA_HOME:-$HOME/.local/share}/netra}"
ASSET="netra-central-linux-x64.tar.gz"
SUMS="SHA256SUMS-desktop.txt"
VERSION=""; FROM_FILE=""; SUMS_FILE=""; LAUNCH=1; UNINSTALL=0

say() { printf '%s\n' "$*"; }
die() { printf 'Erro: %s\n' "$*" >&2; exit 1; }

while [ $# -gt 0 ]; do
  case "$1" in
    --version) VERSION="${2:?informe a versão}"; shift 2 ;;
    --from-file) FROM_FILE="${2:?informe o arquivo}"; shift 2 ;;
    --sums) SUMS_FILE="${2:?informe o arquivo}"; shift 2 ;;
    --no-launch) LAUNCH=0; shift ;;
    --uninstall) UNINSTALL=1; shift ;;
    -h|--help) sed -n '2,6p' "$0"; exit 0 ;;
    *) die "opção desconhecida: $1" ;;
  esac
done

# ---- reconhece o sistema ----
OS="$(uname -s 2>/dev/null || echo desconhecido)"; ARCH="$(uname -m 2>/dev/null || echo desconhecida)"
case "$OS" in
  Linux) ;;
  MINGW*|MSYS*|CYGWIN*) die "Windows detectado: baixe e execute NETRA-Central-Setup.exe em https://github.com/$REPO/releases" ;;
  Darwin) die "macOS ainda não é suportado." ;;
  *) die "sistema não suportado: $OS" ;;
esac
case "$ARCH" in
  x86_64|amd64) ;;
  *) die "arquitetura $ARCH ainda não tem pacote (disponível: x86_64)." ;;
esac

if [ "$UNINSTALL" -eq 1 ]; then
  rm -rf "$PREFIX"; rm -f "$BIN/netra-central" "$BIN/netra" "$APPS/netra-central.desktop"
  say "NETRA Central removido."
  say "Seus dados (banco, certificado, credenciais, backups) foram MANTIDOS em: $DATA"
  say "Para apagá-los também, só se tiver certeza: rm -rf \"$DATA\""
  exit 0
fi

command -v tar >/dev/null 2>&1 || die "o comando 'tar' é necessário."
if command -v sha256sum >/dev/null 2>&1; then SHA="sha256sum"; elif command -v shasum >/dev/null 2>&1; then SHA="shasum -a 256"; else die "sha256sum ou shasum é necessário."; fi

TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT INT TERM
fetch() { if command -v curl >/dev/null 2>&1; then curl -fsSL "$1" -o "$2"; elif command -v wget >/dev/null 2>&1; then wget -q "$1" -O "$2"; else die "curl ou wget é necessário."; fi; }

if [ -n "$FROM_FILE" ]; then
  [ -f "$FROM_FILE" ] || die "arquivo não encontrado: $FROM_FILE"
  cp "$FROM_FILE" "$TMP/$ASSET"
  [ -n "$SUMS_FILE" ] && cp "$SUMS_FILE" "$TMP/$SUMS"
else
  say "Procurando a versão mais recente…"
  if [ -n "$VERSION" ]; then API="https://api.github.com/repos/$REPO/releases/tags/$VERSION"; else API="https://api.github.com/repos/$REPO/releases?per_page=1"; fi
  fetch "$API" "$TMP/release.json" || die "não foi possível consultar as versões (rede?)."
  URL_ASSET="$(grep -o '"browser_download_url": *"[^"]*'"$ASSET"'"' "$TMP/release.json" | head -1 | sed 's/.*"\(https[^"]*\)"/\1/')"
  URL_SUMS="$(grep -o '"browser_download_url": *"[^"]*'"$SUMS"'"' "$TMP/release.json" | head -1 | sed 's/.*"\(https[^"]*\)"/\1/')"
  [ -n "$URL_ASSET" ] && [ -n "$URL_SUMS" ] || die "esta versão não tem o pacote para Linux (ainda em construção?). Tente depois ou use --version."
  say "Baixando $ASSET…"
  fetch "$URL_ASSET" "$TMP/$ASSET"; fetch "$URL_SUMS" "$TMP/$SUMS"
fi

# ---- integridade ----
if [ -f "$TMP/$SUMS" ]; then
  EXPECTED="$(grep "  $ASSET\$" "$TMP/$SUMS" | head -1 | cut -d' ' -f1)"
  [ -n "$EXPECTED" ] || die "soma de verificação de $ASSET ausente."
  ACTUAL="$($SHA "$TMP/$ASSET" | cut -d' ' -f1)"
  [ "$EXPECTED" = "$ACTUAL" ] || die "soma de verificação NÃO confere: o arquivo foi alterado ou está corrompido. Nada foi instalado."
  say "Integridade verificada (SHA-256)."
else
  say "Aviso: sem arquivo de somas (--from-file sem --sums); integridade não verificada."
fi

# ---- instala (sem root) ----
mkdir -p "$TMP/x" "$BIN" "$APPS"
tar -xzf "$TMP/$ASSET" -C "$TMP/x"
[ -x "$TMP/x/netra-central/netra-central" ] || die "pacote inválido."
rm -rf "$PREFIX"; mkdir -p "$(dirname "$PREFIX")"; mv "$TMP/x/netra-central" "$PREFIX"
ln -sf "$PREFIX/netra-central" "$BIN/netra-central"
ln -sf "$PREFIX/netra-central" "$BIN/netra"      # NETRA no terminal: menu ASCII e comandos (`netra --help`)
ICON="$PREFIX/logo.png"; [ -f "$ICON" ] || ICON="utilities-terminal"
cat > "$APPS/netra-central.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=NETRA Central
Comment=Central de Comando do NETRA
Exec=$PREFIX/netra-central
Icon=$ICON
Terminal=false
Categories=Network;System;
DESK
say "Instalado em $PREFIX"
case ":$PATH:" in *":$BIN:"*) ;; *) say "Dica: adicione $BIN ao PATH para usar os comandos 'netra' e 'netra-central'." ;; esac
say "Dados ficarão em: $DATA"
if [ "$LAUNCH" -eq 1 ]; then say "Abrindo a Central…"; (nohup "$PREFIX/netra-central" >/dev/null 2>&1 &) ; fi
say "Pronto. No terminal, execute: netra (menu ASCII; 'netra --help' lista os comandos). O painel web: 'netra painel' ou 'NETRA Central' no menu de aplicativos."
