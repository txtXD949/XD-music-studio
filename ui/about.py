from PyQt6.QtWidgets import (QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QDialog, QTextBrowser)
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt


class AboutDialog(QDialog):
    """Диалоговое окно 'О программе'"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('О программе - XDMusicStudio')
        self.setFixedSize(600, 500)
        self.setModal(True)

        self.setup_ui()
        self.load_about_content()

    def setup_ui(self):
        """Настройка интерфейса окна"""
        layout = QVBoxLayout(self)

        # Логотип
        logo_label = QLabel()
        logo_pixmap = QPixmap(self.load_logo())
        logo_pixmap = logo_pixmap.scaled(200, 200, Qt.AspectRatioMode.KeepAspectRatio,
                                         Qt.TransformationMode.SmoothTransformation)
        logo_label.setPixmap(logo_pixmap)

        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(logo_label)

        # Текстовая область
        self.text_browser = QTextBrowser()
        self.text_browser.setOpenExternalLinks(True)
        self.text_browser.setStyleSheet('''
            QTextBrowser {
                background-color: #3B3A4A;
                border: 1px solid #ccc;
                border-radius: 5px;
                padding: 10px;
                font-family: Arial;
                font-size: 12px;
            }
        ''')
        layout.addWidget(self.text_browser)

        # Кнопка закрытия
        close_btn = QPushButton('Close')
        close_btn.clicked.connect(self.close)
        close_btn.setFixedWidth(100)

        close_btn.setStyleSheet(f'''
               QPushButton {{
                   background-color: #595168;
                   border: 1px solid #575669;
                   border-radius: 4px;
                   color: #FFFFFF;
                   padding: 10px 20px;
                   min-width: 100px;
                   font-size: 13px;
                   font-weight: bold;
               }}
               QPushButton:hover {{
                   background-color: #575669;
               }}
           ''')

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_layout.addWidget(close_btn)
        btn_layout.addStretch()

        layout.addLayout(btn_layout)

    @staticmethod
    def load_logo():
        """Ищет путь для логотипа в help"""

        # Пробуем разные возможные пути к файлу
        paths = [
            '../assets/icons/icon.ico',
            'assets/icons/icon.ico',
        ]

        for path in paths:
            try:
                with open(path, 'r', encoding='utf-8'):
                    return path

            except FileNotFoundError:
                continue

        return 'assets/icons/icon.ico'

    def load_about_content(self):
        """Загружает содержимое из файла about.txt"""
        try:
            # Пробуем разные возможные пути к файлу
            paths = [
                '../assets/other_files/about.txt',
                'assets/other_files/about.txt',
                'other_files/about.txt',
                '../other_files/about.txt'
            ]

            content = ''
            for path in paths:
                try:
                    with open(path, 'r', encoding='utf-8') as file:
                        content = file.read()
                        break
                except FileNotFoundError:
                    continue

            if not content:
                content = self.get_default_about_content()

            self.text_browser.setHtml(self.format_about_content(content))

        except Exception:
            self.text_browser.setHtml(self.format_about_content(self.get_default_about_content()))

    @staticmethod
    def get_default_about_content():
        """Возвращает содержимое по умолчанию если файл не найден"""
        return """
XDMusicStudio - Музыкальный редактор

Версия: 1.0
Разработчики: Danil Kvasha

Описание:
Профессиональный музыкальный редактор с интерфейсом Piano Roll.
Создавайте музыку с помощью виртуальных инструментов и эффектов.

Возможности:
• Многодорожечная запись
• Библиотека инструментов (струнные, клавишные, ударные)
• Эффекты обработки (реверберация, дилей, хорус)
• Экспорт в MIDI и WAV
• Горячие клавиши для быстрой работы

Горячие клавиши:

Основные:
Space - Воспроизведение/Пауза
Ctrl+S - Сохранить проект
Ctrl+Shift+S - Сохранить как...
Ctrl+O - Открыть проект
Ctrl+N - Новый проект
Ctrl+Q - Выход

Редактирование:
Ctrl+Z - Отменить
Ctrl+C - Копировать
Ctrl+X - Вырезать
Ctrl+V - Вставить
Delete - Удалить выделенное

Вид:
Ctrl+M - Показать/скрыть микшер
Ctrl+L - Показать/скрыть контроллеры

Справка:
F1 - Справка

Piano Roll:
(в разработке)

FAQ:
Как добавить контроллер?
 - Двойной клик по панели контроллеров
Как добавить микшер?
 - Никак. Он добавляется при создании контроллера и привязывается к нему
Как создать трек?
 - Двой клик по дорожке, где нужно расположить трек
"""

    @staticmethod
    def format_about_content(content):
        """Форматирует содержимое для красивого отображения"""
        formatted = f"""
        <div style="font-family: Arial; font-size: 12px; line-height: 1.4;">
            {content.replace('\n', '<br>')}
        </div>
        """
        return formatted
