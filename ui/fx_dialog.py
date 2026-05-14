from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QListWidget,
                             QListWidgetItem, QTabWidget, QPushButton, QLabel,
                             QFrame, QSplitter)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from database.fx_manager import FXManager, FXItem


class FXDialog(QDialog):
    """Диалоговое окно выбора FX для дорожки"""

    fx_selected = pyqtSignal(list)  # Сигнал с выбранными FX

    def __init__(self, track, fx_manager: FXManager, parent=None):
        super().__init__(parent)
        self.track = track
        self.fx_manager = fx_manager
        self.selected_fx = []  # Список выбранных FX
        self._is_applying = False
        self.setWindowTitle(f"FX - {track.name}")
        self.setFixedSize(500, 500)
        self.init_ui()
        self.load_fx_data()

    def init_ui(self):
        """Инициализация интерфейса"""
        layout = QVBoxLayout(self)

        # Заголовок
        title_label = QLabel(f"FX для дорожки: {self.track.name}")
        title_label.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        layout.addWidget(title_label)

        # Основная область с вкладками и выбранными FX
        main_splitter = QSplitter(Qt.Orientation.Vertical)

        # Вкладки (верхняя часть - 70%)
        self.tab_widget = QTabWidget()

        # Вкладка инструментов
        self.instruments_tab = QTabWidget()
        self.instruments_layout = QVBoxLayout(self.instruments_tab)
        self.instruments_list = QListWidget()
        self.instruments_list.itemDoubleClicked.connect(self.on_fx_double_clicked)
        self.instruments_layout.addWidget(self.instruments_list)

        # Вкладка эффектов
        self.effects_tab = QTabWidget()
        self.effects_layout = QVBoxLayout(self.effects_tab)
        self.effects_list = QListWidget()
        self.effects_list.itemDoubleClicked.connect(self.on_fx_double_clicked)
        self.effects_layout.addWidget(self.effects_list)

        self.tab_widget.addTab(self.instruments_tab, "Инструменты")
        self.tab_widget.addTab(self.effects_tab, "Эффекты")

        main_splitter.addWidget(self.tab_widget)

        # Область выбранных FX (нижняя часть - 30%)
        selected_frame = QFrame()
        selected_layout = QVBoxLayout(selected_frame)

        selected_label = QLabel("Выбрано FX:")
        selected_label.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        selected_layout.addWidget(selected_label)

        self.selected_list = QListWidget()
        self.selected_list.setFixedHeight(80)
        self.selected_list.itemDoubleClicked.connect(self.on_selected_double_clicked)
        selected_layout.addWidget(self.selected_list)

        main_splitter.addWidget(selected_frame)

        main_splitter.setSizes([350, 150])

        layout.addWidget(main_splitter)

        # Кнопки
        buttons_layout = QHBoxLayout()

        self.clear_button = QPushButton('Очистить все')
        self.clear_button.clicked.connect(self.clear_selected)
        buttons_layout.addWidget(self.clear_button)

        buttons_layout.addStretch()

        self.cancel_button = QPushButton('Отмена')
        self.cancel_button.clicked.connect(self.on_cancel)
        buttons_layout.addWidget(self.cancel_button)

        self.apply_button = QPushButton('Применить')
        self.apply_button.clicked.connect(self.on_apply)
        buttons_layout.addWidget(self.apply_button)

        self.setup_tabwidget_style()

        layout.addLayout(buttons_layout)

    def on_apply(self):
        """Обработчик нажатия кнопки Применить с защитой"""
        if self._is_applying:
            return

        self._is_applying = True
        self.apply_button.setEnabled(False)
        self.apply_fx()

    def on_cancel(self):
        """Обработчик нажатия кнопки Отмена с защитой"""
        if self._is_applying:
            return
        self.reject()

    def load_fx_data(self):
        """Загружает данные FX из БД"""
        # Загружаем инструменты
        instruments = self.fx_manager.get_all_instruments()
        for instrument in instruments:
            item = QListWidgetItem(instrument.name)
            item.setData(Qt.ItemDataRole.UserRole, instrument)
            self.instruments_list.addItem(item)

        # Загружаем эффекты
        effects = self.fx_manager.get_all_effects()
        for effect in effects:
            item = QListWidgetItem(effect.name)
            item.setData(Qt.ItemDataRole.UserRole, effect)
            self.effects_list.addItem(item)

        # Загружаем уже выбранные FX для этой дорожки
        current_fx = self.fx_manager.get_track_fx(getattr(self.track, 'id', 0))
        for fx in current_fx:
            self.add_to_selected(fx)

    def on_fx_double_clicked(self, item):
        """Обработчик двойного клика на FX"""
        fx_item = item.data(Qt.ItemDataRole.UserRole)
        self.add_to_selected(fx_item)

    def on_selected_double_clicked(self, item):
        """Обработчик двойного клика на выбранном FX - УДАЛЕНИЕ"""
        fx_item = item.data(Qt.ItemDataRole.UserRole)
        self.remove_from_selected(fx_item)

    def add_to_selected(self, fx_item: FXItem):
        """Добавляет FX в список выбранных"""
        for existing in self.selected_fx:
            if existing.id == fx_item.id:
                return

        self.selected_fx.append(fx_item)
        self.update_selected_list()

    def remove_from_selected(self, fx_item: FXItem):
        """Удаляет FX из списка выбранных"""
        self.selected_fx = [fx for fx in self.selected_fx if fx.id != fx_item.id]
        self.update_selected_list()

    def update_selected_list(self):
        """Обновляет список выбранных FX"""
        self.selected_list.clear()
        for fx in self.selected_fx:
            item = QListWidgetItem(fx.name)
            item.setData(Qt.ItemDataRole.UserRole, fx)
            self.selected_list.addItem(item)

    def clear_selected(self):
        """Очищает все выбранные FX"""
        self.selected_fx.clear()
        self.update_selected_list()

    def apply_fx(self):
        """Применяет выбранные FX к дорожке"""
        try:
            # Очищаем старые FX из БД
            track_id = getattr(self.track, 'id', 0)
            if track_id == 0:
                track_id = hash(self.track.name) % 1000
                self.track.id = track_id

            self.fx_manager.clear_track_fx(track_id)

            self.track.clear_effects()  # Это вызовет сигнал fx_changed

            for i, fx in enumerate(self.selected_fx):
                self.fx_manager.add_fx_to_track(track_id, fx.id)
                self.track.add_effect(fx)  # 🔥 Добавляем в трек (вызовет сигнал)

            if hasattr(self, 'parent') and self.parent:
                if hasattr(self.parent, 'track_manager'):
                    self.parent.track_manager.update_track_instrument(self.track)

            is_drum = any(fx.type == 'instrument' and
                          any(drum_word in fx.name.lower()
                              for drum_word in ['drum'])
                          for fx in self.selected_fx)

            if is_drum:
                self._cleanup_drum_notes()

            self._quick_refresh_piano_roll()

            self.fx_selected.emit(self.selected_fx)

            from PyQt6.QtCore import QTimer
            QTimer.singleShot(100, self.safe_close)

        except Exception as e:
            print(e)
            self._is_applying = False
            self.apply_button.setEnabled(True)

    def safe_close(self):
        """Безопасное закрытие диалога"""
        self._is_applying = False
        self.apply_button.setEnabled(True)
        self.accept()

    def _cleanup_drum_notes(self):
        """Очищает ноты вне барабанного диапазона для всех MIDI-клипов дорожки"""
        try:

            if not hasattr(self.track, 'midi_items'):
                return

            total_cleaned = 0

            for midi_item in self.track.midi_items:
                if hasattr(midi_item, 'piano_roll_data'):
                    data = midi_item.piano_roll_data
                    if hasattr(data, 'notes'):

                        notes_to_keep = []
                        for note in data.notes:
                            if 48 <= note.pitch <= 72:
                                notes_to_keep.append(note)
                            else:
                                total_cleaned += 1

                        data.notes.clear()
                        data.notes.extend(notes_to_keep)

                        if hasattr(midi_item, 'update_appearance'):
                            midi_item.update_appearance()

        except Exception as e:
            print(e)

    def _quick_refresh_piano_roll(self):
        """Быстро открывает и закрывает Piano Roll для обновления октав"""
        try:
            if hasattr(self.track, 'midi_items') and self.track.midi_items:
                midi_item = self.track.midi_items[0]

                # Проверяем тип инструмента
                is_drum = any(fx.type == 'instrument' and
                              any(drum_word in fx.name.lower()
                                  for drum_word in ['drum'])
                              for fx in self.selected_fx)

                if hasattr(midi_item, 'open_piano_roll'):
                    midi_item.open_piano_roll()

                    from PyQt6.QtCore import QTimer

                    def update_and_close():
                        if (hasattr(midi_item, 'piano_roll_window') and
                                midi_item.piano_roll_window and
                                midi_item.piano_roll_window.isVisible()):

                            piano_roll_window = midi_item.piano_roll_window

                            if is_drum:
                                if hasattr(piano_roll_window, 'setup_drum_mode'):
                                    piano_roll_window.setup_drum_mode()

                            # закрывает окно
                            piano_roll_window.close()

                    QTimer.singleShot(200, update_and_close)

        except Exception as e:
            print(e)

    def closeEvent(self, event):
        """Обработчик закрытия окна"""
        self._is_applying = False
        super().closeEvent(event)

    def setup_tabwidget_style(self):
        self.setStyleSheet('''QDialog {
    background-color: #3B3A4A;
    color: #FFFFFF;
}

QTabWidget::pane {
    border: 1px solid #575669;
    background-color: #252330;
}

QTabBar::tab {
    background-color: #252330;
    color: #FFFFFF;
    padding: 8px 16px;
    border: 1px solid #575669;
    border-bottom: none;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
}

QTabBar::tab:selected {
    background-color: #595168;
    color: #FFFFFF;
}

QTabBar::tab:hover {
    background-color: #575669;
}

QListWidget {
    background-color: #252330;
    color: #FFFFFF;
    border: 1px solid #575669;
    border-radius: 4px;
}

QListWidget::item {
    padding: 8px;
    border-bottom: 1px solid #575669;
}

QListWidget::item:selected {
    background-color: #595168;
    color: #FFFFFF;
}

QListWidget::item:hover {
    background-color: #575669;
}

QPushButton {
    background-color: #595168;
    border: 1px solid #575669;
    border-radius: 6px;
    color: #FFFFFF;
    padding: 8px 16px;
    font-weight: bold;
    font-size: 12px;
    min-width: 80px;
}

QPushButton:hover {
    background-color: #575669;
    border: 1px solid #A1A2AB;
}

QPushButton:pressed {
    background-color: #252330;
}

QPushButton:disabled {
    background-color: #575669;
    color: #A1A2AB;
    border: 1px solid #252330;
}''')