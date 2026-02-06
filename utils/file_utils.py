"""
🛠️ Утилиты для работы с файлами и синхронизации
"""

import os
import hashlib
import shutil
from pathlib import Path
from typing import Optional, Tuple
import mimetypes

class FileUtils:
    """🛠️ Утилиты для работы с файлами"""
    
    @staticmethod
    def get_file_info(file_path: str) -> dict:
        """📋 Получение информации о файле"""
        path = Path(file_path)
        
        if not path.exists():
            return None
            
        stat = path.stat()
        
        return {
            "name": path.name,
            "path": str(path),
            "size": stat.st_size,
            "created": stat.st_ctime,
            "modified": stat.st_mtime,
            "extension": path.suffix.lower(),
            "mime_type": mimetypes.guess_type(file_path)[0] or "application/octet-stream"
        }
    
    @staticmethod
    def calculate_hash(file_path: str, algorithm: str = "sha256") -> str:
        """🔢 Вычисление хеша файла"""
        hash_func = hashlib.new(algorithm)
        
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_func.update(chunk)
                
        return hash_func.hexdigest()
    
    @staticmethod
    def format_size(bytes_size: int) -> str:
        """📊 Форматирование размера файла"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_size < 1024.0:
                return f"{bytes_size:.2f} {unit}"
            bytes_size /= 1024.0
        return f"{bytes_size:.2f} PB"
    
    @staticmethod
    def safe_copy(src: str, dst: str, overwrite: bool = False) -> bool:
        """📝 Безопасное копирование файла"""
        try:
            src_path = Path(src)
            dst_path = Path(dst)
            
            if not src_path.exists():
                return False
                
            if dst_path.exists() and not overwrite:
                # 🔄 Переименование с добавлением суффикса
                counter = 1
                while dst_path.exists():
                    new_name = f"{dst_path.stem}_{counter}{dst_path.suffix}"
                    dst_path = dst_path.parent / new_name
                    counter += 1
            
            # 📦 Копирование с прогрессом (для больших файлов)
            with open(src_path, 'rb') as f_src, open(dst_path, 'wb') as f_dst:
                shutil.copyfileobj(f_src, f_dst)
                
            return True
            
        except Exception as e:
            print(f"ERR: Ошибка копирования {src} -> {dst}: {e}")
            return False
    
    @staticmethod
    def is_audio_file(file_path: str) -> bool:
        """🎵 Проверка, является ли файл аудио"""
        audio_extensions = {
            '.mp3', '.flac', '.wav', '.ogg', '.m4a',
            '.aac', '.wma', '.opus', '.alac', '.aiff'
        }
        return Path(file_path).suffix.lower() in audio_extensions
    
    @staticmethod
    def clean_filename(filename: str) -> str:
        """🧹 Очистка имени файла от недопустимых символов"""
        # ⛔ Замена недопустимых символов
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        
        # 📏 Ограничение длины
        if len(filename) > 255:
            name, ext = os.path.splitext(filename)
            filename = name[:255 - len(ext)] + ext
            
        return filename
    
    @staticmethod
    def get_directory_size(path: str) -> Tuple[int, int]:
        """📈 Получение размера директории"""
        total_size = 0
        file_count = 0
        
        for dirpath, dirnames, filenames in os.walk(path):
            for filename in filenames:
                file_path = os.path.join(dirpath, filename)
                try:
                    total_size += os.path.getsize(file_path)
                    file_count += 1
                except OSError:
                    continue
                    
        return total_size, file_count
