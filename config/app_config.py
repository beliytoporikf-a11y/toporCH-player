"""
⚙️ Конфигурация приложения
"""

import json
import os
from pathlib import Path
from typing import Any, Dict

class AppConfig:
    """⚙️ Менеджер конфигурации приложения"""
    
    def __init__(self, config_path: str = "config/app_config.json"):
        self.config_path = Path(config_path)
        self.config = self.load_config()
        
    def load_config(self) -> Dict[str, Any]:
        """📥 Загрузка конфигурации"""
        default_config = {
            "🎵": "Конфигурация Audio Player Pro",
            "version": "1.0.0",
            
            "📁 Пути": {
                "music_library_path": "~/Music",
                "cache_path": "./cache",
                "playlists_path": "./playlists",
                "downloads_path": "./downloads"
            },
            
            "🎵 Воспроизведение": {
                "repeat_mode": "none",  # none, track, playlist
                "shuffle": False,
                "crossfade": False,
                "crossfade_duration": 3.0,
                "volume": 80,
                "muted": False
            },
            
            "☁️ Синхронизация": {
                "enabled": True,
                "auto_sync": True,
                "sync_interval": 300,
                "wifi_only": True,
                "notifications": True
            },
            
            "🎨 Интерфейс": {
                "theme": "dark",
                "language": "ru",
                "show_lyrics": True,
                "show_visualizer": True,
                "animations": True
            },
            
            "⚡ Производительность": {
                "preload_next_track": True,
                "cache_size": 256,  # MB
                "parallel_processing": True,
                "hardware_acceleration": True
            }
        }
        
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                    self.merge_dicts(default_config, user_config)
            except json.JSONDecodeError:
                print("WARN: Ошибка чтения конфига, используем значения по умолчанию")
        
        return default_config
    
    def save_config(self):
        """💾 Сохранение конфигурации"""
        # 📁 Создание директории если не существует
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(self.config_path, 'w', encoding='utf-8') as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)
    
    def get(self, key: str, default: Any = None) -> Any:
        """🔍 Получение значения по ключу"""
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
                
        return value
    
    def set(self, key: str, value: Any):
        """✏️ Установка значения"""
        keys = key.split('.')
        config = self.config
        
        for i, k in enumerate(keys[:-1]):
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
        self.save_config()
    
    @staticmethod
    def merge_dicts(base: Dict, updates: Dict):
        """🔄 Рекурсивное слияние словарей"""
        for key, value in updates.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                AppConfig.merge_dicts(base[key], value)
            else:
                base[key] = value
