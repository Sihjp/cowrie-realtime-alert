import json
import os
import time

import requests
from rich.console import Console

console = Console()

# Widi Ardhiansyah Ramandani

# ==========================================
# KONFIGURASI UMUM
# ==========================================
# Untuk memantau log Cowrie secara realtime, pastikan path di bawah ini sesuai dengan instalasi Cowrie-mu.

COWRIE_LOG_PATH = "/home/cowrie/cowrie/var/log/cowrie/cowrie.json"

# Ganti dengan URL WebHook Discord Anda
DISCORD_WEBHOOK_URL = "https://ptb.discord.com/api/webhooks/1490971127571415071/DWjiJz70GYtiOeD5qK_VOkhkQQkDpD4Jz-4ENbdhGyonN5cH_zFzLGgq7L2vHNXHahOs"

# ==========================================
# KONFIGURASI LOCAL LLM (LM STUDIO)
# ==========================================
# LM Studio secara default menggunakan alamat IP lokal komputermu di port 1234
# Pastikan alamat ini disamakan dengan tempat instalasi LM Studio berjalan.
# Karena IP Cowrie kamu adalah 192.168.0.102, berarti VirtualBox kamu pakai mode Bridged/WiFi.
# Ganti huruf XXX di bawah ini pakai IP WiFi Windows kamu!

LM_STUDIO_API_URL = "http://192.168.0.101:1234/v1/completions"

# Kamus untuk melacak apa saja yang diketik penyerang di setiap sesinya
active_sessions = {}

def send_discord_alert(message):
    """Fungsi untuk mengirim pesan ke Discord via Webhook"""
    data = {"content": message}
    try:
        response = requests.post(DISCORD_WEBHOOK_URL, json=data)
        if response.status_code == 204:
            pass # Sengaja tidak di-print heboh agar terminal tidak terkesan spam
        else:
            console.print(f"[bold red][X] Failed to send to Discord. Status: {response.status_code}[/bold red]")
    except Exception as e:
        console.print(f"[bold red]Webhook Error: {e}[/bold red]")

def analisa_dan_mitigasi(ip, user, commands):
    """Minta bantuan Local AI (LM Studio) untuk menganalisa aktivitas saat sesi ditutup"""
    if not commands:
        return

    cmd_list = "\n".join(commands)
    console.print(f"[bold yellow][*] Sending log data for {ip} to Local AI (LM Studio) for analysis...[/bold yellow]")
    
    # Prompt mode Completion 
    prompt = f"""Cyber Security Threat Analysis:
Attacker Commands:
{cmd_list}

Attacker's goal (1 sentence) and Threat Level (Low/Medium/High): The user is attempting to"""
    
    payload = {
        "model": "google/gemma-4-e4b",
        "prompt": prompt,
        "temperature": 0.3, 
        "max_tokens": 300,
        "stop": ["\n", "---", "Cyber Security"] 
    }
    
    try:
        app_response = requests.post(LM_STUDIO_API_URL, json=payload, timeout=300)
        app_response.raise_for_status()
        
        jawaban_json = app_response.json()
        analisis_ai = jawaban_json.get('choices', [{}])[0].get('text', '').strip()
        
        if not analisis_ai:
            analisis_ai = "Unknown (Blocked by AI Sensor)"
        
        console.print(f"[bold cyan][✓] Local analysis complete. Check Discord![/bold cyan]")
        
        # Ekstrak masing-masing command menjadi list interaktif dengan link
        list_pesan_cmd = []
        for cmd in commands:
            if not cmd.strip():
                continue
            
            cmd_base = cmd.split()[0]
            # Abaikan link untuk command basi (exit, cd, dll)
            if cmd_base in ["exit", "logout", "cd", "echo", "ls", "clear"]:
                link_web = "*(Basic Command)*"
            else:
                # Validasi Background: Mengecek apakah link GTFOBins beneran hidup (Status 200)
                url_tes = f"https://gtfobins.org/gtfobins/{cmd_base}/"
                try:
                    # Kita pakai get dengan timeout cepat agar proses notifikasi tidak delay lama
                    cek_web = requests.get(url_tes, timeout=3)
                    if cek_web.status_code == 200:
                        link_web = f"[Check GTFOBins]({url_tes})"
                    else:
                        # Jika tidak ada di GTFO, fallback ke sumber dewa lainnya
                        link_web = f"[PayloadsAllTheThings](https://swisskyrepo.github.io/PayloadsAllTheThings/) / [HackTricks](https://hacktricks.wiki/)"
                except requests.RequestException:
                    link_web = "*(Failed to check link)*"
                
            list_pesan_cmd.append(f"• `{cmd}` 🔗 {link_web}")
            
        cmd_text_formatted = "\n".join(list_pesan_cmd)

        # Bentuk Pesan Discord Menyeluruh dan Spesifik
        pesan_discord = (
            f"⚠️ **INTRUSION DETECTED** ⚠️\n"
            f"**Target IP:** `{ip}` | **User:** `{user}`\n\n"
            f"**Executed Command Details:**\n{cmd_text_formatted}\n\n"
            f"**Analysis Result:**\n*The user is attempting to {analisis_ai.strip()}*"
        )
        
        send_discord_alert(pesan_discord)
        
    except requests.exceptions.ConnectionError:
        console.print("[bold red][X] Failed to connect to LM Studio![/bold red]")
    except Exception as e:
        console.print(f"[bold red]Analysis failed: {e}[/bold red]")

