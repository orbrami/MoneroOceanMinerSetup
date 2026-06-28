import os
import sys
import subprocess
import threading
import uuid
import platform
import ctypes
import requests
import zipfile
import shutil
import json
import time
from pathlib import Path
import discord
import asyncio

# ==============================================================================
# ==                             CONFIGURATION                               ==
# ==============================================================================

DISCORD_BOT_TOKEN = "your_bot_token_here"
WALLET_ADDRESS = "your_monero_wallet_here"
DISCORD_SERVER_ID = your_server_id
OWNER_USER_ID = your_discord_user_id
# ==============================================================================
# ==                         END OF CONFIGURATION                             ==
# ==============================================================================

# --- GLOBALS ---
miner_process = None
miner_start_time = None
WORKER_NAME = f"worker-{platform.node()}-{str(uuid.uuid4())[:8]}"
MINER_EXE_NAME = "xmrig.exe"
MINER_URL = "https://github.com/xmrig/xmrig/releases/download/v6.22.0/xmrig-6.22.0-gcc-win64.zip"
MINER_DIR = Path(os.environ['LOCALAPPDATA']) / "MinerRuntime"
MINER_PATH = MINER_DIR / MINER_EXE_NAME
CONFIG_PATH = MINER_DIR / "config.json"
LOG_PATH = MINER_DIR / "miner.log"

# --- DISCORD SETUP ---
intents = discord.Intents.default()
intents.messages = True
intents.message_content = True
client = discord.Client(intents=intents)
control_channel = None

# --- CORE FUNCTIONS ---

def keep_awake():
    """Prevents the system from sleeping."""
    if platform.system() == "Windows":
        ES_CONTINUOUS = 0x80000000
        ES_SYSTEM_REQUIRED = 0x00000001
        ES_DISPLAY_REQUIRED = 0x00000002
        ctypes.windll.kernel32.SetThreadExecutionState(
            ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED
        )


def get_cpu_threads():
    """Get physical core count for optimal thread setting."""
    try:
        import psutil
        return psutil.cpu_count(logical=False) or os.cpu_count()
    except ImportError:
        return os.cpu_count()


def build_config():
    """Builds an optimized XMRig JSON config for MoneroOcean."""
    threads = get_cpu_threads()
    config = {
        "autosave": True,
        "donate-level": 1,
        "cpu": {
            "enabled": True,
            "huge-pages": True,
            "huge-pages-jit": True,
            "hw-aes": None,          # auto-detect
            "priority": 5,           # high priority
            "memory-pool": True,
            "yield": False,          # don't yield CPU to other processes
            "max-threads-hint": 100, # use 100% of threads
            "asm": True,
            "argon2-impl": None
        },
        "opencl": {
            "enabled": False
        },
        "cuda": {
            "enabled": False
        },
        "pools": [
            {
                "algo": None,         # MoneroOcean handles algo switching
                "url": "gulf.moneroocean.stream:10128",
                "user": f"{WALLET_ADDRESS}.{WORKER_NAME}",
                "pass": "x",
                "rig-id": WORKER_NAME,
                "nicehash": False,
                "keepalive": True,
                "enabled": True,
                "tls": False,
                "tls-fingerprint": None,
                "daemon": False
            },
            {
                # TLS fallback
                "algo": None,
                "url": "gulf.moneroocean.stream:10443",
                "user": f"{WALLET_ADDRESS}.{WORKER_NAME}",
                "pass": "x",
                "rig-id": WORKER_NAME,
                "nicehash": False,
                "keepalive": True,
                "enabled": True,
                "tls": True,
                "tls-fingerprint": None,
                "daemon": False
            }
        ],
        "api": {
            "id": None,
            "worker-id": WORKER_NAME,
            "port": 18088,           # local HTTP API for hashrate queries
            "access-token": "miner-api-token",
            "restricted": True
        },
        "log-file": str(LOG_PATH),
        "print-time": 60,
        "health-print-time": 60,
        "pause-on-battery": False,
        "pause-on-active": False
    }
    return config


