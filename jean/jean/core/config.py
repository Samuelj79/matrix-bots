"""
Jean Bot Configuration
"""
import os
from pathlib import Path
from dotenv import load_dotenv


class Config:
    """Bot configuration from environment variables."""
    
    def __init__(self, env_path: str = None):
        # Load .env file
        if env_path:
            load_dotenv(env_path)
        else:
            # Try multiple locations
            for path in [".env", Path(__file__).parent.parent.parent / ".env"]:
                if Path(path).exists():
                    load_dotenv(path)
                    break
        
        # Matrix Configuration
        self.matrix_homeserver = os.getenv('MATRIX_HOMESERVER', 'https://matrix.rs-servertech.com')
        self.matrix_user = os.getenv('MATRIX_USER', '@jean:matrix.rs-servertech.com')
        self.matrix_access_token = os.getenv('MATRIX_ACCESS_TOKEN', '')
        self.matrix_device_id = os.getenv('MATRIX_DEVICE_ID', 'JEAN_BOT_001')
        
        # Ollama Configuration
        self.ollama_url = os.getenv('OLLAMA_URL', 'http://192.168.10.210:11434')
        self.model = os.getenv('OLLAMA_MODEL', 'llama3.2:latest')
        self.vision_model = os.getenv('OLLAMA_VISION_MODEL', 'llama3.2-vision:latest')
        
        # Bot Settings
        self.command_prefix = os.getenv('COMMAND_PREFIX', '!')
        self.log_level = os.getenv('LOG_LEVEL', 'INFO')
        self.database_url = os.getenv('DATABASE_URL', 'sqlite:///data/jean.db')
        
        # Admin Users
        admin_str = os.getenv('ADMIN_USERS', '')
        self.admin_users = [u.strip() for u in admin_str.split(',') if u.strip()]
        
        # Features
        self.enable_image_analysis = os.getenv('ENABLE_IMAGE_ANALYSIS', 'true').lower() == 'true'
        self.enable_voice_transcription = os.getenv('ENABLE_VOICE_TRANSCRIPTION', 'false').lower() == 'true'
        self.enable_document_analysis = os.getenv('ENABLE_DOCUMENT_ANALYSIS', 'true').lower() == 'true'
        
        # Rate Limiting
        self.rate_limit_messages = int(os.getenv('RATE_LIMIT_MESSAGES', '10'))
        self.rate_limit_window = int(os.getenv('RATE_LIMIT_WINDOW', '60'))
    
    def validate(self) -> tuple[bool, list[str]]:
        """Validate configuration."""
        errors = []
        
        if not self.matrix_homeserver:
            errors.append("MATRIX_HOMESERVER is required")
        if not self.matrix_user:
            errors.append("MATRIX_USER is required")
        if not self.matrix_access_token:
            errors.append("MATRIX_ACCESS_TOKEN is required")
        
        return len(errors) == 0, errors
