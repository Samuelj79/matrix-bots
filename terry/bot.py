#!/usr/bin/env python3
"""
Terry Matrix Bot - Lightweight AI Chat Bot
"""
import asyncio
import signal
import os
import logging
from datetime import datetime
from typing import Dict, List

import aiohttp
from nio import AsyncClient, RoomMessageText, MatrixRoom, InviteEvent
from dotenv import load_dotenv

# Load environment
load_dotenv()

# Configuration
HOMESERVER = os.getenv('MATRIX_HOMESERVER', 'https://matrix.rs-servertech.com')
USER_ID = os.getenv('MATRIX_USER', '@terry:matrix.rs-servertech.com')
ACCESS_TOKEN = os.getenv('MATRIX_ACCESS_TOKEN', '')
DEVICE_ID = os.getenv('MATRIX_DEVICE_ID', 'TERRY_BOT_001')

OLLAMA_URL = os.getenv('OLLAMA_URL', 'http://192.168.10.210:11434')
OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'llama3.2:latest')

COMMAND_PREFIX = os.getenv('COMMAND_PREFIX', '!')
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')

# Logging setup
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL.upper()),
    format='%(asctime)s | %(levelname)-8s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger('terry')

# Global state
client: AsyncClient = None
conversation_history: Dict[str, List[dict]] = {}
start_time: float = None
running: bool = True


def signal_handler(signum, frame):
    """Handle shutdown signals."""
    global running
    logger.info(f"Received signal {signum}, shutting down...")
    running = False


async def get_ai_response(user_id: str, message: str) -> str:
    """Get AI response from Ollama."""
    global conversation_history
    
    try:
        if user_id not in conversation_history:
            conversation_history[user_id] = []
        
        conversation_history[user_id].append({"role": "user", "content": message})
        
        # Keep only last 20 messages
        if len(conversation_history[user_id]) > 20:
            conversation_history[user_id] = conversation_history[user_id][-20:]
        
        messages = [
            {"role": "system", "content": "Du bist Terry, ein hilfreicher Matrix-Bot. Antworte kurz, freundlich und auf Deutsch."},
            *conversation_history[user_id]
        ]
        
        payload = {
            "model": OLLAMA_MODEL,
            "messages": messages,
            "stream": False,
            "options": {"temperature": 0.7, "num_predict": 500}
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{OLLAMA_URL}/api/chat",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=60)
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    answer = data["message"]["content"]
                    conversation_history[user_id].append({"role": "assistant", "content": answer})
                    return answer
                else:
                    return f"❌ Ollama Fehler: HTTP {resp.status}"
    
    except aiohttp.ClientConnectorError as e:
        logger.error(f"Connection error: {e}")
        return f"❌ Verbindungsfehler zu Ollama: {e}"
    except Exception as e:
        logger.error(f"Error: {e}")
        return f"❌ Fehler: {e}"


async def send_message(room_id: str, message: str):
    """Send a message to a room."""
    try:
        await client.room_send(
            room_id=room_id,
            message_type="m.room.message",
            content={"msgtype": "m.text", "body": message}
        )
    except Exception as e:
        logger.error(f"Failed to send message: {e}")


async def handle_message(room: MatrixRoom, event: RoomMessageText):
    """Handle incoming messages."""
    global start_time
    
    # Ignore own messages
    if event.sender == client.user_id:
        return
    
    # Ignore old messages
    if event.server_timestamp < start_time * 1000:
        return
    
    message = event.body.strip()
    
    # Commands
    if message.startswith(COMMAND_PREFIX):
        cmd = message[len(COMMAND_PREFIX):].split()[0].lower()
        
        if cmd == "ping":
            uptime = int(datetime.now().timestamp() - start_time)
            h, r = divmod(uptime, 3600)
            m, s = divmod(r, 60)
            await send_message(room.room_id, f"🏓 Pong!\n⏱ Uptime: {h}h {m}m {s}s")
        
        elif cmd == "reset":
            if event.sender in conversation_history:
                del conversation_history[event.sender]
            await send_message(room.room_id, "🔄 Chat-Verlauf gelöscht!")
        
        elif cmd == "help":
            help_text = "**🤖 Terry Bot**\n\n"
            help_text += f"• `{COMMAND_PREFIX}ping` - Bot-Status\n"
            help_text += f"• `{COMMAND_PREFIX}reset` - Chat-Verlauf löschen\n"
            help_text += f"• `{COMMAND_PREFIX}help` - Diese Hilfe\n\n"
            help_text += "💬 In DMs antworte ich automatisch!"
            await send_message(room.room_id, help_text)
        
        return
    
    # DM or mention - respond with AI
    is_dm = room.member_count == 2
    is_mentioned = any(m in message.lower() for m in ["@terry", "terry", "hey terry"])
    
    if is_dm or is_mentioned:
        # Remove mention
        clean_msg = message
        for mention in ["@terry", "terry,", "hey terry,", "hi terry,"]:
            clean_msg = clean_msg.lower().replace(mention, "").strip()
        
        response = await get_ai_response(event.sender, clean_msg or message)
        await send_message(room.room_id, response)


async def handle_invite(room: MatrixRoom, event: InviteEvent):
    """Auto-join on invite."""
    logger.info(f"Invited to {room.room_id}")
    try:
        await client.join(room.room_id)
        logger.info(f"Joined {room.room_id}")
    except Exception as e:
        logger.error(f"Failed to join: {e}")


async def main():
    """Main entry point."""
    global client, start_time, running
    
    logger.info("Starting Terry Bot...")
    logger.info(f"Homeserver: {HOMESERVER}")
    logger.info(f"User: {USER_ID}")
    logger.info(f"Ollama: {OLLAMA_URL}")
    
    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Initialize client
    client = AsyncClient(HOMESERVER, USER_ID, device_id=DEVICE_ID)
    client.access_token = ACCESS_TOKEN
    client.user_id = USER_ID
    
    # Register callbacks
    client.add_event_callback(handle_message, RoomMessageText)
    client.add_event_callback(handle_invite, InviteEvent)
    
    start_time = datetime.now().timestamp()
    
    logger.info("Syncing...")
    
    # Initial sync
    await client.sync(timeout=30000, full_state=True)
    
    logger.info("Bot ready!")
    
    # Main loop
    while running:
        try:
            await client.sync(timeout=30000)
        except Exception as e:
            logger.error(f"Sync error: {e}")
            await asyncio.sleep(5)
    
    await client.close()
    logger.info("Bot stopped")


if __name__ == "__main__":
    asyncio.run(main())
