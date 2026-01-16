"""
Jean Bot Plugin Manager
"""
import importlib
import importlib.util
from pathlib import Path
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Any
from enum import Enum
import logging


class PluginPriority(Enum):
    LOW = 0
    NORMAL = 1
    HIGH = 2


@dataclass
class PluginMetadata:
    name: str
    version: str
    author: str
    description: str
    priority: PluginPriority = PluginPriority.NORMAL
    dependencies: List[str] = field(default_factory=list)


@dataclass
class Command:
    name: str
    callback: Callable
    description: str = ""
    aliases: List[str] = field(default_factory=list)
    admin_only: bool = False


class Plugin:
    """Base class for plugins."""
    
    def __init__(self, bot):
        self.bot = bot
        self.logger = logging.getLogger(f"jean.plugins.{self.__class__.__name__}")
        self._commands: List[Command] = []
    
    @property
    def metadata(self) -> PluginMetadata:
        """Override this to provide plugin metadata."""
        return PluginMetadata(
            name=self.__class__.__name__,
            version="1.0.0",
            author="Unknown",
            description="No description"
        )
    
    def register_command(self, command: Command):
        """Register a command."""
        self._commands.append(command)
    
    def get_commands(self) -> List[Command]:
        """Get all registered commands."""
        return self._commands
    
    async def on_load(self):
        """Called when plugin is loaded."""
        pass
    
    async def on_unload(self):
        """Called when plugin is unloaded."""
        pass


class PluginManager:
    """Manages bot plugins."""
    
    def __init__(self, bot, plugins_dir: str):
        self.bot = bot
        self.plugins_dir = Path(plugins_dir)
        self.plugins: Dict[str, Plugin] = {}
        self.logger = logging.getLogger("jean.plugin_manager")
    
    async def load_plugins(self):
        """Load all plugins from plugins directory."""
        if not self.plugins_dir.exists():
            self.logger.warning(f"Plugins directory not found: {self.plugins_dir}")
            return
        
        # Find all plugin files
        for category_dir in self.plugins_dir.iterdir():
            if category_dir.is_dir() and not category_dir.name.startswith('_'):
                for plugin_file in category_dir.glob("*.py"):
                    if plugin_file.name.startswith('_'):
                        continue
                    await self._load_plugin_file(plugin_file)
    
    async def _load_plugin_file(self, plugin_path: Path):
        """Load a single plugin file."""
        try:
            # Create module name
            relative_path = plugin_path.relative_to(self.plugins_dir.parent)
            module_name = str(relative_path).replace('/', '.').replace('\\', '.')[:-3]
            
            # Load module
            spec = importlib.util.spec_from_file_location(module_name, plugin_path)
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                
                # Find Plugin classes
                for attr_name in dir(module):
                    attr = getattr(module, attr_name)
                    if (isinstance(attr, type) and 
                        issubclass(attr, Plugin) and 
                        attr is not Plugin):
                        
                        # Instantiate plugin
                        plugin = attr(self.bot)
                        await plugin.on_load()
                        
                        self.plugins[plugin.metadata.name] = plugin
                        self.logger.info(f"Loaded plugin: {plugin.metadata.name} v{plugin.metadata.version}")
        
        except Exception as e:
            self.logger.error(f"Failed to load plugin {plugin_path}: {e}")
    
    def get_all_commands(self) -> Dict[str, tuple]:
        """Get all commands from all plugins."""
        commands = {}
        for plugin in self.plugins.values():
            for cmd in plugin.get_commands():
                commands[cmd.name] = (plugin, cmd)
                for alias in cmd.aliases:
                    commands[alias] = (plugin, cmd)
        return commands
    
    async def unload_plugin(self, name: str):
        """Unload a plugin."""
        if name in self.plugins:
            await self.plugins[name].on_unload()
            del self.plugins[name]
            self.logger.info(f"Unloaded plugin: {name}")
