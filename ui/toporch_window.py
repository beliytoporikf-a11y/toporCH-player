# ui/toporch_window.py
import os
import time
from datetime import datetime
from PySide6.QtWidgets import *
from PySide6.QtCore import *
from PySide6.QtGui import *
from ui.svg_icons import svg_icon, svg_pixmap
from utils.settings_store import load_settings


class ToporCHWindow(QMainWindow):
    """Главное окно приложения toporCH"""
    def get_palette(self, is_dark: bool):
        if is_dark:
            return {
                "background": "#121212",
                "sidebar": "#000000",
                "accent": "#1DB954",
                "text_primary": "#FFFFFF",
                "text_secondary": "#B3B3B3",
                "text_disabled": "#5A5A5A",
                "divider": "#282828",
                "hover": "#282828",
                "card": "#181818",
                "white": "#FFFFFF",
                "error": "#FF6B6B",
                "warning": "#FFA726",
                "success": "#4CAF50"
            }
        # light palette
        return {
            "background": "#F4F5F7",
            "sidebar": "#FFFFFF",
            "accent": "#1DB954",
            "text_primary": "#1B1B1B",
            "text_secondary": "#4F4F4F",
            "text_disabled": "#9A9A9A",
            "divider": "#E0E0E0",
            "hover": "#EAEAEA",
            "card": "#FFFFFF",
            "white": "#FFFFFF",
            "error": "#FF6B6B",
            "warning": "#FFA726",
            "success": "#4CAF50"
        }

    def _icon_color(self, active: bool = False) -> str:
        return self.colors["accent"] if active else self.colors["text_secondary"]

    def _set_button_icon(self, button: QPushButton, icon_name: str, size: int = 18, active: bool = False):
        button.setIcon(svg_icon(icon_name, self._icon_color(active), size))
        button.setIconSize(QSize(size, size))

    def _set_label_icon(self, label: QLabel, icon_name: str, size: int = 48, color: str | None = None):
        icon_color = color or self.colors["text_secondary"]
        label.setPixmap(svg_pixmap(icon_name, icon_color, size))

    def _set_action_icon(self, action: QAction, icon_name: str, size: int = 16):
        action.setIcon(svg_icon(icon_name, self.colors["text_secondary"], size))

    def _set_table_header_icon(self, table: QTableWidget, column: int, icon_name: str, size: int = 14):
        item = QTableWidgetItem("")
        item.setIcon(svg_icon(icon_name, self.colors["text_secondary"], size))
        table.setHorizontalHeaderItem(column, item)

    def _set_list_item_icon(self, item: QListWidgetItem, icon_name: str, size: int = 16):
        item.setIcon(svg_icon(icon_name, self.colors["text_secondary"], size))


    def __init__(self, library, player):
        super().__init__()
        self.library = library
        self.player = player
        self.current_tracks = []
        self.settings = load_settings()
        self.is_dark_mode = self.settings.get("interface", {}).get("dark_theme", True)
        self.animations_enabled = self.settings.get("interface", {}).get("animations", True)
        self.notifications_enabled = self.settings.get("interface", {}).get("notifications", True)
        self.show_covers = self.settings.get("interface", {}).get("show_covers", True)
        self.clean_audio = self.settings.get("audio", {}).get("clean_audio", True)
        self.current_playlist = None
        self.queue_tracks = []
        self.last_volume = 80
        self._last_pos_update = 0.0

        # Настройка окна
        self.setWindowTitle("toporCH - Музыкальный плеер")
        self.setMinimumSize(900, 700)
        self.resize(1200, 800)

        # Основные цвета для темной темы
        self.colors = self.get_palette(self.is_dark_mode)

        self.init_ui()
        self.connect_signals()
        self.setup_shortcuts()
        self.setup_tray_icon()
        self.apply_settings(self.settings, initial=True)

        # Подключаем сигналы плеера
        self.player.track_changed.connect(self.on_track_changed)
        self.player.position_changed.connect(self.on_position_changed)
        self.player.duration_changed.connect(self.on_duration_changed)
        self.player.state_changed.connect(self.on_state_changed)
        self.player.track_finished.connect(self.on_track_finished)

        # Таймер для обновления времени
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_current_time)
        self.update_timer.start(100)

    def init_ui(self):
        """Инициализация интерфейса"""
        # Центральный виджет
        central_widget = QWidget()
        central_widget.setStyleSheet(
            f"background-color: {self.colors['background']};")
        self.setCentralWidget(central_widget)

        # Основной layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Верхняя панель
        self.top_bar = self.create_top_bar()
        main_layout.addWidget(self.top_bar)

        # 2. Основная область (боковая панель + центральная)
        content_widget = QWidget()
        content_layout = QHBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        # Левая боковая панель
        self.sidebar = self.create_sidebar()
        content_layout.addWidget(self.sidebar)

        # Центральная область
        self.central_stacked = QStackedWidget()
        self.central_stacked.setStyleSheet(f"""
            QStackedWidget {{
                background-color: {self.colors['background']};
                border: none;
            }}
        """)

        # Создаем экраны
        self.all_tracks_screen = self.create_all_tracks_screen()
        self.queue_screen = self.create_queue_screen()
        self.playlists_screen = self.create_playlists_screen()
        self.albums_screen = self.create_albums_screen()
        self.empty_library_screen = self.create_empty_library_screen()

        self.central_stacked.addWidget(self.all_tracks_screen)
        self.central_stacked.addWidget(self.queue_screen)
        self.central_stacked.addWidget(self.playlists_screen)
        self.central_stacked.addWidget(self.albums_screen)
        self.central_stacked.addWidget(self.empty_library_screen)

        content_layout.addWidget(self.central_stacked)
        main_layout.addWidget(content_widget, 1)

        # 3. Нижняя панель воспроизведения
        self.player_bar = self.create_player_bar()
        main_layout.addWidget(self.player_bar)

        # Установить начальный экран
        self.show_empty_library()

    def create_top_bar(self):
        """Создание верхней панели"""
        top_bar = QWidget()
        top_bar.setFixedHeight(60)
        top_bar.setStyleSheet(f"""
            QWidget {{
                background-color: {self.colors['sidebar']};
                border-bottom: 1px solid {self.colors['divider']};
            }}
        """)

        layout = QHBoxLayout(top_bar)
        layout.setContentsMargins(20, 0, 20, 0)
        layout.setSpacing(10)

        # Название приложения
        title_label = QLabel("toporCH")
        title_label.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['accent']};
                font-size: 24px;
                font-weight: bold;
            }}
        """)
        layout.addWidget(title_label)

        # Кнопка добавления музыки
        self.add_music_btn = QPushButton("+ Добавить музыку")
        self.add_music_btn.setFixedHeight(32)
        self.add_music_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['accent']};
                color: {self.colors['sidebar']};
                border-radius: 4px;
                font-size: 13px;
                font-weight: bold;
                padding: 0 15px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: #1ED760;
            }}
        """)
        layout.addWidget(self.add_music_btn)

        # Поле поиска
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Поиск треков, исполнителей, альбомов...")
        self.search_input.setMinimumWidth(300)
        self.search_input.setFixedHeight(32)
        self.search_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {self.colors['white']};
                color: {self.colors['background']};
                border-radius: 16px;
                padding: 0 15px;
                font-size: 13px;
                border: 2px solid transparent;
            }}
            QLineEdit::placeholder {{
                color: {self.colors['text_disabled']};
            }}
            QLineEdit:focus {{
                border: 2px solid {self.colors['accent']};
            }}
        """)
        layout.addWidget(self.search_input, 1)

        # Кнопка настроек
        self.settings_btn = QPushButton("")
        self.settings_btn.setFixedSize(32, 32)
        self.settings_btn.setToolTip("Настройки")
        self.settings_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['divider']};
                color: {self.colors['text_primary']};
                font-size: 16px;
                border-radius: 16px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: {self.colors['hover']};
            }}
        """)
        self.settings_btn.setIcon(svg_icon("settings", self.colors["text_primary"], 16))
        self.settings_btn.setIconSize(QSize(16, 16))
        layout.addWidget(self.settings_btn)

        return top_bar

    def create_sidebar(self):
        """Создание левой боковой панели"""
        sidebar = QWidget()
        sidebar.setMinimumWidth(200)
        sidebar.setMaximumWidth(280)
        sidebar.setStyleSheet(f"""
            QWidget {{
                background-color: {self.colors['sidebar']};
                border-right: 1px solid {self.colors['divider']};
            }}
        """)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(0, 20, 0, 20)
        layout.setSpacing(0)

        # Секция "Библиотека"
        library_label = QLabel("БИБЛИОТЕКА")
        library_label.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text_disabled']};
                font-size: 11px;
                font-weight: bold;
                padding: 15px 20px 8px 20px;
                text-transform: uppercase;
                letter-spacing: 1px;
            }}
        """)
        layout.addWidget(library_label)

        # Элементы библиотеки
        self.all_tracks_btn = self.create_nav_button("Все треки", "music", True)
        self.albums_btn = self.create_nav_button("Альбомы", "album")
        self.queue_btn = self.create_nav_button("Очередь", "queue")

        layout.addWidget(self.all_tracks_btn)
        layout.addWidget(self.albums_btn)
        layout.addWidget(self.queue_btn)

        layout.addSpacing(20)

        # Секция "Плейлисты"
        playlists_label = QLabel("ПЛЕЙЛИСТЫ")
        playlists_label.setStyleSheet(library_label.styleSheet())
        layout.addWidget(playlists_label)

        # Список плейлистов
        self.playlist_list = QListWidget()
        self.playlist_list.setStyleSheet(f"""
            QListWidget {{
                background-color: transparent;
                border: none;
                color: {self.colors['text_secondary']};
                font-size: 14px;
                outline: none;
            }}
            QListWidget::item {{
                padding: 10px 20px;
                border: none;
                border-radius: 4px;
                margin: 2px 15px;
            }}
            QListWidget::item:hover {{
                background-color: {self.colors['hover']};
                color: {self.colors['text_primary']};
            }}
            QListWidget::item:selected {{
                background-color: {self.colors['hover']};
                color: {self.colors['accent']};
                font-weight: bold;
            }}
        """)
        self.playlist_list.setContextMenuPolicy(Qt.CustomContextMenu)
        layout.addWidget(self.playlist_list, 1)

        # Кнопка "Создать плейлист"
        self.create_playlist_btn = QPushButton("+ Создать плейлист")
        self.create_playlist_btn.setFixedHeight(36)
        self.create_playlist_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {self.colors['text_secondary']};
                border-radius: 4px;
                font-size: 13px;
                font-weight: bold;
                margin: 10px 15px 0 15px;
                border: 1px dashed {self.colors['divider']};
            }}
            QPushButton:hover {{
                background-color: {self.colors['hover']};
                color: {self.colors['text_primary']};
                border: 1px dashed {self.colors['accent']};
            }}
        """)
        layout.addWidget(self.create_playlist_btn)

        # Статистика
        layout.addSpacing(20)
        stats_label = QLabel("СТАТИСТИКА")
        stats_label.setStyleSheet(library_label.styleSheet())
        layout.addWidget(stats_label)

        self.stats_label = QLabel("Треков: 0")
        self.stats_label.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text_disabled']};
                font-size: 12px;
                padding: 5px 20px;
            }}
        """)
        layout.addWidget(self.stats_label)

        return sidebar

    def create_nav_button(self, text, icon_name: str, active=False):
        """Создание кнопки навигации"""
        btn = QPushButton(text)
        btn.setCheckable(True)
        btn.setChecked(active)
        btn.setIcon(svg_icon(icon_name, self._icon_color(active), 16))
        btn.setIconSize(QSize(16, 16))
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {self.colors['text_secondary']};
                text-align: left;
                padding: 12px 20px;
                font-size: 14px;
                border: none;
                border-radius: 0;
            }}
            QPushButton:hover {{
                background-color: {self.colors['hover']};
                color: {self.colors['text_primary']};
            }}
            QPushButton:checked {{
                background-color: {self.colors['hover']};
                color: {self.colors['accent']};
                font-weight: bold;
                border-left: 3px solid {self.colors['accent']};
            }}
        """)
        return btn

    def create_all_tracks_screen(self):
        """Экран 'Все треки'"""
        screen = QWidget()
        layout = QVBoxLayout(screen)
        layout.setContentsMargins(30, 20, 30, 20)
        layout.setSpacing(15)

        # Заголовок и кнопки
        header_layout = QHBoxLayout()

        title = QLabel("ВСЕ ТРЕКИ")
        title.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text_primary']};
                font-size: 28px;
                font-weight: bold;
            }}
        """)
        header_layout.addWidget(title)

        header_layout.addStretch()

        # Кнопки управления
        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)

        self.play_all_btn = QPushButton("Воспроизвести все")
        self.play_all_btn.setFixedHeight(32)
        self.play_all_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['accent']};
                color: {self.colors['sidebar']};
                border-radius: 16px;
                font-size: 13px;
                font-weight: bold;
                padding: 0 20px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: #1ED760;
            }}
        """)
        self.play_all_btn.setIcon(svg_icon("play", self.colors["sidebar"], 14))
        self.play_all_btn.setIconSize(QSize(14, 14))

        self.shuffle_all_btn = QPushButton("Перемешать все")
        self.shuffle_all_btn.setFixedHeight(32)
        self.shuffle_all_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['card']};
                color: {self.colors['text_primary']};
                border-radius: 16px;
                font-size: 13px;
                font-weight: bold;
                padding: 0 20px;
                border: 1px solid {self.colors['divider']};
            }}
            QPushButton:hover {{
                background-color: {self.colors['hover']};
            }}
        """)
        self.shuffle_all_btn.setIcon(svg_icon("shuffle", self.colors["text_primary"], 14))
        self.shuffle_all_btn.setIconSize(QSize(14, 14))

        self.clear_library_btn = QPushButton("Очистить библиотеку")
        self.clear_library_btn.setFixedHeight(32)
        self.clear_library_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['card']};
                color: {self.colors['error']};
                border-radius: 16px;
                font-size: 13px;
                font-weight: bold;
                padding: 0 20px;
                border: 1px solid {self.colors['error']};
            }}
            QPushButton:hover {{
                background-color: {self.colors['error']};
                color: {self.colors['white']};
            }}
        """)
        self.clear_library_btn.setIcon(svg_icon("trash", self.colors["error"], 14))
        self.clear_library_btn.setIconSize(QSize(14, 14))

        button_layout.addWidget(self.play_all_btn)
        button_layout.addWidget(self.shuffle_all_btn)
        button_layout.addWidget(self.clear_library_btn)

        header_layout.addLayout(button_layout)
        layout.addLayout(header_layout)

        # Таблица треков
        self.tracks_table = QTableWidget(0, 7)
        self.tracks_table.setHorizontalHeaderLabels(
            ["#", "НАЗВАНИЕ", "ИСПОЛНИТЕЛЬ", "АЛЬБОМ", "ДЛИТЕЛЬНОСТЬ", "ДОБАВЛЕНО", ""])
        self.tracks_table.setStyleSheet(f"""
            QTableWidget {{
                background-color: transparent;
                color: {self.colors['text_primary']};
                gridline-color: {self.colors['divider']};
                font-size: 13px;
                border: none;
                alternate-background-color: rgba(255, 255, 255, 0.02);
                selection-background-color: {self.colors['hover']};
            }}
            QHeaderView::section {{
                background-color: {self.colors['background']};
                color: {self.colors['text_disabled']};
                padding: 12px 8px;
                border: none;
                border-bottom: 1px solid {self.colors['divider']};
                font-weight: bold;
                font-size: 11px;
                text-transform: uppercase;
            }}
            QTableWidget::item {{
                padding: 10px 8px;
                border: none;
            }}
            QTableWidget::item:selected {{
                background-color: {self.colors['hover']};
            }}
        """)
        self._set_table_header_icon(self.tracks_table, 6, "heart_outline", 12)

        # Настройка таблицы
        self.tracks_table.verticalHeader().setVisible(False)
        self.tracks_table.setShowGrid(False)
        self.tracks_table.setAlternatingRowColors(True)
        self.tracks_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.tracks_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tracks_table.setSelectionMode(QTableWidget.SingleSelection)
        self.tracks_table.setContextMenuPolicy(Qt.CustomContextMenu)

        # Настройка колонок
        header = self.tracks_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Fixed)      # #
        header.setSectionResizeMode(1, QHeaderView.Stretch)    # Название
        header.setSectionResizeMode(
            2, QHeaderView.ResizeToContents)  # Исполнитель
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)  # Альбом
        header.setSectionResizeMode(4, QHeaderView.Fixed)      # Длительность
        header.setSectionResizeMode(5, QHeaderView.Fixed)      # Добавлено
        header.setSectionResizeMode(6, QHeaderView.Fixed)      # Избранное

        self.tracks_table.setColumnWidth(0, 40)
        self.tracks_table.setColumnWidth(4, 80)
        self.tracks_table.setColumnWidth(5, 100)
        self.tracks_table.setColumnWidth(6, 40)

        layout.addWidget(self.tracks_table)

        # Статусная строка
        self.tracks_status = QLabel("Треки не загружены")
        self.tracks_status.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text_disabled']};
                font-size: 12px;
                padding: 5px;
            }}
        """)
        layout.addWidget(self.tracks_status)

        return screen

    def create_queue_screen(self):
        """Экран 'Очередь'"""
        screen = QWidget()
        layout = QVBoxLayout(screen)
        layout.setContentsMargins(30, 20, 30, 20)
        layout.setSpacing(15)

        # Заголовок и кнопки
        header_layout = QHBoxLayout()

        title = QLabel("ОЧЕРЕДЬ ВОСПРОИЗВЕДЕНИЯ")
        title.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text_primary']};
                font-size: 28px;
                font-weight: bold;
            }}
        """)
        header_layout.addWidget(title)

        header_layout.addStretch()

        # Кнопки управления очередью
        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)

        self.play_queue_btn = QPushButton("▶ Воспроизвести очередь")
        self.play_queue_btn.setFixedHeight(32)
        self.play_queue_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['accent']};
                color: {self.colors['sidebar']};
                border-radius: 16px;
                font-size: 13px;
                font-weight: bold;
                padding: 0 20px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: #1ED760;
            }}
        """)

        self.clear_queue_btn = QPushButton("Очистить очередь")
        self.clear_queue_btn.setFixedHeight(32)
        self.clear_queue_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['card']};
                color: {self.colors['text_primary']};
                border: 1px solid {self.colors['divider']};
                border-radius: 16px;
                font-size: 13px;
                padding: 0 20px;
            }}
            QPushButton:hover {{
                background-color: {self.colors['hover']};
                color: {self.colors['text_primary']};
            }}
        """)
        self.clear_queue_btn.setIcon(svg_icon("trash", self.colors["text_primary"], 14))
        self.clear_queue_btn.setIconSize(QSize(14, 14))

        self.save_queue_btn = QPushButton("Сохранить очередь")
        self.save_queue_btn.setFixedHeight(32)
        self.save_queue_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['card']};
                color: {self.colors['text_primary']};
                border: 1px solid {self.colors['divider']};
                border-radius: 16px;
                font-size: 13px;
                padding: 0 20px;
            }}
            QPushButton:hover {{
                background-color: {self.colors['hover']};
                color: {self.colors['text_primary']};
            }}
        """)
        self.save_queue_btn.setIcon(svg_icon("save", self.colors["text_primary"], 14))
        self.save_queue_btn.setIconSize(QSize(14, 14))

        button_layout.addWidget(self.play_queue_btn)
        button_layout.addWidget(self.clear_queue_btn)
        button_layout.addWidget(self.save_queue_btn)

        header_layout.addLayout(button_layout)
        layout.addLayout(header_layout)

        # Таблица очереди
        self.queue_table = QTableWidget(0, 5)
        self.queue_table.setHorizontalHeaderLabels(
            ["#", "НАЗВАНИЕ", "ИСПОЛНИТЕЛЬ", "ДЛИТЕЛЬНОСТЬ", ""])
        self.queue_table.setStyleSheet(f"""
            QTableWidget {{
                background-color: transparent;
                color: {self.colors['text_primary']};
                gridline-color: {self.colors['divider']};
                font-size: 13px;
                border: none;
                alternate-background-color: rgba(255, 255, 255, 0.02);
            }}
            QHeaderView::section {{
                background-color: {self.colors['background']};
                color: {self.colors['text_disabled']};
                padding: 12px 8px;
                border: none;
                border-bottom: 1px solid {self.colors['divider']};
                font-weight: bold;
                font-size: 11px;
                text-transform: uppercase;
            }}
            QTableWidget::item {{
                padding: 10px 8px;
                border: none;
            }}
        """)
        self._set_table_header_icon(self.queue_table, 4, "trash", 12)

        # Настройка таблицы
        self.queue_table.verticalHeader().setVisible(False)
        self.queue_table.setShowGrid(False)
        self.queue_table.setAlternatingRowColors(True)
        self.queue_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.queue_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.queue_table.setContextMenuPolicy(Qt.CustomContextMenu)

        # Настройка колонок
        header = self.queue_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Fixed)      # #
        header.setSectionResizeMode(1, QHeaderView.Stretch)    # Название
        header.setSectionResizeMode(
            2, QHeaderView.ResizeToContents)  # Исполнитель
        header.setSectionResizeMode(3, QHeaderView.Fixed)      # Длительность
        header.setSectionResizeMode(4, QHeaderView.Fixed)      # Удалить

        self.queue_table.setColumnWidth(0, 40)
        self.queue_table.setColumnWidth(3, 80)
        self.queue_table.setColumnWidth(4, 40)

        layout.addWidget(self.queue_table)

        # Статус очереди
        self.queue_status = QLabel("Очередь пуста")
        self.queue_status.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text_disabled']};
                font-size: 12px;
                padding: 5px;
            }}
        """)
        layout.addWidget(self.queue_status)

        return screen

    def create_playlists_screen(self):
        """Экран 'Плейлисты'"""
        screen = QWidget()
        layout = QVBoxLayout(screen)
        layout.setContentsMargins(30, 20, 30, 20)
        layout.setSpacing(15)

        # Заголовок и кнопки
        header_layout = QHBoxLayout()

        title = QLabel("ПЛЕЙЛИСТЫ")
        title.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text_primary']};
                font-size: 28px;
                font-weight: bold;
            }}
        """)
        header_layout.addWidget(title)

        header_layout.addStretch()

        # Кнопка создания плейлиста
        self.create_new_playlist_btn = QPushButton("+ Создать плейлист")
        self.create_new_playlist_btn.setFixedHeight(32)
        self.create_new_playlist_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['accent']};
                color: {self.colors['sidebar']};
                border-radius: 16px;
                font-size: 13px;
                font-weight: bold;
                padding: 0 20px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: #1ED760;
            }}
        """)
        header_layout.addWidget(self.create_new_playlist_btn)

        layout.addLayout(header_layout)

        # Сетка плейлистов
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet(f"""
            QScrollArea {{
                border: none;
                background-color: transparent;
            }}
            QScrollBar:vertical {{
                background-color: transparent;
                width: 8px;
            }}
            QScrollBar::handle:vertical {{
                background-color: {self.colors['divider']};
                border-radius: 4px;
            }}
        """)

        self.playlists_container = QWidget()
        self.playlists_grid = QGridLayout(self.playlists_container)
        self.playlists_grid.setSpacing(20)
        self.playlists_grid.setAlignment(Qt.AlignTop)

        scroll_area.setWidget(self.playlists_container)
        layout.addWidget(scroll_area)

        return screen

    def create_albums_screen(self):
        """Экран 'Альбомы'"""
        screen = QWidget()
        layout = QVBoxLayout(screen)
        layout.setContentsMargins(30, 20, 30, 20)
        layout.setSpacing(15)

        # Заголовок
        title = QLabel("АЛЬБОМЫ")
        title.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text_primary']};
                font-size: 28px;
                font-weight: bold;
            }}
        """)
        layout.addWidget(title)

        # Список альбомов
        self.albums_list = QListWidget()
        self.albums_list.setStyleSheet(f"""
            QListWidget {{
                background-color: transparent;
                color: {self.colors['text_primary']};
                border: none;
                font-size: 14px;
            }}
            QListWidget::item {{
                padding: 12px 15px;
                border-bottom: 1px solid {self.colors['divider']};
            }}
            QListWidget::item:hover {{
                background-color: {self.colors['hover']};
            }}
            QListWidget::item:selected {{
                background-color: {self.colors['hover']};
                color: {self.colors['accent']};
            }}
        """)
        layout.addWidget(self.albums_list)

        return screen

    def create_empty_library_screen(self):
        """Экран пустой библиотеки"""
        screen = QWidget()
        layout = QVBoxLayout(screen)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignCenter)

        container = QWidget()
        container.setFixedSize(400, 350)
        container_layout = QVBoxLayout(container)
        container_layout.setAlignment(Qt.AlignCenter)
        container_layout.setSpacing(25)

        # Иконка
        icon_label = QLabel("")
        icon_label.setStyleSheet("""
            QLabel {
                font-size: 72px;
                padding: 20px;
                background-color: #282828;
                border-radius: 50%;
            }
        """)
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setFixedSize(120, 120)
        self._set_label_icon(icon_label, "music", 64, self.colors["text_primary"])
        container_layout.addWidget(icon_label, 0, Qt.AlignCenter)

        # Текст
        text_label = QLabel("Ваша музыкальная библиотека пуста")
        text_label.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text_primary']};
                font-size: 18px;
                font-weight: bold;
            }}
        """)
        text_label.setAlignment(Qt.AlignCenter)
        container_layout.addWidget(text_label)

        subtext_label = QLabel("Добавьте музыку, чтобы начать слушать")
        subtext_label.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text_secondary']};
                font-size: 14px;
            }}
        """)
        subtext_label.setAlignment(Qt.AlignCenter)
        container_layout.addWidget(subtext_label)

        # Кнопки
        button_layout = QHBoxLayout()

        self.add_folder_btn = QPushButton("Добавить папку")
        self.add_folder_btn.setFixedSize(180, 40)
        self.add_folder_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['accent']};
                color: {self.colors['sidebar']};
                border-radius: 20px;
                font-size: 14px;
                font-weight: bold;
                border: none;
            }}
            QPushButton:hover {{
                background-color: #1ED760;
            }}
        """)
        self.add_folder_btn.setIcon(svg_icon("folder", self.colors["sidebar"], 16))
        self.add_folder_btn.setIconSize(QSize(16, 16))

        self.add_files_btn = QPushButton("Добавить файлы")
        self.add_files_btn.setFixedSize(180, 40)
        self.add_files_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['card']};
                color: {self.colors['text_primary']};
                border-radius: 20px;
                font-size: 14px;
                font-weight: bold;
                border: 1px solid {self.colors['divider']};
            }}
            QPushButton:hover {{
                background-color: {self.colors['hover']};
            }}
        """)
        self.add_files_btn.setIcon(svg_icon("file", self.colors["sidebar"], 16))
        self.add_files_btn.setIconSize(QSize(16, 16))

        button_layout.addWidget(self.add_folder_btn)
        button_layout.addWidget(self.add_files_btn)
        container_layout.addLayout(button_layout)

        layout.addWidget(container)

        return screen

    def create_player_bar(self):
        """Создание нижней панели воспроизведения"""
        player_bar = QWidget()
        player_bar.setMinimumHeight(80)
        player_bar.setMaximumHeight(100)
        player_bar.setStyleSheet(f"""
            QWidget {{
                background-color: {self.colors['sidebar']};
                border-top: 1px solid {self.colors['divider']};
            }}
        """)

        layout = QVBoxLayout(player_bar)
        layout.setContentsMargins(20, 10, 20, 10)
        layout.setSpacing(8)

        # Верхняя строка: элементы управления
        top_row = QHBoxLayout()

        # Информация о треке
        self.track_info_container = QWidget()
        track_info_layout = QHBoxLayout(self.track_info_container)
        track_info_layout.setContentsMargins(0, 0, 0, 0)
        track_info_layout.setSpacing(10)

        # Обложка трека
        self.track_cover_label = QLabel()
        self.track_cover_label.setFixedSize(40, 40)
        self.track_cover_label.setStyleSheet(f"""
            QLabel {{
                background-color: {self.colors['divider']};
                border-radius: 4px;
            }}
        """)

        # Информация о треке
        self.track_info_widget = QWidget()
        track_info_vertical = QVBoxLayout(self.track_info_widget)
        track_info_vertical.setContentsMargins(0, 0, 0, 0)
        track_info_vertical.setSpacing(2)

        self.track_info_label = QLabel("Трек не выбран")
        self.track_info_label.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text_primary']};
                font-size: 14px;
                font-weight: bold;
            }}
        """)

        self.artist_label = QLabel("")
        self.artist_label.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text_secondary']};
                font-size: 12px;
            }}
        """)

        track_info_vertical.addWidget(self.track_info_label)
        track_info_vertical.addWidget(self.artist_label)

        # Кнопка избранного
        self.favorite_btn = QPushButton("")
        self.favorite_btn.setFixedSize(24, 24)
        self.favorite_btn.setToolTip("Добавить в избранное")
        self.favorite_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {self.colors['text_secondary']};
                font-size: 16px;
                border: none;
            }}
            QPushButton:hover {{
                color: {self.colors['text_primary']};
            }}
        """)
        self.favorite_btn.setCheckable(True)
        self._set_button_icon(self.favorite_btn, "heart_outline", 16)

        track_info_layout.addWidget(self.track_cover_label)
        track_info_layout.addWidget(self.track_info_widget)
        track_info_layout.addWidget(self.favorite_btn)
        track_info_layout.addStretch()

        top_row.addWidget(self.track_info_container, 1)

        # Центральные кнопки управления
        controls_widget = QWidget()
        controls_layout = QHBoxLayout(controls_widget)
        controls_layout.setSpacing(15)
        controls_layout.setAlignment(Qt.AlignCenter)

        # Дополнительные кнопки
        self.shuffle_btn = QPushButton("")
        self.shuffle_btn.setFixedSize(28, 28)
        self.shuffle_btn.setToolTip("Перемешать")
        self.shuffle_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {self.colors['text_secondary']};
                font-size: 16px;
                border: none;
                border-radius: 14px;
            }}
            QPushButton:hover {{
                background-color: {self.colors['hover']};
                color: {self.colors['text_primary']};
            }}
            QPushButton:checked {{
                color: {self.colors['accent']};
                background-color: {self.colors['hover']};
            }}
        """)
        self.shuffle_btn.setCheckable(True)
        self._set_button_icon(self.shuffle_btn, "shuffle", 16)

        self.prev_btn = QPushButton("")
        self.prev_btn.setFixedSize(32, 32)
        self.prev_btn.setToolTip("Предыдущий трек")
        self.prev_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {self.colors['text_primary']};
                font-size: 20px;
                border: none;
                border-radius: 16px;
            }}
            QPushButton:hover {{
                background-color: {self.colors['hover']};
            }}
        """)
        self._set_button_icon(self.prev_btn, "prev", 18)

        self.play_btn = QPushButton("")
        self.play_btn.setFixedSize(40, 40)
        self.play_btn.setToolTip("Воспроизведение/Пауза")
        self.play_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['accent']};
                color: {self.colors['sidebar']};
                font-size: 16px;
                border: none;
                border-radius: 20px;
            }}
            QPushButton:hover {{
                background-color: #1ED760;
            }}
        """)
        self.play_btn.setIcon(svg_icon("play", self.colors["sidebar"], 18))
        self.play_btn.setIconSize(QSize(18, 18))

        self.next_btn = QPushButton("")
        self.next_btn.setFixedSize(32, 32)
        self.next_btn.setToolTip("Следующий трек")
        self.next_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {self.colors['text_primary']};
                font-size: 20px;
                border: none;
                border-radius: 16px;
            }}
            QPushButton:hover {{
                background-color: {self.colors['hover']};
            }}
        """)
        self._set_button_icon(self.next_btn, "next", 18)

        self.repeat_btn = QPushButton("")
        self.repeat_btn.setFixedSize(28, 28)
        self.repeat_btn.setToolTip("Повтор: выкл")
        self.repeat_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {self.colors['text_secondary']};
                font-size: 16px;
                border: none;
                border-radius: 14px;
            }}
            QPushButton:hover {{
                background-color: {self.colors['hover']};
                color: {self.colors['text_primary']};
            }}
            QPushButton:checked {{
                color: {self.colors['accent']};
                background-color: {self.colors['hover']};
            }}
        """)
        self._set_button_icon(self.repeat_btn, "repeat", 16)
        # self.repeat_btn.setCheckable(True)  # Убрано для нового режима повтора

        controls_layout.addWidget(self.shuffle_btn)
        controls_layout.addWidget(self.prev_btn)
        controls_layout.addWidget(self.play_btn)
        controls_layout.addWidget(self.next_btn)
        controls_layout.addWidget(self.repeat_btn)

        top_row.addWidget(controls_widget, 2)

        # Правая часть: громкость
        volume_widget = QWidget()
        volume_layout = QHBoxLayout(volume_widget)
        volume_layout.setContentsMargins(0, 0, 0, 0)
        volume_layout.setSpacing(8)

        self.volume_btn = QPushButton("")
        self.volume_btn.setFixedSize(24, 24)
        self.volume_btn.setToolTip("Громкость")
        self.volume_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {self.colors['text_secondary']};
                font-size: 14px;
                border: none;
            }}
            QPushButton:hover {{
                color: {self.colors['text_primary']};
            }}
        """)
        self._set_button_icon(self.volume_btn, "volume_high", 16)

        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setFixedWidth(100)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(80)
        self.volume_slider.setStyleSheet(f"""
            QSlider::groove:horizontal {{
                background-color: {self.colors['divider']};
                height: 4px;
                border-radius: 2px;
            }}
            QSlider::sub-page:horizontal {{
                background-color: {self.colors['text_secondary']};
                height: 4px;
                border-radius: 2px;
            }}
            QSlider::handle:horizontal {{
                background-color: {self.colors['text_primary']};
                width: 12px;
                height: 12px;
                margin: -4px 0;
                border-radius: 6px;
            }}
            QSlider::handle:horizontal:hover {{
                background-color: {self.colors['accent']};
            }}
        """)

        volume_layout.addWidget(self.volume_btn)
        volume_layout.addWidget(self.volume_slider)
        volume_layout.addStretch()

        top_row.addWidget(volume_widget, 1)

        layout.addLayout(top_row)

        # Нижняя строка: прогресс-бар
        bottom_row = QHBoxLayout()

        self.current_time = QLabel("0:00")
        self.current_time.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text_disabled']};
                font-size: 11px;
                font-family: monospace;
                min-width: 40px;
            }}
        """)

        self.progress_slider = QSlider(Qt.Horizontal)
        self.progress_slider.setRange(0, 1000)
        self.progress_slider.setValue(0)
        self.progress_slider.setStyleSheet(f"""
            QSlider::groove:horizontal {{
                background-color: {self.colors['divider']};
                height: 4px;
                border-radius: 2px;
            }}
            QSlider::sub-page:horizontal {{
                background-color: {self.colors['accent']};
                height: 4px;
                border-radius: 2px;
            }}
            QSlider::handle:horizontal {{
                background-color: {self.colors['text_primary']};
                width: 12px;
                height: 12px;
                margin: -4px 0;
                border-radius: 6px;
                border: none;
            }}
            QSlider::handle:horizontal:hover {{
                background-color: {self.colors['accent']};
                width: 14px;
                height: 14px;
                margin: -5px 0;
            }}
        """)

        self.total_time = QLabel("0:00")
        self.total_time.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text_disabled']};
                font-size: 11px;
                font-family: monospace;
                min-width: 40px;
            }}
        """)

        bottom_row.addWidget(self.current_time)
        bottom_row.addWidget(self.progress_slider, 1)
        bottom_row.addWidget(self.total_time)

        layout.addLayout(bottom_row)

        return player_bar

    def setup_shortcuts(self):
        """Настройка горячих клавиш"""
        # Управление воспроизведением
        QShortcut(
            QKeySequence("Space"),
            self).activated.connect(
            self.toggle_playback)
        QShortcut(
            QKeySequence("Ctrl+Space"),
            self).activated.connect(
            self.toggle_playback)
        QShortcut(
            QKeySequence("Media Play"),
            self).activated.connect(
            self.toggle_playback)
        QShortcut(
            QKeySequence("Media Pause"),
            self).activated.connect(
            self.toggle_playback)
        QShortcut(
            QKeySequence("Media Stop"),
            self).activated.connect(
            self.stop_playback)

        # Переход по трекам
        QShortcut(
            QKeySequence("Media Next"),
            self).activated.connect(
            self.player.next_track)
        QShortcut(
            QKeySequence("Ctrl+Right"),
            self).activated.connect(
            self.player.next_track)
        QShortcut(
            QKeySequence("Media Previous"),
            self).activated.connect(
            self.player.prev_track)
        QShortcut(
            QKeySequence("Ctrl+Left"),
            self).activated.connect(
            self.player.prev_track)

        # Управление громкостью
        QShortcut(
            QKeySequence("Ctrl+Up"),
            self).activated.connect(
            self.volume_up)
        QShortcut(
            QKeySequence("Ctrl+Down"),
            self).activated.connect(
            self.volume_down)
        QShortcut(
            QKeySequence("Ctrl+M"),
            self).activated.connect(
            self.toggle_mute)
        QShortcut(
            QKeySequence("Media Volume Up"),
            self).activated.connect(
            self.volume_up)
        QShortcut(
            QKeySequence("Media Volume Down"),
            self).activated.connect(
            self.volume_down)
        QShortcut(
            QKeySequence("Media Volume Mute"),
            self).activated.connect(
            self.toggle_mute)

        # Навигация
        QShortcut(
            QKeySequence("Ctrl+F"),
            self).activated.connect(
            self.focus_search)
        QShortcut(
            QKeySequence("Ctrl+L"),
            self).activated.connect(
            self.focus_library)
        QShortcut(
            QKeySequence("Ctrl+P"),
            self).activated.connect(
            self.create_playlist_dialog)
        QShortcut(
            QKeySequence("Ctrl+O"),
            self).activated.connect(
            self.add_music_folder)
        QShortcut(
            QKeySequence("Ctrl+N"),
            self).activated.connect(
            self.add_music_files)

        # Управление окном
        QShortcut(
            QKeySequence("F11"),
            self).activated.connect(
            self.toggle_fullscreen)
        QShortcut(
            QKeySequence("Alt+Enter"),
            self).activated.connect(
            self.toggle_fullscreen)
        QShortcut(QKeySequence("Ctrl+W"), self).activated.connect(self.close)
        QShortcut(QKeySequence("Ctrl+Q"), self).activated.connect(self.close)

        # Быстрые действия
        QShortcut(
            QKeySequence("Ctrl+S"),
            self).activated.connect(
            self.show_settings)
        QShortcut(QKeySequence("F1"), self).activated.connect(self.show_help)

    def connect_signals(self):
        """Connect UI signals"""
        print("DEBUG: Connecting signals...")
        
        # Navigation
        self.all_tracks_btn.clicked.connect(self.load_all_tracks)
        self.albums_btn.clicked.connect(lambda: self.show_screen("albums"))
        self.queue_btn.clicked.connect(lambda: self.show_screen("queue"))

        # Add music buttons
        self.add_music_btn.clicked.connect(self.add_music_dialog)
        self.add_folder_btn.clicked.connect(self.add_music_folder)
        self.add_files_btn.clicked.connect(self.add_music_files)

        # Playlists
        self.create_playlist_btn.clicked.connect(self.create_playlist_dialog)
        self.create_new_playlist_btn.clicked.connect(self.create_playlist_dialog)
        self.playlist_list.customContextMenuRequested.connect(self.show_playlist_context_menu)

        # Player controls
        self.play_btn.clicked.connect(self.toggle_playback)
        self.prev_btn.clicked.connect(self.on_prev_clicked)
        self.next_btn.clicked.connect(self.on_next_clicked)
        self.shuffle_btn.toggled.connect(self.toggle_shuffle)
        self.repeat_btn.clicked.connect(self.toggle_repeat)
        self.volume_slider.valueChanged.connect(self.set_volume)
        self.volume_btn.clicked.connect(self.toggle_mute)
        self.progress_slider.sliderMoved.connect(self.on_progress_slider_moved)
        self.progress_slider.sliderReleased.connect(self.seek_track)
        self.favorite_btn.toggled.connect(self.toggle_current_favorite)

        # Track actions
        self.play_all_btn.clicked.connect(self.play_all_tracks)
        self.shuffle_all_btn.clicked.connect(self.shuffle_all_tracks)
        self.clear_library_btn.clicked.connect(self.clear_library)
        self.play_queue_btn.clicked.connect(self.play_queue)
        self.clear_queue_btn.clicked.connect(self.clear_queue)
        self.save_queue_btn.clicked.connect(self.save_queue)

        # Albums
        self.albums_list.itemDoubleClicked.connect(self.open_album)

        # Search
        self.search_input.textChanged.connect(self.search_tracks)
        self.search_input.returnPressed.connect(self.perform_search)

        # Sidebar playlist click
        self.playlist_list.itemClicked.connect(self.on_playlist_clicked)
        
        self.settings_btn.clicked.connect(self.show_settings)

        # Tables
        self.tracks_table.customContextMenuRequested.connect(self.show_track_context_menu)
        self.tracks_table.cellDoubleClicked.connect(self.play_track_from_table)
        self.tracks_table.cellClicked.connect(self.on_track_cell_clicked)
        self.queue_table.customContextMenuRequested.connect(self.show_queue_context_menu)
        self.queue_table.cellDoubleClicked.connect(self.play_track_from_queue)
        self.queue_table.cellClicked.connect(self.on_queue_cell_clicked)
        
        print("OK: Signals connected")
    def on_library_loaded(self, tracks):
        """Обработка загрузки библиотеки"""
        if tracks:
            self.current_tracks = tracks
            self.update_tracks_table(tracks)
            self.update_playlists_list()
            self.update_albums_list()
            self.update_statistics()
            self.show_screen("tracks")
            self.tracks_status.setText(f"Библиотека загружена: {len(tracks)}")
            # ?????????? ??????????? ? ????????
            self.show_message(
                f"Загружено треков: {len(tracks)}",
                duration=3000)
        else:
            self.show_empty_library()
    def on_position_changed(self, position_ms):
        """Обработка изменения позиции трека"""
        print(f"DEBUG UI: on_position_changed получен: {position_ms}ms")
        
        # Не обновляем слайдер, если пользователь его перемещает
        if self.progress_slider.isSliderDown():
            print("DEBUG UI: Пользователь перемещает слайдер, пропускаем обновление")
            return
        
        self.current_position_ms = position_ms
        self._last_pos_update = time.monotonic()
        
        # Обновляем текстовое время
        seconds = position_ms // 1000
        minutes = seconds // 60
        seconds = seconds % 60
        self.current_time.setText(f"{minutes}:{seconds:02d}")
        
        # Обновляем слайдер прогресса
        if self.player.duration() > 0:
            progress = int((position_ms / self.player.duration()) * 1000)
            progress = max(0, min(progress, 1000))
            
            current_value = self.progress_slider.value()
            if abs(current_value - progress) > 1:  # Обновляем даже при небольших изменениях
                self.progress_slider.setValue(progress)
                print(f"DEBUG UI: Слайдер обновлен: {progress}/1000")
        else:
            print("DEBUG UI: Длительность трека неизвестна")

    def on_duration_changed(self, duration_ms):
        """Обработка изменения длительности трека"""
        seconds = duration_ms // 1000
        minutes = seconds // 60
        seconds = seconds % 60
        self.total_time.setText(f"{minutes}:{seconds:02d}")

    def on_state_changed(self, state):
        """Обработка изменения состояния плеера"""
        print(f"DEBUG UI: on_state_changed получен: {state}")
        
        if state == 'playing':
            self.play_btn.setIcon(svg_icon("pause", self.colors["sidebar"], 18))
            self.play_btn.setToolTip("Пауза")
            print("DEBUG: Play button set to pause")
        elif state == 'paused':
            self.play_btn.setIcon(svg_icon("play", self.colors["sidebar"], 18))
            self.play_btn.setToolTip("Воспроизведение")
            print("DEBUG: Play button set to play")
        elif state == 'stopped':
            self.play_btn.setIcon(svg_icon("play", self.colors["sidebar"], 18))
            self.play_btn.setToolTip("Воспроизведение")
            print("DEBUG: Play button set to play")
        else:
            print(f"DEBUG: Unknown state: {state}")

    def on_track_finished(self):
        """????????? ?????????? ?????"""
        # ???? ???? ??????? ? ?????? ????????? ?? ???????
        if getattr(self, "queue_tracks", None):
            if self.queue_tracks:
                next_track = self.queue_tracks.pop(0)
                self.update_queue_table()
                self.play_track(next_track)
                return

        mode = getattr(self.player, "repeat_mode", "none")
        if mode == "one":
            # ?????????? ???????? ????? ??? ????? ?????????
            if hasattr(self.player, "set_position"):
                self.player.set_position(0)
            self.player.play()
            return
        elif mode == "all":
            advanced = self.player.next_track(wrap=True)
            if not advanced:
                self.player.stop()
            return
        else:
            # repeat_mode == 'none' ? ?????? ?????????, ????? ???? ? ????? ?????????
            advanced = self.player.next_track(wrap=False)
            if not advanced:
                self.player.stop()
            return
    def on_track_changed(self, track):
        """Обработка изменения трека"""
        print(f"DEBUG: Track changed to: {track.get('title', 'Unknown')}")
        if track:
            title = self.normalize_text(track.get('title') or track.get('filename', "Неизвестный трек"))
            artist = self.normalize_text(track.get('artist', "Неизвестный исполнитель"))

            self.track_info_label.setText(title)
            self.artist_label.setText(artist)

            is_favorite = track.get('favorite', 0) == 1
            self.favorite_btn.setChecked(is_favorite)
            self.favorite_btn.setText("?" if is_favorite else "?")

            if self.show_covers:
                cover_path = track.get('cover_path')
                if cover_path and os.path.exists(cover_path):
                    try:
                        pixmap = QPixmap(cover_path)
                        if not pixmap.isNull():
                            self.track_cover_label.setPixmap(
                                pixmap.scaled(40, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                            )
                    except Exception:
                        self.track_cover_label.clear()
                else:
                    self.track_cover_label.clear()
            else:
                self.track_cover_label.clear()

            if getattr(self, "notifications_enabled", False):
                self.show_system_notification("Сейчас играет", f"{title} - {artist}")
    def update_current_time(self):
        """?????????? ???????, ???? ??? ???????? ???????"""
        if self.player.state() != 'playing':
            return
        now = time.monotonic()
        last = getattr(self, '_last_pos_update', 0.0)
        if now - last < 0.5:
            return
        if hasattr(self.player, 'engine') and hasattr(self.player.engine, 'get_position_ms'):
            position_ms = self.player.engine.get_position_ms()
            self.on_position_changed(position_ms)

    def show_screen(self, screen_name):
        """Показать экран пустой библиотеки"""
        # ?????????? ????????? ???? ??????
        self.all_tracks_btn.setChecked(screen_name == "tracks")
        self.albums_btn.setChecked(screen_name == "albums")
        self.queue_btn.setChecked(screen_name == "queue")

        if screen_name == "tracks":
            if self.current_playlist is None:
                self.tracks_status.setText("Нет треков")
                self.load_all_tracks()
            self.central_stacked.setCurrentWidget(self.all_tracks_screen)
        elif screen_name == "albums":
            self.central_stacked.setCurrentWidget(self.albums_screen)
        elif screen_name == "queue":
            self.central_stacked.setCurrentWidget(self.queue_screen)
            self.update_queue_table()
        elif screen_name == "empty":
            self.central_stacked.setCurrentWidget(self.empty_library_screen)

        self.animate_widget(self.central_stacked.currentWidget())
    def open_album(self, item):
        """Показать треки для альбома"""
        data = item.data(Qt.UserRole)
        if data:
            album_name, artist = data
            album_name = self.normalize_text(album_name)
            artist = self.normalize_text(artist)
            tracks = self.library.get_album_tracks(album_name, artist)
            self.current_tracks = tracks
            self.current_playlist = None
            self.update_tracks_table(tracks)
            self.show_screen("tracks")
            self.tracks_status.setText(
                f"Альбом: {album_name} - {artist} ({len(tracks)} треков)")
    def play_playlist(self, playlist_id):
        """Воспроизвести плейлист"""
        tracks = self.library.get_playlist_tracks(playlist_id)
        if tracks:
            self.player.set_playlist(tracks, 0)
            self.player.play()
            self.show_message(
                f"Воспроизведение плейлиста ({len(tracks)} треков)")

    def rename_playlist(self, item):
        """Переименовать плейлист"""
        from PySide6.QtWidgets import QInputDialog, QLineEdit

        playlist_id = item.data(Qt.UserRole)
        if not playlist_id:
            return

        # Получаем текущее имя плейлиста
        current_name = item.text().replace("📋 ", "")

        # Запрашиваем новое имя
        new_name, ok = QInputDialog.getText(
            self, "Переименовать плейлист",
            "Введите новое название:",
            QLineEdit.Normal, current_name
        )

        if ok and new_name and new_name != current_name:
            if self.library.rename_playlist(playlist_id, new_name):
                item.setText(f"📋 {new_name}")
                self.show_message(f"Плейлист переименован в '{new_name}'")
            else:
                self.show_message(
                    "Не удалось переименовать плейлист",
                    is_error=True)

    def delete_playlist(self, item):
        """Удалить плейлист"""
        from PySide6.QtWidgets import QMessageBox

        playlist_id = item.data(Qt.UserRole)
        if not playlist_id:
            return

        reply = QMessageBox.question(
            self,
            "Удаление плейлиста",
            "Вы уверены, что хотите удалить этот плейлист?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            if self.library.delete_playlist(playlist_id):
                # Удаляем элемент из списка
                self.playlist_list.takeItem(self.playlist_list.row(item))
                self.show_message("Плейлист удален")
            else:
                self.show_message("Ошибка удаления плейлиста", is_error=True)

    def perform_search(self):
        """Выполнить поиск"""
        query = self.search_input.text().strip()
        if query:
            results = self.library.search_tracks(query)
            self.current_tracks = results
            self.current_playlist = None
            self.update_tracks_table(results)
            self.show_screen("tracks")
            self.tracks_status.setText(
                f"Результаты поиска: '{query}' ({
                    len(results)} треков)")
        else:
            # Если запрос пустой, показываем все треки
            self.load_all_tracks()

    def remove_from_queue(self, row):
        """Удалить трек из очереди по индексу"""
        if 0 <= row < len(self.queue_tracks):
            removed_track = self.queue_tracks.pop(row)
            self.update_queue_table()
            self.show_message(
                f"Трек '{removed_track.get('title')}' удален из очереди")

    def search_tracks(self, query):
        """Поиск треков по мере ввода"""
        if not hasattr(self, 'search_timer'):
            # Создаем таймер для отложенного поиска
            from PySide6.QtCore import QTimer
            self.search_timer = QTimer()
            self.search_timer.setSingleShot(True)
            self.search_timer.timeout.connect(self.perform_search)

        # Перезапускаем таймер при каждом изменении текста
        self.search_timer.stop()
        self.search_timer.start(500)  # 500 мс задержка

    def load_all_tracks(self):
        """Показать все треки"""
        self.current_playlist = None
        tracks = self.library.get_all_tracks()
        self.current_tracks = tracks
        self.update_tracks_table(tracks)
        self.tracks_status.setText(f"Найдено: {len(tracks)}")
        self.central_stacked.setCurrentWidget(self.all_tracks_screen)
        self.all_tracks_btn.setChecked(True)
        self.albums_btn.setChecked(False)
        self.queue_btn.setChecked(False)
    def show_empty_library(self):
        """Показать экран пустой библиотеки"""
        self.show_screen("empty")

    def update_tracks_table(self, tracks):
        """Обновление таблицы треков"""
        self.tracks_table.setRowCount(len(tracks))

        for row, track in enumerate(tracks):
            # Номер
            number_item = QTableWidgetItem(str(row + 1))
            number_item.setTextAlignment(Qt.AlignCenter)

            # Название
            title = track.get('title') or track.get(
                'filename', 'Неизвестный трек')
            title_item = QTableWidgetItem(title)

            # Исполнитель
            artist = track.get('artist', 'Неизвестный исполнитель')
            artist_item = QTableWidgetItem(artist)

            # Альбом
            album = track.get('album', 'Неизвестный альбом')
            album_item = QTableWidgetItem(album)

            # Длительность
            duration = track.get('duration_ms', 0)
            minutes = duration // 60000
            seconds = (duration % 60000) // 1000
            duration_item = QTableWidgetItem(f"{minutes}:{seconds:02d}")
            duration_item.setTextAlignment(Qt.AlignCenter)

            # Дата добавления
            added_at = track.get('added_at', 0)
            if added_at:
                date_str = datetime.fromtimestamp(
                    added_at).strftime("%d.%m.%Y")
            else:
                date_str = "Неизвестно"
            added_item = QTableWidgetItem(date_str)
            added_item.setTextAlignment(Qt.AlignCenter)

            # Избранное
            favorite = track.get('favorite', 0)
            favorite_item = QTableWidgetItem("❤" if favorite else "")
            favorite_item.setTextAlignment(Qt.AlignCenter)

            self.tracks_table.setItem(row, 0, number_item)
            self.tracks_table.setItem(row, 1, title_item)
            self.tracks_table.setItem(row, 2, artist_item)
            self.tracks_table.setItem(row, 3, album_item)
            self.tracks_table.setItem(row, 4, duration_item)
            self.tracks_table.setItem(row, 5, added_item)
            self.tracks_table.setItem(row, 6, favorite_item)

            # Сохраняем данные трека в UserRole
            for col in range(7):
                item = self.tracks_table.item(row, col)
                if item:
                    item.setData(Qt.UserRole, track)

    def update_queue_table(self):
        """Обновление таблицы очереди"""
        self.queue_table.setRowCount(len(self.queue_tracks))

        for row, track in enumerate(self.queue_tracks):
            # Номер
            number_item = QTableWidgetItem(str(row + 1))
            number_item.setTextAlignment(Qt.AlignCenter)

            # Название
            title = track.get('title') or track.get(
                'filename', 'Неизвестный трек')
            title_item = QTableWidgetItem(title)

            # Исполнитель
            artist = track.get('artist', 'Неизвестный исполнитель')
            artist_item = QTableWidgetItem(artist)

            # Длительность
            duration = track.get('duration_ms', 0)
            minutes = duration // 60000
            seconds = (duration % 60000) // 1000
            duration_item = QTableWidgetItem(f"{minutes}:{seconds:02d}")
            duration_item.setTextAlignment(Qt.AlignCenter)

            # Кнопка удаления
            delete_item = QTableWidgetItem("🗑")
            delete_item.setTextAlignment(Qt.AlignCenter)

            self.queue_table.setItem(row, 0, number_item)
            self.queue_table.setItem(row, 1, title_item)
            self.queue_table.setItem(row, 2, artist_item)
            self.queue_table.setItem(row, 3, duration_item)
            self.queue_table.setItem(row, 4, delete_item)

            # Сохраняем данные трека в UserRole
            for col in range(5):
                item = self.queue_table.item(row, col)
                if item:
                    item.setData(Qt.UserRole, track)

        self.queue_status.setText(
            f"Треков в очереди: {len(self.queue_tracks)}")

    def update_playlists_list(self):
        """Обновление списка плейлистов"""
        self.playlist_list.clear()
        playlists = self.library.get_playlists()
        for playlist in playlists:
            item = QListWidgetItem(f"{playlist['name']}")
            self._set_list_item_icon(item, "queue", 16)
            item.setData(Qt.UserRole, playlist['id'])
            self.playlist_list.addItem(item)

    def update_playlists_grid(self):
        """Обновление сетки плейлистов"""
        # Очищаем старые виджеты
        while self.playlists_grid.count():
            child = self.playlists_grid.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        playlists = self.library.get_playlists()

        # Добавляем карточки плейлистов
        row, col = 0, 0
        max_cols = 4

        for playlist in playlists:
            # Карточка плейлиста
            card = QWidget()
            card.setFixedSize(180, 180)
            card.setStyleSheet(f"""
                QWidget {{
                    background-color: {self.colors['card']};
                    border-radius: 8px;
                }}
            """)
            card.setCursor(Qt.PointingHandCursor)

            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(15, 15, 15, 15)
            card_layout.setSpacing(10)

            # Иконка плейлиста
            icon_label = QLabel("")
            icon_label.setStyleSheet("font-size: 48px;")
            icon_label.setAlignment(Qt.AlignCenter)
            self._set_label_icon(icon_label, "queue", 48)

            # Название плейлиста
            name_label = QLabel(playlist['name'])
            name_label.setStyleSheet(f"""
                QLabel {{
                    color: {self.colors['text_primary']};
                    font-weight: bold;
                    font-size: 14px;
                }}
            """)
            name_label.setWordWrap(True)
            name_label.setAlignment(Qt.AlignCenter)

            # Описание плейлиста
            description = playlist.get('description', '')
            if description:
                desc_label = QLabel(
                    description[:50] + "..." if len(description) > 50 else description)
                desc_label.setStyleSheet(f"""
                    QLabel {{
                        color: {self.colors['text_secondary']};
                        font-size: 11px;
                    }}
                """)
                desc_label.setWordWrap(True)
                desc_label.setAlignment(Qt.AlignCenter)
                card_layout.addWidget(desc_label)

            card_layout.addWidget(icon_label)
            card_layout.addWidget(name_label)
            card_layout.addStretch()

            # Сохраняем данные плейлиста
            card.playlist_id = playlist['id']
            card.playlist_name = playlist['name']

            # Подключаем клик
            card.mousePressEvent = lambda event, p_id=playlist['id']: self.open_playlist_by_id(
                p_id)

            self.playlists_grid.addWidget(card, row, col)

            col += 1
            if col >= max_cols:
                col = 0
                row += 1

        # Если плейлистов нет, показываем сообщение
        if not playlists:
            no_playlists_label = QLabel("Плейлисты не созданы")
            no_playlists_label.setStyleSheet(f"""
                QLabel {{
                    color: {self.colors['text_disabled']};
                    font-size: 16px;
                    font-weight: bold;
                }}
            """)
            no_playlists_label.setAlignment(Qt.AlignCenter)
            self.playlists_grid.addWidget(
                no_playlists_label, 0, 0, 1, max_cols)

    def update_albums_list(self):
        """Обновление списка альбомов"""
        self.albums_list.clear()
        albums = self.library.get_albums()
        for album in albums:
            name = album.get('album', 'Неизвестный альбом')
            artist = album.get('artist', 'Неизвестный исполнитель')
            track_count = album.get('track_count', 0)
            item = QListWidgetItem(f"{name} - {artist} ({track_count})")
            item.setData(Qt.UserRole, (name, artist))
            self.albums_list.addItem(item)

    def update_statistics(self):
        """Обновление статистики"""
        stats = self.library.get_statistics()
        self.stats_label.setText(
            f"Треков: {stats['total_tracks']} | Исполнителей: {
                stats['unique_artists']} | Альбомов: {
                stats['unique_albums']}")

    def show_track_context_menu(self, pos):
        """Показать контекстное меню для трека"""
        row = self.tracks_table.rowAt(pos.y())
        if row >= 0:
            item = self.tracks_table.item(row, 0)
            if item:
                track = item.data(Qt.UserRole)
                if track:
                    menu = QMenu(self)

                    play_action = QAction("▶ Воспроизвести", self)
                    play_action.triggered.connect(
                        lambda: self.play_track(track))

                    play_next_action = QAction(
                        "⏭ Воспроизвести следующим", self)
                    play_next_action.triggered.connect(
                        lambda: self.play_track_next(track))

                    add_to_queue_action = QAction("➕ Добавить в очередь", self)
                    add_to_queue_action.triggered.connect(
                        lambda: self.add_to_queue(track))

                    add_to_playlist_action = QAction(
                        "📋 Добавить в плейлист...", self)
                    add_to_playlist_action.triggered.connect(
                        lambda: self.add_track_to_playlist_dialog(track))

                    show_info_action = QAction("ℹ Информация о треке", self)
                    show_info_action.triggered.connect(
                        lambda: self.show_track_info(track))

                    edit_info_action = QAction(
                        "✏ Редактировать информацию", self)
                    edit_info_action.triggered.connect(
                        lambda: self.edit_track_info(track))

                    toggle_favorite_action = QAction(
                        "❤ Добавить в избранное", self)
                    toggle_favorite_action.setCheckable(True)
                    toggle_favorite_action.setChecked(
                        track.get('favorite', False))
                    toggle_favorite_action.triggered.connect(
                        lambda checked, t=track: self.toggle_track_favorite(t))

                    remove_action = QAction("🗑 Удалить из библиотеки", self)
                    remove_action.triggered.connect(
                        lambda: self.remove_track(track))

                    menu.addAction(play_action)
                    menu.addAction(play_next_action)
                    menu.addSeparator()
                    menu.addAction(add_to_queue_action)
                    menu.addAction(add_to_playlist_action)
                    menu.addSeparator()
                    menu.addAction(show_info_action)
                    menu.addAction(edit_info_action)
                    menu.addSeparator()
                    menu.addAction(toggle_favorite_action)
                    menu.addSeparator()
                    menu.addAction(remove_action)

                    menu.exec(self.tracks_table.viewport().mapToGlobal(pos))

    def show_queue_context_menu(self, pos):
        """Показать контекстное меню для очереди"""
        row = self.queue_table.rowAt(pos.y())
        if row >= 0:
            menu = QMenu(self)

            play_action = QAction("▶ Воспроизвести", self)
            play_action.triggered.connect(
                lambda: self.play_track_from_queue(row, 0))

            remove_action = QAction("🗑 Удалить из очереди", self)
            remove_action.triggered.connect(
                lambda: self.remove_from_queue(row))

            clear_all_action = QAction("🗑 Очистить очередь", self)
            clear_all_action.triggered.connect(self.clear_queue)

            menu.addAction(play_action)
            menu.addSeparator()
            menu.addAction(remove_action)
            menu.addSeparator()
            menu.addAction(clear_all_action)

            menu.exec(self.queue_table.viewport().mapToGlobal(pos))

    def show_playlist_context_menu(self, pos):
        """Показать контекстное меню для плейлиста"""
        item = self.playlist_list.itemAt(pos)
        if item:
            playlist_id = item.data(Qt.UserRole)
            playlist_name = item.text().replace("📋 ", "")

            menu = QMenu(self)

            open_action = QAction("📂 Открыть", self)
            open_action.triggered.connect(
                lambda: self.open_playlist_by_id(playlist_id))

            play_action = QAction("▶ Воспроизвести", self)
            play_action.triggered.connect(
                lambda: self.play_playlist(playlist_id))

            rename_action = QAction("✏ Переименовать", self)
            rename_action.triggered.connect(lambda: self.rename_playlist(item))

            delete_action = QAction("🗑 Удалить", self)
            delete_action.triggered.connect(lambda: self.delete_playlist(item))

            menu.addAction(open_action)
            menu.addAction(play_action)
            menu.addSeparator()
            menu.addAction(rename_action)
            menu.addSeparator()
            menu.addAction(delete_action)

            menu.exec(self.playlist_list.mapToGlobal(pos))

    def on_track_cell_clicked(self, row, column):
        """Обработка клика по ячейке трека"""
        if column == 6:  # Колонка избранного
            item = self.tracks_table.item(row, 0)
            if item:
                track = item.data(Qt.UserRole)
                if track:
                    self.toggle_track_favorite(track)
                    # Обновляем отображение
                    favorite_item = self.tracks_table.item(row, 6)
                    favorite_item.setText(
                        "❤" if track.get(
                            'favorite', False) else "")

    def on_queue_cell_clicked(self, row, column):
        """Обработка клика по ячейке очереди"""
        if column == 4:  # Колонка удаления
            self.remove_from_queue(row)

    def play_track(self, track):
        """Воспроизвести трек"""
        print(f"DEBUG UI: play_track called, track={track.get('title', 'Unknown')}")
        
        # Устанавливаем текущие треки как плейлист, если они есть
        if hasattr(self, 'current_tracks') and self.current_tracks:
            # Находим индекс трека в current_tracks
            found_index = -1
            for i, t in enumerate(self.current_tracks):
                if t.get('id') == track.get('id') or t.get('path') == track.get('path'):
                    found_index = i
                    break
            
            if found_index >= 0:
                print(f"DEBUG UI: Setting playlist from current_tracks, index={found_index}")
                self.player.set_playlist(self.current_tracks, found_index)
            else:
                print(f"DEBUG UI: Track not found in current_tracks, playing single track")
                self.player.set_playlist([track], 0)
        else:
            print(f"DEBUG UI: No current_tracks, playing single track")
            self.player.set_playlist([track], 0)
        
        self.player.play()

    def play_track_next(self, track):
        """Воспроизвести трек следующим"""
        # Добавляем трек в начало очереди
        self.queue_tracks.insert(0, track)
        self.update_queue_table()
        self.show_message(
            f"Трек '{track.get('title')}' будет воспроизведен следующим")

    def play_track_from_table(self, row, column):
        """Воспроизвести трек при двойном клике в таблице"""
        print(f"DEBUG UI: play_track_from_table called, row={row}, column={column}")
        
        if column != 6:  # Не реагируем на клик по избранному
            item = self.tracks_table.item(row, 0)
            if item:
                track = item.data(Qt.UserRole)
                if track:
                    print(f"DEBUG UI: Playing track from table: {track.get('title', 'Unknown')}")
                    self.play_track(track)
                else:
                    print(f"DEBUG UI: No track data in item")
            else:
                print(f"DEBUG UI: No item at row {row}, column 0")
        else:
            print(f"DEBUG UI: Clicked on favorite column, ignoring")

    def play_track_from_queue(self, row, column):
        """Воспроизвести трек из очереди"""
        if column != 4:  # Не реагируем на клик по удалению
            if 0 <= row < len(self.queue_tracks):
                track = self.queue_tracks[row]
                self.play_track(track)

    def add_to_queue(self, track):
        """Добавить трек в очередь"""
        self.queue_tracks.append(track)
        self.update_queue_table()
        self.show_message(f"Трек '{track.get('title')}' добавлен в очередь")

    def toggle_track_favorite(self, track):
        """Добавить/удалить трек из избранного"""
        if 'id' in track:
            self.library.toggle_favorite(track['id'])
            track['favorite'] = not track.get('favorite', False)
            self.show_message(
                f"Трек {'добавлен в' if track['favorite'] else 'удален из'} избранного")

    def toggle_current_favorite(self, checked):
        """Добавить/удалить текущий трек из избранного"""
        if hasattr(self.player, 'current_track'):
            track = self.player.current_track()
            if track and 'id' in track:
                self.library.toggle_favorite(track['id'])
            if checked:
                self.favorite_btn.setIcon(svg_icon("heart", self.colors["accent"], 16))
            else:
                self.favorite_btn.setIcon(svg_icon("heart_outline", self.colors["text_secondary"], 16))
                self.show_message(
                    f"Трек {'добавлен в' if checked else 'удален из'} избранного")

    def show_track_info(self, track):
        """Показать информацию о треке"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Информация о треке")
        dialog.setFixedSize(400, 350)
        dialog.setStyleSheet(f"""
            QDialog {{
                background-color: {self.colors['background']};
            }}
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        # Заголовок
        title_label = QLabel(track.get('title', 'Неизвестный трек'))
        title_label.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text_primary']};
                font-size: 18px;
                font-weight: bold;
            }}
        """)
        title_label.setWordWrap(True)
        layout.addWidget(title_label)

        # Информация
        duration_sec = track.get('duration_ms', 0) // 1000
        minutes = duration_sec // 60
        seconds = duration_sec % 60

        info_text = f"""
        <b>Исполнитель:</b> {track.get('artist', 'Неизвестно')}<br>
        <b>Альбом:</b> {track.get('album', 'Неизвестно')}<br>
        <b>Длительность:</b> {minutes}:{seconds:02d}<br>
        <b>Файл:</b> {os.path.basename(track.get('path', ''))}<br>
        <b>Путь:</b> {track.get('path', '')}<br>
        <b>Размер:</b> {self.get_file_size(track.get('path', ''))}<br>
        <b>Добавлен:</b> {datetime.fromtimestamp(track.get('added_at', 0)).strftime('%d.%m.%Y %H:%M') if track.get('added_at') else 'Неизвестно'}<br>
        <b>Прослушиваний:</b> {track.get('play_count', 0)}
        """

        info_label = QLabel(info_text)
        info_label.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text_secondary']};
                font-size: 13px;
                line-height: 1.5;
            }}
        """)
        info_label.setWordWrap(True)
        info_label.setTextFormat(Qt.RichText)
        layout.addWidget(info_label)

        layout.addStretch()

        # Кнопка закрытия
        close_btn = QPushButton("Закрыть")
        close_btn.setFixedHeight(36)
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['accent']};
                color: {self.colors['sidebar']};
                border-radius: 4px;
                font-size: 14px;
                font-weight: bold;
            }}
        """)
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn)

        dialog.exec()

    def edit_track_info(self, track):
        """Редактировать информацию о треке"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Редактировать информацию о треке")
        dialog.setFixedSize(400, 300)
        dialog.setStyleSheet(f"""
            QDialog {{
                background-color: {self.colors['background']};
            }}
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        # Поля для редактирования
        title_label = QLabel("Название:")
        title_label.setStyleSheet(f"color: {self.colors['text_primary']};")
        layout.addWidget(title_label)

        title_input = QLineEdit(track.get('title', ''))
        title_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {self.colors['card']};
                color: {self.colors['text_primary']};
                border: 1px solid {self.colors['divider']};
                border-radius: 4px;
                padding: 8px;
            }}
        """)
        layout.addWidget(title_input)

        artist_label = QLabel("Исполнитель:")
        artist_label.setStyleSheet(f"color: {self.colors['text_primary']};")
        layout.addWidget(artist_label)

        artist_input = QLineEdit(track.get('artist', ''))
        artist_input.setStyleSheet(title_input.styleSheet())
        layout.addWidget(artist_input)

        album_label = QLabel("Альбом:")
        album_label.setStyleSheet(f"color: {self.colors['text_primary']};")
        layout.addWidget(album_label)

        album_input = QLineEdit(track.get('album', ''))
        album_input.setStyleSheet(title_input.styleSheet())
        layout.addWidget(album_input)

        layout.addStretch()

        # Кнопки
        button_layout = QHBoxLayout()

        cancel_btn = QPushButton("Отмена")
        cancel_btn.setFixedHeight(36)
        cancel_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['card']};
                color: {self.colors['text_primary']};
                border: 1px solid {self.colors['divider']};
                border-radius: 4px;
                font-size: 14px;
            }}
        """)

        save_btn = QPushButton("Сохранить")
        save_btn.setFixedHeight(36)
        save_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['accent']};
                color: {self.colors['sidebar']};
                border-radius: 4px;
                font-size: 14px;
                font-weight: bold;
            }}
        """)

        button_layout.addWidget(cancel_btn)
        button_layout.addWidget(save_btn)
        layout.addLayout(button_layout)

        cancel_btn.clicked.connect(dialog.reject)

        def save_changes():
            new_title = title_input.text().strip()
            new_artist = artist_input.text().strip()
            new_album = album_input.text().strip()

            if self.library.update_track_info(
                    track['id'], new_title, new_artist, new_album):
                # Обновляем интерфейс
                tracks = self.library.get_all_tracks()
                self.current_tracks = tracks
                self.update_tracks_table(tracks)
                dialog.accept()
                self.show_message("Информация о треке обновлена")
            else:
                self.show_message(
                    "Ошибка обновления информации",
                    is_error=True)

        save_btn.clicked.connect(save_changes)

        dialog.exec()

    def remove_track(self, track):
        """Удалить трек из библиотеки"""
        reply = QMessageBox.question(
            self,
            "Удаление трека",
            f"Вы уверены, что хотите удалить трек '{track.get('title')}' из библиотеки?\n\nФайл на диске не будет удален.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            try:
                self.library.remove_track(track['id'])
                # Удаляем из очереди если есть
                self.queue_tracks = [
                    t for t in self.queue_tracks if t['id'] != track['id']]
                # Обновляем интерфейс
                tracks = self.library.get_all_tracks()
                self.current_tracks = tracks
                self.update_tracks_table(tracks)
                self.update_queue_table()
                self.update_statistics()
                self.show_message("Трек удален из библиотеки")
            except Exception as e:
                self.show_message(
                    f"Ошибка удаления трека: {str(e)}", is_error=True)

    def clear_library(self):
        """Очистить библиотеку"""
        reply = QMessageBox.warning(
            self,
            "Очистка библиотеки",
            "Вы уверены, что хотите удалить все треки?\n\nЭто действие нельзя отменить.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            try:
                self.library.clear_library()
                self.current_tracks = []
                self.queue_tracks = []
                self.update_tracks_table([])
                self.update_queue_table()
                self.update_statistics()
                self.show_empty_library()
                self.show_message("Библиотека очищена")
            except Exception as e:
                self.show_message(
                    f"Ошибка очистки библиотеки: {str(e)}", is_error=True)
    def on_next_clicked(self):
        """Обработка клика на кнопку следующего трека"""
        print("DEBUG: Кнопка 'Следующий' нажата")
        self.player.next_track()

    def on_prev_clicked(self):
        """Обработка клика на кнопку предыдущего трека"""
        print("DEBUG: Кнопка 'Предыдущий' нажата")
        self.player.prev_track()
    def toggle_playback(self):
        """Переключение воспроизведения/паузы"""
        if self.player.state() == 'playing':
            self.player.pause()
        else:
            self.player.play()
    def stop_playback(self):
        """Остановить воспроизведение"""
        self.player.stop()

    def toggle_shuffle(self, checked):
        """Переключение перемешивания"""
        self.player.toggle_shuffle()
        self._set_button_icon(self.shuffle_btn, "shuffle", 16, active=checked)
    def toggle_repeat(self):
        """Переключение режима повтора"""
        mode = self.player.set_repeat_mode()
        if mode == "none":
            self.repeat_btn.setToolTip("Повтор: выкл")
            self.repeat_btn.setIcon(svg_icon("repeat", self.colors["text_secondary"], 16))
        elif mode == "all":
            self.repeat_btn.setToolTip("Повтор: все")
            self.repeat_btn.setIcon(svg_icon("repeat", self.colors["accent"], 16))
        else:
            self.repeat_btn.setToolTip("Повтор: один")
            self.repeat_btn.setIcon(svg_icon("repeat_one", self.colors["accent"], 16))
        mode_label = "выкл" if mode == "none" else "все" if mode == "all" else "один"
        self.show_message(f"Режим повтора: {mode_label}")

    def set_volume(self, value):
        """Установка громкости"""
        volume = value / 100.0
        self.player.set_volume(volume)

        # ????????? ?????? ?????????
        if value == 0:
            self.volume_btn.setIcon(svg_icon("volume_mute", self.colors["text_secondary"], 16))
        elif value < 33:
            self.volume_btn.setIcon(svg_icon("volume_low", self.colors["text_secondary"], 16))
        elif value < 66:
            self.volume_btn.setIcon(svg_icon("volume_medium", self.colors["text_secondary"], 16))
        else:
            self.volume_btn.setIcon(svg_icon("volume_high", self.colors["text_secondary"], 16))

    def on_progress_slider_moved(self, value):
        """Обработка перемещения слайдера прогресса"""
        print(f"DEBUG UI: on_progress_slider_moved: {value}")
        
        if self.player.duration() > 0:
            position = int((value / 1000) * self.player.duration())
            seconds = position // 1000
            minutes = seconds // 60
            seconds = seconds % 60
            self.current_time.setText(f"{minutes}:{seconds:02d}")
            print(f"DEBUG UI: Время обновлено: {minutes}:{seconds:02d}")
        else:
            print("DEBUG UI: Длительность неизвестна")

    def seek_track(self):
        """Перемотка трека"""
        value = self.progress_slider.value()
        print(f"DEBUG UI: seek_track вызван, значение слайдера: {value}")
        
        if self.player.duration() > 0:
            position = int((value / 1000) * self.player.duration())
            print(f"DEBUG UI: Перемотка на позицию: {position}ms")
            self.player.set_position(position)
        else:
            print("⚠️ Длительность трека неизвестна, перемотка невозможна")

    def volume_up(self):
        """Увеличить громкость"""
        value = min(self.volume_slider.value() + 10, 100)
        self.volume_slider.setValue(value)

    def volume_down(self):
        """Уменьшить громкость"""
        value = max(self.volume_slider.value() - 10, 0)
        self.volume_slider.setValue(value)

    def toggle_mute(self):
        """Включить/выключить звук"""
        if self.volume_slider.value() > 0:
            self.last_volume = self.volume_slider.value()
            self.volume_slider.setValue(0)
        else:
            self.volume_slider.setValue(
                self.last_volume if hasattr(
                    self, 'last_volume') else 80)

    def add_music_dialog(self):
        """Диалог добавления музыки"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Добавить музыку")
        dialog.setFixedSize(400, 250)
        dialog.setStyleSheet(f"""
            QDialog {{
                background-color: {self.colors['background']};
            }}
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(20)

        label = QLabel("Выберите способ добавления музыки:")
        label.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text_primary']};
                font-size: 14px;
                font-weight: bold;
            }}
        """)
        layout.addWidget(label)

        folder_btn = QPushButton("📁 Добавить папку")
        folder_btn.setFixedHeight(45)
        folder_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['card']};
                color: {self.colors['text_primary']};
                border-radius: 8px;
                font-size: 14px;
                font-weight: bold;
                border: 1px solid {self.colors['divider']};
            }}
            QPushButton:hover {{
                background-color: {self.colors['hover']};
                border: 1px solid {self.colors['accent']};
            }}
        """)

        files_btn = QPushButton("📄 Добавить файлы")
        files_btn.setFixedHeight(45)
        files_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['accent']};
                color: {self.colors['sidebar']};
                border-radius: 8px;
                font-size: 14px;
                font-weight: bold;
                border: none;
            }}
            QPushButton:hover {{
                background-color: #1ED760;
            }}
        """)

        layout.addWidget(folder_btn)
        layout.addWidget(files_btn)
        layout.addStretch()

        folder_btn.clicked.connect(
            lambda: (
                self.add_music_folder(),
                dialog.accept()))
        files_btn.clicked.connect(
            lambda: (
                self.add_music_files(),
                dialog.accept()))

        dialog.exec()

    def add_music_folder(self):
        """Добавить папку с музыкой"""
        folder = QFileDialog.getExistingDirectory(
            self, "Выберите папку с музыкой")
        if folder:
            self.scan_and_add_folder(folder)

    def add_music_files(self):
        """Добавить файлы с музыкой"""
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Выберите аудиофайлы",
            "",
            "Аудио файлы (*.mp3 *.flac *.wav *.ogg *.m4a *.aac *.wma *.opus *.alac *.aiff);;Все файлы (*.*)"
        )
        if files:
            self.scan_and_add_files(files)

    def scan_and_add_folder(self, folder):
        """Сканировать и добавить папку"""
        audio_extensions = {
            '.mp3',
            '.flac',
            '.wav',
            '.ogg',
            '.m4a',
            '.aac',
            '.wma',
            '.opus',
            '.alac',
            '.aiff'}
        audio_files = []

        progress = QProgressDialog(
            "Сканирование папки...", "Отмена", 0, 100, self)
        progress.setWindowTitle("Добавление музыки")
        progress.setWindowModality(Qt.WindowModal)
        progress.setAutoClose(True)
        progress.show()

        start_time = time.time()

        # Счетчик для отслеживания прогресса
        total_files = 0
        scanned_files = 0

        # Сначала подсчитываем общее количество файлов
        for root, dirs, files in os.walk(folder):
            total_files += len([f for f in files if os.path.splitext(f)
                               [1].lower() in audio_extensions])

        progress.setMaximum(total_files)

        # Теперь собираем файлы
        for root, dirs, files in os.walk(folder):
            for file in files:
                if os.path.splitext(file)[1].lower() in audio_extensions:
                    audio_files.append(os.path.join(root, file))
                    scanned_files += 1
                    progress.setValue(scanned_files)
                    QApplication.processEvents()
                    if progress.wasCanceled():
                        progress.close()
                        return

        progress.close()

        if audio_files:
            added = self.library.scan_and_add(audio_files)

            # Обновляем интерфейс
            tracks = self.library.get_all_tracks()
            self.current_tracks = tracks
            self.update_tracks_table(tracks)
            self.update_albums_list()
            self.update_statistics()
            self.show_screen("tracks")

            elapsed = time.time() - start_time
            self.show_message(
                f"Добавлено {added} треков за {
                    elapsed:.1f} секунд")
        else:
            self.show_message(
                "В выбранной папке нет аудиофайлов",
                is_error=True)

    def scan_and_add_files(self, files):
        """Сканировать и добавить файлы"""
        progress = QProgressDialog(
            "Добавление файлов...", "Отмена", 0, len(files), self)
        progress.setWindowTitle("Добавление музыки")
        progress.setWindowModality(Qt.WindowModal)
        progress.setAutoClose(True)
        progress.show()

        added = 0
        for i, file in enumerate(files):
            if self.library.add_track(file):
                added += 1
            progress.setValue(i + 1)
            QApplication.processEvents()
            if progress.wasCanceled():
                break

        progress.close()

        # Обновляем интерфейс
        tracks = self.library.get_all_tracks()
        self.current_tracks = tracks
        self.update_tracks_table(tracks)
        self.update_albums_list()
        self.update_statistics()
        self.show_screen("tracks")

        self.show_message(f"Добавлено {added} треков")

    def create_playlist_dialog(self):
        """Диалог создания плейлиста"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Создать плейлист")
        dialog.setFixedSize(350, 220)
        dialog.setStyleSheet(f"""
            QDialog {{
                background-color: {self.colors['background']};
            }}
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(20)

        name_input = QLineEdit()
        name_input.setPlaceholderText("Название плейлиста")
        name_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {self.colors['card']};
                color: {self.colors['text_primary']};
                border: 1px solid {self.colors['divider']};
                border-radius: 8px;
                padding: 12px;
                font-size: 14px;
            }}
            QLineEdit:focus {{
                border: 1px solid {self.colors['accent']};
            }}
        """)
        layout.addWidget(name_input)

        desc_input = QLineEdit()
        desc_input.setPlaceholderText("Описание (необязательно)")
        desc_input.setStyleSheet(name_input.styleSheet())
        layout.addWidget(desc_input)

        button_layout = QHBoxLayout()

        cancel_btn = QPushButton("Отмена")
        cancel_btn.setFixedHeight(36)
        cancel_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {self.colors['text_secondary']};
                border: 1px solid {self.colors['divider']};
                border-radius: 6px;
                font-size: 13px;
            }}
            QPushButton:hover {{
                background-color: {self.colors['hover']};
                color: {self.colors['text_primary']};
            }}
        """)

        create_btn = QPushButton("Создать")
        create_btn.setFixedHeight(36)
        create_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['accent']};
                color: {self.colors['sidebar']};
                border-radius: 6px;
                font-size: 13px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: #1ED760;
            }}
        """)

        button_layout.addWidget(cancel_btn)
        button_layout.addWidget(create_btn)
        layout.addLayout(button_layout)

        cancel_btn.clicked.connect(dialog.reject)

        def create_playlist():
            name = name_input.text().strip()
            if not name:
                self.show_message("Введите название плейлиста", is_error=True)
                return

            description = desc_input.text().strip()

            if self.library.create_playlist(name, description):
                self.update_playlists_list()
                dialog.accept()
                self.show_message(f"Плейлист '{name}' создан")
            else:
                self.show_message(
                    "Плейлист с таким именем уже существует",
                    is_error=True)

        create_btn.clicked.connect(create_playlist)
        name_input.returnPressed.connect(create_playlist)

        dialog.exec()

    def add_track_to_playlist_dialog(self, track):
        """Диалог добавления трека в плейлист"""
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Добавить '{track.get('title')}' в плейлист")
        dialog.setFixedSize(350, 400)
        dialog.setStyleSheet(f"""
            QDialog {{
                background-color: {self.colors['background']};
            }}
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        playlists_label = QLabel("Выберите плейлист:")
        playlists_label.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text_primary']};
                font-size: 14px;
                font-weight: bold;
            }}
        """)
        layout.addWidget(playlists_label)

        playlist_list = QListWidget()
        playlists = self.library.get_playlists()

        for playlist in playlists:
            item = QListWidgetItem(f"{playlist['name']}")
            self._set_list_item_icon(item, "queue", 16)
            item.setData(Qt.UserRole, playlist['id'])
            playlist_list.addItem(item)

        playlist_list.setStyleSheet(f"""
            QListWidget {{
                background-color: {self.colors['card']};
                color: {self.colors['text_primary']};
                border: 1px solid {self.colors['divider']};
                border-radius: 8px;
                font-size: 13px;
            }}
            QListWidget::item {{
                padding: 10px;
                border-bottom: 1px solid {self.colors['divider']};
            }}
            QListWidget::item:selected {{
                background-color: {self.colors['hover']};
            }}
        """)
        layout.addWidget(playlist_list, 1)

        button_layout = QHBoxLayout()

        new_playlist_btn = QPushButton("+ Новый плейлист")
        new_playlist_btn.setFixedHeight(36)
        new_playlist_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {self.colors['text_secondary']};
                border: 1px solid {self.colors['divider']};
                border-radius: 6px;
                font-size: 13px;
            }}
            QPushButton:hover {{
                background-color: {self.colors['hover']};
                color: {self.colors['text_primary']};
            }}
        """)

        add_btn = QPushButton("Добавить")
        add_btn.setFixedHeight(36)
        add_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['accent']};
                color: {self.colors['sidebar']};
                border-radius: 6px;
                font-size: 13px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: #1ED760;
            }}
        """)

        button_layout.addWidget(new_playlist_btn)
        button_layout.addWidget(add_btn)
        layout.addLayout(button_layout)

        def add_to_selected_playlist():
            selected = playlist_list.currentItem()
            if selected:
                playlist_id = selected.data(Qt.UserRole)
                if self.library.add_track_to_playlist(
                        playlist_id, track['id']):
                    dialog.accept()
                    self.show_message(f"Трек добавлен в плейлист")
                else:
                    self.show_message(
                        "Трек уже есть в этом плейлисте", is_error=True)
            else:
                self.show_message("Выберите плейлист", is_error=True)

        new_playlist_btn.clicked.connect(
            lambda: (
                self.create_playlist_dialog(),
                dialog.close()))
        add_btn.clicked.connect(add_to_selected_playlist)
        playlist_list.itemDoubleClicked.connect(
            lambda: add_to_selected_playlist())

        dialog.exec()

    def open_playlist(self, item):
        """Открыть плейлист"""
        playlist_id = item.data(Qt.UserRole)
        self.open_playlist_by_id(playlist_id)

    def on_playlist_clicked(self, item):
        """Обработка клика по плейлисту в сайдбаре"""
        playlist_id = item.data(Qt.UserRole)
        if playlist_id:
            self.open_playlist_by_id(playlist_id)

    def open_playlist_by_id(self, playlist_id):
        """Открыть плейлист по ID"""
        playlist = self.library.get_playlist_by_id(playlist_id)
        if playlist:
            playlist_name = self.normalize_text(playlist["name"])
            tracks = self.library.get_playlist_tracks(playlist_id)
            self.current_tracks = tracks
            self.current_playlist = playlist_id
            self.update_tracks_table(tracks)
            self.show_screen("tracks")
            self.tracks_status.setText(
                f"Плейлист: {playlist_name} ({
                    len(tracks)} треков)")

    def play_all_tracks(self):
        """Воспроизвести все треки из текущего списка"""
        print(f"DEBUG UI: play_all_tracks called, current_tracks={len(self.current_tracks) if hasattr(self, 'current_tracks') else 0}")
        
        if hasattr(self, 'current_tracks') and self.current_tracks:
            print(f"DEBUG UI: Setting playlist with {len(self.current_tracks)} tracks")
            self.player.set_playlist(self.current_tracks, 0)
            self.player.play()
            self.show_message(
                f"Воспроизведение всех треков ({len(self.current_tracks)} треков)")
        else:
            print(f"DEBUG UI: No current_tracks to play")
            self.show_message("Нет треков для воспроизведения", is_error=True)

    def shuffle_all_tracks(self):
        """Перемешать и воспроизвести все треки"""
        if hasattr(self, 'current_tracks') and self.current_tracks:
            import random
            shuffled_tracks = self.current_tracks.copy()
            random.shuffle(shuffled_tracks)
            self.player.set_playlist(shuffled_tracks, 0)
            self.player.play()
            self.show_message(
                f"Перемешанные треки ({len(shuffled_tracks)} треков)")

    def play_queue(self):
        """Воспроизвести очередь"""
        if hasattr(self, 'queue_tracks') and self.queue_tracks:
            self.player.set_playlist(self.queue_tracks, 0)
            self.player.play()
            self.show_message(
                f"Воспроизведение очереди ({len(self.queue_tracks)} треков)")
        else:
            self.show_message("Очередь пуста", is_error=True)

    def clear_queue(self):
        """Очистить очередь"""
        if hasattr(self, 'queue_tracks'):
            self.queue_tracks = []
            self.update_queue_table()
            self.show_message("Очередь очищена")

    def save_queue(self):
        """Сохранить очередь как плейлист"""
        if not hasattr(self, 'queue_tracks') or not self.queue_tracks:
            self.show_message("Очередь пуста", is_error=True)
            return

        from PySide6.QtWidgets import QDialog, QLineEdit, QPushButton, QVBoxLayout, QHBoxLayout

        dialog = QDialog(self)
        dialog.setWindowTitle("Сохранить очередь как плейлист")
        dialog.setFixedSize(350, 200)
        dialog.setStyleSheet(f"""
            QDialog {{
                background-color: {self.colors['background']};
            }}
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        name_input = QLineEdit()
        name_input.setPlaceholderText("Название плейлиста")
        name_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {self.colors['card']};
                color: {self.colors['text_primary']};
                border: 1px solid {self.colors['divider']};
                border-radius: 8px;
                padding: 12px;
                font-size: 14px;
            }}
            QLineEdit:focus {{
                border: 1px solid {self.colors['accent']};
            }}
        """)
        layout.addWidget(name_input)

        button_layout = QHBoxLayout()

        cancel_btn = QPushButton("Отмена")
        cancel_btn.setFixedHeight(36)
        cancel_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {self.colors['text_secondary']};
                border: 1px solid {self.colors['divider']};
                border-radius: 6px;
                font-size: 13px;
            }}
            QPushButton:hover {{
                background-color: {self.colors['hover']};
                color: {self.colors['text_primary']};
            }}
        """)

        save_btn = QPushButton("Сохранить")
        save_btn.setFixedHeight(36)
        save_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['accent']};
                color: {self.colors['sidebar']};
                border-radius: 6px;
                font-size: 13px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: #1ED760;
            }}
        """)

        button_layout.addWidget(cancel_btn)
        button_layout.addWidget(save_btn)
        layout.addLayout(button_layout)

        def save_playlist():
            name = name_input.text().strip()
            if not name:
                self.show_message("Введите название плейлиста", is_error=True)
                return

            # Создаем плейлист
            if self.library.create_playlist(
                    name, f"Сохраненная очередь ({len(self.queue_tracks)} треков)"):
                playlist_id = None
                for playlist in self.library.get_playlists():
                    if playlist['name'] == name:
                        playlist_id = playlist['id']
                        break

                # Добавляем треки в плейлист
                if playlist_id:
                    added = 0
                    for track in self.queue_tracks:
                        if self.library.add_track_to_playlist(
                                playlist_id, track['id']):
                            added += 1

                    self.update_playlists_list()
                    dialog.accept()
                    self.show_message(
                        f"Очередь сохранена как '{name}' ({added} треков)")
                else:
                    self.show_message(
                        "Ошибка создания плейлиста", is_error=True)
            else:
                self.show_message(
                    "Плейлист с таким именем уже существует",
                    is_error=True)

        cancel_btn.clicked.connect(dialog.reject)
        save_btn.clicked.connect(save_playlist)
        name_input.returnPressed.connect(save_playlist)

        dialog.exec()

    def setup_tray_icon(self):
        """Initialize system tray notifications"""
        if not QSystemTrayIcon.isSystemTrayAvailable():
            self.tray_icon = None
            return
        self.tray_icon = QSystemTrayIcon(self)
        icon = self.windowIcon()
        if icon is None or icon.isNull():
            for icon_path in ("ui/icons/app_icon.png", "icons/app_icon.png", "app_icon.png"):
                if os.path.exists(icon_path):
                    icon = QIcon(icon_path)
                    break
        self.tray_icon.setIcon(icon)
        self.tray_icon.setVisible(True)
    def show_system_notification(self, title: str, message: str, is_error: bool = False):
        if not hasattr(self, "tray_icon") or self.tray_icon is None:
            return
        title = self.normalize_text(title)
        message = self.normalize_text(message)
        icon = QSystemTrayIcon.Warning if is_error else QSystemTrayIcon.Information
        try:
            self.tray_icon.showMessage(title, message, icon, 3000)
        except Exception:
            pass
    def apply_settings(self, settings: dict, initial: bool = False):
        self.settings = settings
        interface = settings.get("interface", {})
        audio = settings.get("audio", {})

        prev_dark = getattr(self, "is_dark_mode", True)
        self.notifications_enabled = interface.get("notifications", True)
        self.animations_enabled = interface.get("animations", True)
        self.show_covers = interface.get("show_covers", True)
        self.is_dark_mode = interface.get("dark_theme", True)

        if hasattr(self, "track_cover_label"):
            self.track_cover_label.setVisible(bool(self.show_covers))

        # apply audio settings
        if hasattr(self, "player"):
            if hasattr(self.player, "set_clean_audio"):
                self.player.set_clean_audio(bool(audio.get("clean_audio", True)))
            if hasattr(self.player, "set_output_device"):
                device = audio.get("output_device")
                if isinstance(device, str):
                    device = None
                self.player.set_output_device(device)
            if hasattr(self.player, "set_sample_rate"):
                sr = audio.get("sample_rate", 44100)
                if isinstance(sr, str):
                    try:
                        sr = int(sr.split()[0])
                    except Exception:
                        sr = 44100
                self.player.set_sample_rate(int(sr))
            if hasattr(self.player, "engine") and hasattr(self.player.engine, "crossfeed"):
                self.player.engine.crossfeed.enabled = bool(audio.get("crossfeed", False))

        if not initial and self.is_dark_mode != prev_dark:
            self.show_message("Theme change will apply after restart")
    def animate_widget(self, widget):
        if not getattr(self, "animations_enabled", True):
            return
        if widget is None:
            return
        effect = widget.graphicsEffect()
        if not isinstance(effect, QGraphicsOpacityEffect):
            effect = QGraphicsOpacityEffect(widget)
            widget.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", widget)
        anim.setDuration(220)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.start(QAbstractAnimation.DeleteWhenStopped)

    def show_message(self, message: str, duration: int = 3000, is_error: bool = False):
        """Показать всплывающее сообщение"""
        from PySide6.QtWidgets import QToolTip, QMessageBox
        from PySide6.QtCore import QPoint

        message = self.normalize_text(message)
        if getattr(self, "notifications_enabled", False):
            self.show_system_notification("toporCH", message, is_error=is_error)

        QToolTip.showText(
            self.mapToGlobal(QPoint(self.width() // 2, 100)),
            message,
            self,
            self.rect(),
            duration)
        if is_error:
            QMessageBox.warning(self, "Ошибка", message)
    def _cyr_count(self, text: str) -> int:
        return sum(1 for ch in text if '\u0400' <= ch <= '\u04FF')

    def _suspect_count(self, text: str) -> int:
        suspects = {chr(c) for c in (0x0452, 0x0453, 0x0454, 0x0455, 0x0456, 0x0457, 0x0491, 0x0409, 0x040A, 0x045B, 0x045C, 0x040E, 0x0404, 0x0407, 0x0451, 0x045E, 0x045F)}
        return sum(1 for ch in text if ch in suspects)

    def _is_probably_better(self, original: str, fixed: str) -> bool:
        return (
            self._suspect_count(fixed) < self._suspect_count(original)
            and self._cyr_count(fixed) >= self._cyr_count(original)
        )

    def normalize_text(self, text):
        if not text or not isinstance(text, str):
            return text
        original = text
        try:
            fixed = text.encode('latin-1').decode('cp1251')
        except (UnicodeEncodeError, UnicodeDecodeError):
            fixed = text
        if self._is_probably_better(original, fixed):
            return fixed
        if self._suspect_count(original) > 0:
            try:
                fixed2 = text.encode('cp1251').decode('utf-8')
                if self._is_probably_better(original, fixed2):
                    return fixed2
            except (UnicodeEncodeError, UnicodeDecodeError):
                pass
        return original

    def get_file_size(self, path: str) -> str:
        """Получить размер файла в читаемом формате"""
        import os
        try:
            size = os.path.getsize(path)
            for unit in ['B', 'KB', 'MB', 'GB']:
                if size < 1024.0:
                    return f"{size:.1f} {unit}"
                size /= 1024.0
            return f"{size:.1f} TB"
        except BaseException:
            return "Неизвестно"

    def focus_search(self):
        """Фокус на поле поиска"""
        if hasattr(self, 'search_input'):
            self.search_input.setFocus()

    def focus_library(self):
        """Фокус на библиотеке"""
        self.show_screen("tracks")

    def show_settings(self):
        """Показать настройки"""
        try:
            from ui.dialogs import SettingsDialog
            dialog = SettingsDialog(self)
            dialog.exec()
        except ImportError:
            self.show_message("Модуль настроек не найден", is_error=True)

    def show_help(self):
        """Показать справку"""
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.information(self, "Справка",
                                "toporCH - Музыкальный плеер\n\n"
                                "Горячие клавиши:\n"
                                "Пробел - Воспроизведение/Пауза\n"
                                "Ctrl+→ - Следующий трек\n"
                                "Ctrl+← - Предыдущий трек\n"
                                "Ctrl+↑ - Увеличить громкость\n"
                                "Ctrl+↓ - Уменьшить громкость\n"
                                "Ctrl+M - Вкл/выкл звук\n"
                                "F11 - Полноэкранный режим\n"
                                "F1 - Справка")

    def toggle_fullscreen(self):
        """Переключить полноэкранный режим"""
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()
