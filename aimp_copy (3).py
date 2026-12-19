
import sys
import csv
import os
import math
import json
import threading
import subprocess
import numpy as np
import sounddevice as sd
import imageio_ffmpeg
from scipy.signal import lfilter
from pathlib import Path
from enum import Enum
from PyQt6.QtGui import (
    QAction, QPixmap, QPainter, QPainterPath, QColor, QFont,
    QLinearGradient, QPen, QRadialGradient, QConicalGradient,
    QIcon, QFontDatabase, QBrush
)
from PyQt6.QtCore import (
    Qt, pyqtSignal, QUrl, QRectF, QPointF, QTimer, QSize,
    QPropertyAnimation, QEasingCurve, pyqtProperty, QObject
)
from PyQt6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QPushButton,
    QVBoxLayout, QWidget, QListWidget, QMainWindow,
    QComboBox, QFileDialog, QSlider, QGraphicsDropShadowEffect,
    QFrame, QMessageBox, QSizePolicy, QGraphicsBlurEffect,
    QMenu, QListWidgetItem, QToolButton, QStackedLayout
)
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput, QMediaMetaData

class Theme:
    BG_MAIN       = "#FAF7F2"
    BG_PANEL      = "#FFFFFF"
    BG_ELEVATED   = "#F5EFE8"
    BG_DARK       = "#EFEBE4"
    
    COFFEE_LIGHT  = "#BCAAA4"
    COFFEE_MID    = "#A1887F"
    COFFEE        = "#8D6E63"
    COFFEE_DARK   = "#6D4C41"
    COFFEE_DEEP   = "#4E342E"
    COFFEE_BLACK  = "#3E2723"
    
    ACCENT_GOLD   = "#C9A96E"
    ACCENT_CREAM  = "#E8DCC4"
    
    TEXT_PRIMARY   = "#3E2723"
    TEXT_SECONDARY = "#795548"
    TEXT_TERTIARY  = "#A1887F"
    TEXT_ON_DARK   = "#FAF7F2"
    
    BORDER         = "#E7E0DB"
    BORDER_LIGHT   = "#F0EAE3"
    SHADOW_SOFT    = "#8D6E6340"
    SHADOW_HARD    = "#3E272350"
    
    SPEC_LOW       = "#D7CCC8"
    SPEC_MID       = "#A1887F"
    SPEC_HIGH      = "#5D4037"
    
    SUCCESS        = "#7CB342"
    WARNING        = "#FFA726"
    ERROR          = "#E57373"
    
    BAND_COLORS = [
        "#5D4037", "#6D4C41", "#795548", "#8D6E63",
        "#A1887F", "#BCAAA4", "#D7CCC8",
    ]

GLOBAL_STYLES = f"""
QMainWindow {{
    background-color: {Theme.BG_MAIN};
}}
QWidget {{
    font-family: 'Segoe UI', 'SF Pro Display', sans-serif;
    color: {Theme.TEXT_PRIMARY};
}}
QMenuBar {{
    background-color: {Theme.BG_MAIN};
    color: {Theme.TEXT_PRIMARY};
    border-bottom: 1px solid {Theme.BORDER_LIGHT};
    padding: 4px;
}}
QMenuBar::item {{
    padding: 6px 14px;
    border-radius: 6px;
    background: transparent;
}}
QMenuBar::item:selected {{
    background-color: {Theme.BG_ELEVATED};
}}
QMenu {{
    background-color: {Theme.BG_PANEL};
    color: {Theme.TEXT_PRIMARY};
    border: 1px solid {Theme.BORDER};
    border-radius: 10px;
    padding: 6px;
}}
QMenu::item {{
    padding: 8px 24px 8px 12px;
    border-radius: 6px;
}}
QMenu::item:selected {{
    background-color: {Theme.BG_ELEVATED};
    color: {Theme.COFFEE_DARK};
}}
QMenu::separator {{
    height: 1px;
    background: {Theme.BORDER_LIGHT};
    margin: 4px 8px;
}}
QComboBox {{
    background-color: {Theme.BG_PANEL};
    border: 1px solid {Theme.BORDER};
    border-radius: 8px;
    padding: 7px 14px;
    color: {Theme.TEXT_PRIMARY};
    font-weight: 500;
    min-width: 140px;
}}
QComboBox:hover {{
    border-color: {Theme.COFFEE_MID};
    background-color: {Theme.BG_ELEVATED};
}}
QComboBox::drop-down {{
    border: none;
    width: 24px;
}}
QComboBox QAbstractItemView {{
    background-color: {Theme.BG_PANEL};
    border: 1px solid {Theme.BORDER};
    border-radius: 8px;
    selection-background-color: {Theme.ACCENT_CREAM};
    selection-color: {Theme.COFFEE_DEEP};
    outline: none;
    padding: 4px;
}}
QListWidget {{
    background-color: {Theme.BG_PANEL};
    border: 1px solid {Theme.BORDER};
    border-radius: 12px;
    outline: none;
    padding: 4px;
}}
QListWidget::item {{
    padding: 10px 14px;
    border-radius: 8px;
    margin: 2px 0px;
}}
QListWidget::item:hover {{
    background-color: {Theme.BG_ELEVATED};
}}
QListWidget::item:selected {{
    background-color: {Theme.ACCENT_CREAM};
    color: {Theme.COFFEE_DEEP};
    font-weight: 500;
}}
QSlider::groove:horizontal {{
    border: none;
    height: 6px;
    background: {Theme.BG_DARK};
    border-radius: 3px;
}}
QSlider::handle:horizontal {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 {Theme.COFFEE_MID}, stop:1 {Theme.COFFEE_DARK});
    border: 2px solid {Theme.BG_PANEL};
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 9px;
}}
QSlider::handle:horizontal:hover {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 {Theme.COFFEE}, stop:1 {Theme.COFFEE_DEEP});
}}
QSlider::sub-page:horizontal {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {Theme.COFFEE}, stop:1 {Theme.COFFEE_DARK});
    border-radius: 3px;
}}
QToolTip {{
    background-color: {Theme.COFFEE_DEEP};
    color: {Theme.TEXT_ON_DARK};
    border: none;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 11px;
}}
"""

class FilterType(Enum):
    PEAKING    = ("Peaking", "PK")
    LOW_SHELF  = ("Low Shelf", "LS")
    HIGH_SHELF = ("High Shelf", "HS")
    LOW_PASS   = ("Low Pass", "LP")
    HIGH_PASS  = ("High Pass", "HP")
    NOTCH      = ("Notch", "NT")
    ALL_PASS   = ("All Pass", "AP")
    
    @property
    def label(self): return self.value[0]
    @property
    def short(self): return self.value[1]

class Toast(QWidget):
    def __init__(self, parent, message, type_="info"):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        
        colors = {
            "info":    (Theme.COFFEE, Theme.TEXT_ON_DARK),
            "success": (Theme.SUCCESS, Theme.TEXT_ON_DARK),
            "warning": (Theme.WARNING, Theme.COFFEE_BLACK),
            "error":   (Theme.ERROR, Theme.TEXT_ON_DARK),
        }
        bg, fg = colors.get(type_, colors["info"])
        
        self.setStyleSheet(f"""
            QLabel {{
                background-color: {bg};
                color: {fg};
                padding: 10px 20px;
                border-radius: 10px;
                font-size: 12px;
                font-weight: 500;
            }}
        """)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        lbl = QLabel(message)
        layout.addWidget(lbl)
        
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(Theme.SHADOW_SOFT))
        self.setGraphicsEffect(shadow)
        
        self.adjustSize()
        self.move(20, parent.height() - self.height() - 80)

