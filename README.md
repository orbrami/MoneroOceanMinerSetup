# ⛏️ XMRig Discord Miner Bot

> **Tired of setting up a new mining configuration for every computer you own?**
> This project automates the entire process so you can deploy miners quickly and control them remotely from Discord.



\

---

# 🚀 Overview

**XMRig Discord Miner Bot** is a self-hosted Discord-controlled Monero miner that automatically downloads, configures, and manages XMRig.

Instead of manually configuring every mining machine, simply launch the program and manage every worker directly from Discord.

Perfect for users with multiple computers who want centralized monitoring and control.

---

# ✨ Features

* 🤖 Automatic XMRig download & installation
* ⚙️ Automatic configuration generation
* 💰 Optimized for MoneroOcean with algorithm switching
* 💬 Discord bot remote control
* 📊 Live hashrate monitoring
* 🔄 Automatic restart if the miner crashes
* 🖥️ Individual Discord channel for every worker
* 💤 Prevents Windows from sleeping while mining
* ⚡ Huge Pages support (Administrator recommended)
* 📦 Can be distributed as a standalone `.exe`

---

# ⚠️ Important

This software performs cryptocurrency mining.

Before using it, understand that:

* CPU usage may reach 100%
* Power consumption will increase
* Mining can generate additional heat
* Ensure you have permission to mine on any computer you use
* Verify compliance with local laws and organizational policies
* Change the default wallet address if you want mining rewards sent to your own wallet

---

# 📋 Requirements

### Operating System

* Windows (fully supported)
* Linux/macOS (limited support)

### Software

* Python 3.8+

### Python Packages

```bash
pip install discord.py psutil requests
```
Edit the top of the script (miner_bot.py):
DISCORD_BOT_TOKEN = "your_bot_token_here"
WALLET_ADDRESS = "your_monero_wallet_here"
DISCORD_SERVER_ID = your_server_id
OWNER_USER_ID = your_discord_user_id
### Recommended

* Administrator privileges (enables Huge Pages)
* Stable internet connection (required for first-time download)

---

# 📦 Build as an Executable (Recommended)

You do **not** need Python installed on every mining computer if you convert the project into an executable.

Using an `.exe` makes deployment much easier across multiple systems.

## Install PyInstaller

```bash
pip install pyinstaller
```

## Build

Navigate to the project folder:

```bash
cd path\to\your\project
```

Then run:

```bash
pyinstaller --onefile --noconsole --clean --uac-admin miner_bot.py
```

---

## Build Options

| Option        | Description                            |
| ------------- | -------------------------------------- |
| `--onefile`   | Creates a single executable            |
| `--noconsole` | Runs silently without a console window |
| `--clean`     | Removes previous build files           |
| `--uac-admin` | Requests Administrator privileges      |

---

## Output

Your executable will be created here:

```text
dist\miner_bot.exe
```

---

## Alternative Commands

### Console Visible (Debugging)

```bash
pyinstaller --onefile miner_bot.py
```

### Silent Build

```bash
pyinstaller --onefile --noconsole miner_bot.py
```

---

# ❓ Frequently Asked Questions

## Do I need Administrator privileges?

**No.**

The program runs without Administrator permissions.

However, running as Administrator enables **Huge Pages**, which can improve mining performance.

---

## Is this a virus?

**No.**

Cryptocurrency miners are commonly flagged by antivirus software because malware sometimes abuses mining software.

If you compiled the project yourself or trust the source, you may need to create a Windows Defender exclusion.

---

## Why use this project?

Instead of manually configuring XMRig on every computer:

✅ Automatic setup

✅ Automatic updates

✅ Remote Discord control

✅ Live monitoring

✅ Automatic crash recovery

✅ Centralized management

This makes managing multiple mining machines significantly easier.

---

# 🤝 Contributing

Pull requests, suggestions, and bug reports are welcome.

Feel free to fork the repository and improve the project.

---

# ⭐ Support

If this project helped you, consider leaving a ⭐ on the repository.

It helps other people discover the project.

---

# ⚖️ Disclaimer

This software is provided for educational and legitimate cryptocurrency mining purposes.

The authors are not responsible for misuse, excessive power consumption, hardware damage, or violations of third-party policies resulting from the use of this software.
**MORE UPDATES COMING SOON! STAY TUNED!**
