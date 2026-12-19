import sys
import calendar
import csv
import os
from pathlib import Path
from datetime import date

from PyQt6.QtGui import QIcon, QAction, QPixmap, QPainter, QPainterPath, QColor, QFont
from PyQt6.QtCore import Qt, pyqtSignal, QUrl, QRectF
from PyQt6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QPushButton,
    QVBoxLayout, QWidget, QSpinBox, QGridLayout, QListWidgetItem,
    QListWidget, QTextEdit, QTabWidget, QMainWindow, QProgressBar,
    QComboBox, QMessageBox, QFileDialog, QSlider, QGraphicsDropShadowEffect
)
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput, QMediaMetaData


class editSound(QWidget):
    volume_changed = pyqtSignal(float)
    speed_changed = pyqtSignal(float)
    eq_changed = pyqtSignal(list)

    PRESETS = {
        "По умолчанию": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        "Рок":          [5, 4, 3, 1, -1, -1, 1, 3, 4, 5],
        "Поп":          [-1, 2, 4, 5, 3, 0, -1, -1, 2, 3],
        "Бас (Bass)":   [8, 7, 5, 2, 0, 0, 0, 0, 0, 0],
        "Классика":     [4, 3, 2, 1, -1, -1, 0, 2, 3, 4],
        "Вокал":        [-2, -1, 0, 2, 5, 5, 3, 1, 0, -1],
    }

    BANDS = ["31", "62", "125", "250", "500", "1k", "2k", "4k", "8k", "16k"]

    def __init__(self, current_volume: float = 0.7, current_speed: float = 1.0):
        super().__init__()
        self.setWindowTitle("Эквалайзер и звук")
        self.resize(560, 340)
        self.sliders: list[QSlider] = []
        self.val_labels: list[QLabel] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        top_row = QHBoxLayout()
        top_row.addWidget(QLabel("Пресет:"))

        self.preset_combo = QComboBox()
        self.preset_combo.addItems(self.PRESETS.keys())
        top_row.addWidget(self.preset_combo, 1)

        reset_btn = QPushButton("Сбросить")
        reset_btn.clicked.connect(self.reset_eq)
        top_row.addWidget(reset_btn)
        root.addLayout(top_row)

        bands_layout = QHBoxLayout()
        bands_layout.setSpacing(10)

        for freq in self.BANDS:
            col = QVBoxLayout()
            col.setAlignment(Qt.AlignmentFlag.AlignCenter)

            val_lbl = QLabel("0 дБ")
            val_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            val_lbl.setStyleSheet("font-size: 11px; color: #9CA3AF;")

            slider = QSlider(Qt.Orientation.Vertical)
            slider.setRange(-12, 12)
            slider.setValue(0)
            slider.setTickPosition(QSlider.TickPosition.TicksBothSides)
            slider.setTickInterval(6)

            freq_lbl = QLabel(freq)
            freq_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            freq_lbl.setStyleSheet("font-size: 11px; font-weight: 600;")

            slider.valueChanged.connect(self.on_band_changed)

            col.addWidget(val_lbl)
            col.addWidget(slider, 1, alignment=Qt.AlignmentFlag.AlignHCenter)
            col.addWidget(freq_lbl)

            bands_layout.addLayout(col)
            self.sliders.append(slider)
            self.val_labels.append(val_lbl)

        root.addLayout(bands_layout, 1)

        extra_row = QHBoxLayout()
        extra_row.setSpacing(12)

        extra_row.addWidget(QLabel("Громкость:"))
        self.vol_slider = QSlider(Qt.Orientation.Horizontal)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(int(current_volume * 100))
        self.vol_label = QLabel(f"{int(current_volume * 100)}%")
        self.vol_label.setFixedWidth(38)

        extra_row.addWidget(self.vol_slider, 1)
        extra_row.addWidget(self.vol_label)

        extra_row.addSpacing(12)

        extra_row.addWidget(QLabel("Скорость:"))
        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(50, 200)
        self.speed_slider.setValue(int(current_speed * 100))
        self.speed_label = QLabel(f"{current_speed:.2f}x")
        self.speed_label.setFixedWidth(44)

        extra_row.addWidget(self.speed_slider, 1)
        extra_row.addWidget(self.speed_label)

        root.addLayout(extra_row)

        self.preset_combo.currentTextChanged.connect(self.apply_preset)
        self.vol_slider.valueChanged.connect(self.on_volume_changed)
        self.speed_slider.valueChanged.connect(self.on_speed_changed)

    def apply_preset(self, name: str):
        values = self.PRESETS.get(name)
        if not values:
            return
        for slider, val in zip(self.sliders, values):
            slider.blockSignals(True)
            slider.setValue(val)
            slider.blockSignals(False)
        self.on_band_changed()

    def reset_eq(self):
        self.preset_combo.setCurrentText("По умолчанию")
        self.apply_preset("По умолчанию")
        self.vol_slider.setValue(70)
        self.speed_slider.setValue(100)

    def on_band_changed(self):
        values = []
        for slider, lbl in zip(self.sliders, self.val_labels):
            val = slider.value()
            sign = "+" if val > 0 else ""
            lbl.setText(f"{sign}{val} дБ")
            values.append(val)
        self.eq_changed.emit(values)

    def on_volume_changed(self, value: int):
        self.vol_label.setText(f"{value}%")
        self.volume_changed.emit(value / 100.0)

    def on_speed_changed(self, value: int):
        rate = value / 100.0
        self.speed_label.setText(f"{rate:.2f}x")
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

        eq_action = QAction("Эквалайзер", self)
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
        self.play_btn.setText(
            "⏸" if state == QMediaPlayer.PlaybackState.PlayingState else "▶"
        )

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
            self.editSound = editSound(
                current_volume=self.audio.volume(),
                current_speed=self.player.playbackRate(),
            )
            self.editSound.volume_changed.connect(self.audio.setVolume)
            self.editSound.speed_changed.connect(self.player.setPlaybackRate)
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