class Knob(QWidget):
    valueChanged = pyqtSignal(float)
    
    def __init__(self, min_val=0.0, max_val=1.0, value=0.5, label="", unit="", parent=None):
        super().__init__(parent)
        self.min_val = min_val
        self.max_val = max_val
        self._value = value
        self.label = label
        self.unit = unit
        self.setFixedSize(70, 90)
        self._drag_start = None
        
    @property
    def value(self): return self._value
    
    @value.setter
    def value(self, v):
        self._value = max(self.min_val, min(self.max_val, v))
        self.update()
    
    def _value_to_angle(self, v):
        norm = (v - self.min_val) / (self.max_val - self.min_val)
        return -135 + norm * 270
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start = event.position().y()
            
    def mouseMoveEvent(self, event):
        if self._drag_start is not None:
            delta = self._drag_start - event.position().y()
            self._drag_start = event.position().y()
            range_ = self.max_val - self.min_val
            step = range_ / 100.0
            new_val = self._value + delta * step
            self.value = new_val
            self.valueChanged.emit(self._value)
            
    def mouseReleaseEvent(self, event):
        self._drag_start = None
        
    def mouseDoubleClickEvent(self, event):
        self.value = (self.min_val + self.max_val) / 2
        self.valueChanged.emit(self._value)
        
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), 70
        
        cx, cy = w//2, 35
        r = 26
        
        p.setPen(QPen(QColor(Theme.BG_DARK), 4, cap=Qt.PenCapStyle.RoundCap))
        p.drawArc(QRectF(cx-r, cy-r, 2*r, 2*r), 225*16, -270*16)
        
        norm = (self._value - self.min_val) / (self.max_val - self.min_val)
        angle_span = -270 * norm
        grad = QConicalGradient(cx, cy, 225)
        grad.setColorAt(0, QColor(Theme.COFFEE_MID))
        grad.setColorAt(1, QColor(Theme.COFFEE_DEEP))
        p.setPen(QPen(QBrush(grad), 4, cap=Qt.PenCapStyle.RoundCap))
        p.drawArc(QRectF(cx-r, cy-r, 2*r, 2*r), 225*16, int(angle_span*16))
        
        knob_grad = QRadialGradient(cx-4, cy-4, r)
        knob_grad.setColorAt(0, QColor(Theme.BG_PANEL))
        knob_grad.setColorAt(1, QColor(Theme.BG_ELEVATED))
        p.setBrush(QBrush(knob_grad))
        p.setPen(QPen(QColor(Theme.BORDER), 1))
        p.drawEllipse(QRectF(cx-18, cy-18, 36, 36))
        
        angle = math.radians(self._value_to_angle(self._value))
        ix = cx + math.cos(angle) * 14
        iy = cy - math.sin(angle) * 14
        p.setPen(QPen(QColor(Theme.COFFEE_DARK), 2.5, cap=Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(cx, cy), QPointF(ix, iy))
        
        p.setPen(QColor(Theme.TEXT_PRIMARY))
        p.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        val_text = f"{self._value:.1f}{self.unit}" if self.unit else f"{self._value:.2f}"
        p.drawText(QRectF(0, h-5, w, 18), Qt.AlignmentFlag.AlignCenter, val_text)
        
        p.setPen(QColor(Theme.TEXT_SECONDARY))
        p.setFont(QFont("Segoe UI", 8))
        p.drawText(QRectF(0, 0, w, 16), Qt.AlignmentFlag.AlignCenter, self.label)

class VUMeter(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(120, 14)
        self._level = 0.0
        self._peak = 0.0
        
    def set_level(self, level):
        self._level = max(0.0, min(1.0, level))
        self._peak = max(self._peak * 0.95, self._level)
        self.update()
        
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(Theme.BG_DARK))
        p.drawRoundedRect(QRectF(0, 0, w, h), 4, 4)
        
        bar_w = self._level * (w - 4)
        grad = QLinearGradient(0, 0, w, 0)
        grad.setColorAt(0.0, QColor(Theme.COFFEE_MID))
        grad.setColorAt(0.7, QColor(Theme.COFFEE_DARK))
        grad.setColorAt(1.0, QColor(Theme.WARNING))
        p.setBrush(QBrush(grad))
        p.drawRoundedRect(QRectF(2, 2, bar_w, h-4), 3, 3)
        
        peak_x = 2 + self._peak * (w - 4)
        p.setPen(QPen(QColor(Theme.COFFEE_DEEP), 2))
        p.drawLine(QPointF(peak_x, 3), QPointF(peak_x, h-3))

class RealTimeEQEngine:
    def __init__(self, sample_rate=44100):
        self.sr = sample_rate
        self.channels = 2
        self.audio_data = np.zeros((0, 2), dtype=np.float32)
        self.pos = 0
        self.playing = False
        self.volume = 0.7
        self.speed = 1.0
        self.lock = threading.Lock()
        self.on_track_end = None
        self.loop_mode = 0
        
        self.spectrum_bins = np.zeros(128, dtype=np.float32)
        self.peak_level = 0.0
        
        self.pre_gain = 1.0
        self.output_gain = 1.0
        self.stereo_width = 1.0
        self.compressor_on = False
        self.compressor_threshold = 0.7
        self.compressor_ratio = 3.0
        
        self.sos_b = np.zeros((7, 3), dtype=np.float64)
        self.sos_b[:, 0] = 1.0
        self.sos_a = np.zeros((7, 3), dtype=np.float64)
        self.sos_a[:, 0] = 1.0
        self.zi = np.zeros((7, 2, 2), dtype=np.float64)
        
        self.band_enabled = [True] * 7
        self.band_solo = [False] * 7
        
        try:
            self.stream = sd.OutputStream(
                samplerate=self.sr,
                channels=self.channels,
                dtype='float32',
                blocksize=1024,
                callback=self._audio_callback
            )
            self.stream.start()
        except Exception as e:
            print(f"Audio Stream Error: {e}")

    def load_file(self, filepath: str) -> bool:
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        cmd = [
            ffmpeg_exe, "-nostdin", "-v", "error",
            "-i", filepath,
            "-f", "f32le", "-acodec", "pcm_f32le",
            "-ac", str(self.channels),
            "-ar", str(self.sr),
            "pipe:1"
        ]
        try:
            startupinfo = None
            if os.name == "nt":
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            proc = subprocess.run(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                startupinfo=startupinfo, check=True
            )
            raw = np.frombuffer(proc.stdout, dtype=np.float32)
            if len(raw) == 0: return False
            data = raw.reshape((-1, self.channels))
            with self.lock:
                self.audio_data = data
                self.pos = 0
                self.zi.fill(0.0)
            return True
        except Exception as e:
            print("FFmpeg decode error:", e)
            return False

    def _compute_band_coefficients(self, b):
        nx = b["x"]
        db = b["db"]
        q = max(0.3, b["q"])
        ftype = b.get("type", FilterType.PEAKING)
        
        freq = 20.0 * (1000.0 ** nx)
        freq = max(20.0, min(self.sr * 0.45, freq))
        
        A = 10.0 ** (db / 40.0)
        w0 = 2.0 * math.pi * freq / self.sr
        cos_w0 = math.cos(w0)
        sin_w0 = math.sin(w0)
        alpha = sin_w0 / (2.0 * q)
        
        if ftype == FilterType.PEAKING:
            b0 = 1.0 + alpha * A
            b1 = -2.0 * cos_w0
            b2 = 1.0 - alpha * A
            a0 = 1.0 + alpha / A
            a1 = -2.0 * cos_w0
            a2 = 1.0 - alpha / A
        elif ftype == FilterType.LOW_SHELF:
            sqrtA = math.sqrt(A)
            b0 = A * ((A+1) - (A-1)*cos_w0 + 2*sqrtA*alpha)
            b1 = 2*A * ((A-1) - (A+1)*cos_w0)
            b2 = A * ((A+1) - (A-1)*cos_w0 - 2*sqrtA*alpha)
            a0 = (A+1) + (A-1)*cos_w0 + 2*sqrtA*alpha
            a1 = -2 * ((A-1) + (A+1)*cos_w0)
            a2 = (A+1) + (A-1)*cos_w0 - 2*sqrtA*alpha
        elif ftype == FilterType.HIGH_SHELF:
            sqrtA = math.sqrt(A)
            b0 = A * ((A+1) + (A-1)*cos_w0 + 2*sqrtA*alpha)
            b1 = -2*A * ((A-1) + (A+1)*cos_w0)
            b2 = A * ((A+1) + (A-1)*cos_w0 - 2*sqrtA*alpha)
            a0 = (A+1) - (A-1)*cos_w0 + 2*sqrtA*alpha
            a1 = 2 * ((A-1) - (A+1)*cos_w0)
            a2 = (A+1) - (A-1)*cos_w0 - 2*sqrtA*alpha
        elif ftype == FilterType.LOW_PASS:
            b0 = (1 - cos_w0) / 2
            b1 = 1 - cos_w0
            b2 = (1 - cos_w0) / 2
            a0 = 1 + alpha
            a1 = -2 * cos_w0
            a2 = 1 - alpha
        elif ftype == FilterType.HIGH_PASS:
            b0 = (1 + cos_w0) / 2
            b1 = -(1 + cos_w0)
            b2 = (1 + cos_w0) / 2
            a0 = 1 + alpha
            a1 = -2 * cos_w0
            a2 = 1 - alpha
        elif ftype == FilterType.NOTCH:
            b0 = 1.0
            b1 = -2.0 * cos_w0
            b2 = 1.0
            a0 = 1 + alpha
            a1 = -2 * cos_w0
            a2 = 1 - alpha
        elif ftype == FilterType.ALL_PASS:
            b0 = 1 - alpha
            b1 = -2 * cos_w0
            b2 = 1 + alpha
            a0 = 1 + alpha
            a1 = -2 * cos_w0
            a2 = 1 - alpha
        else:
            return None, None
            
        return [b0/a0, b1/a0, b2/a0], [1.0, a1/a0, a2/a0]

    def update_bands(self, bands: list):
        new_b = np.zeros((7, 3), dtype=np.float64)
        new_a = np.zeros((7, 3), dtype=np.float64)
        new_b[:, 0] = 1.0
        new_a[:, 0] = 1.0
        
        for i, b in enumerate(bands[:7]):
            if abs(b["db"]) < 0.05 and b.get("type", FilterType.PEAKING) == FilterType.PEAKING:
                continue
            coeffs = self._compute_band_coefficients(b)
            if coeffs[0] is not None:
                new_b[i] = coeffs[0]
                new_a[i] = coeffs[1]
                
        with self.lock:
            self.sos_b = new_b
            self.sos_a = new_a

    def _process_biquads(self, block: np.ndarray) -> np.ndarray:
        y = block.astype(np.float64)
        
        any_solo = any(self.band_solo)
        
        if any_solo:
            y_solo = np.zeros_like(y)
            for b_idx in range(7):
                if not self.band_solo[b_idx]:
                    continue
                b = self.sos_b[b_idx]
                a = self.sos_a[b_idx]
                if b[0] == 1.0 and b[1] == 0.0 and b[2] == 0.0 and a[1] == 0.0 and a[2] == 0.0:
                    y_solo += y
                else:
                    tmp = np.zeros_like(y)
                    tmp[:, 0], self.zi[b_idx, 0] = lfilter(b, a, y[:, 0], zi=self.zi[b_idx, 0])
                    tmp[:, 1], self.zi[b_idx, 1] = lfilter(b, a, y[:, 1], zi=self.zi[b_idx, 1])
                    y_solo += tmp
            y = y_solo
        else:
            for b_idx in range(7):
                if not self.band_enabled[b_idx]:
                    continue
                b = self.sos_b[b_idx]
                a = self.sos_a[b_idx]
                if b[0] == 1.0 and b[1] == 0.0 and b[2] == 0.0 and a[1] == 0.0 and a[2] == 0.0:
                    continue
                y[:, 0], self.zi[b_idx, 0] = lfilter(b, a, y[:, 0], zi=self.zi[b_idx, 0])
                y[:, 1], self.zi[b_idx, 1] = lfilter(b, a, y[:, 1], zi=self.zi[b_idx, 1])
        
        return y.astype(np.float32)

    def _apply_compressor(self, block: np.ndarray) -> np.ndarray:
        if not self.compressor_on:
            return block
        mono = np.mean(np.abs(block), axis=1)
        env = np.maximum.reduceat(mono, np.arange(0, len(mono), 64))
        env = np.repeat(env, 64)[:len(mono)]
        gain = np.ones_like(env)
        mask = env > self.compressor_threshold
        gain[mask] = (self.compressor_threshold + 
                     (env[mask] - self.compressor_threshold) / self.compressor_ratio) / env[mask]
        gain = gain.reshape(-1, 1)
        return block * gain

    def _apply_stereo_width(self, block: np.ndarray) -> np.ndarray:
        mid = (block[:, 0] + block[:, 1]) * 0.5
        side = (block[:, 0] - block[:, 1]) * 0.5
        side *= self.stereo_width
        out = np.zeros_like(block)
        out[:, 0] = mid + side
        out[:, 1] = mid - side
        return out

    def _audio_callback(self, outdata, frames, time_info, status):
        with self.lock:
            if not self.playing or len(self.audio_data) == 0:
                outdata.fill(0)
                self.spectrum_bins *= 0.85
                self.peak_level *= 0.9
                return

            total_len = len(self.audio_data)
            if self.pos >= total_len:
                outdata.fill(0)
                self.playing = False
                if self.loop_mode == 1:
                    self.pos = 0
                    self.zi.fill(0.0)
                    self.playing = True
                elif self.on_track_end:
                    threading.Thread(target=self.on_track_end, daemon=True).start()
                if not self.playing:
                    return

            if abs(self.speed - 1.0) < 0.01:
                end = min(self.pos + frames, total_len)
                chunk = self.audio_data[self.pos:end].copy()
                self.pos = end
                if len(chunk) < frames:
                    pad = np.zeros((frames - len(chunk), self.channels), dtype=np.float32)
                    chunk = np.vstack((chunk, pad))
            else:
                step = self.speed
                indices = self.pos + np.arange(frames) * step
                valid = indices < total_len
                int_idx = np.clip(indices.astype(np.int64), 0, total_len - 1)
                chunk = self.audio_data[int_idx].copy()
                chunk[~valid] = 0.0
                self.pos = int(self.pos + frames * step)

            filtered = chunk * self.pre_gain
            filtered = self._process_biquads(filtered)
            filtered = self._apply_stereo_width(filtered)
            filtered = self._apply_compressor(filtered)
            filtered = filtered * self.volume * self.output_gain
            
            filtered = np.tanh(filtered)
            
            peak = float(np.max(np.abs(filtered)))
            self.peak_level = max(self.peak_level * 0.95, peak)
            
            outdata[:] = filtered
            
            mono = np.mean(filtered, axis=1)
            window = np.hanning(len(mono))
            fft_mag = np.abs(np.fft.rfft(mono * window))
            freqs = np.fft.rfftfreq(len(mono), 1.0 / self.sr)
            
            bins = np.zeros(128, dtype=np.float32)
            for i in range(128):
                f_low = 20.0 * (1000.0 ** (i / 128.0))
                f_high = 20.0 * (1000.0 ** ((i + 1) / 128.0))
                mask = (freqs >= f_low) & (freqs < f_high)
                if np.any(mask):
                    val = np.mean(fft_mag[mask]) / 25.0
                    bins[i] = min(1.0, val)
            
            self.spectrum_bins = np.maximum(bins, self.spectrum_bins * 0.7)

    def play(self):
        with self.lock:
            if len(self.audio_data) > 0:
                self.playing = True

    def pause(self):
        with self.lock:
            self.playing = False

    def set_position_ms(self, ms: int):
        with self.lock:
            sample = int((ms / 1000.0) * self.sr)
            self.pos = max(0, min(len(self.audio_data), sample))
            self.zi.fill(0.0)

    def get_position_ms(self) -> int:
        with self.lock:
            return int((self.pos / self.sr) * 1000)

    def get_duration_ms(self) -> int:
        with self.lock:
            return int((len(self.audio_data) / self.sr) * 1000)

    def close(self):
        if hasattr(self, 'stream') and self.stream:
            self.stream.stop()
            self.stream.close()

class ParametricEQCanvas(QWidget):
    bands_changed = pyqtSignal(list)
    
    def __init__(self, eq_engine: RealTimeEQEngine, parent=None):
        super().__init__(parent)
        self.eq_engine = eq_engine
        self.setMinimumSize(640, 280)
        self.setMouseTracking(True)
        
        self.band_colors = [QColor(c) for c in Theme.BAND_COLORS]
        
        self.bands = [
            {"x": 0.08, "db": 0.0, "q": 1.2, "type": FilterType.HIGH_PASS,  "color": self.band_colors[0], "label": "SUB",       "hz": "35 Hz"},
            {"x": 0.20, "db": 0.0, "q": 1.4, "type": FilterType.PEAKING,    "color": self.band_colors[1], "label": "BASS",      "hz": "80 Hz"},
            {"x": 0.35, "db": 0.0, "q": 1.5, "type": FilterType.PEAKING,    "color": self.band_colors[2], "label": "LOW MID",   "hz": "225 Hz"},
            {"x": 0.50, "db": 0.0, "q": 1.5, "type": FilterType.PEAKING,    "color": self.band_colors[3], "label": "MID",       "hz": "632 Hz"},
            {"x": 0.65, "db": 0.0, "q": 1.5, "type": FilterType.PEAKING,    "color": self.band_colors[4], "label": "HI MID",    "hz": "1.8 kHz"},
            {"x": 0.80, "db": 0.0, "q": 1.4, "type": FilterType.PEAKING,    "color": self.band_colors[5], "label": "PRESENCE",  "hz": "5.0 kHz"},
            {"x": 0.92, "db": 0.0, "q": 1.2, "type": FilterType.LOW_SHELF,  "color": self.band_colors[6], "label": "AIR",       "hz": "11.5 kHz"},
        ]
        self.max_db = 18.0
        self.selected_idx = -1
        self.hovered_idx = -1
        self.show_rta = True
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(33)
        
    def x_to_hz_str(self, nx: float) -> str:
        hz = 20.0 * (1000.0 ** nx)
        return f"{hz / 1000:.1f} kHz" if hz >= 1000 else f"{int(hz)} Hz"
        
    def db_to_y(self, db: float) -> float:
        h = self.height()
        pad = 24
        usable_h = h - pad * 2
        norm = 0.5 - (db / (2.0 * self.max_db))
        return pad + norm * usable_h
        
    def y_to_db(self, y: float) -> float:
        h = self.height()
        pad = 24
        usable_h = h - pad * 2
        norm = (y - pad) / usable_h
        db = (0.5 - norm) * (2.0 * self.max_db)
        return max(-self.max_db, min(self.max_db, db))
        
    def get_band_pos(self, idx: int) -> QPointF:
        b = self.bands[idx]
        return QPointF(b["x"] * self.width(), self.db_to_y(b["db"]))
        
    def evaluate_curve_db(self, nx: float) -> float:
        total_db = 0.0
        for i, b in enumerate(self.bands):
            if not self.eq_engine.band_enabled[i]:
                continue
            dist = (nx - b["x"]) * (3.5 * b["q"])
            total_db += b["db"] * math.exp(-(dist * dist))
        return max(-self.max_db, min(self.max_db, total_db))
        
    def _notify_change(self):
        self.eq_engine.update_bands(self.bands)
        self.bands_changed.emit(self.bands)
        self.update()
        
    def set_preset(self, values_db: list):
        default_x = [0.08, 0.20, 0.35, 0.50, 0.65, 0.80, 0.92]
        for i, db in enumerate(values_db):
            if i < len(self.bands):
                self.bands[i]["x"] = default_x[i]
                self.bands[i]["db"] = float(db)
                self.bands[i]["q"] = 1.4
                self.bands[i]["hz"] = self.x_to_hz_str(default_x[i])
        self._notify_change()
        
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position()
            for i in range(len(self.bands)):
                bp = self.get_band_pos(i)
                if math.hypot(pos.x() - bp.x(), pos.y() - bp.y()) <= 16:
                    self.selected_idx = i
                    self.update()
                    break
        elif event.button() == Qt.MouseButton.RightButton:
            pos = event.position()
            for i in range(len(self.bands)):
                bp = self.get_band_pos(i)
                if math.hypot(pos.x() - bp.x(), pos.y() - bp.y()) <= 16:
                    self.bands[i]["db"] = 0.0
                    self.bands[i]["q"] = 1.4
                    self._notify_change()
                    break
                    
    def mouseMoveEvent(self, event):
        pos = event.position()
        if self.selected_idx != -1:
            nx = max(0.03, min(0.97, pos.x() / self.width()))
            db = self.y_to_db(pos.y())
            self.bands[self.selected_idx]["x"] = nx
            self.bands[self.selected_idx]["db"] = db
            self.bands[self.selected_idx]["hz"] = self.x_to_hz_str(nx)
            self._notify_change()
        else:
            prev_hover = self.hovered_idx
            self.hovered_idx = -1
            for i in range(len(self.bands)):
                bp = self.get_band_pos(i)
                if math.hypot(pos.x() - bp.x(), pos.y() - bp.y()) <= 16:
                    self.hovered_idx = i
                    self.setCursor(Qt.CursorShape.OpenHandCursor)
                    break
            if self.hovered_idx == -1:
                self.setCursor(Qt.CursorShape.ArrowCursor)
            if prev_hover != self.hovered_idx:
                self.update()
                
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.selected_idx != -1:
            self.selected_idx = -1
            self.update()
            
    def wheelEvent(self, event):
        target = self.selected_idx if self.selected_idx != -1 else self.hovered_idx
        if target != -1:
            delta = event.angleDelta().y() / 120.0
            new_q = self.bands[target]["q"] + delta * 0.25
            self.bands[target]["q"] = max(0.5, min(5.0, new_q))
            self._notify_change()
            
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        
        bg_grad = QLinearGradient(0, 0, 0, h)
        bg_grad.setColorAt(0.0, QColor(Theme.BG_PANEL))
        bg_grad.setColorAt(1.0, QColor(Theme.BG_ELEVATED))
        p.fillRect(QRectF(0, 0, w, h), bg_grad)
        
        if self.show_rta:
            bins = self.eq_engine.spectrum_bins
            bars = len(bins)
            bar_w = w / bars
            for i in range(bars):
                energy = float(bins[i])
                if energy > 0.01:
                    bar_h = energy * (h - 20)
                    grad = QLinearGradient(0, h, 0, h - bar_h)
                    grad.setColorAt(0.0, QColor(Theme.COFFEE_LIGHT))
                    grad.setColorAt(0.6, QColor(Theme.COFFEE_MID))
                    grad.setColorAt(1.0, QColor(Theme.COFFEE_DARK))
                    p.setOpacity(0.25)
                    p.fillRect(QRectF(i * bar_w, h - bar_h, bar_w - 0.5, bar_h), grad)
                    p.setOpacity(1.0)
        
        freq_marks = [
            (0.08, "35Hz"), (0.20, "80Hz"), (0.35, "225Hz"), 
            (0.50, "630Hz"), (0.65, "1.8k"), (0.80, "5k"), (0.92, "11.5k")
        ]
        p.setFont(QFont("Segoe UI", 8))
        for fx, flabel in freq_marks:
            x = fx * w
            p.setPen(QPen(QColor(Theme.BORDER), 1))
            p.drawLine(QPointF(x, 0), QPointF(x, h))
            p.setPen(QColor(Theme.TEXT_TERTIARY))
            p.drawText(QPointF(x + 4, h - 6), flabel)
            
        for db in (-12, -6, 0, 6, 12):
            y = self.db_to_y(db)
            if db == 0:
                p.setPen(QPen(QColor(Theme.COFFEE_MID), 1.5, Qt.PenStyle.DashLine))
            else:
                p.setPen(QPen(QColor(Theme.BORDER), 1, Qt.PenStyle.DotLine))
            p.drawLine(QPointF(0, y), QPointF(w, y))
            p.setPen(QColor(Theme.TEXT_TERTIARY))
            p.drawText(QPointF(6, y - 3), f"{db:+d}dB" if db != 0 else "0dB")
            
        path = QPainterPath()
        fill_path = QPainterPath()
        zero_y = self.db_to_y(0)
        steps = 200
        for s in range(steps + 1):
            nx = s / steps
            x = nx * w
            y = self.db_to_y(self.evaluate_curve_db(nx))
            if s == 0:
                path.moveTo(x, y)
                fill_path.moveTo(x, zero_y)
                fill_path.lineTo(x, y)
            else:
                path.lineTo(x, y)
                fill_path.lineTo(x, y)
        fill_path.lineTo(w, zero_y)
        fill_path.closeSubpath()
        
        curve_grad = QLinearGradient(0, 0, w, 0)
        for b in self.bands:
            c = QColor(b["color"])
            c.setAlpha(50)
            curve_grad.setColorAt(b["x"], c)
        p.fillPath(fill_path, curve_grad)
        
        line_grad = QLinearGradient(0, 0, w, 0)
        for b in self.bands:
            line_grad.setColorAt(b["x"], b["color"])
        p.setPen(QPen(line_grad, 2.5))
        p.drawPath(path)
        
        for i, b in enumerate(self.bands):
            bp = self.get_band_pos(i)
            color = b["color"]
            is_active = (i == self.selected_idx or i == self.hovered_idx)
            enabled = self.eq_engine.band_enabled[i]
            
            if not enabled:
                color = QColor(color)
                color.setAlpha(80)
            
            if is_active and enabled:
                glow = QColor(color)
                glow.setAlpha(80)
                p.setBrush(glow)
                p.setPen(Qt.PenStyle.NoPen)
                p.drawEllipse(bp, 20, 20)
            
            p.setBrush(QColor(Theme.BG_PANEL))
            p.setPen(QPen(color, 2.5))
            p.drawEllipse(bp, 12, 12)
            
            p.setBrush(color)
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(bp, 4, 4)
            
            p.setPen(QColor(Theme.TEXT_PRIMARY))
            p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            p.drawText(QRectF(bp.x() - 12, bp.y() - 12, 24, 24), 
                      Qt.AlignmentFlag.AlignCenter, str(i + 1))
            
            if is_active:
                type_label = b.get("type", FilterType.PEAKING).short
                tip = f"{b['label']} • {type_label} • {b['hz']} • {b['db']:+.1f} dB • Q:{b['q']:.1f}"
                
                metrics = p.fontMetrics()
                text_w = metrics.horizontalAdvance(tip) + 16
                tx = min(w - text_w - 8, max(8, bp.x() - text_w/2))
                ty = max(20, bp.y() - 24)
                
                p.setBrush(QColor(Theme.BG_PANEL))
                p.setPen(QPen(color, 1))
                p.drawRoundedRect(QRectF(tx, ty - 14, text_w, 20), 5, 5)
                
                p.setPen(color)
                p.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
                p.drawText(QPointF(tx + 8, ty), tip)
                
        p.end()

class EditSoundWindow(QWidget):
    volume_changed = pyqtSignal(float)
    speed_changed = pyqtSignal(float)
    
    def __init__(self, eq_engine: RealTimeEQEngine, parent_window=None):
        super().__init__()
        self.eq_engine = eq_engine
        self.parent_window = parent_window
        self.setWindowTitle("Parametric EQ 2 — Premium")
        self.resize(820, 620)
        self.undo_stack = []
        self.redo_stack = []
        
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {Theme.BG_MAIN};
                color: {Theme.TEXT_PRIMARY};
            }}
            QLabel {{
                color: {Theme.TEXT_PRIMARY};
            }}
            QComboBox, QPushButton {{
                background-color: {Theme.BG_PANEL};
                border: 1px solid {Theme.BORDER};
                border-radius: 8px;
                padding: 7px 14px;
                color: {Theme.TEXT_PRIMARY};
                font-weight: 500;
            }}
            QComboBox:hover, QPushButton:hover {{
                background-color: {Theme.BG_ELEVATED};
                border-color: {Theme.COFFEE_MID};
            }}
            QPushButton:pressed {{
                background-color: {Theme.ACCENT_CREAM};
            }}
        """)
        
        self.presets = {
            "Default (Flat)": [0, 0, 0, 0, 0, 0, 0],
            "808 & Sub Bass": [15, 11, 2, -2, 0, 3, 5],
            "Club / EDM": [11, 7, -3, -4, 3, 8, 11],
            "Hard Trap / Phonk": [18, 12, -5, -3, 5, 10, 13],
            "Vocal Presence": [-7, -3, 0, 6, 9, 6, 3],
            "Radio / Lo-Fi": [-18, -14, 5, 10, 5, -14, -18],
            "Warm Vinyl": [-3, 2, 4, 2, -1, 3, 6],
            "Podcast Voice": [-12, -6, 2, 8, 6, 3, -2],
            "Cinematic": [8, 4, -2, 0, 2, 6, 10],
        }
        
        self._build_ui()
        
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(14)
        
        top_bar = QHBoxLayout()
        
        title_lbl = QLabel("✦ PARAMETRIC EQ 2")
        title_lbl.setStyleSheet(f"""
            font-weight: 700; font-size: 15px; 
            color: {Theme.COFFEE_DEEP}; letter-spacing: 2px;
        """)
        top_bar.addWidget(title_lbl)
        
        hint_lbl = QLabel("ЛКМ: двигать  ·  Колёсико: Q  ·  ПКМ: сброс")
        hint_lbl.setStyleSheet(f"color: {Theme.TEXT_TERTIARY}; font-size: 11px;")
        top_bar.addWidget(hint_lbl)
        top_bar.addStretch(1)
        
        undo_btn = QPushButton("↶")
        undo_btn.setFixedSize(32, 32)
        undo_btn.setToolTip("Отменить")
        undo_btn.clicked.connect(self._undo)
        
        redo_btn = QPushButton("↷")
        redo_btn.setFixedSize(32, 32)
        redo_btn.setToolTip("Повторить")
        redo_btn.clicked.connect(self._redo)
        
        top_bar.addWidget(undo_btn)
        top_bar.addWidget(redo_btn)
        
        self.preset_box = QComboBox()
        self.preset_box.addItems(self.presets.keys())
        self.preset_box.currentTextChanged.connect(self._apply_preset)
        top_bar.addWidget(self.preset_box)
        
        save_btn = QPushButton("💾 Сохранить")
        save_btn.clicked.connect(self._save_preset)
        top_bar.addWidget(save_btn)
        
        load_btn = QPushButton("📂 Загрузить")
        load_btn.clicked.connect(self._load_preset)
        top_bar.addWidget(load_btn)
        
        reset_btn = QPushButton("Сброс")
        reset_btn.clicked.connect(lambda: self.preset_box.setCurrentText("Default (Flat)"))
        top_bar.addWidget(reset_btn)
        
        root.addLayout(top_bar)
        
        canvas_frame = QFrame()
        canvas_frame.setStyleSheet(f"""
            border: 1px solid {Theme.BORDER}; 
            border-radius: 12px; 
            background-color: {Theme.BG_PANEL};
        """)
        frame_layout = QVBoxLayout(canvas_frame)
        frame_layout.setContentsMargins(4, 4, 4, 4)
        
        self.eq_canvas = ParametricEQCanvas(self.eq_engine)
        self.eq_canvas.bands_changed.connect(self._on_bands_changed)
        frame_layout.addWidget(self.eq_canvas, 1)
        root.addWidget(canvas_frame, 1)
        
        bands_row = QHBoxLayout()
        bands_row.setSpacing(6)
        self.band_badges = []
        self.band_type_boxes = []
        self.band_bypass_btns = []
        self.band_solo_btns = []
        
        for i, b in enumerate(self.eq_canvas.bands):
            badge = QFrame()
            badge.setStyleSheet(f"""
                QFrame {{
                    background-color: {Theme.BG_ELEVATED};
                    border-top: 3px solid {b['color'].name()};
                    border-radius: 8px;
                    padding: 4px;
                }}
            """)
            badge_layout = QVBoxLayout(badge)
            badge_layout.setContentsMargins(6, 4, 6, 6)
            badge_layout.setSpacing(4)
            
            lbl = QLabel(f"{i+1}. {b['label']}\n0.0 dB")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet(f"""
                background: transparent;
                font-size: 10px;
                color: {Theme.TEXT_SECONDARY};
                font-weight: 500;
                border: none;
            """)
            badge_layout.addWidget(lbl)
            
            type_box = QComboBox()
            for ft in FilterType:
                type_box.addItem(ft.label, ft)
            type_box.setCurrentText(b["type"].label)
            type_box.setStyleSheet(f"""
                QComboBox {{
                    font-size: 9px;
                    padding: 3px 6px;
                    min-width: 0px;
                    border-radius: 5px;
                }}
            """)
            type_box.currentIndexChanged.connect(
                lambda idx, band_idx=i: self._on_type_changed(band_idx, idx)
            )
            badge_layout.addWidget(type_box)
            self.band_type_boxes.append(type_box)
            
            btn_row = QHBoxLayout()
            btn_row.setSpacing(3)
            
            bypass_btn = QPushButton("B")
            bypass_btn.setCheckable(True)
            bypass_btn.setFixedSize(22, 22)
            bypass_btn.setToolTip("Bypass")
            bypass_btn.setStyleSheet(f"""
                QPushButton {{
                    font-size: 9px; font-weight: bold;
                    border-radius: 4px;
                    padding: 0;
                }}
                QPushButton:checked {{
                    background-color: {Theme.WARNING};
                    color: white;
                }}
            """)
            bypass_btn.clicked.connect(
                lambda checked, band_idx=i: self._on_bypass(band_idx, checked)
            )
            btn_row.addWidget(bypass_btn)
            self.band_bypass_btns.append(bypass_btn)
            
            solo_btn = QPushButton("S")
            solo_btn.setCheckable(True)
            solo_btn.setFixedSize(22, 22)
            solo_btn.setToolTip("Solo")
            solo_btn.setStyleSheet(f"""
                QPushButton {{
                    font-size: 9px; font-weight: bold;
                    border-radius: 4px;
                    padding: 0;
                }}
                QPushButton:checked {{
                    background-color: {Theme.SUCCESS};
                    color: white;
                }}
            """)
            solo_btn.clicked.connect(
                lambda checked, band_idx=i: self._on_solo(band_idx, checked)
            )
            btn_row.addWidget(solo_btn)
            self.band_solo_btns.append(solo_btn)
            
            badge_layout.addLayout(btn_row)
            
            bands_row.addWidget(badge)
            self.band_badges.append((badge, lbl))
            
        root.addLayout(bands_row)
        
        master_frame = QFrame()
        master_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Theme.BG_PANEL};
                border: 1px solid {Theme.BORDER};
                border-radius: 12px;
            }}
        """)
        master_layout = QHBoxLayout(master_frame)
        master_layout.setContentsMargins(16, 12, 16, 12)
        
        self.pre_gain_knob = Knob(-12, 12, 0, "PRE GAIN", "dB")
        self.pre_gain_knob.valueChanged.connect(self._on_pre_gain)
        master_layout.addWidget(self.pre_gain_knob)
        
        self.out_gain_knob = Knob(-12, 12, 0, "OUTPUT", "dB")
        self.out_gain_knob.valueChanged.connect(self._on_out_gain)
        master_layout.addWidget(self.out_gain_knob)
        
        self.width_knob = Knob(0, 2, 1, "WIDTH", "x")
        self.width_knob.valueChanged.connect(self._on_width)
        master_layout.addWidget(self.width_knob)
        
        vu_container = QVBoxLayout()
        vu_lbl = QLabel("OUTPUT")
        vu_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        vu_lbl.setStyleSheet(f"color: {Theme.TEXT_TERTIARY}; font-size: 9px; font-weight: 600;")
        self.vu_meter = VUMeter()
        vu_container.addWidget(vu_lbl)
        vu_container.addWidget(self.vu_meter)
        master_layout.addLayout(vu_container)
        
        comp_container = QVBoxLayout()
        comp_lbl = QLabel("COMPRESSOR")
        comp_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        comp_lbl.setStyleSheet(f"color: {Theme.TEXT_TERTIARY}; font-size: 9px; font-weight: 600;")
        self.comp_btn = QPushButton("OFF")
        self.comp_btn.setCheckable(True)
        self.comp_btn.setFixedSize(70, 32)
        self.comp_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.BG_ELEVATED};
                border: 1px solid {Theme.BORDER};
                border-radius: 6px;
                font-weight: 600;
                font-size: 11px;
            }}
            QPushButton:checked {{
                background-color: {Theme.COFFEE};
                color: white;
                border-color: {Theme.COFFEE_DARK};
            }}
        """)
        self.comp_btn.clicked.connect(self._on_compressor)
        comp_container.addWidget(comp_lbl)
        comp_container.addWidget(self.comp_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        master_layout.addLayout(comp_container)
        
        master_layout.addStretch(1)
        
        vol_container = QVBoxLayout()
        vol_lbl = QLabel("MASTER VOLUME")
        vol_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        vol_lbl.setStyleSheet(f"color: {Theme.TEXT_TERTIARY}; font-size: 9px; font-weight: 600;")
        self.vol_slider = QSlider(Qt.Orientation.Horizontal)
        self.vol_slider.setRange(0, 150)
        self.vol_slider.setValue(70)
        self.vol_slider.setFixedWidth(200)
        self.vol_val = QLabel("70%")
        self.vol_val.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.vol_val.setStyleSheet(f"color: {Theme.COFFEE_DARK}; font-weight: 700; font-size: 12px;")
        self.vol_slider.valueChanged.connect(self._on_vol)
        vol_container.addWidget(vol_lbl)
        vol_container.addWidget(self.vol_slider)
        vol_container.addWidget(self.vol_val)
        master_layout.addLayout(vol_container)
        
        speed_container = QVBoxLayout()
        speed_lbl = QLabel("TEMPO")
        speed_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        speed_lbl.setStyleSheet(f"color: {Theme.TEXT_TERTIARY}; font-size: 9px; font-weight: 600;")
        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(50, 200)
        self.speed_slider.setValue(100)
        self.speed_slider.setFixedWidth(200)
        self.speed_val = QLabel("1.0x")
        self.speed_val.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.speed_val.setStyleSheet(f"color: {Theme.COFFEE_DARK}; font-weight: 700; font-size: 12px;")
        self.speed_slider.valueChanged.connect(self._on_speed)
        speed_container.addWidget(speed_lbl)
        speed_container.addWidget(self.speed_slider)
        speed_container.addWidget(self.speed_val)
        master_layout.addLayout(speed_container)
        
        root.addWidget(master_frame)
        
        self.vu_timer = QTimer(self)
        self.vu_timer.timeout.connect(self._update_vu)
        self.vu_timer.start(50)
        
    def _save_state(self):
        state = []
        for b in self.eq_canvas.bands:
            state.append({
                "x": b["x"], "db": b["db"], "q": b["q"],
                "type": b["type"].name
            })
        self.undo_stack.append(state)
        if len(self.undo_stack) > 30:
            self.undo_stack.pop(0)
        self.redo_stack.clear()
        
    def _undo(self):
        if not self.undo_stack: return
        current = []
        for b in self.eq_canvas.bands:
            current.append({
                "x": b["x"], "db": b["db"], "q": b["q"],
                "type": b["type"].name
            })
        self.redo_stack.append(current)
        state = self.undo_stack.pop()
        self._restore_state(state)
        
    def _redo(self):
        if not self.redo_stack: return
        current = []
        for b in self.eq_canvas.bands:
            current.append({
                "x": b["x"], "db": b["db"], "q": b["q"],
                "type": b["type"].name
            })
        self.undo_stack.append(current)
        state = self.redo_stack.pop()
        self._restore_state(state)
        
    def _restore_state(self, state):
        for i, s in enumerate(state):
            if i < len(self.eq_canvas.bands):
                self.eq_canvas.bands[i]["x"] = s["x"]
                self.eq_canvas.bands[i]["db"] = s["db"]
                self.eq_canvas.bands[i]["q"] = s["q"]
                self.eq_canvas.bands[i]["type"] = FilterType[s["type"]]
                self.eq_canvas.bands[i]["hz"] = self.eq_canvas.x_to_hz_str(s["x"])
                self.band_type_boxes[i].setCurrentText(FilterType[s["type"]].label)
        self.eq_canvas._notify_change()
        
    def _on_bands_changed(self, bands):
        for i, b in enumerate(bands):
            badge, lbl = self.band_badges[i]
            lbl.setText(f"{i+1}. {b['label']}\n{b['db']:+.1f} dB")
        
    def _on_type_changed(self, band_idx, type_idx):
        self._save_state()
        ftype = list(FilterType)[type_idx]
        self.eq_canvas.bands[band_idx]["type"] = ftype
        self.eq_canvas._notify_change()
        
    def _on_bypass(self, band_idx, checked):
        self.eq_engine.band_enabled[band_idx] = not checked
        
    def _on_solo(self, band_idx, checked):
        self.eq_engine.band_solo[band_idx] = checked
        
    def _apply_preset(self, name: str):
        if name in self.presets:
            self._save_state()
            self.eq_canvas.set_preset(self.presets[name])
            
    def _on_pre_gain(self, val):
        db = val
        self.eq_engine.pre_gain = 10.0 ** (db / 20.0)
        
    def _on_out_gain(self, val):
        db = val
        self.eq_engine.output_gain = 10.0 ** (db / 20.0)
        
    def _on_width(self, val):
        self.eq_engine.stereo_width = val
        
    def _on_compressor(self, checked):
        self.eq_engine.compressor_on = checked
        self.comp_btn.setText("ON" if checked else "OFF")
        
    def _on_vol(self, val: int):
        self.vol_val.setText(f"{val}%")
        self.volume_changed.emit(val / 100.0)
        
    def _on_speed(self, val: int):
        rate = val / 100.0
        self.speed_val.setText(f"{rate:.2f}x")
        self.speed_changed.emit(rate)
        
    def _update_vu(self):
        self.vu_meter.set_level(self.eq_engine.peak_level)
        
    def _save_preset(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить пресет", "preset.eqpreset", "EQ Preset (*.eqpreset)"
        )
        if not path: return
        data = []
        for b in self.eq_canvas.bands:
            data.append({
                "x": b["x"], "db": b["db"], "q": b["q"],
                "type": b["type"].name, "label": b["label"]
            })
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        if self.parent_window:
            Toast(self.parent_window, "Пресет сохранён ✓", "success")
            
    def _load_preset(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Загрузить пресет", "", "EQ Preset (*.eqpreset)"
        )
        if not path: return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._save_state()
            for i, d in enumerate(data):
                if i < len(self.eq_canvas.bands):
                    self.eq_canvas.bands[i]["x"] = d["x"]
                    self.eq_canvas.bands[i]["db"] = d["db"]
                    self.eq_canvas.bands[i]["q"] = d["q"]
                    self.eq_canvas.bands[i]["type"] = FilterType[d["type"]]
                    self.eq_canvas.bands[i]["hz"] = self.eq_canvas.x_to_hz_str(d["x"])
                    self.band_type_boxes[i].setCurrentText(FilterType[d["type"]].label)
            self.eq_canvas._notify_change()
            if self.parent_window:
                Toast(self.parent_window, "Пресет загружен ✓", "success")
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", f"Не удалось загрузить пресет:\n{e}")

class PlaylistWindow(QWidget):
    track_selected = pyqtSignal(int)
    
    def __init__(self, tracks: list, add_callback):
        super().__init__()
        self.setWindowTitle("Плейлист")
        self.resize(480, 450)
        self.tracks = tracks
        self.add_callback = add_callback
        
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {Theme.BG_MAIN};
                color: {Theme.TEXT_PRIMARY};
            }}
            QPushButton {{
                background-color: {Theme.COFFEE};
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background-color: {Theme.COFFEE_DARK};
            }}
        """)
        
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)
        
        title = QLabel("♫ ПЛЕЙЛИСТ")
        title.setStyleSheet(f"""
            font-size: 14px; font-weight: 700; 
            color: {Theme.COFFEE_DEEP}; letter-spacing: 2px;
        """)
        root.addWidget(title)
        
        self.list = QListWidget()
        root.addWidget(self.list, 1)
        
        add_btn = QPushButton("+ Добавить файлы…")
        root.addWidget(add_btn)
        add_btn.clicked.connect(self.add_callback)
        
        self.list.itemDoubleClicked.connect(
            lambda item: self.track_selected.emit(self.list.row(item))
        )
        self.refresh_list()
        
    def refresh_list(self, current_index=-1):
        self.list.clear()
        for url in self.tracks:
            name = Path(url.toLocalFile()).name
            item = QListWidgetItem(name)
            self.list.addItem(item)
        if 0 <= current_index < self.list.count():
            self.list.setCurrentRow(current_index)

