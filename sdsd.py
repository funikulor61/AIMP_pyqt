import sys
from PyQt6.QtWidgets import QApplication, QMainWindow, QWidget, QPushButton, QVBoxLayout, QLabel


# Класс второго (нового) окна
class SecondWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Новое окно")
        self.resize(300, 150)

        layout = QVBoxLayout()
        label = QLabel("Старое окно всё ещё открыто!")
        layout.addWidget(label)
        self.setLayout(layout)


# Класс главного (старого) окна
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Главное окно")
        self.resize(400, 200)

        # Заранее создаем пустой атрибут для хранения ссылки на второе окно
        self.second_window = None

        # Создаем кнопку и привязываем сигнал нажатия
        button = QPushButton("Открыть новое окно")
        button.clicked.connect(self.open_new_window)

        self.setCentralWidget(button)

    def open_new_window(self):
        # Создаем окно, только если оно еще не открыто (чтобы не плодить копии)
        if self.second_window is None:
            self.second_window = SecondWindow()
        
        self.second_window.show()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
