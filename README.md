# Matrix AI Bots - Jean & Terry 🤖

Vollständige Matrix-Bot-Infrastruktur mit KI-Integration über Ollama.

## Übersicht

| Bot | Beschreibung | Features |
|-----|--------------|----------|
| **Jean** | Hauptbot mit Plugin-System | KI-Chat, Bildanalyse, Dokumentenverarbeitung |
| **Terry** | Leichtgewichtiger Chat-Bot | KI-Chat, einfache Architektur |

## Architektur

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Matrix User   │────▶│  Matrix Server  │────▶│   Jean/Terry    │
│                 │◀────│ (Synapse/etc)   │◀────│   Bot Server    │
└─────────────────┘     └─────────────────┘     └────────┬────────┘
                                                         │
                                                         ▼
                                                ┌─────────────────┐
                                                │  Ollama Server  │
                                                │  (KI Backend)   │
                                                └─────────────────┘
```

## Voraussetzungen

- Python 3.11+
- Matrix Homeserver (Synapse, Dendrite, etc.)
- Ollama Server mit Modellen
- Linux Server (Ubuntu 22.04+ empfohlen)

## Quick Start

### 1. Repository klonen

```bash
git clone https://github.com/yourusername/matrix-bots.git
cd matrix-bots
```

### 2. Setup ausführen

```bash
# Für Jean
cd jean
./setup.sh

# Für Terry
cd terry
./setup.sh
```

### 3. Konfiguration anpassen

```bash
# .env Datei editieren
nano .env
```

### 4. Token generieren (optional - automatisch)

```bash
python3 get_token.py
```

### 5. Bot starten

```bash
# Manuell
python -m jean.core.bot

# Als Daemon (empfohlen)
sudo systemctl start jean-bot
```

## Installation als Systemd-Daemon

### Automatische Installation

```bash
sudo ./install-daemon.sh jean    # Für Jean
sudo ./install-daemon.sh terry   # Für Terry
```

### Manuelle Installation

1. Service-Datei kopieren:
```bash
sudo cp systemd/jean-bot.service /etc/systemd/system/
sudo systemctl daemon-reload
```

2. Service aktivieren:
```bash
sudo systemctl enable jean-bot
sudo systemctl start jean-bot
```

3. Status prüfen:
```bash
sudo systemctl status jean-bot
journalctl -u jean-bot -f
```

## Konfiguration

### Umgebungsvariablen (.env)

```env
# Matrix Server
MATRIX_HOMESERVER=https://matrix.example.com
MATRIX_USER=@bot:matrix.example.com
MATRIX_ACCESS_TOKEN=your_token_here
MATRIX_DEVICE_ID=BOT_DEVICE_001

# Ollama Server
OLLAMA_URL=http://192.168.10.210:11434
OLLAMA_MODEL=llama3.2:latest
OLLAMA_VISION_MODEL=llama3.2-vision:latest

# Bot Settings
COMMAND_PREFIX=!
LOG_LEVEL=INFO
DATABASE_URL=sqlite:///data/bot.db

# Admin Users (comma-separated)
ADMIN_USERS=@admin:matrix.example.com
```

### Ollama Server Konfiguration

Ollama muss auf allen Netzwerk-Interfaces lauschen:

```bash
# Systemd Override erstellen
sudo mkdir -p /etc/systemd/system/ollama.service.d
echo '[Service]
Environment="OLLAMA_HOST=0.0.0.0:11434"' | sudo tee /etc/systemd/system/ollama.service.d/override.conf

sudo systemctl daemon-reload
sudo systemctl restart ollama

# Verifizieren
ss -tlnp | grep 11434
# Sollte zeigen: *:11434 oder 0.0.0.0:11434
```

## Befehle

### Jean Bot

| Befehl | Beschreibung |
|--------|--------------|
| `!help` | Hilfe anzeigen |
| `!ping` | Bot-Status prüfen |
| `!chat <nachricht>` | KI-Chat starten |
| `!reset` | Chat-Verlauf löschen |
| `!status` | Systemstatus anzeigen |
| `!models` | Verfügbare Modelle auflisten |

### Terry Bot

| Befehl | Beschreibung |
|--------|--------------|
| `!ping` | Bot-Status prüfen |
| `!reset` | Chat-Verlauf löschen |

In DMs antwortet Terry automatisch ohne Prefix.

## Projektstruktur

```
matrix-bots/
├── README.md
├── LICENSE
├── install-daemon.sh
├── systemd/
│   ├── jean-bot.service
│   └── terry-bot.service
│
├── jean/
│   ├── setup.sh
│   ├── get_token.py
│   ├── requirements.txt
│   ├── .env.example
│   ├── jean/
│   │   ├── __init__.py
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── bot.py
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   └── plugin_manager.py
│   │   ├── plugins/
│   │   │   ├── __init__.py
│   │   │   ├── core/
│   │   │   │   ├── __init__.py
│   │   │   │   └── admin.py
│   │   │   └── ai/
│   │   │       ├── __init__.py
│   │   │       └── chat.py
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── logger.py
│   │       └── rate_limiter.py
│   └── data/
│
└── terry/
    ├── setup.sh
    ├── get_token.py
    ├── requirements.txt
    ├── .env.example
    ├── bot.py
    └── data/
```

## Troubleshooting

### Bot kann Ollama nicht erreichen

```bash
# Vom Bot-Server testen
curl http://192.168.10.210:11434/api/tags

# Falls Fehler: Ollama-Konfiguration prüfen
ssh user@ollama-server
ss -tlnp | grep 11434
# Muss 0.0.0.0:11434 oder *:11434 zeigen
```

### SSL-Fehler im Bot-Log

Der Fehler `ssl:default [Connect call failed]` bedeutet meist Netzwerkprobleme, nicht SSL:

1. Ollama erreichbar prüfen (siehe oben)
2. Firewall-Regeln prüfen
3. Bot neu starten nach Ollama-Neustart

### Bot reagiert nicht

```bash
# Prozess prüfen
pgrep -af "jean\|terry"

# Logs prüfen
journalctl -u jean-bot -n 50

# Neu starten
sudo systemctl restart jean-bot
```

### Open WebUI sieht keine Models nach Ollama-Änderung

Wenn Ollama auf `0.0.0.0` umgestellt wird, funktioniert Open WebUI weiterhin über `127.0.0.1` - keine Änderung nötig.

## Entwicklung

### Neues Plugin erstellen (Jean)

```python
# jean/plugins/custom/myplugin.py
from jean.core.plugin_manager import Plugin, PluginMetadata, Command

class MyPlugin(Plugin):
    def __init__(self, bot):
        super().__init__(bot)
        self.register_command(Command(
            name="mycommand",
            callback=self.my_command,
            description="Mein neuer Befehl"
        ))
    
    @property
    def metadata(self):
        return PluginMetadata(
            name="myplugin",
            version="1.0.0",
            author="You",
            description="Mein Plugin"
        )
    
    async def my_command(self, room, event, args):
        await self.bot.send_message(room.room_id, "Hello!")
```

### Tests ausführen

```bash
python -m pytest tests/
```

## Lizenz

MIT License - siehe [LICENSE](LICENSE)

## Support

Bei Problemen:
1. Logs prüfen: `journalctl -u jean-bot -f`
2. Ollama-Verbindung testen: `curl http://OLLAMA_IP:11434/api/tags`
3. Issue auf GitHub erstellen
