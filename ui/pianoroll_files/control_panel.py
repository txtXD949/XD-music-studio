import time
from PyQt6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel, QSlider, QComboBox, QFrame)
from PyQt6.QtCore import Qt, QTimer
from core.piano_roll_data import Note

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


class ControlPanel(QWidget):
    def __init__(self, notes_widget, sound_generator):
        super().__init__()
        self.notes_widget = notes_widget
        self.sound_generator = sound_generator
        self.is_playing = False
        self.play_timer = QTimer()
        self.play_timer.timeout.connect(self.update_playhead)
        self.start_time = 0
        self.project_tempo = 120

        self.playback_events = []
        self.current_event_index = 0

        self.init_ui()

    def init_ui(self):
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {COLORS['surface']};
                color: {COLORS['text_primary']};
                font-family: 'Segoe UI', Arial;
                border: none;
            }}
        """)

        layout = QHBoxLayout()
        layout.setContentsMargins(15, 8, 15, 8)
        layout.setSpacing(12)

        control_frame = QFrame()
        control_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['background']};
                border-radius: 6px;
                border: 1px solid {COLORS['surface_light']};
            }}
        """)
        control_layout = QHBoxLayout(control_frame)
        control_layout.setContentsMargins(10, 5, 10, 5)
        control_layout.setSpacing(8)

        self.play_button = QPushButton('Play')
        self.play_button.setFixedSize(120, 32)
        self.play_button.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['accent']};
                border: 1px solid {COLORS['surface_light']};
                border-radius: 4px;
                color: {COLORS['text_primary']};
                font-weight: bold;
                font-size: 11px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['surface_light']};
            }}
            QPushButton:pressed {{
                background-color: {COLORS['surface']};
            }}
        """)
        self.play_button.clicked.connect(self.toggle_play)
        self.play_button.installEventFilter(self)
        control_layout.addWidget(self.play_button)

        self.stop_button = QPushButton('Stop')
        self.stop_button.setFixedSize(80, 32)
        self.stop_button.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['surface_light']};
                border: 1px solid {COLORS['surface_light']};
                border-radius: 4px;
                color: {COLORS['text_primary']};
                font-weight: bold;
                font-size: 11px;
            }}
            QPushButton:hover {{
                background-color: #6B6A7A;
            }}
            QPushButton:pressed {{
                background-color: {COLORS['surface']};
            }}
        """)
        self.stop_button.clicked.connect(self.stop_playback)
        self.stop_button.installEventFilter(self)
        control_layout.addWidget(self.stop_button)

        self.clear_button = QPushButton('Clear All')
        self.clear_button.setFixedSize(100, 32)
        self.clear_button.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['surface_light']};
                border: 1px solid {COLORS['surface_light']};
                border-radius: 4px;
                color: {COLORS['text_primary']};
                font-weight: bold;
                font-size: 11px;
            }}
            QPushButton:hover {{
                background-color: #6B6A7A;
            }}
            QPushButton:pressed {{
                background-color: {COLORS['surface']};
            }}
        """)
        self.clear_button.clicked.connect(self.clear_all_notes)
        self.clear_button.installEventFilter(self)
        control_layout.addWidget(self.clear_button)

        self.snap_button = QPushButton('Snap: ON')
        self.snap_button.setFixedSize(100, 32)
        self.snap_button.setCheckable(True)
        self.snap_button.setChecked(True)
        self.snap_button.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['accent']};
                border: 1px solid {COLORS['surface_light']};
                border-radius: 4px;
                color: {COLORS['text_primary']};
                font-weight: bold;
                font-size: 11px;
            }}
            QPushButton:checked {{
                background-color: {COLORS['surface_light']};
            }}
            QPushButton:hover {{
                background-color: #6B6A7A;
            }}
        """)
        self.snap_button.clicked.connect(self.toggle_snap)
        self.snap_button.installEventFilter(self)
        control_layout.addWidget(self.snap_button)

        layout.addWidget(control_frame)

        params_frame = QFrame()
        params_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['background']};
                border-radius: 6px;
                border: 1px solid {COLORS['surface_light']};
            }}
        """)
        params_layout = QHBoxLayout(params_frame)
        params_layout.setContentsMargins(15, 5, 15, 5)
        params_layout.setSpacing(15)

        velocity_container = QFrame()
        velocity_container.setStyleSheet(f"border: none;")
        velocity_layout = QVBoxLayout(velocity_container)
        velocity_layout.setSpacing(2)
        velocity_layout.setContentsMargins(0, 0, 0, 0)

        velocity_label = QLabel('Velocity')
        velocity_label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 10px; font-weight: bold;")
        velocity_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        velocity_layout.addWidget(velocity_label)

        velocity_slider_layout = QHBoxLayout()
        velocity_slider_layout.setSpacing(8)

        self.velocity_slider = QSlider(Qt.Orientation.Horizontal)
        self.velocity_slider.setFixedWidth(120)
        self.velocity_slider.setRange(0, 127)
        self.velocity_slider.setValue(80)
        self.velocity_slider.setStyleSheet(f"""
            QSlider::groove:horizontal {{
                border: 1px solid {COLORS['surface_light']};
                background: {COLORS['surface']};
                height: 4px;
                border-radius: 2px;
            }}
            QSlider::handle:horizontal {{
                background: {COLORS['accent']};
                border: 1px solid {COLORS['text_primary']};
                width: 12px;
                height: 12px;
                margin: -4px 0;
                border-radius: 6px;
            }}
            QSlider::add-page:horizontal {{
                background: {COLORS['surface_light']};
                border-radius: 2px;
            }}
            QSlider::sub-page:horizontal {{
                background: {COLORS['accent']};
                border-radius: 2px;
            }}
        """)
        self.velocity_slider.valueChanged.connect(self.update_velocity)
        velocity_slider_layout.addWidget(self.velocity_slider)

        self.velocity_label = QLabel('80')
        self.velocity_label.setFixedWidth(25)
        self.velocity_label.setStyleSheet(f"""
            background-color: {COLORS['surface_light']};
            border-radius: 3px;
            padding: 2px 5px;
            color: {COLORS['text_primary']};
            font-weight: bold;
            font-size: 10px;
        """)
        self.velocity_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        velocity_slider_layout.addWidget(self.velocity_label)

        velocity_layout.addLayout(velocity_slider_layout)
        params_layout.addWidget(velocity_container)

        duration_container = QFrame()
        duration_container.setStyleSheet(f"border: none;")
        duration_layout = QVBoxLayout(duration_container)
        duration_layout.setSpacing(2)
        duration_layout.setContentsMargins(0, 0, 0, 0)

        duration_label = QLabel('Duration')
        duration_label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 10px; font-weight: bold;")
        duration_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        duration_layout.addWidget(duration_label)

        self.duration_combo = QComboBox()
        self.duration_combo.setFixedWidth(80)
        self.duration_combo.setStyleSheet(f"""
            QComboBox {{
                background-color: {COLORS['surface']};
                border: 1px solid {COLORS['surface_light']};
                border-radius: 4px;
                padding: 4px 8px;
                color: {COLORS['text_primary']};
                font-size: 10px;
            }}
            QComboBox::drop-down {{
                border: none;
                width: 15px;
            }}
            QComboBox::down-arrow {{
                image: none;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-top: 4px solid {COLORS['text_secondary']};
                width: 0px;
                height: 0px;
            }}
            QComboBox QAbstractItemView {{
                background-color: {COLORS['surface']};
                border: 1px solid {COLORS['surface_light']};
                color: {COLORS['text_primary']};
                selection-background-color: {COLORS['accent']};
            }}
        """)
        self.duration_combo.addItems(['1/4', '1/2', '1', '2', '4'])
        self.duration_combo.setCurrentIndex(2)
        self.duration_combo.currentIndexChanged.connect(self.update_duration)
        duration_layout.addWidget(self.duration_combo)
        params_layout.addWidget(duration_container)

        layout.addWidget(params_frame)

        self.info_label = QLabel('Ready')
        self.info_label.setStyleSheet(f"""
            background-color: {COLORS['background']};
            border-radius: 4px;
            padding: 6px 12px;
            color: {COLORS['text_secondary']};
            font-size: 10px;
            border: 1px solid {COLORS['surface_light']};
        """)
        self.info_label.setFixedHeight(32)
        layout.addWidget(self.info_label)

        layout.addStretch()

        self.setLayout(layout)

    def eventFilter(self, obj, event):
        if (event.type() == event.Type.KeyPress and
                event.key() == Qt.Key.Key_Space and
                isinstance(obj, QPushButton)):
            return True
        return super().eventFilter(obj, event)

    def change_grid_division(self, division_text):
        division_map = {'1/4': 4, '1/8': 8, '1/16': 16, '1/32': 32}
        if division_text in division_map:
            self.notes_widget.set_grid_division(division_map[division_text])

    def toggle_snap(self):
        self.notes_widget.toggle_grid_snap()
        snap_text = 'ON' if self.notes_widget.grid_snap else 'OFF'
        self.snap_button.setText(f'Snap: {snap_text}')

        if self.notes_widget.grid_snap:
            self.snap_button.setStyleSheet(f"""
                QPushButton {{
                    background-color: {COLORS['accent']};
                    border: 1px solid {COLORS['surface_light']};
                    border-radius: 4px;
                    color: {COLORS['text_primary']};
                    font-weight: bold;
                    font-size: 11px;
                }}
                QPushButton:hover {{
                    background-color: #6B6A7A;
                }}
            """)
        else:
            self.snap_button.setStyleSheet(f"""
                QPushButton {{
                    background-color: {COLORS['surface_light']};
                    border: 1px solid {COLORS['surface_light']};
                    border-radius: 4px;
                    color: {COLORS['text_primary']};
                    font-weight: bold;
                    font-size: 11px;
                }}
                QPushButton:hover {{
                    background-color: #6B6A7A;
                }}
            """)

    def set_project_tempo(self, tempo):
        self.project_tempo = tempo

    def ticks_per_second(self):
        if hasattr(self, 'project_tempo') and self.notes_widget and self.notes_widget.data:
            tps = (self.project_tempo * self.notes_widget.data.ticks_per_beat) / 60
            return tps
        return (120 * 480) / 60

    def clear_all_notes(self):
        if self.notes_widget.data.notes:
            self.notes_widget.history_manager.save_state('Clear all notes')
            self.notes_widget.data.clear_all_notes()
            self.notes_widget.selected_notes.clear()
            self.notes_widget.playhead_pos = 0
            self.notes_widget.update()
            self.info_label.setText('All notes cleared')

    def update_velocity(self, value):
        self.notes_widget.default_velocity = value
        self.velocity_label.setText(str(value))

    def update_duration(self, index):
        durations = [
            self.notes_widget.data.ticks_per_beat // 4,
            self.notes_widget.data.ticks_per_beat // 2,
            self.notes_widget.data.ticks_per_beat,
            self.notes_widget.data.ticks_per_beat * 2,
            self.notes_widget.data.ticks_per_beat * 4
        ]
        self.notes_widget.default_duration = durations[index]

    def toggle_play(self):
        try:
            if self.is_playing:
                self.is_playing = False
                self.play_button.setText('Play')
                self.play_timer.stop()
                self.sound_generator.stop_all_notes()
                self.info_label.setText('Paused')
            else:
                if not self.notes_widget or not self.notes_widget.data.notes:
                    self.info_label.setText('No notes to play!')
                    return

                self.is_playing = True
                self.play_button.setText('Pause')

                current_pos = self.notes_widget.playhead_pos
                self.start_time = time.time() - (current_pos / self.ticks_per_second())

                self.prepare_playback_events()

                if not self.playback_events:
                    self.info_label.setText('No playback events!')
                    self.is_playing = False
                    self.play_button.setText('Play')
                    return

                self.current_event_index = 0
                self.sound_generator.stop_all_notes()
                self.play_timer.start(16)
                self.info_label.setText('Playing...')

        except Exception as e:
            print(e)

    def update_playhead(self):
        try:
            if not self.is_playing:
                return

            elapsed = time.time() - self.start_time
            new_pos = int(elapsed * self.ticks_per_second())

            self.notes_widget.playhead_pos = new_pos
            self.info_label.setText(f'Time: {new_pos} ticks')

            while (self.current_event_index < len(self.playback_events) and
                   self.playback_events[self.current_event_index]['time'] <= new_pos):

                event = self.playback_events[self.current_event_index]

                if event['type'] == 'note_on':
                    self.play_note_event(event['note'])
                elif event['type'] == 'note_off':
                    self.sound_generator.stop_note(event['pitch'])

                self.current_event_index += 1

            max_time = self.notes_widget.data.get_max_playback_time()
            if new_pos >= max_time:
                self.stop_playback()
                self.info_label.setText('Finished')
                return

            self.notes_widget.update()

        except Exception as e:
            print(e)

    def play_note_event(self, note):
        instrument = None
        if hasattr(self.notes_widget, 'track_instrument'):
            instrument = self.notes_widget.track_instrument

        play_note = note

        if (hasattr(self.notes_widget, 'piano_widget') and
                hasattr(self.notes_widget.piano_widget, '__class__') and
                'DrumPianoWidget' in str(self.notes_widget.piano_widget.__class__)):
            drum_map = {
                72: 75, 71: 84, 70: 39, 69: 37, 68: 51, 67: 55, 66: 52,
                65: 49, 64: 57, 63: 42, 62: 46, 61: 44, 60: 38, 59: 40,
                58: 50, 57: 48, 56: 47, 55: 45, 54: 43, 53: 41, 52: 36,
                51: 35, 50: 54, 49: 56, 48: 58
            }
            drum_note = drum_map.get(note.pitch, note.pitch)
            play_note = Note(pitch=drum_note, velocity=note.velocity)

        if instrument:
            self.sound_generator.play_note(play_note, instrument)

    def update_playback(self, current_time):
        try:
            if not hasattr(self, 'notes_widget') or not self.notes_widget:
                return

            instrument = None
            if hasattr(self.notes_widget, 'track_instrument'):
                instrument = self.notes_widget.track_instrument

            current_playing_notes = self.notes_widget.data.get_notes_playing_at(current_time)
            current_note_objects = {note.pitch: note for note in current_playing_notes}
            current_pitches = set(current_note_objects.keys())

            previous_pitches = set(self.notes_widget.notes_playing) if hasattr(self.notes_widget,
                                                                               'notes_playing') else set()

            notes_to_stop = previous_pitches - current_pitches

            notes_to_start = []
            for note in current_playing_notes:
                if note.pitch not in previous_pitches:
                    notes_to_start.append(note)

            for pitch in notes_to_stop:
                self.sound_generator.stop_note(pitch)

            for note in notes_to_start:
                play_note = note

                if (hasattr(self.notes_widget, 'piano_widget') and
                        hasattr(self.notes_widget.piano_widget, '__class__') and
                        'DrumPianoWidget' in str(self.notes_widget.piano_widget.__class__)):

                    drum_note = note.pitch

                    if note.pitch == 72:
                        drum_note = 75
                    elif note.pitch == 71:
                        drum_note = 84
                    elif note.pitch == 70:
                        drum_note = 39
                    elif note.pitch == 69:
                        drum_note = 37
                    elif note.pitch == 68:
                        drum_note = 51
                    elif note.pitch == 67:
                        drum_note = 55
                    elif note.pitch == 66:
                        drum_note = 52
                    elif note.pitch == 65:
                        drum_note = 49
                    elif note.pitch == 64:
                        drum_note = 57
                    elif note.pitch == 63:
                        drum_note = 42
                    elif note.pitch == 62:
                        drum_note = 46
                    elif note.pitch == 61:
                        drum_note = 44
                    elif note.pitch == 60:
                        drum_note = 38
                    elif note.pitch == 59:
                        drum_note = 40
                    elif note.pitch == 58:
                        drum_note = 50
                    elif note.pitch == 57:
                        drum_note = 48
                    elif note.pitch == 56:
                        drum_note = 47
                    elif note.pitch == 55:
                        drum_note = 45
                    elif note.pitch == 54:
                        drum_note = 43
                    elif note.pitch == 53:
                        drum_note = 41
                    elif note.pitch == 52:
                        drum_note = 36
                    elif note.pitch == 51:
                        drum_note = 35
                    elif note.pitch == 50:
                        drum_note = 54
                    elif note.pitch == 49:
                        drum_note = 56
                    elif note.pitch == 48:
                        drum_note = 58

                    play_note = Note(pitch=drum_note, velocity=note.velocity)

                if instrument:
                    self.sound_generator.play_note(play_note, instrument)

            self.notes_widget.notes_playing = current_pitches
            self.notes_widget.update()

        except Exception as e:
            print(e)

    def stop_playback(self):
        try:
            self.is_playing = False
            self.play_button.setText('Play')
            self.play_timer.stop()

            if self.sound_generator:
                self.sound_generator.stop_all_notes()

            if hasattr(self, 'notes_widget'):
                self.notes_widget.playhead_pos = 0
                self.notes_widget.notes_playing.clear()
                self.notes_widget.update()

            self.current_event_index = 0
            self.info_label.setText('Stopped')

        except Exception as e:
            print(e)

    def get_drum_note_for_playback(self, grid_note):
        return self.grid_to_drum_mapping.get(grid_note, grid_note)

    def prepare_playback_events(self):
        self.playback_events = []

        try:
            if not self.notes_widget or not self.notes_widget.data:
                return

            notes_list = self.notes_widget.data.notes
            if not notes_list:
                return

            for note in notes_list:
                self.playback_events.append({
                    'time': note.start,
                    'type': 'note_on',
                    'note': note
                })
                self.playback_events.append({
                    'time': note.start + note.duration,
                    'type': 'note_off',
                    'pitch': note.pitch
                })

            self.playback_events.sort(key=lambda x: x['time'])

        except Exception as e:
            print(e)

    def start_playback(self):
        try:
            if not self.notes_widget or not self.notes_widget.data.notes:
                self.info_label.setText('No notes to play!')
                return

            self.prepare_playback_events()

            if not self.playback_events:
                self.info_label.setText('No playback events!')
                return

            self.is_playing = True
            self.play_button.setText('Pause (Space)')
            self.current_event_index = 0
            self.playhead_pos = self.notes_widget.playhead_pos

            self.start_time = time.time() - (self.playhead_pos / self.ticks_per_second())

            self.sound_generator.stop_all_notes()
            self.play_timer.start(16)
            self.info_label.setText('Playing...')

        except Exception as e:
            print(e)

    def seek_playback(self, new_pos):
        try:
            if not self.is_playing:
                return

            self.sound_generator.stop_all_notes()

            self.notes_widget.playhead_pos = new_pos
            self.start_time = time.time() - (new_pos / self.ticks_per_second())

            self.current_event_index = 0
            while (self.current_event_index < len(self.playback_events) and
                   self.playback_events[self.current_event_index]['time'] <= new_pos):
                self.current_event_index += 1

            self.notes_widget.update()

        except Exception as e:
            print(e)

    def update_playback_events(self):
        if self.is_playing:
            current_pos = self.notes_widget.playhead_pos
            self.prepare_playback_events()

            self.current_event_index = 0
            while (self.current_event_index < len(self.playback_events) and
                   self.playback_events[self.current_event_index]['time'] <= current_pos):
                self.current_event_index += 1
