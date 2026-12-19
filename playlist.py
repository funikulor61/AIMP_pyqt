import sys
import calendar
import csv
from pathlib import Path
from PyQt6.QtGui import QIcon, QAction
from PyQt6.QtCore import Qt, pyqtSignal, QUrl
from PyQt6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QPushButton,
    QVBoxLayout, QWidget, QSpinBox, QGridLayout, QListWidgetItem, QListWidget, QTextEdit, QTabWidget, QMainWindow, QProgressBar, QComboBox, QMessageBox, QFileDialog
)
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
import os
from datetime import date


class editSound(QWidget):
    pass


class playlistOfTracks(QWidget):
    pass


class copyOfAIMP(QMainWindow):
    def __init__(self):
        super().__init__()
        self.editSound = None
        self.playlistOfTracks = None

        self.createWindow()
        self.create_menu()
        self.init_playlist_ui()

    def init_playlist_ui(self):
        self.tracks: list[QUrl] = []
        self.index = -1

        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)

        self.info = QLabel("Добавьте файлы")
        root.addWidget(self.info)

        self.list = QListWidget()
        root.addWidget(self.list, 1)

        row = QHBoxLayout()
        add_btn = QPushButton("Добавить…")
        prev_btn = QPushButton("⏮")
        self.play_btn = QPushButton("▶")
        next_btn = QPushButton("⏭")
        for b in (add_btn, prev_btn, self.play_btn, next_btn):
            row.addWidget(b)
        root.addLayout(row)

        add_btn.clicked.connect(self.add_files)
        prev_btn.clicked.connect(self.prev)
        next_btn.clicked.connect(self.next)
        self.play_btn.clicked.connect(self.toggle)
        self.list.itemDoubleClicked.connect(
            lambda item: self.play_index(self.list.row(item)))

        # автопереход в конце трека
        self.player.mediaStatusChanged.connect(self.on_status)
        self.player.playbackStateChanged.connect(self.on_state)

    def add_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Аудио", "", "Аудио (*.mp3 *.wav *.ogg *.flac);;Все файлы (*)")
        for p in paths:
            self.tracks.append(QUrl.fromLocalFile(p))
            self.list.addItem(Path(p).name)
        if self.index < 0 and self.tracks:
            self.play_index(0)

    def play_index(self, i):
        if not self.tracks:
            return
        self.index = i % len(self.tracks)          # зацикливаем
        self.player.setSource(self.tracks[self.index])
        self.player.play()
        self.list.setCurrentRow(self.index)
        self.info.setText(self.list.item(self.index).text())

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
            "⏸" if state == QMediaPlayer.PlaybackState.PlayingState else "▶")

    def makeCSV(self):
        if not os.path.exists("playlist.csv"):
            with open("playlist.csv", "w", encoding="utf-8-sig", newline="") as f:
                csv.writer(f).writerow(["дата", "название", "статус"])

    def create_menu(self):
        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu("Файл")

        open_action = QAction("Открыть", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.open_file)
        file_menu.addAction(open_action)

        view_menu = menu_bar.addMenu("Вид")
        fullscreen_action = QAction("Полный экран", self, checkable=True)
        fullscreen_action.triggered.connect(self.toggle_fullscreen)
        view_menu.addAction(fullscreen_action)

    def open_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Открыть аудиофайл",
            "",
            "Аудиофайлы (*.mp3 *.wav *.ogg *.flac *.m4a *.aac)",
        )
        if file_path:
            self.audio_path = file_path

    def toggle_fullscreen(self, checked):
        if checked:
            self.showFullScreen()
        else:
            self.showNormal()

    def createWindow(self):
        self.setWindowTitle('Плеер')
        self.resize(1200, 700)

    def openEditWindow(self):
        if self.editSound is None:
            self.editSound = editSound()
        self.editSound.show()

    def openPLaylistWindow(self):
        if self.playlistOfTracks is None:
            self.playlistOfTracks = playlistOfTracks()
        self.playlistOfTracks.show()

    def componentsINIT(self):
        self.player = QMediaPlayer(self)
        self.player.setAudioOutput(self.audio)

        self.audio.setVolume(0.7)
        self.audio = QAudioOutput(self)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    w = copyOfAIMP()
    w.show()
    sys.exit(app.exec())
