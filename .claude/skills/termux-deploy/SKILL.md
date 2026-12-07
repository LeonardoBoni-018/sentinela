---
name: termux-deploy
description: Deploy, operação e depuração do Sentinela no celular Android (Termux) via ADB ou SSH. Use ao instalar/atualizar no celular, ler logs, reiniciar o serviço, ou mexer em código de sensores (termux-api).
---

# Deploy no celular (Termux)

## Conectar
- **Cabo USB:** `scripts/adb-deploy.sh check` → confirma o aparelho. `scripts/adb-deploy.sh ssh` faz `adb forward tcp:8022 tcp:8022`; depois `ssh -p 8022 localhost`.
- **Rede:** `ssh -p 8022 <ip>` (ou o IP do Tailscale).
- Se `adb devices` mostrar `unauthorized`, peça ao usuário para aceitar o prompt de depuração USB no celular.

## Atualizar o código no celular
```bash
ssh -p 8022 localhost 'cd ~/sentinela && git pull && . .venv/bin/activate && pip install -e . -q'
ssh -p 8022 localhost 'pkill -f "python -m sentinela"; nohup bash ~/.termux/boot/sentinela.sh >/dev/null 2>&1 &'
```

## Diagnóstico
- Logs: `ssh -p 8022 localhost 'tail -n 100 ~/sentinela/data/sentinela.log'`
- Processo vivo? `ssh -p 8022 localhost 'pgrep -af sentinela'`
- Sensores: `termux-battery-status`, `termux-sensor -l`, `termux-microphone-record`, `termux-camera-photo`
- Se o processo morre sozinho: confirmar "Sem restrições" de bateria e `termux-wake-lock` no script de boot.

## Regras ao mexer em sensores
- Todo acesso ao hardware fica em `src/sentinela/sensors/termux.py` e retorna `None` fora do Termux.
- Separe *parsing* (função pura, testada com JSON de exemplo) de *execução* (`subprocess`).
- Nunca rode comandos destrutivos no celular (`rm -rf`, reset) sem confirmação explícita do usuário.
