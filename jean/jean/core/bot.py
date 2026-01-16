"""
Jean Matrix Bot - Main Bot Class
"""
import asyncio
import signal
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from nio import (
    AsyncClient,
    RoomMessageText,
    MatrixRoom,
    InviteEvent,
    LoginResponse
)

from jean.core.config import Config
from jean.core.plugin_manager import PluginManager
from jean.utils.logger import setup_logger


class JeanBot:
    """Jean Matrix Bot with Plugin System."""
    
    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        self.logger = setup_logger('jean', self.config.log_level)
        self.command_prefix = self.config.command_prefix
        self.version = "3.0.0"
        
        # Initialize Matrix client
        self.client = AsyncClient(
            self.config.matrix_homeserver,
            self.config.matrix_user,
            device_id=self.config.matrix_device_id
        )
        self.client.access_token = self.config.matrix_access_token
        self.client.user_id = self.config.matrix_user
        
        # Initialize plugin manager
        plugins_path = Path(__file__).parent.parent / "plugins"
        self.plugin_manager = PluginManager(self, str(plugins_path))
        
        self.running = False
        self.start_time = None
        
        # Signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        self.logger.info(f"Received signal {signum}, shutting down...")
        self.running = False
    
    async def send_message(self, room_id: str, message: str, html: str = None):
        """Send a message to a room."""
        content = {
            "msgtype": "m.text",
            "body": message,
        }
        if html:
            content["format"] = "org.matrix.custom.html"
            content["formatted_body"] = html
        
        try:
            await self.client.room_send(
                room_id=room_id,
                message_type="m.room.message",
                content=content
            )
        except Exception as e:
            self.logger.error(f"Failed to send message: {e}")
    
    async def _handle_message(self, room: MatrixRoom, event: RoomMessageText):
        """Handle incoming messages."""
        # Ignore own messages
        if event.sender == self.client.user_id:
            return
        
        # Ignore old messages
        if event.server_timestamp < self.start_time * 1000:
            return
        
        message = event.body.strip()
        
        # Check for commands
        if message.startswith(self.command_prefix):
            await self._handle_command(room, event, message[len(self.command_prefix):])
        # Check for DM or mention
        elif room.member_count == 2 or self._is_mentioned(message):
            await self._handle_chat(room, event, message)
    
    def _is_mentioned(self, message: str) -> bool:
        """Check if bot is mentioned."""
        mentions = ["@jean", "jean", "hey jean", "hi jean"]
        msg_lower = message.lower()
        return any(m in msg_lower for m in mentions)
    
    async def _handle_command(self, room: MatrixRoom, event: RoomMessageText, command_line: str):
        """Process a command."""
        parts = command_line.split(maxsplit=1)
        command = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""
        
        # Find and execute command
        commands = self.plugin_manager.get_all_commands()
        if command in commands:
            plugin, cmd = commands[command]
            try:
                await cmd.callback(room, event, args)
            except Exception as e:
                self.logger.error(f"Command error: {e}")
                await self.send_message(room.room_id, f"❌ Fehler: {e}")
        else:
            await self.send_message(room.room_id, f"❓ Unbekannter Befehl: `{command}`\nNutze `{self.command_prefix}help` für Hilfe.")
    
    async def _handle_chat(self, room: MatrixRoom, event: RoomMessageText, message: str):
        """Handle chat messages (DMs or mentions)."""
        # Remove mention from message
        clean_message = message
        for mention in ["@jean", "jean,", "hey jean,", "hi jean,"]:
            clean_message = clean_message.lower().replace(mention, "").strip()
        
        # Get AI chat plugin
        commands = self.plugin_manager.get_all_commands()
        if "chat" in commands:
            plugin, cmd = commands["chat"]
            await cmd.callback(room, event, clean_message or message)
    
    async def _handle_invite(self, room: MatrixRoom, event: InviteEvent):
        """Auto-join on invite."""
        self.logger.info(f"Invited to {room.room_id} by {event.sender}")
        try:
            await self.client.join(room.room_id)
            self.logger.info(f"Joined {room.room_id}")
        except Exception as e:
            self.logger.error(f"Failed to join {room.room_id}: {e}")
    
    def get_uptime(self) -> float:
        """Get bot uptime in seconds."""
        if self.start_time:
            return datetime.now().timestamp() - self.start_time
        return 0
    
    async def start(self):
        """Start the bot."""
        self.logger.info(f"Starting Jean Bot v{self.version}")
        self.logger.info(f"Homeserver: {self.config.matrix_homeserver}")
        self.logger.info(f"User: {self.config.matrix_user}")
        self.logger.info(f"Ollama: {self.config.ollama_url}")
        
        # Load plugins
        await self.plugin_manager.load_plugins()
        self.logger.info(f"Loaded {len(self.plugin_manager.plugins)} plugins")
        
        # Register callbacks
        self.client.add_event_callback(self._handle_message, RoomMessageText)
        self.client.add_event_callback(self._handle_invite, InviteEvent)
        
        self.start_time = datetime.now().timestamp()
        self.running = True
        
        self.logger.info("Bot started, syncing...")
        
        # Initial sync
        await self.client.sync(timeout=30000, full_state=True)
        
        # Main loop
        while self.running:
            try:
                await self.client.sync(timeout=30000)
            except Exception as e:
                self.logger.error(f"Sync error: {e}")
                await asyncio.sleep(5)
        
        # Cleanup
        await self.client.close()
        self.logger.info("Bot stopped")


async def main():
    """Main entry point."""
    bot = JeanBot()
    await bot.start()


if __name__ == "__main__":
    asyncio.run(main())
