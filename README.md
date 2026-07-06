# 🍯 Cowrie Honeypot AI Notifier

> Real-time SSH intrusion detection with AI-powered behavioral analysis and modular alerting — supports Discord, Telegram, Email, and any LLM API.

Bagian dari penelitian Tugas Akhir:
**"Implementasi Kecerdasan Buatan untuk Analisis Teknik dan Pola Serangan Siber pada Cowrie Honeypot"**
— Widi Ardhiansyah Ramandani, Universitas Pembangunan Jaya (2026)

---

## 📌 Tentang Proyek Ini

Skrip ini adalah **agen Python** yang berjalan di background server dan memantau log Cowrie Honeypot secara real-time. Ketika penyerang masuk dan keluar dari sesi SSH, skrip ini secara otomatis:

1. Menangkap seluruh command yang diketik penyerang
2. Mengirimkan command tersebut ke **LLM** untuk dianalisis secara kontekstual
3. Menentukan **intent serangan** dan **Threat Level** (Low / Medium / High)
4. Mengirimkan laporan lengkap ke platform notifikasi pilihan secara real-time

Sistem ini dirancang secara **modular** — komponen LLM dan komponen notifikasi bersifat independen dan dapat diganti tanpa mengubah logika inti sistem. Secara default menggunakan LM Studio (lokal) dan Discord, namun keduanya bisa diganti sesuai kebutuhan.

---

## 🏗️ Arsitektur Sistem

```
Penyerang
    │
    ▼ (port 22)
iptables REDIRECT
    │
    ▼ (port 2222)
Cowrie Honeypot ──── cowrie.json
                          │
                          ▼
                   Agent Python (skrip ini)
                     │                │
                     ▼                ▼
          ┌─────────────────┐  ┌─────────────────────┐
          │   LLM Provider  │  │  Notifikasi Platform │
          │  (modular)      │  │  (modular)           │
          ├─────────────────┤  ├─────────────────────┤
          │ ✅ LM Studio    │  │ ✅ Discord           │
          │ • OpenAI        │  │ • Telegram           │
          │ • Anthropic     │  │ • Email (SMTP)       │
          │ • Google Gemini │  │ • Slack              │
          │ • dll           │  │ • dll                │
          └─────────────────┘  └─────────────────────┘
```

| Port | Fungsi |
|------|--------|
| 22   | Target penyerang, dialihkan ke 2222 via iptables |
| 2222 | Layanan Cowrie aktif |
| 4444 | SSH administratif (akses peneliti) |

---

## ⚙️ Cara Kerja

| Event Cowrie | Aksi Agen |
|---|---|
| `cowrie.login.success` | Kirim alert login ke Discord |
| `cowrie.command.input` | Catat command + kirim notifikasi per baris |
| `cowrie.session.closed` | Kompilasi semua command → kirim ke LLM → kirim laporan akhir ke Discord |

Laporan akhir Discord berisi:
- Daftar command lengkap dengan link referensi **GTFOBins** atau **PayloadsAllTheThings / HackTricks**
- Hasil analisis AI: intent serangan + Threat Level

---

## 🔧 Requirements

```bash
pip install requests rich
```

