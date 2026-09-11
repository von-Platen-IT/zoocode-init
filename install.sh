#!/usr/bin/env bash
# ============================================================================
# ZooCode Init — One-Click Installer
#
# Installs the `zoocode-init` command so it can be run from ANY directory
# without touching Python environments manually.
#
# Strategy (first match wins):
#   1. pipx  — isolated install, command available globally (recommended)
#   2. uv    — `uv tool install`, equally isolated
#   3. venv  — plain Python venv + symlink into ~/.local/bin (fallback)
#
# Usage:
#   ./install.sh          # install
#   ./install.sh --update # reinstall/upgrade an existing installation
# ============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${HOME}/.local/bin"
VENV_DIR="${HOME}/.local/share/zoocode-init-venv"

cd "${SCRIPT_DIR}"

# Parse flags
UPDATE=false
for arg in "$@"; do
    case "${arg}" in
        --update) UPDATE=true ;;
        -h|--help)
            echo "Usage: ./install.sh [--update]"
            echo "  (no flag)   install zoocode-init"
            echo "  --update    reinstall/upgrade an existing installation"
            exit 0
            ;;
        *)
            echo "Unknown option: ${arg}. Use --help for usage."
            exit 1
            ;;
    esac
done

echo "=============================================="
echo "  ZooCode Init — Installer"
echo "=============================================="
echo

# ----------------------------------------------------------------------------
# 1. pipx (preferred)
# ----------------------------------------------------------------------------
if command -v pipx >/dev/null 2>&1; then
    echo ">> Using pipx (isolated install)..."
    if pipx list 2>/dev/null | grep -q "zoocode-init"; then
        pipx upgrade zoocode-init || pipx install .
    else
        pipx install .
    fi
    echo
    echo "✔ Installed via pipx. Run from anywhere:"
    echo "    zoocode-init --readme /path/to/README.md"
    exit 0
fi

# ----------------------------------------------------------------------------
# 2. uv (fallback)
# ----------------------------------------------------------------------------
if command -v uv >/dev/null 2>&1; then
    echo ">> pipx not found — using uv (isolated install)..."
    uv tool install . --force --reinstall
    echo
    echo "✔ Installed via uv. Run from anywhere:"
    echo "    zoocode-init --readme /path/to/README.md"
    exit 0
fi

# ----------------------------------------------------------------------------
# 3. Plain venv (last resort)
# ----------------------------------------------------------------------------
echo ">> Neither pipx nor uv found — falling back to a plain venv..."
echo "   (Tip: install pipx for cleaner management: pip install --user pipx)"

python3 -m venv "${VENV_DIR}"
"${VENV_DIR}/bin/pip" install --upgrade pip --quiet
# Plain venv has no upgrade tracking; both fresh install and --update
# simply (re)install the package from the current directory.
"${VENV_DIR}/bin/pip" install . --quiet

mkdir -p "${BIN_DIR}"
cat > "${BIN_DIR}/zoocode-init" <<EOF
#!/usr/bin/env bash
exec "${VENV_DIR}/bin/zoocode-init" "\$@"
EOF
chmod +x "${BIN_DIR}/zoocode-init"

echo
echo "✔ Installed venv at ${VENV_DIR}"
echo "  Wrapper created at ${BIN_DIR}/zoocode-init"

case ":${PATH}:" in
    *":${BIN_DIR}:"*) ;;
    *)
        echo "  NOTE: ${BIN_DIR} is not in your PATH."
        echo "  Add this to your ~/.bashrc or ~/.zshrc:"
        echo "      export PATH=\"\$HOME/.local/bin:\$PATH\""
        ;;
esac

echo
echo "Run from anywhere:"
echo "    zoocode-init --readme /path/to/README.md"
