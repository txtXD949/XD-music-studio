import sys
from PyQt6.QtWidgets import QApplication
from ui import MainWindow


def main():
    app = QApplication(sys.argv)

    app.setApplicationName('XDMusicStudio')
    app.setApplicationVersion('1.0.0')

    try:
        window = MainWindow()
        window.show()

        sys.exit(app.exec())
    except Exception as e:
        print(e)


if __name__ == '__main__':
    main()
