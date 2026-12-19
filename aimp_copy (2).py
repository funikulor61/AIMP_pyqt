import sys
import csv
import os
import math
from pathlib import Path

from PyQt6.QtGui import (
    QAction, QPixmap, QPainter, QPainterPath, QColor, QFont,
    QLinearGradient, QPen
)
from PyQt6.QtCore import Qt, pyqtSignal, QUrl, QRectF, QPointF, QTimer
from PyQt6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QPushButton,
    QVBoxLayout, QWidget, QListWidget, QMainWindow,
    QComboBox, QFileDialog, QSlider, QGraphicsDropShadowEffect, QFrame
)
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput, QMediaMetaData


class ParametricEQCanvas(QWidget):
    """Интерактивный график АЧХ в стиле FL Studio Parametric EQ 2"""
    bands_changed = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(640, 260)
        self.setMouseTracking(True)

        # 7 полос: [нормализованная позиция X (0..1), усиление dB (-18..+18), добротность Q (0.5..5.0), цвет, название]
        self.bands = [
            {"x": 0.08, "db": 0.0, "q": 1.2, "color": QColor("#FF4D6D"), "label": "SUB", "hz": "45 Hz"},
            {"x": 0.20, "db": 0.0, "q": 1.4, "color": QColor("#FF8500"), "label": "BASS", "hz": "110 Hz"},
            {"x": 0.35, "db": 0.0, "q": 1.5, "color": QColor("#FFD60A"), "label": "LOW MID", "hz": "280 Hz"},
            {"x": 0.50, "db": 0.0, "q": 1.5, "color": QColor("#00F5D4"), "label": "MID", "hz": "800 Hz"},
            {"x": 0.65, "db": 0.0, "q": 1.5, "color": QColor("#00BBF9"), "label": "HI MID", "hz": "2.4 kHz"},
            {"x": 0.80, "db": 0.0, "q": 1.4, "color": QColor("#9B5DE5"), "label": "PRESENCE", "hz": "6.5 kHz"},
            {"x": 0.92, "db": 0.0, "q": 1.2, "color": QColor("#F15BB5"), "label": "AIR", "hz": "14 kHz"},
        ]
        self.max_db = 18.0
        self.selected_idx = -1
        self.hovered_idx = -1
        self.spectrum_phase = 0.0
        self.is_playing = False

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._animate_spectrum)
        self.timer.start(35)

    def _animate_spectrum(self):
        if self.is_playing:
            self.spectrum_phase += 0.18
            self.update()

    def set_playing(self, playing: bool):
        self.is_playing = playing
        self.update()

    def x_to_hz_str(self, nx: float) -> str:
        # Логарифмическая шкала от 20 Гц до 20 000 Гц
        hz = 20.0 * (1000.0 ** nx)
        if hz >= 1000:
            return f"{hz / 1000:.1f} kHz"
        return f"{int(hz)} Hz"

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
        for b in self.bands:
            dist = (nx - b["x"]) * (3.5 * b["q"])
            total_db += b["db"] * math.exp(-(dist * dist))
        return max(-self.max_db, min(self.max_db, total_db))

    def set_preset(self, values_db: list[float]):
        default_x = [0.08, 0.20, 0.35, 0.50, 0.65, 0.80, 0.92]
        for i, db in enumerate(values_db):
            if i < len(self.bands):
                self.bands[i]["x"] = default_x[i]
                self.bands[i]["db"] = float(db)
                self.bands[i]["q"] = 1.4
                self.bands[i]["hz"] = self.x_to_hz_str(default_x[i])
        self.update()
        self.bands_changed.emit(self.bands)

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
            # Правый клик по точке сбрасывает её в 0 dB (как в FL Studio)
            pos = event.position()
            for i in range(len(self.bands)):
                bp = self.get_band_pos(i)
                if math.hypot(pos.x() - bp.x(), pos.y() - bp.y()) <= 16:
                    self.bands[i]["db"] = 0.0
                    self.bands[i]["q"] = 1.4
                    self.update()
                    self.bands_changed.emit(self.bands)
                    break

    def mouseMoveEvent(self, event):
        pos = event.position()
        if self.selected_idx != -1:
            nx = max(0.03, min(0.97, pos.x() / self.width()))
            db = self.y_to_db(pos.y())
            self.bands[self.selected_idx]["x"] = nx
            self.bands[self.selected_idx]["db"] = db
            self.bands[self.selected_idx]["hz"] = self.x_to_hz_str(nx)
            self.update()
            self.bands_changed.emit(self.bands)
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
        # Колёсико мыши над точкой меняет ширину полосы (Q-фактор), как в FL Studio
        target = self.selected_idx if self.selected_idx != -1 else self.hovered_idx
        if target != -1:
            delta = event.angleDelta().y() / 120.0
            new_q = self.bands[target]["q"] + delta * 0.25
            self.bands[target]["q"] = max(0.5, min(5.0, new_q))
            self.update()
            self.bands_changed.emit(self.bands)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        # 1. Тёмный фон в стиле FL Studio
        bg_rect = QRectF(0, 0, w, h)
        painter.fillRect(bg_rect, QColor("#181B20"))

        # 2. Спектрограмма (тепловая подсветка на заднем плане)
        bars = 64
        bar_w = w / bars
        for i in range(bars):
            nx = (i + 0.5) / bars
            eq_boost = (self.evaluate_curve_db(nx) + self.max_db) / (2 * self.max_db)
            if self.is_playing:
                wave = (
                    0.45 * math.sin(self.spectrum_phase + i * 0.35)
                    + 0.35 * math.cos(self.spectrum_phase * 1.7 - i * 0.22)
                    + 0.20 * math.sin(self.spectrum_phase * 2.3 + i * 0.6)
                )
                energy = max(0.05, min(1.0, (0.35 + 0.35 * wave) * (0.4 + eq_boost * 1.1) * (1.1 - nx * 0.5)))
            else:
                energy = 0.04

            bar_h = energy * (h - 20)
            grad = QLinearGradient(0, h, 0, h - bar_h)
            grad.setColorAt(0.0, QColor(255, 110, 40, 25))
            grad.setColorAt(0.6, QColor(255, 165, 50, 75))
            grad.setColorAt(1.0, QColor(255, 220, 120, 140))
            painter.fillRect(QRectF(i * bar_w, h - bar_h, bar_w - 1, bar_h), grad)

        # 3. Сетка частот и децибел
        painter.setPen(QPen(QColor("#262B33"), 1))
        freq_marks = [(0.08, "50Hz"), (0.22, "150Hz"), (0.38, "500Hz"), (0.55, "1.5k"), (0.72, "5k"), (0.88, "12k")]
        font_grid = QFont("Segoe UI", 8)
        painter.setFont(font_grid)

        for fx, flabel in freq_marks:
            x = fx * w
            painter.setPen(QPen(QColor("#262B33"), 1))
            painter.drawLine(QPointF(x, 0), QPointF(x, h))
            painter.setPen(QColor("#5C6470"))
            painter.drawText(QPointF(x + 4, h - 6), flabel)

        for db in (-12, -6, 0, 6, 12):
            y = self.db_to_y(db)
            if db == 0:
                painter.setPen(QPen(QColor("#3E4652"), 1.5))
            else:
                painter.setPen(QPen(QColor("#242830"), 1, Qt.PenStyle.DashLine))
            painter.drawLine(QPointF(0, y), QPointF(w, y))
            painter.setPen(QColor("#5C6470"))
            painter.drawText(QPointF(6, y - 3), f"{db:+d}dB" if db != 0 else "0dB")

        # 4. Суммарная кривая АЧХ и заливка под ней
        path = QPainterPath()
        fill_path = QPainterPath()
        zero_y = self.db_to_y(0)

        steps = 180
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
            c.setAlpha(55)
            curve_grad.setColorAt(b["x"], c)
        painter.fillPath(fill_path, curve_grad)

        line_grad = QLinearGradient(0, 0, w, 0)
        for b in self.bands:
            line_grad.setColorAt(b["x"], b["color"])
        painter.setPen(QPen(line_grad, 2.8))
        painter.drawPath(path)

        # 5. Интерактивные узлы (точки полос)
        for i, b in enumerate(self.bands):
            bp = self.get_band_pos(i)
            color = b["color"]
            is_active = (i == self.selected_idx or i == self.hovered_idx)

            # Ореол при наведении/перетаскивании
            if is_active:
                glow = QColor(color)
                glow.setAlpha(70)
                painter.setBrush(glow)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawEllipse(bp, 18, 18)

            # Кружок точки с номером
            painter.setBrush(QColor("#181B20"))
            painter.setPen(QPen(color, 2.5))
            painter.drawEllipse(bp, 11, 11)

            painter.setPen(QColor("#FFFFFF"))
            font_num = QFont("Segoe UI", 8, QFont.Weight.Bold)
            painter.setFont(font_num)
            painter.drawText(QRectF(bp.x() - 11, bp.y() - 11, 22, 22), Qt.AlignmentFlag.AlignCenter, str(i + 1))

            # Подпись параметров рядом с активной точкой
            if is_active:
                tip = f"{b['label']} • {b['hz']} • {b['db']:+.1f} dB • Q:{b['q']:.1f}"
                painter.setPen(color)
                painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
                tx = min(w - 210, max(8, bp.x() - 70))
                ty = max(18, bp.y() - 20)
                painter.drawText(QPointF(tx, ty), tip)

        painter.end()


