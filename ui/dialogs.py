# ui/dialogs.py
from PySide6.QtWidgets import *
from pathlib import Path
from PySide6.QtCore import *
from PySide6.QtGui import *
from utils.settings_store import load_settings, save_settings, DEFAULT_SETTINGS

class SettingsDialog(QDialog):
    """Диалог настроек с сохранением конфигурации"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        self.config_changed = False
        self.setup_ui()
        self.load_settings()
        
    def setup_ui(self):
        self.setWindowTitle("Настройки toporCH")
        self.setFixedSize(600, 500)
        
        layout = QVBoxLayout(self)
        
        # Вкладки
        tabs = QTabWidget()
        
        # Вкладка аудио
        audio_tab = QWidget()
        audio_layout = QVBoxLayout(audio_tab)
        audio_layout.setContentsMargins(10, 10, 10, 10)
        audio_layout.setSpacing(10)
        
        # Устройство вывода
        output_layout = QHBoxLayout()
        output_layout.addWidget(QLabel("Устройство вывода:"))
        self.output_combo = QComboBox()
        self.output_combo.addItem("?? ?????????", None)
        
        try:
            import sounddevice as sd
            devices = sd.query_devices()
            default_output = sd.default.device[1] if isinstance(sd.default.device, tuple) else sd.default.device
            
            for i, device in enumerate(devices):
                if device['max_output_channels'] > 0:
                    device_name = f"{device['name']} ({device['hostapi_name']})"
                    self.output_combo.addItem(device_name, i)
                    if i == default_output:
                        self.output_combo.setCurrentIndex(self.output_combo.count() - 1)
        except Exception:
            self.output_combo.addItems(["По умолчанию", "Динамики", "Наушники"])
        
        output_layout.addWidget(self.output_combo)
        audio_layout.addLayout(output_layout)
        
        # Частота дискретизации
        sample_rate_layout = QHBoxLayout()
        sample_rate_layout.addWidget(QLabel("Частота дискретизации:"))
        self.sample_rate_combo = QComboBox()
        self.sample_rate_combo.addItems(["44100 Гц", "48000 Гц", "96000 Гц"])
        sample_rate_layout.addWidget(self.sample_rate_combo)
        audio_layout.addLayout(sample_rate_layout)
        # ?????? ????
        self.clean_audio_check = QCheckBox("?????? ???? (??? ????????)")
        self.clean_audio_check.setChecked(True)
        audio_layout.addWidget(self.clean_audio_check)
        
        # Кроссфейд
        self.crossfeed_check = QCheckBox("Включить кроссфейд для наушников")
        audio_layout.addWidget(self.crossfeed_check)
        
        audio_layout.addStretch()
        tabs.addTab(audio_tab, "🎵 Аудио")
        
        # Вкладка интерфейса
        interface_tab = QWidget()
        interface_layout = QVBoxLayout(interface_tab)
        interface_layout.setContentsMargins(10, 10, 10, 10)
        interface_layout.setSpacing(10)
        
        # Темная тема
        self.dark_theme_check = QCheckBox("Темная тема")
        interface_layout.addWidget(self.dark_theme_check)
        
        # Показывать обложки
        self.show_covers_check = QCheckBox("Показывать обложки альбомов")
        self.show_covers_check.setChecked(True)
        interface_layout.addWidget(self.show_covers_check)
        
        # Анимации
        self.animations_check = QCheckBox("Включить анимации")
        self.animations_check.setChecked(True)
        interface_layout.addWidget(self.animations_check)
        # ????????? ???????????
        self.notifications_check = QCheckBox("?????????? ??????????? Windows")
        self.notifications_check.setChecked(True)
        interface_layout.addWidget(self.notifications_check)
        
        interface_layout.addStretch()
        tabs.addTab(interface_tab, "🎨 Интерфейс")
        
        # Вкладка воспроизведения
        playback_tab = QWidget()
        playback_layout = QVBoxLayout(playback_tab)
        playback_layout.setContentsMargins(10, 10, 10, 10)
        playback_layout.setSpacing(10)
        
        # Кроссфейд между треками
        self.crossfade_check = QCheckBox("Включить плавный переход между треками")
        playback_layout.addWidget(self.crossfade_check)
        
        # Длительность перехода
        crossfade_layout = QHBoxLayout()
        crossfade_layout.addWidget(QLabel("Длительность перехода (сек):"))
        self.crossfade_spin = QSpinBox()
        self.crossfade_spin.setRange(1, 10)
        self.crossfade_spin.setValue(3)
        crossfade_layout.addWidget(self.crossfade_spin)
        playback_layout.addLayout(crossfade_layout)
        
        # Предзагрузка следующего трека
        self.preload_check = QCheckBox("Предзагружать следующий трек")
        self.preload_check.setChecked(True)
        playback_layout.addWidget(self.preload_check)
        
        # Гаплесс воспроизведение
        self.gapless_check = QCheckBox("Гаплесс воспроизведение")
        self.gapless_check.setChecked(True)
        playback_layout.addWidget(self.gapless_check)
        # Not yet implemented: disable unsupported playback options
        self.crossfade_check.setEnabled(False)
        self.crossfade_spin.setEnabled(False)
        self.preload_check.setEnabled(False)
        self.gapless_check.setEnabled(False)
        
        playback_layout.addStretch()
        tabs.addTab(playback_tab, "▶️ Воспроизведение")
        
        layout.addWidget(tabs)
        
        # Кнопки
        button_layout = QHBoxLayout()
        
        self.cancel_btn = QPushButton("Отмена")
        self.save_btn = QPushButton("Сохранить")
        
        button_layout.addStretch()
        button_layout.addWidget(self.cancel_btn)
        button_layout.addWidget(self.save_btn)
        
        layout.addLayout(button_layout)
        
        # Подключение кнопок
        self.cancel_btn.clicked.connect(self.reject)
        self.save_btn.clicked.connect(self.save_settings)
        
        # Подключаем сигналы изменений
        self.output_combo.currentIndexChanged.connect(self.on_config_changed)
        self.sample_rate_combo.currentIndexChanged.connect(self.on_config_changed)
        self.clean_audio_check.stateChanged.connect(self.on_config_changed)
        self.crossfeed_check.stateChanged.connect(self.on_config_changed)
        self.dark_theme_check.stateChanged.connect(self.on_config_changed)
        self.show_covers_check.stateChanged.connect(self.on_config_changed)
        self.animations_check.stateChanged.connect(self.on_config_changed)
        self.notifications_check.stateChanged.connect(self.on_config_changed)
        self.crossfade_check.stateChanged.connect(self.on_config_changed)
        self.crossfade_spin.valueChanged.connect(self.on_config_changed)
        self.preload_check.stateChanged.connect(self.on_config_changed)
        self.gapless_check.stateChanged.connect(self.on_config_changed)
    
    def _toggle_crossfeed_available(self):
        # crossfeed has effect only when clean audio is off
        enabled = not self.clean_audio_check.isChecked()
        self.crossfeed_check.setEnabled(enabled)

    def on_config_changed(self):
        """Обработчик изменения настроек"""
        self.config_changed = True
        self._toggle_crossfeed_available()
    
    def load_settings(self):
        """???????? ??????? ????????"""
        try:
            settings = load_settings()
            self._settings = settings
            audio = settings.get("audio", {})
            interface = settings.get("interface", {})
            playback = settings.get("playback", {})

            # output device
            saved_device = audio.get("output_device")
            if isinstance(saved_device, str):
                saved_device = None
            for i in range(self.output_combo.count()):
                if self.output_combo.itemData(i) == saved_device:
                    self.output_combo.setCurrentIndex(i)
                    break

            # sample rate
            sr = int(audio.get("sample_rate", 44100))
            sr_text = f"{sr} ??"
            for i in range(self.sample_rate_combo.count()):
                if self.sample_rate_combo.itemText(i).startswith(str(sr)):
                    self.sample_rate_combo.setCurrentIndex(i)
                    break

            self.clean_audio_check.setChecked(bool(audio.get("clean_audio", True)))
            self.crossfeed_check.setChecked(bool(audio.get("crossfeed", False)))

            self.dark_theme_check.setChecked(bool(interface.get("dark_theme", True)))
            self.show_covers_check.setChecked(bool(interface.get("show_covers", True)))
            self.animations_check.setChecked(bool(interface.get("animations", True)))
            self.notifications_check.setChecked(bool(interface.get("notifications", True)))

            self.crossfade_check.setChecked(bool(playback.get("crossfade", False)))
            self.crossfade_spin.setValue(int(playback.get("crossfade_duration", 3)))
            self.preload_check.setChecked(bool(playback.get("preload_next", True)))
            self.gapless_check.setChecked(bool(playback.get("gapless", True)))

            self._toggle_crossfeed_available()
        except Exception as e:
            print(f"?????? ???????? ????????: {e}")
    def save_settings(self):
        """?????????? ????????"""
        try:
            settings = load_settings()
            settings["audio"] = {
                "output_device": self.output_combo.currentData(),
                "sample_rate": int(self.sample_rate_combo.currentText().split()[0]),
                "clean_audio": self.clean_audio_check.isChecked(),
                "crossfeed": self.crossfeed_check.isChecked(),
            }
            settings["interface"] = {
                "dark_theme": self.dark_theme_check.isChecked(),
                "show_covers": self.show_covers_check.isChecked(),
                "animations": self.animations_check.isChecked(),
                "notifications": self.notifications_check.isChecked(),
            }
            settings["playback"] = {
                "crossfade": self.crossfade_check.isChecked(),
                "crossfade_duration": self.crossfade_spin.value(),
                "preload_next": self.preload_check.isChecked(),
                "gapless": self.gapless_check.isChecked(),
            }
            save_settings(settings)

            if self.parent_window and hasattr(self.parent_window, "apply_settings"):
                self.parent_window.apply_settings(settings)

            from PySide6.QtWidgets import QMessageBox
            QMessageBox.information(self, "?????????", "????????? ??????? ?????????")
            self.config_changed = False
            self.accept()
        except Exception as e:
            print(f"?????? ?????????? ????????: {e}")
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "??????", f"?? ??????? ????????? ?????????: {e}")
    def save_to_config(self):
        """Сохраняет настройки в файл конфигурации"""
        try:
            config_dir = Path.home() / "Documents" / "toporCH player data"
            config_dir.mkdir(parents=True, exist_ok=True)
            
            config_file = config_dir / "settings.json"
            
            import json
            settings = {
                'audio': {
                    'output_device': self.output_combo.currentText(),
                    'sample_rate': self.sample_rate_combo.currentText(),
                    'crossfeed': self.crossfeed_check.isChecked()
                },
                'interface': {
                    'dark_theme': self.dark_theme_check.isChecked(),
                    'show_covers': self.show_covers_check.isChecked(),
                    'animations': self.animations_check.isChecked()
                },
                'playback': {
                    'crossfade': self.crossfade_check.isChecked(),
                    'crossfade_duration': self.crossfade_spin.value(),
                    'preload_next': self.preload_check.isChecked(),
                    'gapless': self.gapless_check.isChecked()
                }
            }
            
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(settings, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            print(f"Ошибка сохранения конфига: {e}")
    
    def reject(self):
        """Обработка отмены с подтверждением"""
        if self.config_changed:
            from PySide6.QtWidgets import QMessageBox
            reply = QMessageBox.question(
                self,
                "Несохраненные изменения",
                "У вас есть несохраненные изменения. Вы уверены, что хотите отменить?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                super().reject()
        else:
            super().reject()
