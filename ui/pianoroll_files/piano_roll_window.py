import sys
import os
from PyQt6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, QWidget, QPushButton, QLabel
from PyQt6.QtCore import Qt

from core.piano_roll_data import PianoRollData, Note
from core.audio_engine import SoundGenerator, HistoryManager
from ui.pianoroll_files.control_panel import ControlPanel
from ui.pianoroll_files.time_line_widget import TimelineWidget
from ui.pianoroll_files.piano_widget import PianoWidget
from ui.pianoroll_files.notes_grid_widget import NotesGridWidget


class PianoRollWindow(QMainWindow):
    """Окно piano roll"""

    def __init__(self, project_tempo=120, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.data = None
        self.sound_generator = None
        self.history_manager = None
        self.midi_item = None
        self.project_tempo = project_tempo
        self.track_instrument = None
        self.track = None

        self.octave_offset = 1  # По умолчанию октавы 3-4
        self.total_octaves = 6  # всего 6 октав
        self.notes_per_octave = 12

        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)

    def set_data(self, data):
        """Устанавливает данные и инициализирует UI"""
        self.data = data
        self.history_manager = HistoryManager(self.data)
        if self.parent and hasattr(self.parent, 'sound_generator'):
            self.sound_generator = self.parent.sound_generator
            if hasattr(self, 'track') and self.track:
                if hasattr(self.parent, 'track_manager'):
                    self.parent.track_manager.update_track_instrument(self.track)
                track_instrument = self.track.instrument
                self.track_instrument = track_instrument
        else:
            from core.audio_engine import SoundGenerator
            self.sound_generator = SoundGenerator()

        self.init_ui()

    def init_ui(self):
        """Инициализирует UI после установки данных"""
        self.setWindowTitle('Piano Roll')
        self.setFixedSize(1000, 650)

        self.setStyleSheet('''
            QMainWindow {
                background-color: #f0f0f0;
            }
            QWidget {
                font-family: Arial, sans-serif;
                font-size: 12px;
            }
        ''')

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)

        self.control_panel = ControlPanel(None, self.sound_generator)
        self.control_panel.set_project_tempo(self.project_tempo)
        main_layout.addWidget(self.control_panel)

        # Timeline с кнопками октав
        self.timeline = TimelineWidget(self.data, self)
        main_layout.addWidget(self.timeline)

        # Определяем тип Piano Widget
        is_drum_kit = self.track_instrument and any(drum_word in self.track_instrument.name.lower()
                                                    for drum_word in ['drum', 'percussion', 'bongo', 'conga'])

        if is_drum_kit:
            from ui.drumkit_files.drumkit_piano_widget import DrumPianoWidget
            self.piano_widget = DrumPianoWidget(self.sound_generator)
        else:
            from ui.pianoroll_files.piano_widget import PianoWidget
            self.piano_widget = PianoWidget(self.sound_generator)

        self.notes_widget = NotesGridWidget(
            self.data,
            self.sound_generator,
            self.control_panel,
            self.piano_widget,
            self.history_manager
        )

        # Передаем инструмент и настройки октав
        if hasattr(self, 'track_instrument'):
            self.piano_widget.track_instrument = self.track_instrument
            self.notes_widget.track_instrument = self.track_instrument

        self.control_panel.notes_widget = self.notes_widget
        self.history_manager.save_state('Initial state')

        piano_notes_layout = QHBoxLayout()
        piano_notes_layout.addWidget(self.piano_widget)
        piano_notes_layout.addWidget(self.notes_widget)

        main_layout.addLayout(piano_notes_layout)

        # ПОДКЛЮЧАЕМ КНОПКИ ОКТАВ ПОСЛЕ СОЗДАНИЯ ВСЕХ ВИДЖЕТОВ
        self.timeline.connect_octave_buttons(self)
        self.update_octave_display()

        # ПРИНУДИТЕЛЬНО ОБНОВЛЯЕМ ДИАПАЗОН ПРИ ЗАПУСКЕ
        self.update_piano_range()
        if hasattr(self, 'piano_widget') and self.piano_widget:
            self.piano_widget.update()

    def update_octave_display(self):
        """Обновляет отображение октав в timeline"""
        is_drum_kit = self.track_instrument and any(drum_word in self.track_instrument.name.lower()
                                                    for drum_word in ['drum'])

        if hasattr(self, 'timeline'):
            self.timeline.update_octave_display(self.octave_offset, is_drum_kit)

    def update_piano_range(self):
        """Обновляет диапазон нот в зависимости от выбранной октавы"""
        base_notes = {
            0: (24, 48),  # 1-2: C2 - C4
            1: (48, 72),  # 3-4: C4 - C6
            2: (72, 96)  # 5-6: C6 - C8
        }

        if self.octave_offset in base_notes:
            low_note, high_note = base_notes[self.octave_offset]

            if hasattr(self, 'piano_widget') and self.piano_widget:
                self.piano_widget.lowest_note = low_note
                self.piano_widget.highest_note = high_note
                self.piano_widget.total_notes = high_note - low_note + 1
                self.piano_widget.setFixedHeight(self.piano_widget.total_notes * self.piano_widget.key_height)

            if hasattr(self, 'notes_widget') and self.notes_widget:
                self.notes_widget.lowest_note = low_note
                self.notes_widget.highest_note = high_note
                self.notes_widget.octave_offset = self.octave_offset

    def octave_down(self):
        """Переключает на октаву ниже"""
        if self.octave_offset > 0:
            self.octave_offset -= 1
            self.update_octave_display()
            self.update_piano_range()
            if hasattr(self, 'piano_widget') and self.piano_widget:
                self.piano_widget.update()
            if hasattr(self, 'notes_widget') and self.notes_widget:
                self.notes_widget.update()

    def octave_up(self):
        """Переключает на октаву выше"""
        if self.octave_offset < 2:
            self.octave_offset += 1
            self.update_octave_display()
            self.update_piano_range()
            if hasattr(self, 'piano_widget') and self.piano_widget:
                self.piano_widget.update()
            if hasattr(self, 'notes_widget') and self.notes_widget:
                self.notes_widget.update()

    def closeEvent(self, event):
        """Обработчик закрытия окна"""
        try:
            # останавливаем воспроизведение если играет
            if hasattr(self, 'control_panel') and self.control_panel.is_playing:
                self.control_panel.stop_playback()

            self.sound_generator.stop_all_notes()

            self.destroyed.emit()

            super().closeEvent(event)

        except Exception as e:
            print(e)

    def setup_drum_mode(self):
        """Настраивает режим барабанов с фиксированными октавами"""
        try:
            self.lowest_note = 48  # C4
            self.highest_note = 72  # C6
            self._force_cleanup_drum_notes()
            self._update_drum_widgets()
            self._block_octaves()

        except Exception as e:
            print(e)

    def _force_cleanup_drum_notes(self):
        """СИЛЬНАЯ очистка нот вне барабанного диапазона"""
        if not self.data or not hasattr(self.data, 'notes'):
            return

        notes_before = len(self.data.notes)

        notes_to_keep = []
        for note in self.data.notes:
            if 48 <= note.pitch <= 72:
                notes_to_keep.append(note)

        self.data.notes.clear()
        self.data.notes.extend(notes_to_keep)

        # сохраняем в историю
        if hasattr(self, 'history_manager'):
            self.history_manager.save_state('Cleanup drum notes')

        if hasattr(self, 'notes_widget'):
            self.notes_widget.update()

    def cleanup_out_of_range_notes(self):
        """Очищает ноты вне барабанного диапазона"""
        if self.data and hasattr(self.data, 'notes'):

            notes_to_keep = []
            for note in self.data.notes:
                if 48 <= note.pitch <= 72:
                    notes_to_keep.append(note)

            # ПОЛНАЯ ЗАМЕНА списка нот
            self.data.notes.clear()
            self.data.notes.extend(notes_to_keep)

            # Сохраняем в историю и обновляем визуал
            if hasattr(self, 'history_manager'):
                self.history_manager.save_state('Cleanup drum notes')

            if hasattr(self, 'notes_widget'):
                self.notes_widget.update()

    def _update_drum_widgets(self):
        """Обновляет виджеты для барабанного режима"""
        if hasattr(self, 'piano_widget'):
            self.piano_widget.lowest_note = 48
            self.piano_widget.highest_note = 72
            self.piano_widget.total_notes = 25
            self.piano_widget.setFixedHeight(25 * self.piano_widget.key_height)
            self.piano_widget.update()

        if hasattr(self, 'notes_widget'):
            self.notes_widget.lowest_note = 48
            self.notes_widget.highest_note = 72
            self.notes_widget.update()

    def _block_octaves(self):
        """Блокирует переключение октав"""
        if hasattr(self, 'timeline'):
            self.timeline.octave_down_btn.setEnabled(False)
            self.timeline.octave_up_btn.setEnabled(False)
            self.timeline.octave_label.setText('-')

    def keyPressEvent(self, event):
        """Обработчик горячих клавиш в окне Piano Roll"""
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_Space:
                # игнорируем Ctrl+Space
                event.ignore()
                return
        super().keyPressEvent(event)
