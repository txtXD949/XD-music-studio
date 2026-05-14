from PyQt6.QtWidgets import QGraphicsRectItem, QGraphicsTextItem
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QBrush, QCursor, QFont
from core.piano_roll_data import PianoRollData


class MidiGraphicsItem(QGraphicsRectItem):
    """MIDI Item в Arrange View - связывает Piano Roll с главным экраном"""

    def __init__(self, track, start_time=0.0, duration=4.0, name='MI'):
        width = 200
        height = 80
        super().__init__(0, 0, width, height)

        self.track = track
        self.start_time = start_time
        self.duration = duration
        self.name = name
        self.piano_roll_data = PianoRollData()

        self.piano_roll_data.lowest_note = 37  # C#3
        self.piano_roll_data.highest_note = 72  # C5

        self.original_pos = None
        self.original_track = track
        self.piano_roll_window = None

        self.setup_appearance()
        self.setup_label()

    def setup_appearance(self):
        """Настраиваем внешний вид"""
        self.update_appearance()

        self.setFlag(QGraphicsRectItem.GraphicsItemFlag.ItemIsMovable, True)
        self.setFlag(QGraphicsRectItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setFlag(QGraphicsRectItem.GraphicsItemFlag.ItemSendsGeometryChanges, True)

        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

    def setup_label(self):
        """Добавляем текстовую метку"""
        self.label = QGraphicsTextItem(self.name, self)
        font = QFont()
        font.setPointSize(8)
        font.setBold(True)
        self.label.setFont(font)
        self.label.setDefaultTextColor(QColor(255, 255, 255))

        text_rect = self.label.boundingRect()
        x = (self.rect().width() - text_rect.width()) / 2
        y = (self.rect().height() - text_rect.height()) / 2
        self.label.setPos(x, y)

    def mousePressEvent(self, event):
        """Обработчик нажатия - ИГНОРИРУЕМ ПРАВУЮ КНОПКУ МЫШИ, ВЫДЕЛЯЕМ ТОЛЬКО 1 ОБЪЕКТ"""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clear_selection()  # Снимаем выделение со всех
            self.setSelected(True)  # Выделяем только этот клип

            self.original_pos = self.pos()
            self.original_track = self.track
            super().mousePressEvent(event)

        elif event.button() == Qt.MouseButton.RightButton:
            event.ignore()

    def clear_selection(self):
        """Снимает выделение со всех MIDI-клипов на сцене"""
        scene = self.scene()
        if scene:
            for item in scene.items():
                if isinstance(item, MidiGraphicsItem):
                    item.setSelected(False)

    def mouseReleaseEvent(self, event):
        """При отпускании - привязываем к сетке и ОБНОВЛЯЕМ ИНСТРУМЕНТ"""
        if self.original_pos:
            current_pos = self.pos()
            snapped_x = round(current_pos.x() / 200) * 200

            # индекс из y координаты
            snapped_y = round(current_pos.y() / 100) * 100 + 10
            target_track_index = int((snapped_y - 10) / 100)

            # получаем сцену
            scene = self.scene()
            if scene:
                view = scene.views()[0] if scene.views() else None
                if view:
                    main_window = view.parent().parent() if view.parent() else None
                    if main_window and hasattr(main_window, 'tracks'):
                        tracks_count = len(main_window.tracks)

                        if target_track_index < 0 or target_track_index >= tracks_count:
                            self.setPos(self.original_pos)
                            self.track = self.original_track
                            self.original_pos = None
                            self.original_track = None
                            super().mouseReleaseEvent(event)
                            return

                        new_track = main_window.tracks[target_track_index]

                        if self.original_track and hasattr(self.original_track, 'midi_items'):
                            if self in self.original_track.midi_items:
                                self.original_track.midi_items.remove(self)

                        self.track = new_track
                        if self not in new_track.midi_items:
                            new_track.midi_items.append(self)

                        if main_window.is_playing:
                            main_window.prepare_playback_events()
                            main_window.sound_generator.stop_all_notes()

            snapped_x = max(0, snapped_x)
            self.setPos(snapped_x, snapped_y)
            self.start_time = snapped_x / 50

            scene = self.scene()
            if scene:
                view = scene.views()[0] if scene.views() else None
                if view:
                    main_window = view.parent().parent() if view.parent() else None
                    if main_window and main_window.is_playing:
                        main_window.prepare_playback_events()
                        main_window.sound_generator.stop_all_notes()

        self.original_pos = None
        self.original_track = None
        super().mouseReleaseEvent(event)

    def itemChange(self, change, value):
        """Обработчик изменений элемента - для выделения"""
        if change == QGraphicsRectItem.GraphicsItemChange.ItemSelectedChange:
            self.update_appearance()
        return super().itemChange(change, value)

    def update_appearance(self):
        """Обновляем внешний вид на основе содержимого и выделения"""
        if self.isSelected():
            # выделение
            if self.piano_roll_data.notes:
                self.setBrush(QBrush(QColor(37, 35, 48, 200)))
            else:
                self.setBrush(QBrush(QColor(57, 55, 68, 100)))
        else:
            # нет выдедления
            if self.piano_roll_data.notes:
                self.setBrush(QBrush(QColor(37, 35, 48, 200)))
            else:
                self.setBrush(QBrush(QColor(57, 55, 68, 100)))

    def mouseDoubleClickEvent(self, event):
        """Двойной клик - открыть Piano Roll"""
        if event.button() == Qt.MouseButton.LeftButton:
            self.open_piano_roll()
            event.accept()
        else:
            event.accept()

    def open_piano_roll(self):
        """Открывает окно Piano Roll для этого MIDI Item"""
        try:
            from ui.pianoroll_files.piano_roll_window import PianoRollWindow

            project_tempo = 120
            scene = self.scene()
            if scene:
                view = scene.views()[0] if scene.views() else None
                if view:
                    main_window = view.parent().parent() if view.parent() else None
                    if main_window and hasattr(main_window, 'project_tempo'):
                        project_tempo = main_window.project_tempo

            if (hasattr(self, 'piano_roll_window') and
                    self.piano_roll_window and
                    self.piano_roll_window.isVisible()):
                self.piano_roll_window.raise_()
                self.piano_roll_window.activateWindow()
                return

            # Создаем новое окно
            self.piano_roll_window = PianoRollWindow(project_tempo, main_window)
            self.piano_roll_window.midi_item = self
            self.piano_roll_window.track = self.track
            self.piano_roll_window.set_data(self.piano_roll_data)

            track_name = self.track.name if self.track else 'Unknown'
            self.piano_roll_window.setWindowTitle(f'Piano Roll - {track_name} - {self.name}')

            # Устанавливаем флаг для автоматического закрытия
            self.piano_roll_window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)

            # Подключаем сигнал уничтожения
            self.piano_roll_window.destroyed.connect(self.on_piano_roll_destroyed)

            self.piano_roll_window.show()
            self.piano_roll_window.raise_()
            self.piano_roll_window.activateWindow()

        except Exception as e:
            print(e)

    def on_piano_roll_destroyed(self):
        """Вызывается когда Piano Roll уничтожен"""
        if hasattr(self, 'piano_roll_window'):
            self.piano_roll_window = None

    def show_context_menu(self, screen_pos):
        """Показывает контекстное меню"""
        menu = MidiContextMenu(self)
        menu.exec(screen_pos)

    def on_piano_roll_closed(self):
        """Обновляем MIDI Item после редактирования в Piano Roll"""
        self.update_appearance()

    def set_name(self, new_name):
        """Изменяет имя MIDI Item"""
        self.name = new_name[:2]  # максимум 2 символа
        self.label.setPlainText(self.name)

        text_rect = self.label.boundingRect()
        x = (self.rect().width() - text_rect.width()) / 2
        y = (self.rect().height() - text_rect.height()) / 2
        self.label.setPos(x, y)