class editSound(QWidget):
    """Окно параметрического эквалайзера в стиле FL Studio Parametric EQ 2"""
    volume_changed = pyqtSignal(float)
    speed_changed = pyqtSignal(float)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Parametric EQ 2 — Эквалайзер")
        self.resize(740, 450)
        self.setStyleSheet("""
            QWidget {
                background-color: #1E2229;
                color: #E5E7EB;
                font-family: 'Segoe UI', sans-serif;
            }
            QComboBox, QPushButton {
                background-color: #2A303C;
                border: 1px solid #3B4252;
                border-radius: 6px;
                padding: 5px 12px;
                color: #F3F4F6;
            }
            QComboBox:hover, QPushButton:hover {
                background-color: #353C4B;
                border-color: #FF8500;
            }
        """)

        self.presets = {
            "Default (Flat)": [0, 0, 0, 0, 0, 0, 0],
            "808 & Sub Bass": [14, 10, 2, -2, 0, 3, 5],
            "Club / EDM": [10, 7, -3, -4, 3, 8, 11],
            "Hard Trap / Phonk": [16, 11, -4, -3, 5, 9, 12],
            "Vocal Presence": [-6, -3, 0, 5, 8, 6, 3],
            "Radio / Lo-Fi": [-18, -12, 4, 9, 4, -12, -18],
        }

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(12)

        # Верхняя панель (Пресеты + Сброс + Подсказка)
        top_bar = QHBoxLayout()
        title_lbl = QLabel("PARAMETRIC EQ 2")
        title_lbl.setStyleSheet("font-weight: 700; font-size: 13px; color: #FF8500; letter-spacing: 1px;")
        top_bar.addWidget(title_lbl)

        hint_lbl = QLabel("ЛКМ: двигать точку  |  Колёсико: ширина (Q)  |  ПКМ: сброс точки")
        hint_lbl.setStyleSheet("color: #7D8590; font-size: 11px;")
        top_bar.addWidget(hint_lbl)
        top_bar.addStretch(1)

        self.preset_box = QComboBox()
        self.preset_box.addItems(self.presets.keys())
        self.preset_box.currentTextChanged.connect(self.apply_preset)
        top_bar.addWidget(self.preset_box)

        reset_btn = QPushButton("Сброс")
        reset_btn.clicked.connect(lambda: self.preset_box.setCurrentText("Default (Flat)"))
        top_bar.addWidget(reset_btn)

        root.addLayout(top_bar)

        # Главный интерактивный холст АЧХ
        canvas_frame = QFrame()
        canvas_frame.setStyleSheet("border: 1px solid #303641; border-radius: 8px;")
        frame_layout = QVBoxLayout(canvas_frame)
        frame_layout.setContentsMargins(2, 2, 2, 2)

        self.eq_canvas = ParametricEQCanvas()
        self.eq_canvas.bands_changed.connect(self.sync_bottom_badges)
        frame_layout.addWidget(self.eq_canvas, 1)
        root.addWidget(canvas_frame, 1)

        # Панель индикаторов 7 полос (как правая панель фейдеров в FL EQ 2)
        bands_row = QHBoxLayout()
        bands_row.setSpacing(8)
        self.band_badges = []
        for i, b in enumerate(self.eq_canvas.bands):
            lbl = QLabel(f"{i+1}. {b['label']}0.0 dB")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet(f"""
                background-color: #252A34;
                border-top: 3px solid {b['color'].name()};
                border-radius: 5px;
                padding: 4px;
                font-size: 11px;
                color: #D1D5DB;
            """)
            bands_row.addWidget(lbl)
            self.band_badges.append(lbl)
        root.addLayout(bands_row)

        # Нижняя панель мастер-выхода (Preamp / Громкость и Скорость / Pitch)
        master_row = QHBoxLayout()
        master_row.setSpacing(16)

        vol_title = QLabel("MASTER GAIN:")
        vol_title.setStyleSheet("font-weight: 600; color: #9CA3AF; font-size: 11px;")
        self.vol_slider = QSlider(Qt.Orientation.Horizontal)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(70)
        self.vol_val = QLabel("70%")
        self.vol_val.setFixedWidth(36)

        speed_title = QLabel("TEMPO / PITCH:")
        speed_title.setStyleSheet("font-weight: 600; color: #9CA3AF; font-size: 11px;")
        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(50, 200)
        self.speed_slider.setValue(100)
        self.speed_val = QLabel("1.0x")
        self.speed_val.setFixedWidth(36)

        self.vol_slider.valueChanged.connect(self._on_vol)
        self.speed_slider.valueChanged.connect(self._on_speed)

        master_row.addWidget(vol_title)
        master_row.addWidget(self.vol_slider, 1)
        master_row.addWidget(self.vol_val)
        master_row.addSpacing(12)
        master_row.addWidget(speed_title)
        master_row.addWidget(self.speed_slider, 1)
        master_row.addWidget(self.speed_val)

        root.addLayout(master_row)

    def sync_bottom_badges(self, bands):
        for i, b in enumerate(bands):
            self.band_badges[i].setText(f"{i+1}. {b['label']}{b['db']:+.1f} dB")

    def apply_preset(self, name: str):
        if name in self.presets:
            self.eq_canvas.set_preset(self.presets[name])

    def _on_vol(self, val: int):
        self.vol_val.setText(f"{val}%")
        self.volume_changed.emit(val / 100.0)

    def _on_speed(self, val: int):
        rate = val / 100.0
        self.speed_val.setText(f"{rate:.1f}x")
        self.speed_changed.emit(rate)


