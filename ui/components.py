# ui/components.py
from PySide6.QtWidgets import *
from PySide6.QtCore import *
from PySide6.QtGui import *

class TrackTable(QTableWidget):
    """Таблица треков с контекстным меню"""
    
    def __init__(self):
        super().__init__()
        self.setColumnCount(5)
        self.setHorizontalHeaderLabels(["", "Название", "Исполнитель", "Альбом", "Длительность"])
        self.setup_ui()
        
    def setup_ui(self):
        self.verticalHeader().setVisible(False)
        self.setShowGrid(False)
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QTableWidget.SelectRows)
        self.setEditTriggers(QTableWidget.NoEditTriggers)
        
        # Настройка колонок
        header = self.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
    
    def contextMenuEvent(self, event):
        """Показать контекстное меню"""
        menu = QMenu(self)
        
        play_action = QAction("▶ Воспроизвести", self)
        add_to_playlist_action = QAction("+ Добавить в плейлист", self)
        delete_action = QAction("🗑 Удалить", self)
        
        menu.addAction(play_action)
        menu.addSeparator()
        menu.addAction(add_to_playlist_action)
        menu.addSeparator()
        menu.addAction(delete_action)
        
        action = menu.exec(self.mapToGlobal(event.pos()))