Pastikan sudah terinstall:
- [Cowrie Honeypot](https://github.com/cowrie/cowrie)
- [LM Studio](https://lmstudio.ai/) (berjalan di komputer lokal)
- Discord server + Webhook URL

---

## 🚀 Cara Penggunaan

**1. Clone repo ini**
```bash
git clone https://github.com/username/cowrie-ai-notifier.git
cd cowrie-ai-notifier
```

**2. Sesuaikan konfigurasi di bagian atas skrip**
```python
# Path log Cowrie
COWRIE_LOG_PATH = "/home/cowrie/cowrie/var/log/cowrie/cowrie.json"

# Webhook Discord kamu
DISCORD_WEBHOOK_URL = "https://discord.com/api/webhooks/..."

# IP dan port LM Studio kamu
LM_STUDIO_API_URL = "http://192.168.0.XXX:1234/v1/completions"
```

**3. Jalankan skrip**
```bash
python3 realtime_notifier.py
```

**4. Jalankan di background (opsional)**
```bash
nohup python3 realtime_notifier.py &
```

---

## 🔔 Konfigurasi Notifikasi (Modular)

Secara default sistem mengirim notifikasi ke **Discord via webhook**. Karena notifikasi hanya berupa HTTP POST dengan payload teks, komponen ini mudah diganti ke platform lain tanpa mengubah logika inti.

### Discord (Default)
```python
DISCORD_WEBHOOK_URL = "https://discord.com/api/webhooks/..."

def send_discord_alert(message):
    requests.post(DISCORD_WEBHOOK_URL, json={"content": message})
```

### Telegram
```python
TELEGRAM_BOT_TOKEN = "your_bot_token"
TELEGRAM_CHAT_ID   = "your_chat_id"

def send_discord_alert(message):  # ganti nama fungsi jika mau rapi
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": message})
```

### Email (SMTP)
```python
import smtplib
from email.mime.text import MIMEText

def send_discord_alert(message):  # ganti nama fungsi jika mau rapi
    msg = MIMEText(message)
    msg["Subject"] = "⚠️ Honeypot Alert"
    msg["From"]    = "sender@gmail.com"
    msg["To"]      = "admin@gmail.com"
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login("sender@gmail.com", "app_password")
        smtp.send_message(msg)
```

### Slack
```python
SLACK_WEBHOOK_URL = "https://hooks.slack.com/services/..."

def send_discord_alert(message):  # ganti nama fungsi jika mau rapi
    requests.post(SLACK_WEBHOOK_URL, json={"text": message})
```

> **Catatan:** Nama fungsi `send_discord_alert` bisa diganti menjadi `send_alert` atau nama lain yang lebih netral jika kamu mengganti platform notifikasi.

---

## 🤖 Konfigurasi LLM (Modular)

Skrip ini secara default menggunakan **LM Studio** dengan model `google/gemma-4-e4b` yang berjalan secara lokal — tidak membutuhkan koneksi internet dan bebas biaya. Namun karena komponen LLM bersifat modular, kamu bisa menggantinya ke API berbayar kapan saja hanya dengan mengubah 4 titik di skrip.

| Provider | Tipe | Biaya |
|---|---|---|
| LM Studio | Local | Gratis |
| OpenAI (GPT-4o, dll) | Cloud | Berbayar |
| Anthropic (Claude) | Cloud | Berbayar |
| Google Gemini API | Cloud | Berbayar / Free tier |

### Ganti ke API Berbayar

Kalau ingin pakai API berbayar, ada 4 titik yang perlu disesuaikan di dalam skrip:

**1. Ganti URL endpoint** (di bagian konfigurasi atas)
```python
# OpenAI
LM_STUDIO_API_URL = "https://api.openai.com/v1/chat/completions"

# Anthropic
LM_STUDIO_API_URL = "https://api.anthropic.com/v1/messages"
```

**2. Tambah variabel API Key**
```python
API_KEY = "sk-xxxxxxxx"
```

**3. Ganti format payload** (di fungsi `analisa_dan_mitigasi`)
```python
# OpenAI Chat API
payload = {
    "model": "gpt-4o-mini",
    "messages": [{"role": "user", "content": prompt}],
    "temperature": 0.3,
    "max_tokens": 300
}
```

**4. Tambah header + sesuaikan parsing response**
```python
# Header OpenAI
headers = {"Authorization": f"Bearer {API_KEY}"}

# Parsing OpenAI
analisis_ai = jawaban_json['choices'][0]['message']['content'].strip()

# Parsing Anthropic
analisis_ai = jawaban_json['content'][0]['text'].strip()
```

---

## 📊 Contoh Output Discord

```
🚨 URGENT: INTRUDER LOGGED IN! 🚨
IP: 10.5.52.226 | Username: root

🖥️ 10.5.52.226 typed: uname -a
🖥️ 10.5.52.226 typed: cat /etc/passwd

👋 INTRUDER LOGGED OUT
IP 10.5.52.226 disconnected. Local AI is generating the report...

⚠️ INTRUSION DETECTED ⚠️
Target IP: 10.5.52.226 | User: root

Executed Command Details:
• `uname -a` 🔗 PayloadsAllTheThings / HackTricks
• `cat /etc/passwd` 🔗 Check GTFOBins
• `exit` 🔗 (Basic Command)

Analysis Result:
The user is attempting to gather system information,
which suggests reconnaissance. Threat Level: Medium
```

---

## 🧪 Skenario Pengujian

| Skenario | Command Utama | Threat Level |
|---|---|---|
| Reconnaissance | `id`, `uname -a`, `ip a`, `cat /etc/passwd` | Medium |
| Malware Deployment | `wget`, `chmod +x`, `./payload.sh`, `history -c` | High |
| Privilege Escalation | `sudo -l`, `find / -perm -u=s`, `cat /etc/shadow` | High |

---

## ⚠️ Disclaimer

Proyek ini dibuat **khusus untuk keperluan penelitian dan edukasi keamanan siber**. Gunakan hanya pada sistem yang kamu miliki atau memiliki izin eksplisit untuk diuji. Penyalahgunaan di luar konteks tersebut sepenuhnya menjadi tanggung jawab pengguna.

---

## 📄 Lisensi

MIT License — bebas digunakan dan dimodifikasi dengan tetap mencantumkan kredit.

---

**Widi Ardhiansyah Ramandani**
Program Studi Informatika, Universitas Pembangunan Jaya