class playlistOfTracks(QWidget):
    track_selected = pyqtSignal(int)

    def __init__(self, tracks: list[QUrl], add_callback):
        super().__init__()
        self.setWindowTitle("Плейлист всех песен")
        self.resize(460, 400)
        self.tracks = tracks
        self.add_callback = add_callback

        root = QVBoxLayout(self)

        self.list = QListWidget()
        root.addWidget(self.list)

        add_btn = QPushButton("Добавить файлы…")
        root.addWidget(add_btn)

        add_btn.clicked.connect(self.add_callback)
        self.list.itemDoubleClicked.connect(
            lambda item: self.track_selected.emit(self.list.row(item))
        )

        self.refresh_list()

    def refresh_list(self, current_index=-1):
        self.list.clear()
        for url in self.tracks:
            self.list.addItem(Path(url.toLocalFile()).name)
        if 0 <= current_index < self.list.count():
            self.list.setCurrentRow(current_index)


class copyOfAIMP(QMainWindow):
    def __init__(self):
        super().__init__()
        # 1. Инициализация переменных и состояния
        self.editSound = None
        self.playlistOfTracks = None
        self.tracks: list[QUrl] = []
        self.index = -1
        self.is_seeking = False

        # 2. Настройка окна, файлов, аудио и интерфейса
        self.createWindow()
        self.makeCSV()
        self.componentsINIT()
        self.create_menu()
        self.init_main_ui()
        self.connect_signals()

    def createWindow(self):
        self.setWindowTitle('Плеер')
        self.resize(800, 620)

    def makeCSV(self):
        if not os.path.exists("playlist.csv"):
            with open("playlist.csv", "w", encoding="utf-8-sig", newline="") as f:
                csv.writer(f).writerow(["дата", "название", "статус"])

    def componentsINIT(self):
        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.audio.setVolume(0.7)

    def create_menu(self):
        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu("Файл")
        open_action = QAction("Добавить треки…", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.add_files)
        file_menu.addAction(open_action)

        playlist_action = QAction("Открыть плейлист", self)
        playlist_action.setShortcut("Ctrl+P")
        playlist_action.triggered.connect(self.openPLaylistWindow)
        file_menu.addAction(playlist_action)

        eq_action = QAction("Эквалайзер (FL EQ 2)", self)
        eq_action.setShortcut("Ctrl+E")
        eq_action.triggered.connect(self.openEditWindow)
        file_menu.addAction(eq_action)

        view_menu = menu_bar.addMenu("Вид")
        fullscreen_action = QAction("Полный экран", self, checkable=True)
        fullscreen_action.triggered.connect(self.toggle_fullscreen)
        view_menu.addAction(fullscreen_action)

    def init_main_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(32, 28, 32, 24)
        root.setSpacing(14)

        root.addStretch(1)

        # Обложка трека со скруглёнными углами и мягкой тенью
        self.cover_label = QLabel()
        self.cover_label.setFixedSize(260, 260)
        self.cover_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 95))
        self.cover_label.setGraphicsEffect(shadow)

        self.set_default_cover()
        root.addWidget(self.cover_label, alignment=Qt.AlignmentFlag.AlignCenter)

        root.addSpacing(6)

        # Блок информации о треке (Название + Исполнитель)
        title_box = QVBoxLayout()
        title_box.setSpacing(4)

        self.info = QLabel("Трек не выбран")
        self.info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.info.setWordWrap(True)
        self.info.setStyleSheet("""
            QLabel {
                font-size: 19px;
                font-weight: 600;
                color: #F3F4F6;
                padding: 0 16px;
            }
        """)

        self.artist_label = QLabel("Добавьте аудиофайлы для воспроизведения")
        self.artist_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.artist_label.setStyleSheet("""
            QLabel {
                font-size: 13px;
                color: #9CA3AF;
            }
        """)

        title_box.addWidget(self.info)
        title_box.addWidget(self.artist_label)
        root.addLayout(title_box)

        root.addStretch(1)

        # Слайдер времени и метки длительности
        time_row = QHBoxLayout()
        time_row.setSpacing(10)

        self.time_current = QLabel("00:00")
        self.time_current.setStyleSheet("color: #9CA3AF; font-size: 12px;")

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 0)

        self.time_total = QLabel("00:00")
        self.time_total.setStyleSheet("color: #9CA3AF; font-size: 12px;")

        time_row.addWidget(self.time_current)
        time_row.addWidget(self.slider, 1)
        time_row.addWidget(self.time_total)
        root.addLayout(time_row)

        # Кнопки управления
        controls_row = QHBoxLayout()
        add_btn = QPushButton("Добавить…")
        prev_btn = QPushButton("⏮")
        self.play_btn = QPushButton("▶")
        next_btn = QPushButton("⏭")
        playlist_btn = QPushButton("Плейлист")
        eq_btn = QPushButton("Эквалайзер")

        for b in (add_btn, prev_btn, self.play_btn, next_btn, playlist_btn, eq_btn):
            controls_row.addWidget(b)
        root.addLayout(controls_row)

        # Сигналы кнопок
        add_btn.clicked.connect(self.add_files)
        prev_btn.clicked.connect(self.prev)
        next_btn.clicked.connect(self.next)
        self.play_btn.clicked.connect(self.toggle)
        playlist_btn.clicked.connect(self.openPLaylistWindow)
        eq_btn.clicked.connect(self.openEditWindow)

    def create_rounded_pixmap(self, source: QPixmap, radius: int = 18) -> QPixmap:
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

        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, size.width(), size.height()), 18, 18)
        painter.fillPath(path, QColor("#262932"))

        painter.setPen(QColor("#383C4A"))
        painter.drawPath(path)

        painter.setPen(QColor("#6B7280"))
        font = QFont()
        font.setPointSize(54)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "♫")
        painter.end()

        self.cover_label.setPixmap(pixmap)

    def connect_signals(self):
        self.player.mediaStatusChanged.connect(self.on_status)
        self.player.playbackStateChanged.connect(self.on_state)
        self.player.positionChanged.connect(self.on_position_changed)
        self.player.durationChanged.connect(self.on_duration_changed)
        self.player.metaDataChanged.connect(self.update_metadata)

        self.slider.sliderPressed.connect(lambda: setattr(self, 'is_seeking', True))
        self.slider.sliderReleased.connect(self.seek_position)

    def add_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Аудио", "", "Аудио (*.mp3 *.wav *.ogg *.flac *.m4a *.aac);;Все файлы (*)"
        )
        if not paths:
            return

        for p in paths:
            self.tracks.append(QUrl.fromLocalFile(p))

        if self.playlistOfTracks is not None:
            self.playlistOfTracks.refresh_list(self.index)

        if self.index < 0 and self.tracks:
            self.play_index(0)

    def play_index(self, i):
        if not self.tracks:
            return
        self.index = i % len(self.tracks)
        current_url = self.tracks[self.index]

        self.player.setSource(current_url)
        self.player.play()

        clean_name = Path(current_url.toLocalFile()).stem
        self.info.setText(clean_name)
        self.artist_label.setText("Неизвестный исполнитель")

        if self.playlistOfTracks is not None:
            self.playlistOfTracks.refresh_list(self.index)

    def next(self):
        self.play_index(self.index + 1)

    def prev(self):
        self.play_index(self.index - 1)

    def toggle(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def on_status(self, status):
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            self.next()

    def on_state(self, state):
        is_playing = (state == QMediaPlayer.PlaybackState.PlayingState)
        self.play_btn.setText("⏸" if is_playing else "▶")
        if self.editSound is not None:
            self.editSound.eq_canvas.set_playing(is_playing)

    def on_duration_changed(self, duration):
        self.slider.setRange(0, duration)
        self.time_total.setText(self.format_time(duration))

    def on_position_changed(self, position):
        if not self.is_seeking:
            self.slider.setValue(position)
        self.time_current.setText(self.format_time(position))

    def seek_position(self):
        self.player.setPosition(self.slider.value())
        self.is_seeking = False

    def format_time(self, ms):
        seconds = ms // 1000
        minutes = seconds // 60
        seconds %= 60
        return f"{minutes:02d}:{seconds:02d}"

    def update_metadata(self):
        meta = self.player.metaData()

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
            rounded = self.create_rounded_pixmap(QPixmap.fromImage(cover), radius=18)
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
            self.editSound = editSound()
            self.editSound.volume_changed.connect(self.audio.setVolume)
            self.editSound.speed_changed.connect(self.player.setPlaybackRate)
            is_playing = (self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState)
            self.editSound.eq_canvas.set_playing(is_playing)
        self.editSound.show()
        self.editSound.raise_()

    def openPLaylistWindow(self):
        if self.playlistOfTracks is None:
            self.playlistOfTracks = playlistOfTracks(self.tracks, self.add_files)
            self.playlistOfTracks.track_selected.connect(self.play_index)
        else:
            self.playlistOfTracks.refresh_list(self.index)
        self.playlistOfTracks.show()
        self.playlistOfTracks.raise_()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    w = copyOfAIMP()
    w.show()
    sys.exit(app.exec())
