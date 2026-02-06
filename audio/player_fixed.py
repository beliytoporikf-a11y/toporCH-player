# audio/player_fixed.py
import numpy as np
import subprocess
import os
import random
import sys
from pathlib import Path
from PySide6.QtCore import QObject, Signal, QTimer
from audio.audio_engine_fixed import AudioEngine

class AudioPlayer(QObject):
    """Плеер с FFmpeg, поддерживающий все сигналы и методы UI"""
    
    track_changed = Signal(dict)
    position_changed = Signal(int)
    duration_changed = Signal(int)
    state_changed = Signal(str)
    track_finished = Signal()
    
    def __init__(self):
        super().__init__()
        self.engine = AudioEngine()
        self.current_track_path = None
        self.playlist = []
        self.current_index = -1
        self.is_shuffle = False
        self.repeat_mode = "none" # none, all, one
        self._state = "stopped"
        self._duration_ms = 0
        self._current_track = None
        self._track_finished_emitted = False

        self._position_timer = QTimer()
        self._position_timer.setInterval(200)
        self._position_timer.timeout.connect(self._poll_position)
        self._position_timer.start()

    def _debug(self, message: str):
        if os.environ.get("TOPORCH_DEBUG") != "1":
            return
        try:
            log_dir = Path.home() / "Documents" / "toporCH player data"
            log_dir.mkdir(parents=True, exist_ok=True)
            log_path = log_dir / "debug.log"
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(message + "\n")
        except Exception:
            pass

    def load(self, path):
        """Декодирование через FFmpeg pipe"""
        if not os.path.exists(path):
            self._debug(f"Файл не найден: {path}")
            return False
            
        try:
            self.engine.stop()
            
            # ????????? FFmpeg ??? ?????? PCM Float32LE
            ffmpeg_cmd = "ffmpeg"
            base_dir = getattr(sys, "_MEIPASS", os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
            local_ffmpeg = os.path.join(base_dir, "ffmpeg-8.0.1", "bin", "ffmpeg.exe")
            if os.path.exists(local_ffmpeg):
                ffmpeg_cmd = local_ffmpeg

            command = [
                ffmpeg_cmd, "-v", "quiet",
                "-i", path,
                "-f", "f32le", "-acodec", "pcm_f32le",
                "-ar", str(self.engine.sample_rate), "-ac", "2", "-"
            ]

            creationflags = 0
            if os.name == "nt":
                creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                bufsize=10**7,
                creationflags=creationflags
            )
            stdout, _ = process.communicate()
            
            if not stdout:
                self._debug(f"FFmpeg не вернул данные для: {path}")
                return False
                
            # Превращаем байты в numpy массив
            audio = np.frombuffer(stdout, dtype=np.float32).reshape((-1, 2))
            
            self.engine.set_data(audio)
            self.current_track_path = path
            
            # Отправляем длительность в UI (в мс)
            duration_ms = int((len(audio) / self.engine.sample_rate) * 1000)
            self._duration_ms = duration_ms
            self.duration_changed.emit(duration_ms)
            self._track_finished_emitted = False
            
            return True
        except Exception as e:
            self._debug(f"Ошибка загрузки трека: {e}")
            return False

    def play(self):
        if self.playlist and self.current_index >= 0:
            track = self.playlist[self.current_index]
            track_path = track.get('path')
            if track_path and self.current_track_path != track_path:
                if self.load(track_path):
                    self._current_track = track
                    self.track_changed.emit(track)
        if self.current_track_path:
            self.engine.start()
            self._state = "playing"
            self.state_changed.emit("playing")

    def pause(self):
        self.engine.is_running = False
        self._state = "paused"
        self.state_changed.emit("paused")

    def stop(self):
        self.engine.stop()
        self._state = "stopped"
        self._track_finished_emitted = False
        self.state_changed.emit("stopped")
        self.position_changed.emit(0)

    def set_volume(self, value):
        """?????????? ?????? UI ????????????????"""
        self.engine.set_volume(value)

    def is_playing(self):
        return self.engine.is_running

    def set_playlist(self, tracks, start_index=0):
        """?????????? ?????? ???????????????? ???????????? ???????????? ???? UI"""
        self.playlist = tracks or []
        if not self.playlist:
            self.current_index = -1
        else:
            if start_index < 0 or start_index >= len(self.playlist):
                start_index = 0
            self.current_index = start_index

    def next_track(self, wrap: bool = True):
        """?????????? ?????? ???????????? >> ?? UI

        wrap=False ? ?? ??????????? ????????, ???? ????????? ?????.
        ?????????? True, ???? ???? ??????? ???????.
        """
        if not self.playlist:
            return False

        if self.is_shuffle:
            self.current_index = random.randint(0, len(self.playlist) - 1)
        else:
            if self.current_index < len(self.playlist) - 1:
                self.current_index += 1
            elif wrap:
                self.current_index = 0
            else:
                return False

        track = self.playlist[self.current_index]
        if self.load(track['path']):
            self._current_track = track
            self.track_changed.emit(track)
            self.play()
            return True
        return False

    def prev_track(self, wrap: bool = True):
        """?????????? ?????? ???????????? << (???????????????????? AttributeError)

        wrap=False ? ?? ??????????? ????????, ???? ????????? ??????.
        ?????????? True, ???? ???? ??????? ???????.
        """
        if not self.playlist:
            return False

        if self.current_index > 0:
            self.current_index -= 1
        elif wrap:
            self.current_index = len(self.playlist) - 1
        else:
            return False

        track = self.playlist[self.current_index]
        if self.load(track['path']):
            self._current_track = track
            self.track_changed.emit(track)
            self.play()
            return True
        return False
    def toggle_shuffle(self):
        self.is_shuffle = not self.is_shuffle
        return self.is_shuffle

    def set_repeat_mode(self):
        modes = ["none", "all", "one"]
        curr = modes.index(self.repeat_mode)
        self.repeat_mode = modes[(curr + 1) % 3]
        return self.repeat_mode

    def state(self):
        return self._state

    def duration(self):
        return self._duration_ms

    def current_track(self):
        return self._current_track

    def set_position(self, position_ms: int):
        self.engine.set_position_ms(position_ms)
        self.position_changed.emit(position_ms)
        if self._duration_ms and position_ms < self._duration_ms:
            self._track_finished_emitted = False


    def set_sample_rate(self, sample_rate: int):
        self.stop()
        self.engine.set_sample_rate(sample_rate)
        self.current_track_path = None
        self._duration_ms = 0
        self._current_track = None

    def set_output_device(self, device_index):
        self.engine.set_output_device(device_index)

    def set_clean_audio(self, enabled: bool):
        if hasattr(self.engine, 'set_clean_mode'):
            self.engine.set_clean_mode(enabled)

    def _poll_position(self):
        if self._state != "playing":
            return
        position_ms = self.engine.get_position_ms()
        self.position_changed.emit(position_ms)
        if self._duration_ms > 0 and position_ms >= self._duration_ms and not self._track_finished_emitted:
            self._track_finished_emitted = True
            self.track_finished.emit()
