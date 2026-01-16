"""
Jean Admin Plugin - Core commands
"""
import psutil
from datetime import datetime

from jean.core.plugin_manager import Plugin, PluginMetadata, PluginPriority, Command


class AdminPlugin(Plugin):
    """Core admin commands."""
    
    def __init__(self, bot):
        super().__init__(bot)
        self.register_command(Command(
            name="help",
            callback=self.help_cmd,
            description="Zeigt alle verfügbaren Befehle"
        ))
        self.register_command(Command(
            name="ping",
            callback=self.ping_cmd,
            description="Prüft ob der Bot antwortet"
        ))
        self.register_command(Command(
            name="status",
            callback=self.status_cmd,
            description="Zeigt Bot-Status und Systeminfo"
        ))
        self.register_command(Command(
            name="models",
            callback=self.models_cmd,
            description="Zeigt verfügbare KI-Modelle"
        ))
    
    @property
    def metadata(self):
        return PluginMetadata(
            name="admin",
            version="1.0.0",
            author="Jean",
            description="Core admin commands",
            priority=PluginPriority.HIGH
        )
    
    async def help_cmd(self, room, event, args):
        """Show help message."""
        commands = self.bot.plugin_manager.get_all_commands()
        
        help_text = f"**🤖 Jean Bot v{self.bot.version}**\n\n"
        help_text += "**Verfügbare Befehle:**\n\n"
        
        # Group by plugin
        seen = set()
        for cmd_name, (plugin, cmd) in sorted(commands.items()):
            if cmd.name in seen:
                continue
            seen.add(cmd.name)
            
            aliases = f" ({', '.join(cmd.aliases)})" if cmd.aliases else ""
            help_text += f"• `{self.bot.command_prefix}{cmd.name}`{aliases} - {cmd.description}\n"
        
        help_text += "\n💬 In DMs antworte ich automatisch auf Nachrichten."
        help_text += "\n📣 In Gruppen: @jean oder 'hey jean' + Nachricht"
        
        await self.bot.send_message(room.room_id, help_text)
    
    async def ping_cmd(self, room, event, args):
        """Ping command."""
        uptime = int(self.bot.get_uptime())
        hours, remainder = divmod(uptime, 3600)
        minutes, seconds = divmod(remainder, 60)
        
        await self.bot.send_message(
            room.room_id,
            f"🏓 Pong!\n\n⏱ Uptime: {hours}h {minutes}m {seconds}s"
        )
    
    async def status_cmd(self, room, event, args):
        """Show system status."""
        uptime = int(self.bot.get_uptime())
        hours, remainder = divmod(uptime, 3600)
        minutes, seconds = divmod(remainder, 60)
        
        # System info
        cpu = psutil.cpu_percent()
        mem = psutil.virtual_memory()
        
        status = f"**🤖 Jean Bot Status**\n\n"
        status += f"📌 Version: {self.bot.version}\n"
        status += f"⏱ Uptime: {hours}h {minutes}m {seconds}s\n"
        status += f"🔌 Plugins: {len(self.bot.plugin_manager.plugins)}\n"
        status += f"\n**System:**\n"
        status += f"💻 CPU: {cpu}%\n"
        status += f"🧠 RAM: {mem.percent}% ({mem.used // 1024 // 1024}MB / {mem.total // 1024 // 1024}MB)\n"
        status += f"\n**Konfiguration:**\n"
        status += f"🏠 Homeserver: {self.bot.config.matrix_homeserver}\n"
        status += f"🤖 Ollama: {self.bot.config.ollama_url}\n"
        status += f"📦 Model: {self.bot.config.model}\n"
        
        await self.bot.send_message(room.room_id, status)
    
    async def models_cmd(self, room, event, args):
        """List available Ollama models."""
        import aiohttp
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.bot.config.ollama_url}/api/tags",
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        models = data.get("models", [])
                        
                        if models:
                            msg = "**📦 Verfügbare Modelle:**\n\n"
                            for model in models[:15]:  # Limit to 15
                                name = model.get("name", "Unknown")
                                size = model.get("size", 0) / 1024 / 1024 / 1024
                                msg += f"• `{name}` ({size:.1f} GB)\n"
                            
                            msg += f"\n✅ Aktiv: `{self.bot.config.model}`"
                            await self.bot.send_message(room.room_id, msg)
                        else:
                            await self.bot.send_message(room.room_id, "❌ Keine Modelle gefunden")
                    else:
                        await self.bot.send_message(room.room_id, f"❌ Fehler: HTTP {resp.status}")
        except Exception as e:
            await self.bot.send_message(room.room_id, f"❌ Fehler: {e}")
