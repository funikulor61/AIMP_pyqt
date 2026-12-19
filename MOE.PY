import sys
import calendar
import csv
from PyQt6.QtGui import QIcon, QAction
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QPushButton,
    QVBoxLayout, QWidget, QSpinBox, QGridLayout, QListWidgetItem, QListWidget,QTextEdit,QTabWidget, QMainWindow,QProgressBar, QComboBox, QMessageBox, QFileDialog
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