# audio/audio_engine_fixed.py
import os
import sounddevice as sd
import numpy as np
import threading
from pathlib import Path
from dsp_core import DSPChain

class AudioEngine:
    """Движок вывода звука с поддержкой DSP и громкости"""
    
    def __init__(self, sample_rate=44100, block_size=1024, output_device=None):
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.output_device = output_device
        self.volume = 0.8  # Громкость по умолчанию
        self.dsp = DSPChain(sample_rate)
        self.crossfeed = self.dsp.crossfeed
        self.stream = None
        self.is_running = False
        self._lock = threading.Lock()
        
        # Буфер для данных от плеера
        self.current_data = None
        self.current_pos = 0
        
        self._debug(f"AudioEngine initialized: {sample_rate}Hz, block: {block_size}")
    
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

    def set_volume(self, value):
        """Установка уровня громкости (0.0 - 1.0). ТОТ САМЫЙ МЕТОД"""
        with self._lock:
            self.volume = max(0.0, min(1.0, value))
            # Синхронизация с MasterFader в dsp_core.py
            if hasattr(self.dsp, 'fader'):
                try:
                    self.dsp.fader.target_volume = self.volume
                except:
                    pass
        self._debug(f"Volume set to: {int(self.volume * 100)}%")

    def get_volume(self):
        return self.volume

    def callback(self, outdata, frames, time, status):
        if status:
            self._debug(f"Audio status: {status}")
            
        with self._lock:
            if not self.is_running or self.current_data is None:
                outdata.fill(0)
                return

            start = self.current_pos
            end = start + frames
            
            if start >= len(self.current_data):
                outdata.fill(0)
                self.is_running = False
                self.current_pos = len(self.current_data)
                return

            if end > len(self.current_data):
                chunk = self.current_data[start:]
                res = np.zeros((frames, 2), dtype=np.float32)
                res[:len(chunk)] = chunk
                self.current_pos = len(self.current_data)
            else:
                res = self.current_data[start:end]
                self.current_pos = end

            # Применяем DSP (EQ, Limiter и т.д.)
            try:
                processed_data = self.dsp.process(res)
            except:
                processed_data = res
                
            # Применяем финальную громкость
            outdata[:] = processed_data * self.volume

    def start(self):
        if self.stream is None:
            def _try_open(sample_rate, device):
                return sd.OutputStream(
                    samplerate=sample_rate,
                    blocksize=self.block_size,
                    channels=2,
                    callback=self.callback,
                    dtype='float32',
                    device=device
                )

            try:
                self.stream = _try_open(self.sample_rate, self.output_device)
                self.stream.start()
            except Exception:
                try:
                    # Fallback to default device
                    self.stream = _try_open(self.sample_rate, None)
                    self.stream.start()
                    self.output_device = None
                except Exception:
                    try:
                        # Fallback to safe sample rate on default device
                        safe_rate = 44100
                        self.stream = _try_open(safe_rate, None)
                        self.stream.start()
                        self.sample_rate = safe_rate
                        self.output_device = None
                    except Exception as e:
                        self._debug(f"Ошибка запуска аудиопотока: {e}")
                        self.stream = None
                        self.is_running = False
                        return
        self.is_running = True

    def stop(self):
        with self._lock:
            self.is_running = False
            self.current_pos = 0
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None

    def set_data(self, data):
        with self._lock:
            self.current_data = data
            self.current_pos = 0

    def set_output_device(self, device_index):
        with self._lock:
            self.output_device = device_index
        if self.stream is not None:
            running = self.is_running
            self.stop()
            if running:
                self.start()

    def set_sample_rate(self, sample_rate: int):
        with self._lock:
            self.sample_rate = int(sample_rate)
            self.dsp = DSPChain(self.sample_rate)
            self.crossfeed = self.dsp.crossfeed
        if self.stream is not None:
            running = self.is_running
            self.stop()
            if running:
                self.start()

    def set_clean_mode(self, enabled: bool):
        with self._lock:
            self.dsp.clean_mode = bool(enabled)

    def get_position_ms(self):
        with self._lock:
            pos = self.current_pos or 0
        return int((pos / self.sample_rate) * 1000)

    def set_position_ms(self, position_ms: int):
        with self._lock:
            if self.current_data is None:
                return
            pos = int((position_ms / 1000) * self.sample_rate)
            pos = max(0, min(pos, len(self.current_data)))
            self.current_pos = pos
