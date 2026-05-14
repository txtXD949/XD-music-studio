from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPainter, QColor
from core.piano_roll_data import Note


class PianoWidget(QWidget):
    def __init__(self, sound_generator):
        super().__init__()
        self.sound_generator = sound_generator
        self.track_instrument = None
        self.setFixedWidth(80)
        self.key_height = 20
        self.lowest_note = 37  # C#3 по умолчанию (октавы 3-4)
        self.highest_note = 72  # C5
        self.total_notes = self.highest_note - self.lowest_note + 1
        self.setFixedHeight(self.total_notes * self.key_height)

        self.pressed_keys = set()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Рисуем клавиши
        for note in range(self.highest_note, self.lowest_note - 1, -1):
            y = self.note_to_y(note)

            if note in self.pressed_keys:
                color = QColor(255, 200, 100)
            elif self.is_white_key(note):
                color = QColor(255, 255, 255)
            else:
                color = QColor(0, 0, 0)

            if self.is_white_key(note):
                painter.fillRect(0, y, self.width(), self.key_height, color)
                painter.setPen(QColor(200, 200, 200))
            else:
                painter.fillRect(0, y, self.width() - 15, self.key_height, color)
                painter.setPen(QColor(100, 100, 100))

            painter.drawRect(0, y, self.width(), self.key_height)

            # Подписываем КАЖДУЮ ноту C (не только C1, C3, C5)
            # Это обеспечит правильные названия при смене октав
            if note % 12 == 0:  # Каждая нота C
                painter.setPen(QColor(100, 100, 100))
                note_name = self.sound_generator.get_note_name(note)
                painter.drawText(5, y + 15, note_name)

        painter.setPen(QColor(0, 0, 0))
        painter.drawRect(0, 0, self.width() - 1, self.height() - 1)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            note = self.y_to_note(event.pos().y())
            self.play_piano_note(note)

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            note = self.y_to_note(event.pos().y())
            if note not in self.pressed_keys:
                self.play_piano_note(note)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.sound_generator.stop_all_notes()
            self.pressed_keys.clear()
            self.update()

    def play_piano_note(self, note):
        test_note = Note(pitch=note, velocity=80)

        if self.track_instrument:
            self.sound_generator.play_note(test_note, self.track_instrument)

        self.pressed_keys.add(note)
        self.update()

        QTimer.singleShot(500, lambda: self.stop_piano_note(note))

    def stop_piano_note(self, note):
        if note in self.pressed_keys:
            self.sound_generator.stop_note(note)
            self.pressed_keys.remove(note)
            self.update()

    @staticmethod
    def is_white_key(note):
        note_in_octave = note % 12
        return note_in_octave in [0, 2, 4, 5, 7, 9, 11]

    def note_to_y(self, note):
        visual_note = self.highest_note - note
        return visual_note * self.key_height

    def y_to_note(self, y):
        visual_note = y // self.key_height
        note = self.highest_note - visual_note
        return max(self.lowest_note, min(self.highest_note, note))
