#!/usr/bin/env bash
# Utilitários para o celular ligado por cabo USB (rode no PC, com adb instalado).
# Uso:
#   scripts/adb-deploy.sh check     # mostra o aparelho e a bateria
#   scripts/adb-deploy.sh termux    # abre o Termux no celular
#   scripts/adb-deploy.sh ssh       # faz o túnel adb para o sshd do Termux (porta 8022)
#   scripts/adb-deploy.sh logs      # logcat filtrado do Termux
set -euo pipefail
cmd="${1:-check}"
command -v adb >/dev/null || { echo "Instale o Android platform-tools (adb)."; exit 1; }

case "$cmd" in
  check)
    adb devices -l
    adb shell getprop ro.product.model
    adb shell dumpsys battery | grep -E "level|AC powered|USB powered|temperature"
    ;;
  termux)
    adb shell am start -n com.termux/.app.TermuxActivity
    ;;
  ssh)
    adb forward tcp:8022 tcp:8022
    echo "Agora: ssh -p 8022 localhost   (no Termux rode antes: pkg install openssh && passwd && sshd)"
    ;;
  logs)
    adb logcat | grep -i termux
    ;;
  *) echo "comando desconhecido: $cmd"; exit 1 ;;
esac