def setup_miner():
    """Downloads, extracts XMRig, and writes config."""
    MINER_DIR.mkdir(exist_ok=True)

    # Write optimized config
    with open(CONFIG_PATH, 'w') as f:
        json.dump(build_config(), f, indent=2)

    if not MINER_PATH.exists():
        try:
            print("Downloading miner...")
            r = requests.get(MINER_URL, stream=True, timeout=60)
            r.raise_for_status()
            zip_path = MINER_DIR / MINER_URL.split('/')[-1]
            with open(zip_path, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(MINER_DIR)
                for item in MINER_DIR.iterdir():
                    if item.is_dir() and (item / MINER_EXE_NAME).exists():
                        shutil.move(str(item / MINER_EXE_NAME), str(MINER_PATH))
                        shutil.rmtree(item)
                        break
            os.remove(zip_path)
            print("Miner setup complete.")
        except Exception as e:
            print(f"FATAL: Could not setup miner: {e}")
            sys.exit(1)


def try_enable_huge_pages():
    """Attempts to enable large pages on Windows for better hashrate."""
    if platform.system() != "Windows":
        return
    try:
        import win32security
        import win32api
        import ntsecuritycon as con
        priv_flags = win32security.TOKEN_ADJUST_PRIVILEGES | win32security.TOKEN_QUERY
        hToken = win32security.OpenProcessToken(win32api.GetCurrentProcess(), priv_flags)
        priv_id = win32security.LookupPrivilegeValue(None, "SeLockMemoryPrivilege")
        win32security.AdjustTokenPrivileges(
            hToken, False,
            [(priv_id, win32security.SE_PRIVILEGE_ENABLED)]
        )
        print("Large pages enabled.")
    except Exception:
        print("Could not enable large pages (run as Administrator for best performance).")


def start_miner():
    """Starts the XMRig process."""
    global miner_process, miner_start_time
    if miner_process and miner_process.poll() is None:
        return "ג ן¸ Miner is already running."

    setup_miner()
    try_enable_huge_pages()

    cmd = [str(MINER_PATH), "--config", str(CONFIG_PATH)]

    startupinfo = None
    if platform.system() == "Windows":
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

    try:
        miner_process = subprocess.Popen(cmd, startupinfo=startupinfo)
        miner_start_time = time.time()
        # Start watchdog
        threading.Thread(target=watchdog, daemon=True).start()
        return f"ג›ן¸ Miner started! Worker: `{WORKER_NAME}` ג†’ MoneroOcean"
    except Exception as e:
        return f"ג Failed to start miner: {e}"


def stop_miner():
    """Stops the XMRig process."""
    global miner_process, miner_start_time
    if miner_process and miner_process.poll() is None:
        miner_process.terminate()
        try:
            miner_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            miner_process.kill()
        miner_process = None
        miner_start_time = None
        return f"נ›‘ Miner stopped. Worker: `{WORKER_NAME}`"
    return "ג„¹ן¸ Miner is not running."


def watchdog():
    """Automatically restarts the miner if it crashes."""
    global miner_process
    while True:
        time.sleep(30)
        if miner_process is not None and miner_process.poll() is not None:
            print("Watchdog: miner crashed, restarting...")
            asyncio.run_coroutine_threadsafe(
                notify_and_restart(), client.loop
            )
            break


async def notify_and_restart():
    global control_channel
    if control_channel:
        await control_channel.send("ג ן¸ Miner crashed! Auto-restarting in 5s...")
    await asyncio.sleep(5)
    msg = start_miner()
    if control_channel:
        await control_channel.send(msg)


def get_hashrate_from_api():
    """Queries XMRig's local HTTP API for live hashrate."""
    try:
        r = requests.get(
            "http://127.0.0.1:18088/2/summary",
            headers={"Authorization": "Bearer miner-api-token"},
            timeout=3
        )
        data = r.json()
        hr = data.get("hashrate", {}).get("total", [None])[0]
        algo = data.get("algo", "N/A")
        accepted = data.get("results", {}).get("shares_good", 0)
        rejected = data.get("results", {}).get("shares_total", 0) - accepted
        return hr, algo, accepted, rejected
    except Exception:
        return None, None, None, None


def format_uptime(seconds):
    if seconds is None:
        return "N/A"
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h}h {m}m {s}s"


