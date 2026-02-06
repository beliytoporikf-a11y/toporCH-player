# dsp_core.py
"""
🎵 Цепочка Digital Signal Processing (DSP) для обработки аудио
"""

import numpy as np

try:
    import scipy.signal as _signal
    _SCIPY_AVAILABLE = True
except Exception:
    _signal = None
    _SCIPY_AVAILABLE = False


class BiQuadEQ:
    """Эквалайзер с плавной интерполяцией коэффициентов"""
    def __init__(self, sample_rate):
        self.sample_rate = sample_rate
        self.frequencies = [31.25, 62.5, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
        self.gains = [0.0] * 10
        self.target_gains = [0.0] * 10
        self.sos = None
        self.zi = None
        self._needs_update = True
        self.smoothing = 0.95

    def set_band_gain(self, idx, db):
        if 0 <= idx < 10:
            self.target_gains[idx] = float(db)
            self._needs_update = True

    def _peaking_eq(self, f0, dB, Q):
        A = 10 ** (dB / 40.0)
        w0 = 2 * np.pi * f0 / self.sample_rate
        alpha = np.sin(w0) / (2 * Q)
        cos_w0 = np.cos(w0)
        b = np.array([1 + alpha * A, -2 * cos_w0, 1 - alpha * A])
        a = np.array([1 + alpha / A, -2 * cos_w0, 1 - alpha / A])
        return b / a[0], a / a[0]

    def process(self, data):
        if not _SCIPY_AVAILABLE:
            return data.astype(np.float32)
        self.gains = [
            g + (tg - g) * (1.0 - self.smoothing)
            for g, tg in zip(self.gains, self.target_gains)
        ]

        if self._needs_update or any(abs(a - b) > 0.05 for a, b in zip(self.gains, self.target_gains)):
            sos_list = []
            for i, (f, g) in enumerate(zip(self.frequencies, self.gains)):
                if abs(g) > 0.1:
                    b, a = self._peaking_eq(f, g, 1.41)
                    sos_list.append(np.concatenate([b, a]))
            
            self.sos = np.array(sos_list) if sos_list else None
            
            if self.sos is not None:
                self.zi = np.zeros((len(sos_list), 2, 2), dtype=np.float32)
            else:
                self.zi = None
            self._needs_update = False

        if self.sos is None:
            return data.astype(np.float32)
        
        out, self.zi = _signal.sosfilt(self.sos, data, axis=0, zi=self.zi)
        return out.astype(np.float32)

    def reset_state(self):
        self.zi = None


class MasterFader:
    """Главный регулятор громкости с плавным fade-in/fade-out"""
    def __init__(self, sample_rate):
        self.current_volume = 0.8
        self.target_volume = 0.8
        self.user_volume = 0.8
        self.sample_rate = sample_rate
        self.fade_step = 0.005
        self.is_fading = False
        self.fade_direction = None
        
    def set_volume(self, vol):
        self.user_volume = max(0.0, min(1.0, float(vol)))
        self.target_volume = self.user_volume

    def fade_in(self):
        self.current_volume = 0.0
        self.is_fading = True
        self.fade_direction = "in"

    def fade_out(self):
        self.is_fading = True
        self.fade_direction = "out"

    def is_fade_complete(self):
        return not self.is_fading

    def process(self, data):
        if self.is_fading:
            if self.fade_direction == "in":
                self.current_volume = min(self.current_volume + self.fade_step, self.target_volume)
                if self.current_volume >= self.target_volume - 0.001:
                    self.current_volume = self.target_volume
                    self.is_fading = False
            elif self.fade_direction == "out":
                self.current_volume = max(self.current_volume - self.fade_step, 0.0)
                if self.current_volume <= 0.001:
                    self.current_volume = 0.0
                    self.is_fading = False
        else:
            diff = self.target_volume - self.current_volume
            if abs(diff) > self.fade_step * 0.1:
                self.current_volume += self.fade_step * 0.1 if diff > 0 else -self.fade_step * 0.1
            else:
                self.current_volume = self.target_volume

        return (data * self.current_volume).astype(np.float32)

    def reset_state(self):
        self.is_fading = False
        self.current_volume = self.target_volume


class SoftLimiter:
    """Мягкий лимитер"""
    def __init__(self, threshold=0.95):
        self.threshold = threshold
        
    def process(self, data):
        return np.tanh(data * self.threshold).astype(np.float32)
    
    def reset_state(self):
        pass


class HeadphoneCrossfeed:
    """Кроссфид для наушников"""
    def __init__(self, sample_rate):
        self.enabled = False
        self.zi = None
        self.sample_rate = sample_rate
        if _SCIPY_AVAILABLE:
            self.b, self.a = _signal.butter(1, 700 / (sample_rate / 2))
        else:
            self.b, self.a = None, None
        
    def set_enabled(self, e):
        self.enabled = bool(e)

    def process(self, data):
        if not self.enabled or not _SCIPY_AVAILABLE or self.b is None or self.a is None:
            return data.astype(np.float32)
        
        if self.zi is None:
            self.zi = np.zeros((2, 2), dtype=np.float32)
        
        low, self.zi = _signal.lfilter(self.b, self.a, data, axis=0, zi=self.zi)
        result = data * 0.8 + np.flip(low, axis=1) * 0.2
        return result.astype(np.float32)

    def reset_state(self):
        self.zi = None


class DCBlocker:
    """Блокиратор постоянной со��тавляющей"""
    def __init__(self):
        self.zi = None
        
    def process(self, data):
        if not _SCIPY_AVAILABLE:
            return data.astype(np.float32)
        b, a = [1, -1], [1, -0.995]
        
        if self.zi is None or self.zi.shape != (1, 2):
            self.zi = np.array([[float(data[0, 0]), float(data[0, 1])]], dtype=np.float32)
        
        out, self.zi = _signal.lfilter(b, a, data, axis=0, zi=self.zi)
        return out.astype(np.float32)

    def reset_state(self):
        self.zi = None


class DSPChain:
    """Полная цепочка DSP"""
    def __init__(self, sample_rate):
        self.sample_rate = sample_rate
        self.eq = BiQuadEQ(sample_rate)
        self.fader = MasterFader(sample_rate)
        self.limiter = SoftLimiter(threshold=0.95)
        self.crossfeed = HeadphoneCrossfeed(sample_rate)
        # ?????? ?????: ??? ????????, ?????? ?????????
        self.clean_mode = True
        self.crossfeed.enabled = False
        self.dc_blocker = DCBlocker()
    
    def reset_all(self):
        self.eq.reset_state()
        self.fader.reset_state()
        self.limiter.reset_state()
        self.crossfeed.reset_state()
        self.dc_blocker.reset_state()
    
    def process(self, data):
        if self.clean_mode:
            return self.fader.process(data).astype(np.float32)
        data = self.dc_blocker.process(data)
        data = self.eq.process(data)
        data = self.crossfeed.process(data)
        data = self.fader.process(data)
        data = self.limiter.process(data)
        return data.astype(np.float32)


# Экспорт
__all__ = ['BiQuadEQ', 'MasterFader', 'SoftLimiter', 'HeadphoneCrossfeed', 'DCBlocker', 'DSPChain']
