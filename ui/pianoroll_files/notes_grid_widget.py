from PyQt6.QtWidgets import QWidget, QApplication, QPushButton
from PyQt6.QtCore import Qt, QTimer, QRect
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush
from core.piano_roll_data import Note

import time

COLORS = {
    'background': '#3B3A4A',
    'surface': '#252330',
    'surface_light': '#575669',
    'accent': '#595168',
    'text_primary': '#FFFFFF',
    'text_secondary': '#A1A2AB',
    'mute_red': '#FF6B6B',
    'solo_yellow': '#FFD93D',
}


class NotesGridWidget(QWidget):
    def __init__(self, data, sound_generator, control_panel, piano_widget, history_manager):
        super().__init__()
        self.data = data
        self.sound_generator = sound_generator
        self.control_panel = control_panel
        self.piano_widget = piano_widget
        self.history_manager = history_manager

        self.octave_offset = 1
        self.lowest_note = 36
        self.highest_note = 72

        self.ticks_per_pixel = 10
        self.selected_notes = []
        self.dragging = False
        self.drag_start_pos = None
        self.drag_start_notes = None
        self.drag_mode = None
        self.playhead_pos = 0
        self.notes_playing = set()
        self.last_playhead_pos = 0

        self.home_button_width = 8
        self.home_button_height = 12

        self.grid_snap = True
        self.grid_step_ticks = self.data.ticks_per_beat // 4

        self.selection_rect = None
        self.selecting = False
        self.selection_start = None

        self.clipboard_notes = []

        self.key_height = 20
        self.lowest_note = 48
        self.highest_note = 72

        total_height = (self.highest_note - self.lowest_note + 1) * self.key_height
        self.setFixedHeight(total_height)
        self.setMinimumWidth(800)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self.default_velocity = 80
        self.default_duration = self.data.ticks_per_beat

        self.setStyleSheet(f"""
            QWidget {{
                background-color: {COLORS['background']};
                border: none;
            }}
        """)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        self.draw_background(painter)
        self.draw_grid(painter)
        self.draw_notes(painter)
        self.draw_playhead(painter)

        if self.selection_rect:
            painter.setPen(QPen(QColor(0, 120, 215), 1, Qt.PenStyle.DashLine))
            painter.setBrush(QBrush(QColor(0, 120, 215, 50)))
            painter.drawRect(self.selection_rect)

    def draw_background(self, painter):
        width = self.width()
        height = self.height()

        beats_per_measure = self.data.time_signature[0]
        ticks_per_measure = self.data.ticks_per_beat * beats_per_measure

        measure_width = ticks_per_measure / self.ticks_per_pixel
        measures = 4

        painter.fillRect(0, 0, width, height, QColor(COLORS['surface']))

        empty_area_start = measures * measure_width
        painter.fillRect(int(empty_area_start), 0, width - int(empty_area_start), height, QColor(COLORS['background']))

    def draw_grid(self, painter):
        width = self.width()
        height = self.height()

        ticks_per_beat = self.data.ticks_per_beat
        beats_per_measure = self.data.time_signature[0]
        ticks_per_measure = self.data.ticks_per_beat * beats_per_measure

        measure_width = ticks_per_measure / self.ticks_per_pixel
        measures = 4

        total_ticks = measures * ticks_per_measure

        for tick in range(0, total_ticks + self.grid_step_ticks, self.grid_step_ticks):
            x = tick / self.ticks_per_pixel
            if x > width:
                break

            if tick % ticks_per_measure == 0:
                painter.setPen(QPen(QColor(COLORS['surface_light']), 2))
                painter.setPen(QColor(COLORS['text_secondary']))
                measure_num = tick // ticks_per_measure + 1
                painter.drawText(int(x) + 5, 15, f'{measure_num}')
            elif tick % ticks_per_beat == 0:
                painter.setPen(QPen(QColor(COLORS['surface_light']), 1))
            else:
                painter.setPen(QPen(QColor(COLORS['background']), 1, Qt.PenStyle.DotLine))

            painter.drawLine(int(x), 0, int(x), height)

        for note in range(self.highest_note, self.lowest_note - 1, -1):
            y = self.note_to_y(note)
            painter.setPen(QPen(QColor(COLORS['background']), 1))
            painter.drawLine(0, int(y), width, int(y))

        empty_area_start = measures * measure_width
        if empty_area_start < width:
            painter.fillRect(int(empty_area_start), 0, width - int(empty_area_start), height,
                             QColor(COLORS['background']))

    def draw_notes(self, painter):
        max_time = self.data.get_max_time()

        for note in self.data.notes:
            if note.pitch < self.lowest_note or note.pitch > self.highest_note:
                continue

            note_end = note.start + note.duration
            if note_end > max_time:
                note.duration = max_time - note.start

            x = note.start / self.ticks_per_pixel
            y = self.note_to_y(note.pitch)
            width_val = max(3, note.duration / self.ticks_per_pixel)
            height_val = self.key_height

            visual_rect = QRect(
                int(x) + 3,
                int(y) + 2,
                int(width_val) - 6,
                int(height_val) - 3
            )

            base_color = QColor(COLORS['accent'])
            if note.pitch in self.notes_playing:
                base_color = QColor(COLORS['solo_yellow'])
            elif note in self.selected_notes:
                base_color = QColor(COLORS['mute_red'])

            velocity_factor = note.velocity / 127.0
            color = QColor(
                int(base_color.red() * velocity_factor),
                int(base_color.green() * velocity_factor),
                int(base_color.blue() * velocity_factor)
            )

            painter.fillRect(visual_rect, color)
            painter.setPen(QColor(COLORS['surface_light']))
            painter.drawRect(visual_rect)

            if width_val > 25:
                painter.setPen(QColor(COLORS['text_primary']))
                note_name = self.sound_generator.get_note_name(note.pitch)
                painter.drawText(visual_rect.x() + 2, visual_rect.y() + 15, f'{note_name}')

    def draw_playhead(self, painter):
        x = self.playhead_pos / self.ticks_per_pixel

        painter.setPen(QPen(QColor(COLORS['mute_red']), 2))
        painter.drawLine(int(x), 0, int(x), self.height())

        home_button_rect = QRect(0, 0, self.home_button_width, self.home_button_height)
        painter.setBrush(QBrush(QColor(COLORS['surface_light'])))
        painter.setPen(QPen(QColor(COLORS['background']), 1))
        painter.drawRect(home_button_rect)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.pos()

            ticks_per_measure = self.data.ticks_per_beat * self.data.time_signature[0]
            max_playable_x = (4 * ticks_per_measure) / self.ticks_per_pixel
            if pos.x() > max_playable_x:
                return

            home_button_rect = QRect(0, 0, self.home_button_width, self.home_button_height)
            if home_button_rect.contains(pos):
                self.playhead_pos = 0
                self.update()
                if self.control_panel.is_playing:
                    self.control_panel.start_time = time.time()
                return

            # ОСТАНАВЛИВАЕМ ВСЕ НОТЫ ПЕРЕД ЛЮБЫМ ДЕЙСТВИЕМ
            self.stop_all_notes()

            if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                self.selecting = True
                self.selection_start = pos
                self.selection_rect = QRect(pos, pos)
                self.selected_notes.clear()
            else:
                note = self.find_note_at(pos)

                if note:
                    if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                        if note not in self.selected_notes:
                            self.selected_notes.append(note)
                        else:
                            self.selected_notes.remove(note)
                    else:
                        if note not in self.selected_notes:
                            self.selected_notes = [note]

                    self.dragging = True
                    self.drag_start_pos = pos
                    self.drag_start_notes = [n.copy() for n in self.selected_notes]

                    note_rect = self.get_note_rect(note)
                    if pos.x() < note_rect.x() + 5:
                        self.drag_mode = 'resize_left'
                    elif pos.x() > note_rect.x() + note_rect.width() - 5:
                        self.drag_mode = 'resize_right'
                    else:
                        self.drag_mode = 'move'

                    self.play_note_preview(note)
                else:
                    if not (event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
                        self.selected_notes.clear()

                    pitch = self.y_to_pitch(pos.y())
                    start = int(pos.x() * self.ticks_per_pixel)

                    if self.grid_snap:
                        start = self.snap_to_grid(start)

                    max_time = self.data.get_max_time()
                    if start >= max_time:
                        return

                    duration = self.default_duration
                    if self.grid_snap:
                        duration = self.snap_to_grid(duration)

                    if start + duration > max_time:
                        duration = max_time - start

                    new_note = Note(pitch, start, duration, self.default_velocity)
                    self.data.add_note(new_note)
                    self.history_manager.save_state('Add note')

                    if not (event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
                        self.selected_notes = [new_note]
                    else:
                        self.selected_notes.append(new_note)

                    if self.control_panel.is_playing:
                        self.control_panel.update_playback_events()

                    self.play_note_preview(new_note)

            self.update()

        elif event.button() == Qt.MouseButton.RightButton:
            pos = event.pos()
            ticks_per_measure = self.data.ticks_per_beat * self.data.time_signature[0]
            max_playable_x = (4 * ticks_per_measure) / self.ticks_per_pixel
            if pos.x() > max_playable_x:
                return

            new_pos = int(pos.x() * self.ticks_per_pixel)

            if self.grid_snap:
                new_pos = self.snap_to_grid(new_pos)

            if self.control_panel.is_playing:
                self.control_panel.seek_playback(new_pos)
            else:
                self.playhead_pos = new_pos
                self.update()

    def mouseMoveEvent(self, event):
        if self.selecting:
            pos = event.pos()
            self.selection_rect = QRect(self.selection_start, pos).normalized()
            self.update()

        elif self.dragging and self.selected_notes:
            pos = event.pos()
            delta_x = pos.x() - self.drag_start_pos.x()
            max_time = self.data.get_max_time()

            if self.drag_mode == 'move':
                for i, note in enumerate(self.selected_notes):
                    new_start = self.drag_start_notes[i].start + int(delta_x * self.ticks_per_pixel)

                    if self.grid_snap:
                        new_start = self.snap_to_grid(new_start)

                    new_start = max(0, min(new_start, max_time - note.duration))

                    delta_y = pos.y() - self.drag_start_pos.y()

                    if abs(delta_y) > self.key_height / 2:
                        new_pitch = self.y_to_pitch(pos.y())
                        original_pitch = self.drag_start_notes[i].pitch
                        pitch_delta = new_pitch - self.y_to_pitch(self.drag_start_pos.y())
                        note.pitch = max(self.lowest_note, min(self.highest_note, original_pitch + pitch_delta))

                    note.start = new_start

            elif self.drag_mode == 'resize_left':
                delta_ticks = int(delta_x * self.ticks_per_pixel)
                for i, note in enumerate(self.selected_notes):
                    new_start = self.drag_start_notes[i].start + delta_ticks
                    new_start = max(0, new_start)
                    new_duration = self.drag_start_notes[i].duration - delta_ticks

                    if self.grid_snap:
                        new_start = self.snap_to_grid(new_start)
                        new_duration = self.snap_to_grid(new_duration)

                    if new_duration >= 10:
                        note.start = new_start
                        note.duration = new_duration

            elif self.drag_mode == 'resize_right':
                delta_ticks = int(delta_x * self.ticks_per_pixel)
                for i, note in enumerate(self.selected_notes):
                    new_duration = self.drag_start_notes[i].duration + delta_ticks

                    if self.grid_snap:
                        new_duration = self.snap_to_grid(new_duration)

                    new_duration = max(10, new_duration)

                    if note.start + new_duration > max_time:
                        new_duration = max_time - note.start

                    note.duration = new_duration

            self.update()

        elif event.buttons() & Qt.MouseButton.RightButton:
            pos = event.pos()
            ticks_per_measure = self.data.ticks_per_beat * self.data.time_signature[0]
            max_playable_x = (4 * ticks_per_measure) / self.ticks_per_pixel
            if pos.x() > max_playable_x:
                return

            new_pos = int(pos.x() * self.ticks_per_pixel)

            if self.grid_snap:
                new_pos = self.snap_to_grid(new_pos)

            if self.control_panel.is_playing:
                self.control_panel.seek_playback(new_pos)
            else:
                self.playhead_pos = new_pos
                self.update()

    def mouseReleaseEvent(self, event):
        if self.selecting:
            self.selecting = False
            if self.selection_rect:
                self.selected_notes = []
                for note in self.data.notes:
                    note_rect = self.get_note_rect(note)
                    if self.selection_rect.intersects(note_rect):
                        self.selected_notes.append(note)
            self.selection_rect = None
            if self.selected_notes:
                self.history_manager.save_state('Select notes')

        elif self.dragging and self.selected_notes:
            self.dragging = False
            self.drag_mode = None
            self.history_manager.save_state('Move notes')

            # останавливаем ноты
            self.stop_all_notes()

            if self.control_panel.is_playing:
                self.control_panel.update_playback_events()

        self.update()

    def wheelEvent(self, event):
        return

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Delete and self.selected_notes:
            for note in self.selected_notes:
                self.data.remove_note(note)
            self.history_manager.save_state('Delete notes')

            if self.control_panel.is_playing:
                self.control_panel.update_playback_events()

            self.selected_notes.clear()
            self.update()

        elif event.key() == Qt.Key.Key_Space:
            if not self.is_button_focused():
                self.control_panel.toggle_play()

        elif event.key() == Qt.Key.Key_Home:
            self.control_panel.stop_playback()
            self.playhead_pos = 0
            self.update()

        elif event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_Z:
                if self.history_manager.undo():
                    self.selected_notes.clear()
                    if self.control_panel.is_playing:
                        self.control_panel.update_playback_events()
                    self.update()

            elif event.key() == Qt.Key.Key_C:
                self.copy_selected_notes()

            elif event.key() == Qt.Key.Key_X:
                self.cut_selected_notes()

            elif event.key() == Qt.Key.Key_V:
                self.paste_notes()

            elif event.key() == Qt.Key.Key_A:
                self.select_all_notes()

    @staticmethod
    def is_button_focused():
        focused_widget = QApplication.focusWidget()
        return isinstance(focused_widget, QPushButton)

    def copy_selected_notes(self):
        if not self.selected_notes:
            return

        self.clipboard_notes = []
        for note in self.selected_notes:
            copied_note = Note(
                pitch=note.pitch,
                start=note.start,
                duration=note.duration,
                velocity=note.velocity
            )
            self.clipboard_notes.append(copied_note)

    def cut_selected_notes(self):
        if not self.selected_notes:
            return

        self.copy_selected_notes()

        for note in self.selected_notes:
            self.data.remove_note(note)

        self.history_manager.save_state('Cut notes')

        if self.control_panel.is_playing:
            self.control_panel.update_playback_events()

        self.selected_notes.clear()
        self.update()

    def paste_notes(self):
        if not self.clipboard_notes:
            return

        self.selected_notes.clear()

        if self.clipboard_notes:
            min_start = min(note.start for note in self.clipboard_notes)

            for note in self.clipboard_notes:
                time_offset = self.playhead_pos - min_start

                new_note = Note(
                    pitch=note.pitch,
                    start=note.start + time_offset,
                    duration=note.duration,
                    velocity=note.velocity
                )

                max_time = self.data.get_max_time()
                if new_note.start < max_time:
                    self.data.add_note(new_note)
                    self.selected_notes.append(new_note)

        self.history_manager.save_state('Paste notes')

        if self.control_panel.is_playing:
            self.control_panel.update_playback_events()

        self.update()

    def select_all_notes(self):
        self.selected_notes = self.data.notes.copy()
        self.update()

    def note_to_y(self, pitch):
        visual_note = self.highest_note - pitch
        return visual_note * self.key_height

    def get_note_rect(self, note):
        x = note.start / self.ticks_per_pixel
        y = self.note_to_y(note.pitch)
        width_val = max(5, note.duration / self.ticks_per_pixel)
        height_val = self.key_height
        return QRect(int(x), int(y), int(width_val), int(height_val))

    def find_note_at(self, pos):
        for note in self.data.notes:
            if note.pitch < self.lowest_note or note.pitch > self.highest_note:
                continue
            rect = self.get_note_rect(note)
            if rect.contains(pos):
                return note
        return None

    def y_to_pitch(self, y):
        visual_note = y // self.key_height
        note = self.highest_note - visual_note
        return max(self.lowest_note, min(self.highest_note, note))

    def stop_all_notes(self):
        """Останавливает все воспроизводимые ноты"""
        if hasattr(self, 'sound_generator') and self.sound_generator:
            self.sound_generator.stop_all_notes()

    def play_note_preview(self, note):
        """Воспроизводит ноту для предпрослушивания"""
        # Сначала останавливаем все ноты
        self.stop_all_notes()

        if hasattr(self, 'track_instrument') and self.track_instrument:
            if hasattr(self.piano_widget, 'get_drum_note_for_grid'):
                drum_note = self.piano_widget.get_drum_note_for_grid(note.pitch)
                drum_note_obj = Note(pitch=drum_note, velocity=note.velocity, start=note.start, duration=note.duration)

                self.sound_generator.play_note(drum_note_obj, self.track_instrument)

                # Автоматически останавливаем ноту через 300ms
                QTimer.singleShot(300, lambda: self.sound_generator.stop_note(drum_note))
            else:
                self.sound_generator.play_note(note, self.track_instrument)

                # Автоматически останавливаем ноту через 300ms
                QTimer.singleShot(300, lambda: self.sound_generator.stop_note(note.pitch))

    def update_playback(self, current_time):
        try:
            current_playing_notes = self.data.get_notes_playing_at(current_time)
            current_pitches = set(note.pitch for note in current_playing_notes)

            notes_to_stop = set(self.sound_generator.current_notes.keys()) - current_pitches
            for pitch in notes_to_stop:
                self.sound_generator.stop_note(pitch)

            for note in current_playing_notes:
                if note.pitch not in self.sound_generator.current_notes:
                    if (hasattr(self, 'piano_widget') and
                            hasattr(self.piano_widget, 'get_drum_note_for_playback')):
                        drum_note = self.piano_widget.get_drum_note_for_playback(note.pitch)
                        drum_note_obj = Note(pitch=drum_note, velocity=note.velocity)
                        self.sound_generator.play_note(drum_note_obj, self.track_instrument)
                    else:
                        self.sound_generator.play_note(note, self.track_instrument)

            self.notes_playing = current_pitches
            self.update()

        except Exception as e:
            print(e)

    def toggle_grid_snap(self):
        self.grid_snap = not self.grid_snap
        self.update()

    def snap_to_grid(self, position):
        if not self.grid_snap:
            return position

        snapped = round(position / self.grid_step_ticks) * self.grid_step_ticks
        return max(0, snapped)