# --- DISCORD EVENTS ---

@client.event
async def on_ready():
    global control_channel
    print(f"Bot logged in as: {client.user}")
    print(f"Worker: {WORKER_NAME}")

    guild = client.get_guild(DISCORD_SERVER_ID)
    if not guild:
        print("CRITICAL ERROR: Bot is not in the specified server ID.")
        return

    main_category = discord.utils.get(guild.categories, name="Miner Farm Control")
    if not main_category:
        overwrites = {guild.default_role: discord.PermissionOverwrite(read_messages=False)}
        main_category = await guild.create_category("Miner Farm Control", overwrites=overwrites)

    control_channel = discord.utils.get(main_category.text_channels, name=WORKER_NAME.lower())
    if not control_channel:
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            discord.Object(OWNER_USER_ID): discord.PermissionOverwrite(read_messages=True, send_messages=True),
            client.user: discord.PermissionOverwrite(read_messages=True, send_messages=True, manage_channels=True)
        }
        control_channel = await main_category.create_text_channel(WORKER_NAME.lower(), overwrites=overwrites)

    await control_channel.send(f"נ¢ **`{WORKER_NAME}`** is online ג†’ **MoneroOcean**")
    await control_channel.send(start_miner())


@client.event
async def on_message(message):
    global miner_process, control_channel
    if message.author == client.user or not control_channel or message.channel.id != control_channel.id:
        return

    content = message.content.lower().strip()

    if content == '!start':
        await message.channel.send(start_miner())

    elif content == '!stop':
        await message.channel.send(stop_miner())

    elif content == '!restart':
        await message.channel.send(stop_miner())
        await asyncio.sleep(2)
        await message.channel.send(start_miner())

    elif content == '!status':
        running = miner_process and miner_process.poll() is None
        uptime = format_uptime(time.time() - miner_start_time) if miner_start_time else "N/A"
        hr, algo, accepted, rejected = get_hashrate_from_api()

        color = 0x00ff00 if running else 0xff0000
        embed = discord.Embed(title=f"נ“ Status: {WORKER_NAME}", color=color)
        embed.add_field(name="Status", value="נ¢ Running" if running else "נ”´ Stopped", inline=True)
        embed.add_field(name="Uptime", value=uptime, inline=True)
        embed.add_field(name="Pool", value="MoneroOcean", inline=True)
        embed.add_field(name="Node", value=platform.node(), inline=True)
        embed.add_field(name="CPU Threads", value=str(get_cpu_threads()), inline=True)
        if hr is not None:
            embed.add_field(name="Hashrate", value=f"{hr:.1f} H/s", inline=True)
            embed.add_field(name="Algorithm", value=algo, inline=True)
            embed.add_field(name="Shares", value=f"ג… {accepted} / ג {rejected}", inline=True)
        embed.add_field(name="Worker ID", value=f"`{WORKER_NAME}`", inline=False)
        await message.channel.send(embed=embed)

    elif content == '!hashrate':
        hr, algo, accepted, rejected = get_hashrate_from_api()
        if hr is not None:
            await message.channel.send(
                f"ג›ן¸ **{hr:.1f} H/s** | Algo: `{algo}` | ג… {accepted} shares accepted"
            )
        else:
            await message.channel.send("ג ן¸ Could not fetch hashrate (miner may be starting up).")

    elif content == '!help':
        embed = discord.Embed(title="נ› ן¸ Commands", color=0x3498db)
        embed.add_field(name="!start", value="Start the miner", inline=False)
        embed.add_field(name="!stop", value="Stop the miner", inline=False)
        embed.add_field(name="!restart", value="Restart the miner", inline=False)
        embed.add_field(name="!status", value="Full status + hashrate", inline=False)
        embed.add_field(name="!hashrate", value="Quick hashrate check", inline=False)
        await message.channel.send(embed=embed)


# --- MAIN ---
if __name__ == "__main__":
    threading.Thread(target=keep_awake, daemon=True).start()
    try:
        client.run(DISCORD_BOT_TOKEN)
    except discord.errors.LoginFailure:
        print("CRITICAL ERROR: Invalid Discord Token.")
    except Exception as e:
        print(f"Unexpected error: {e}")