class CopyOfAIMP(QMainWindow):
    track_ended_signal = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self.editSound = None
        self.playlistWindow = None
        self.tracks: list = []
        self.index = -1
        self.is_seeking = False
        self.loop_mode = 0
        self._play_pulse = 0
        
        self.createWindow()
        self.makeCSV()
        self.componentsINIT()
        self.create_menu()
        self.init_main_ui()
        self.connect_signals()
        
    def createWindow(self):
        self.setWindowTitle('☕ Coffee Player')
        self.resize(820, 680)
        self.setStyleSheet(GLOBAL_STYLES)
        
    def makeCSV(self):
        if not os.path.exists("playlist.csv"):
            with open("playlist.csv", "w", encoding="utf-8-sig", newline="") as f:
                csv.writer(f).writerow(["дата", "название", "статус"])
                
    def componentsINIT(self):
        self.eq_engine = RealTimeEQEngine(sample_rate=44100)
        self.eq_engine.on_track_end = self.track_ended_signal.emit
        self.meta_player = QMediaPlayer(self)
        self.meta_audio = QAudioOutput(self)
        self.meta_audio.setVolume(0.0)
        self.meta_player.setAudioOutput(self.meta_audio)
        self.ui_timer = QTimer(self)
        self.ui_timer.setInterval(200)
        self.ui_timer.timeout.connect(self.update_time_ui)
        self.ui_timer.start()
        
    def create_menu(self):
        menu_bar = self.menuBar()
        
        file_menu = menu_bar.addMenu("Файл")
        
        open_action = QAction("➕  Добавить треки…", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.add_files)
        file_menu.addAction(open_action)
        
        playlist_action = QAction("☰  Открыть плейлист", self)
        playlist_action.setShortcut("Ctrl+P")
        playlist_action.triggered.connect(self.openPlaylistWindow)
        file_menu.addAction(playlist_action)
        
        eq_action = QAction("🎚  Эквалайзер", self)
        eq_action.setShortcut("Ctrl+E")
        eq_action.triggered.connect(self.openEditWindow)
        file_menu.addAction(eq_action)
        
        file_menu.addSeparator()
        
        quit_action = QAction("Выход", self)
        quit_action.setShortcut("Ctrl+Q")
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)
        
        view_menu = menu_bar.addMenu("Вид")
        fullscreen_action = QAction("Полный экран", self, checkable=True)
        fullscreen_action.setShortcut("F11")
        fullscreen_action.triggered.connect(self.toggle_fullscreen)
        view_menu.addAction(fullscreen_action)
        
    def init_main_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(40, 24, 40, 24)
        root.setSpacing(18)
        
        cover_container = QWidget()
        cover_container.setFixedSize(300, 300)
        cover_layout = QVBoxLayout(cover_container)
        cover_layout.setContentsMargins(0, 0, 0, 0)
        
        self.cover_label = QLabel()
        self.cover_label.setFixedSize(300, 300)
        self.cover_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(40)
        shadow.setOffset(0, 12)
        shadow.setColor(QColor(Theme.SHADOW_SOFT))
        self.cover_label.setGraphicsEffect(shadow)
        
        self.set_default_cover()
        cover_layout.addWidget(self.cover_label)
        root.addWidget(cover_container, alignment=Qt.AlignmentFlag.AlignCenter)
        
        title_box = QVBoxLayout()
        title_box.setSpacing(6)
        
        self.info = QLabel("Трек не выбран")
        self.info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.info.setWordWrap(True)
        self.info.setStyleSheet(f"""
            QLabel {{
                font-size: 24px;
                font-weight: 700;
                color: {Theme.COFFEE_BLACK};
                padding: 0 20px;
            }}
        """)
        
        self.artist_label = QLabel("Добавьте аудиофайлы для воспроизведения")
        self.artist_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.artist_label.setStyleSheet(f"""
            QLabel {{
                font-size: 14px;
                color: {Theme.TEXT_SECONDARY};
                font-weight: 500;
            }}
        """)
        
        title_box.addWidget(self.info)
        title_box.addWidget(self.artist_label)
        root.addLayout(title_box)
        
        root.addStretch(1)
        
        time_row = QHBoxLayout()
        time_row.setSpacing(14)
        
        self.time_current = QLabel("00:00")
        self.time_current.setStyleSheet(f"""
            color: {Theme.TEXT_SECONDARY}; 
            font-size: 12px; font-weight: 600;
            min-width: 40px;
        """)
        
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 0)
        self.slider.setFixedHeight(20)
        
        self.time_total = QLabel("00:00")
        self.time_total.setStyleSheet(f"""
            color: {Theme.TEXT_SECONDARY}; 
            font-size: 12px; font-weight: 600;
            min-width: 40px;
        """)
        
        time_row.addWidget(self.time_current)
        time_row.addWidget(self.slider, 1)
        time_row.addWidget(self.time_total)
        root.addLayout(time_row)
        
        controls_row = QHBoxLayout()
        controls_row.setSpacing(12)
        
        self.loop_btn = QPushButton("🔁")
        self.loop_btn.setFixedSize(52, 52)
        self.loop_btn.setFont(QFont("Segoe UI", 18))
        self.loop_btn.setToolTip("Режим повтора: Выкл")
        self.loop_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.BG_PANEL};
                color: {Theme.TEXT_TERTIARY};
                border: 2px solid {Theme.BORDER};
                border-radius: 26px;
                font-size: 20px;
            }}
            QPushButton:hover {{
                background-color: {Theme.BG_ELEVATED};
                border-color: {Theme.COFFEE_MID};
                color: {Theme.COFFEE};
            }}
        """)
        self.loop_btn.clicked.connect(self.toggle_loop)
        
        prev_btn = QPushButton("⏮")
        prev_btn.setFixedSize(52, 52)
        prev_btn.setFont(QFont("Segoe UI", 18))
        prev_btn.setToolTip("Предыдущий трек")
        prev_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.BG_PANEL};
                color: {Theme.TEXT_SECONDARY};
                border: 2px solid {Theme.BORDER};
                border-radius: 26px;
                font-size: 20px;
            }}
            QPushButton:hover {{
                background-color: {Theme.BG_ELEVATED};
                border-color: {Theme.COFFEE_MID};
                color: {Theme.COFFEE};
            }}
        """)
        prev_btn.clicked.connect(self.prev)
        
        self.play_btn = QPushButton("▶")
        self.play_btn.setFixedSize(72, 72)
        self.play_btn.setFont(QFont("Segoe UI", 24))
        self.play_btn.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 {Theme.COFFEE}, stop:1 {Theme.COFFEE_DEEP});
                color: white;
                border: 3px solid {Theme.BG_PANEL};
                border-radius: 36px;
                font-size: 24px;
            }}
            QPushButton:hover {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 {Theme.COFFEE_DARK}, stop:1 {Theme.COFFEE_BLACK});
            }}
            QPushButton:pressed {{
                background: {Theme.COFFEE_BLACK};
            }}
        """)
        shadow_play = QGraphicsDropShadowEffect()
        shadow_play.setBlurRadius(24)
        shadow_play.setOffset(0, 8)
        shadow_play.setColor(QColor(Theme.COFFEE + "90"))
        self.play_btn.setGraphicsEffect(shadow_play)
        self.play_btn.clicked.connect(self.toggle)
        
        next_btn = QPushButton("⏭")
        next_btn.setFixedSize(52, 52)
        next_btn.setFont(QFont("Segoe UI", 18))
        next_btn.setToolTip("Следующий трек")
        next_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.BG_PANEL};
                color: {Theme.TEXT_SECONDARY};
                border: 2px solid {Theme.BORDER};
                border-radius: 26px;
                font-size: 20px;
            }}
            QPushButton:hover {{
                background-color: {Theme.BG_ELEVATED};
                border-color: {Theme.COFFEE_MID};
                color: {Theme.COFFEE};
            }}
        """)
        next_btn.clicked.connect(self.next)
        
        eq_btn = QPushButton("🎚")
        eq_btn.setFixedSize(52, 52)
        eq_btn.setFont(QFont("Segoe UI", 18))
        eq_btn.setToolTip("Эквалайзер (Ctrl+E)")
        eq_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.BG_PANEL};
                color: {Theme.TEXT_SECONDARY};
                border: 2px solid {Theme.BORDER};
                border-radius: 26px;
                font-size: 20px;
            }}
            QPushButton:hover {{
                background-color: {Theme.BG_ELEVATED};
                border-color: {Theme.COFFEE_MID};
                color: {Theme.COFFEE};
            }}
        """)
        eq_btn.clicked.connect(self.openEditWindow)
        
        playlist_btn = QPushButton("☰")
        playlist_btn.setFixedSize(52, 52)
        playlist_btn.setFont(QFont("Segoe UI", 20))
        playlist_btn.setToolTip("Плейлист (Ctrl+P)")
        playlist_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.BG_PANEL};
                color: {Theme.TEXT_SECONDARY};
                border: 2px solid {Theme.BORDER};
                border-radius: 26px;
                font-size: 22px;
            }}
            QPushButton:hover {{
                background-color: {Theme.BG_ELEVATED};
                border-color: {Theme.COFFEE_MID};
                color: {Theme.COFFEE};
            }}
        """)
        playlist_btn.clicked.connect(self.openPlaylistWindow)
        
        controls_row.addStretch(1)
        controls_row.addWidget(self.loop_btn)
        controls_row.addSpacing(8)
        controls_row.addWidget(prev_btn)
        controls_row.addWidget(self.play_btn)
        controls_row.addWidget(next_btn)
        controls_row.addSpacing(8)
        controls_row.addWidget(eq_btn)
        controls_row.addWidget(playlist_btn)
        controls_row.addStretch(1)
        
        root.addLayout(controls_row)
        
    def toggle_loop(self):
        self.loop_mode = (self.loop_mode + 1) % 3
        self.eq_engine.loop_mode = self.loop_mode
        
        if self.loop_mode == 0:
            self.loop_btn.setText("🔁")
            self.loop_btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {Theme.BG_PANEL};
                    color: {Theme.TEXT_TERTIARY};
                    border: 2px solid {Theme.BORDER};
                    border-radius: 26px;
                    font-size: 20px;
                }}
                QPushButton:hover {{
                    background-color: {Theme.BG_ELEVATED};
                    border-color: {Theme.COFFEE_MID};
                    color: {Theme.COFFEE};
                }}
            """)
            self.loop_btn.setToolTip("Режим повтора: Выкл")
        elif self.loop_mode == 1:
            self.loop_btn.setText("🔂")
            self.loop_btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {Theme.ACCENT_CREAM};
                    color: {Theme.COFFEE_DEEP};
                    border: 2px solid {Theme.COFFEE};
                    border-radius: 26px;
                    font-size: 20px;
                    font-weight: bold;
                }}
                QPushButton:hover {{
                    background-color: {Theme.COFFEE_LIGHT};
                }}
            """)
            self.loop_btn.setToolTip("Режим повтора: Один трек")
        else:
            self.loop_btn.setText("🔁")
            self.loop_btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {Theme.ACCENT_CREAM};
                    color: {Theme.COFFEE_DEEP};
                    border: 2px solid {Theme.COFFEE};
                    border-radius: 26px;
                    font-size: 20px;
                    font-weight: bold;
                }}
                QPushButton:hover {{
                    background-color: {Theme.COFFEE_LIGHT};
                }}
            """)
            self.loop_btn.setToolTip("Режим повтора: Весь плейлист")
            
    def create_rounded_pixmap(self, source: QPixmap, radius: int = 24) -> QPixmap:
        size = self.cover_label.size()
        scaled = source.scaled(
            size,
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        x = (scaled.width() - size.width()) // 2
        y = (scaled.height() - size.height()) // 2
        cropped = scaled.copy(x, y, size.width(), size.height())
        
        rounded = QPixmap(size)
        rounded.fill(Qt.GlobalColor.transparent)
        painter = QPainter(rounded)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, size.width(), size.height()), radius, radius)
        painter.setClipPath(path)
        painter.drawPixmap(0, 0, cropped)
        painter.end()
        return rounded
        
    def set_default_cover(self):
        size = self.cover_label.size()
        pixmap = QPixmap(size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        grad = QLinearGradient(0, 0, 0, size.height())
        grad.setColorAt(0.0, QColor(Theme.BG_ELEVATED))
        grad.setColorAt(1.0, QColor(Theme.ACCENT_CREAM))
        
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, size.width(), size.height()), 24, 24)
        painter.fillPath(path, grad)
        
        painter.setPen(QPen(QColor(Theme.COFFEE_LIGHT), 2))
        painter.drawPath(path)
        
        painter.setPen(QColor(Theme.COFFEE))
        font = QFont("Segoe UI", 72)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "☕")
        
        painter.end()
        self.cover_label.setPixmap(pixmap)
        
    def connect_signals(self):
        self.meta_player.metaDataChanged.connect(self.update_metadata)
        self.track_ended_signal.connect(self.handle_track_end)
        self.slider.sliderPressed.connect(lambda: setattr(self, 'is_seeking', True))
        self.slider.sliderReleased.connect(self.seek_position)
        
    def handle_track_end(self):
        if self.loop_mode == 2:
            self.next()
        else:
            self.play_btn.setText("▶")
            
    def add_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Аудио", "", 
            "Аудио (*.mp3 *.wav *.ogg *.flac *.m4a *.aac);;Все файлы (*)"
        )
        if not paths:
            return
        for p in paths:
            self.tracks.append(QUrl.fromLocalFile(p))
        if self.playlistWindow is not None:
            self.playlistWindow.refresh_list(self.index)
        if self.index < 0 and self.tracks:
            self.play_index(0)
        Toast(self, f"Добавлено {len(paths)} трек(ов)", "success")
        
    def play_index(self, i):
        if not self.tracks:
            return
        self.index = i % len(self.tracks)
        current_url = self.tracks[self.index]
        filepath = current_url.toLocalFile()
        
        self.eq_engine.pause()
        loaded = self.eq_engine.load_file(filepath)
        if not loaded:
            QMessageBox.warning(
                self, "Ошибка загрузки",
                "Не удалось декодировать аудиофайл."
            )
            return
        
        duration = self.eq_engine.get_duration_ms()
        self.slider.setRange(0, duration)
        self.time_total.setText(self.format_time(duration))
        self.time_current.setText("00:00")
        
        self.eq_engine.play()
        self.play_btn.setText("⏸")
        
        self.meta_player.setSource(current_url)
        clean_name = Path(filepath).stem
        self.info.setText(clean_name)
        self.artist_label.setText("Загрузка метаданных...")
        
        if self.playlistWindow is not None:
            self.playlistWindow.refresh_list(self.index)
            
    def next(self):
        if self.loop_mode == 1:
            self.play_index(self.index)
        else:
            self.play_index(self.index + 1)
            
    def prev(self):
        if self.eq_engine.get_position_ms() > 3000:
            self.eq_engine.set_position_ms(0)
        else:
            self.play_index(self.index - 1)
            
    def toggle(self):
        if self.eq_engine.playing:
            self.eq_engine.pause()
            self.play_btn.setText("▶")
        else:
            self.eq_engine.play()
            if self.eq_engine.playing:
                self.play_btn.setText("⏸")
                
    def update_time_ui(self):
        if self.eq_engine.playing and not self.is_seeking:
            pos = self.eq_engine.get_position_ms()
            self.slider.setValue(pos)
            self.time_current.setText(self.format_time(pos))
            
    def seek_position(self):
        self.eq_engine.set_position_ms(self.slider.value())
        self.is_seeking = False
        
    def format_time(self, ms):
        seconds = ms // 1000
        minutes = seconds // 60
        seconds %= 60
        return f"{minutes:02d}:{seconds:02d}"
        
    def update_metadata(self):
        meta = self.meta_player.metaData()
        title = meta.value(QMediaMetaData.Key.Title)
        artist = meta.value(QMediaMetaData.Key.ContributingArtist) or meta.value(
            QMediaMetaData.Key.AlbumArtist
        )
        if title:
            self.info.setText(str(title))
        if artist:
            if isinstance(artist, list):
                artist = ", ".join(artist)
            self.artist_label.setText(str(artist))
        
        cover = meta.value(QMediaMetaData.Key.CoverArtImage) or meta.value(
            QMediaMetaData.Key.ThumbnailImage
        )
        if cover and not cover.isNull():
            rounded = self.create_rounded_pixmap(QPixmap.fromImage(cover), radius=24)
            self.cover_label.setPixmap(rounded)
        else:
            self.set_default_cover()
            
    def toggle_fullscreen(self, checked):
        if checked:
            self.showFullScreen()
        else:
            self.showNormal()
            
    def openEditWindow(self):
        if self.editSound is None:
            self.editSound = EditSoundWindow(self.eq_engine, self)
            self.editSound.volume_changed.connect(
                lambda v: setattr(self.eq_engine, 'volume', v)
            )
            self.editSound.speed_changed.connect(
                lambda s: setattr(self.eq_engine, 'speed', s)
            )
        self.editSound.show()
        self.editSound.raise_()
        
    def openPlaylistWindow(self):
        if self.playlistWindow is None:
            self.playlistWindow = PlaylistWindow(self.tracks, self.add_files)
            self.playlistWindow.track_selected.connect(self.play_index)
        else:
            self.playlistWindow.refresh_list(self.index)
        self.playlistWindow.show()
        self.playlistWindow.raise_()
        
    def closeEvent(self, event):
        self.eq_engine.close()
        super().closeEvent(event)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))
    w = CopyOfAIMP()
    w.show()
    sys.exit(app.exec())
