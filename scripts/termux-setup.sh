#!/data/data/com.termux/files/usr/bin/bash
# Instala o Sentinela no Termux e configura o início automático (Termux:Boot).
# Uso: bash scripts/termux-setup.sh [--with-api]
set -euo pipefail
cd "$(dirname "$0")/.."

pkg update -y
pkg install -y python git termux-api
python -m venv .venv
. .venv/bin/activate
pip install --upgrade pip
if [[ "${1:-}" == "--with-api" ]]; then
  pkg install -y rust binutils   # pydantic-core compila em ARM64
  pip install -e ".[api]"
else
  pip install -e .
fi

[[ -f .env ]] || cp .env.example .env

mkdir -p ~/.termux/boot
cat > ~/.termux/boot/sentinela.sh <<BOOT
#!/data/data/com.termux/files/usr/bin/bash
termux-wake-lock
cd $PWD
. .venv/bin/activate
mkdir -p data
exec python -m sentinela >> data/sentinela.log 2>&1
BOOT
chmod +x ~/.termux/boot/sentinela.sh

echo "✅ Pronto. Edite o .env e reinicie o celular (ou rode: bash ~/.termux/boot/sentinela.sh &)"