def tail_f(file):
    """Membaca file secara realtime"""
    file.seek(0, 2)
    while True:
        line = file.readline()
        if not line:
            time.sleep(1)
            continue
        yield line

if __name__ == "__main__":
    if not os.path.exists(COWRIE_LOG_PATH):
        console.print(f"[bold red][X] Log file {COWRIE_LOG_PATH} not found![/bold red]")
    else:
        console.print("[bold cyan][*] Honeypot IPS + LOCAL AI is on standby... (Press Ctrl+C to stop)[/bold cyan]")
        try:
            with open(COWRIE_LOG_PATH, "r", encoding="utf-8") as logfile:
                for line in tail_f(logfile):
                    try:
                        log_data = json.loads(line)
                        event_id = log_data.get("eventid", "")
                        session_id = log_data.get("session", "")
                        ip = log_data.get("src_ip", "N/A")
                        
                        # EVENT: LOGIN SUKSES
                        if event_id == "cowrie.login.success":
                            user = log_data.get("username", "N/A")
                            active_sessions[session_id] = {"ip": ip, "user": user, "commands": []}
                            console.print(f"[bold red]>> INTRUDER LOGGED IN! ({ip})[/bold red]")
                            send_discord_alert(f"🚨 **URGENT: INTRUDER LOGGED IN!** 🚨\n**IP:** `{ip}` |\n**Username:** `{user}`")
                            
                        # EVENT: MENGETIK SESUATU
                        elif event_id == "cowrie.command.input":
                            if session_id in active_sessions:
                                cmd = log_data.get("input", "")
                                active_sessions[session_id]["commands"].append(cmd)
                                console.print(f"[dim] {ip} typed: {cmd}[/dim]")
                                send_discord_alert(f"🖥️ *{ip} typed:* `{cmd}`")
                                
                        # EVENT: KELUAR
                        elif event_id == "cowrie.session.closed":
                            if session_id in active_sessions:
                                commands = active_sessions[session_id]["commands"]
                                user = active_sessions[session_id]["user"]
                                console.print(f"[bold yellow]<< Intruder {ip} LOGGED OUT. Processing Local API report...[/bold yellow]")
                                send_discord_alert(f"👋 **INTRUDER LOGGED OUT**\nIP `{ip}` disconnected. Local AI is generating the report...")
                                
                                analisa_dan_mitigasi(ip, user, commands)
                                del active_sessions[session_id]
                                
                    except json.JSONDecodeError:
                        continue
        except KeyboardInterrupt:
            console.print("\n[bold yellow]System shut down.[/bold yellow]")
        except Exception as e:
            console.print(f"[bold red]Error occurred while reading log: {e}[/bold red]")


