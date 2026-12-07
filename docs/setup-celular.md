# Setup do celular (Redmi Note 11)

## 1. Preparar o Android
1. **Configurações → Sobre o telefone →** toque 7x em *Versão do MIUI* para ativar o modo desenvolvedor.
2. **Configurações adicionais → Opções do desenvolvedor →** ative *Depuração USB* (e, na MIUI, *Depuração USB (configurações de segurança)*, se for usar ADB para digitar).
3. **Bateria:** em *Apps → Termux → Economia de bateria*, escolha **Sem restrições**. Ative também *Início automático*.
4. Deixe o aparelho **sempre na tomada**. Se a MIUI oferecer, limite a carga em ~80% para preservar a bateria.

## 2. Instalar apps (pelo F-Droid, não pela Play Store)
- [F-Droid](https://f-droid.org) → instalar **Termux**, **Termux:API** e **Termux:Boot**.
- Abra o Termux:Boot uma vez (é isso que registra o início automático).

## 3. Instalar o Sentinela
No Termux:
```bash
pkg update -y && pkg install -y git
git clone https://github.com/LeonardoBoni-018/sentinela.git ~/sentinela
cd ~/sentinela && bash scripts/termux-setup.sh
nano .env   # preencha TELEGRAM_BOT_TOKEN e TELEGRAM_ALLOWED_CHAT_IDS
```
> FastAPI depende de `pydantic-core` (Rust). No Termux a instalação do extra `[api]` pode compilar por vários minutos (`pkg install rust` é instalado pelo script). O bot **não** precisa disso.

## 4. Criar o bot no Telegram
1. Fale com **@BotFather** → `/newbot` → copie o token para `TELEGRAM_BOT_TOKEN`.
2. Rode o Sentinela, mande `/ping` ao bot: ele responde com seu `chat_id` se você ainda não estiver autorizado. Coloque esse número em `TELEGRAM_ALLOWED_CHAT_IDS`.

## 5. Acesso pelo PC
- **Via cabo (ADB):** `scripts/adb-deploy.sh` (veja comentários no script).
- **Via rede (SSH):** no Termux, `pkg install openssh && passwd && sshd` → do PC: `ssh -p 8022 <ip-do-celular>`.
- **De qualquer lugar:** instale o app **Tailscale** no celular e no PC (gratuito).

## 6. Expor a API (opcional, para o dashboard)
```bash
pkg install cloudflared
cloudflared tunnel --url http://127.0.0.1:8080   # URL temporária gratuita
```
