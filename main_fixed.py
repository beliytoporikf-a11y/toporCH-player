# main_fixed.py
import sys
import os
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QIcon

# Silence console output in packaged build unless debug is requested
if getattr(sys, "frozen", False) and os.environ.get("TOPORCH_DEBUG") != "1":
    try:
        sys.stdout = open(os.devnull, "w")
        sys.stderr = open(os.devnull, "w")
    except Exception:
        pass

# Очистка кеша модулей
modules_to_clear = []
for module in list(sys.modules.keys()):
    if 'audio' in module or 'player' in module:
        modules_to_clear.append(module)

for module in modules_to_clear:
    del sys.modules[module]

from database.library import MusicLibrary
from ui.toporch_window import ToporCHWindow

# Импортируем исправленный плеер
sys.path.insert(0, str(Path(__file__).parent))
from audio.player_fixed import AudioPlayer
from audio.audio_engine_fixed import AudioEngine

class LibraryLoader(QThread):
    """Поток для загрузки библиотеки"""
    loaded = Signal(list)
    
    def __init__(self, library):
        super().__init__()
        self.library = library
        
    def run(self):
        try:
            tracks = self.library.get_all_tracks()
            self.loaded.emit(tracks)
        except Exception as e:
            print(f"Ошибка загрузки библиотеки: {e}")
            self.loaded.emit([])

def resource_path(rel_path: str) -> str:
    base = getattr(sys, "_MEIPASS", str(Path(__file__).parent))
    return str(Path(base) / rel_path)


def main():
    print(">>> Запуск toporCH (исправленная версия)")
    app = QApplication(sys.argv)
    
    # Настройка стиля
    app.setStyle("Fusion")
    app.setApplicationName("toporCH")
    app.setApplicationDisplayName("toporCH")
    
    # Создание папок приложения
    app_data_dir = Path.home() / "Documents" / "toporCH player data"
    cache_dir = app_data_dir / "cache"
    cache_dir.mkdir(exist_ok=True)
    
    # Перенаправление путей кеша
    import utils.tag_reader
    utils.tag_reader.CACHE_DIR = str(cache_dir)
    
    # Загрузка базы данных
    print(f">>> Инициализация базы данных в {app_data_dir}")
    library = MusicLibrary()
    library.initialize()
    
    # Создание плеера
    print(">>> Создание аудиоплеера")
    try:
        player = AudioPlayer()
        print("OK: Аудиоплеер создан успешно")
        
        # Проверяем метод set_volume
        if hasattr(player.engine, 'set_volume'):
            print("OK: Метод set_volume присутствует")
            player.engine.set_volume(0.8)
        else:
            print("ERR: Метод set_volume отсутствует!")
            
    except Exception as e:
        print(f"ERR: Ошибка создания плеера: {e}")
        return
    
    # Создание окна
    print(">>> Создание главного окна")
    window = ToporCHWindow(library, player)
    
    # Установка иконки приложения
    icon_paths = [
        resource_path("ui/icons/app_icon.png"),
        resource_path("icons/app_icon.png"),
        resource_path("app_icon.png")
    ]
    
    for icon_path in icon_paths:
        if os.path.exists(icon_path):
            app.setWindowIcon(QIcon(icon_path))
            window.setWindowIcon(QIcon(icon_path))
            print(f">>> Загружена иконка: {icon_path}")
            break
    
    # Показать окно
    window.show()
    
    # Загрузка библиотеки
    print(">>> Загрузка библиотеки...")
    loader = LibraryLoader(library)
    loader.loaded.connect(window.on_library_loaded)
    loader.start()
    
    print(">>> Вход в основной цикл")
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
