"""
Jean AI Chat Plugin - Ollama Integration
"""
import aiohttp
import requests
from typing import Dict, List

from jean.core.plugin_manager import Plugin, PluginMetadata, PluginPriority, Command


class ChatPlugin(Plugin):
    """AI Chat via Ollama."""
    
    def __init__(self, bot):
        super().__init__(bot)
        self.ollama_url = bot.config.ollama_url
        self.ollama_model = bot.config.model
        self.conversations: Dict[str, List[dict]] = {}
        
        self.register_command(Command(
            name="chat",
            callback=self.chat_command,
            description="Startet einen KI-Chat",
            aliases=["c", "ask"]
        ))
        self.register_command(Command(
            name="reset",
            callback=self.reset_command,
            description="Löscht den Chat-Verlauf"
        ))
    
    @property
    def metadata(self):
        return PluginMetadata(
            name="chat",
            version="1.0.0",
            author="Jean",
            description="AI Chat via Ollama",
            priority=PluginPriority.NORMAL
        )
    
    async def on_load(self):
        """Check Ollama connectivity on load."""
        try:
            resp = requests.get(f"{self.ollama_url}/api/tags", timeout=5)
            if resp.status_code == 200:
                self.logger.info(f"Ollama connected: {self.ollama_url}")
            else:
                self.logger.warning(f"Ollama returned {resp.status_code}")
        except Exception as e:
            self.logger.error(f"Cannot reach Ollama at {self.ollama_url}: {e}")
    
    async def get_ai_response(self, user_id: str, message: str) -> str:
        """Get AI response from Ollama."""
        try:
            # Initialize conversation history
            if user_id not in self.conversations:
                self.conversations[user_id] = []
            
            # Add user message
            self.conversations[user_id].append({"role": "user", "content": message})
            
            # Keep only last 20 messages
            if len(self.conversations[user_id]) > 20:
                self.conversations[user_id] = self.conversations[user_id][-20:]
            
            # Build messages
            messages = [
                {"role": "system", "content": "Du bist Jean, ein hilfreicher Matrix-Bot. Antworte kurz, freundlich und auf Deutsch."},
                *self.conversations[user_id]
            ]
            
            payload = {
                "model": self.ollama_model,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": 0.7,
                    "num_predict": 500
                }
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.ollama_url}/api/chat",
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=60)
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        answer = data["message"]["content"]
                        self.conversations[user_id].append({"role": "assistant", "content": answer})
                        return answer
                    else:
                        return f"❌ Ollama Fehler: HTTP {resp.status}"
        
        except aiohttp.ClientConnectorError as e:
            self.logger.error(f"Connection error: {e}")
            return f"❌ Verbindungsfehler zu Ollama: {e}"
        except Exception as e:
            self.logger.error(f"Ollama error: {e}")
            return f"❌ Fehler: {e}"
    
    async def chat_command(self, room, event, args):
        """Handle chat command or direct message."""
        if not args:
            await self.bot.send_message(
                room.room_id,
                "💬 **Chat mit Jean**\n\n"
                "In DMs antworte ich automatisch.\n"
                "In Gruppen: `!chat <nachricht>` oder @jean"
            )
            return
        
        # Show typing indicator (optional)
        user_id = event.sender
        
        # Get response
        response = await self.get_ai_response(user_id, args)
        await self.bot.send_message(room.room_id, response)
    
    async def reset_command(self, room, event, args):
        """Reset conversation history."""
        user_id = event.sender
        if user_id in self.conversations:
            del self.conversations[user_id]
        await self.bot.send_message(room.room_id, "🔄 Chat-Verlauf gelöscht!")
