from PyQt6.QtWidgets import (QApplication, QMainWindow, QDockWidget, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                             QLabel, QSlider, QScrollArea, QComboBox, QProgressBar,
                             QSpinBox, QGraphicsView, QGraphicsScene, QToolBar, QGraphicsRectItem,
                             QGraphicsTextItem, QGraphicsLineItem, QDialog, QMessageBox, QFileDialog)

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon, QBrush, QColor, QPen, QFont

from core import TrackManager
from ui.midi_graphics_item import MidiGraphicsItem
from core.piano_roll_data import PianoRollData, Note
from .about import AboutDialog
import time


class MainWindow(QMainWindow):
    COLORS = {
        'background': '#3B3A4A',
        'surface': '#252330',
        'i_surface': '#363449',
        'surface_light': '#575669',
        'accent': '#595168',
        'text_primary': '#FFFFFF',
        'text_secondary': '#A1A2AB',
        'mute_red': '#FF6B6B',
        'solo_yellow': '#FFD93D',
    }

    def __init__(self):
        super().__init__()
        self.setWindowTitle('XDMusicStudio')
        self.setWindowIcon(QIcon(self.load_logo()))
        self.setGeometry(100, 100, 1200, 700)
        self.setStyleSheet(f'background-color: {self.COLORS["background"]};')

        self.data = PianoRollData()

        self.currently_playing_notes = set()
        self.notes_to_stop = {}
        self.playback_events = []
        self.current_event_index = 0
        self.track_labels = {}

        self.clipboard = []

        self.history_manager = MainWindowHistoryManager(self)

        from core.audio_engine import SoundGenerator
        self.sound_generator = SoundGenerator()
        self.sound_generator.setup_audio()

        self.master_volume = 80
        if hasattr(self, 'sound_generator') and self.sound_generator.use_midi:
            self.update_midi_master_volume(self.master_volume)

        self.is_playing = False
        self.play_timer = QTimer()
        self.play_timer.timeout.connect(self.update_playback)
        self.playhead_pos = 0
        self.playhead_line = None

        self.is_dragging_playhead = False

        self.tracks = []
        self.track_height = 100

        self.current_measures = 32
        self.measure_width = 50
        self.grid_size = 4

        self.viewport_margin = 800
        self.auto_expand_timer = QTimer()
        self.auto_expand_timer.timeout.connect(self.check_viewport)

        self.project_tempo = 120

        self.setup_central_widget()
        self.setup_menubar()
        self.setup_tool_bar()
        self.setup_left_dock()
        self.setup_bottom_dock()

        self.track_manager = TrackManager()
        self.track_manager.refresh_all_track_instruments()

        self.setup_grid()
        self.setup_playhead()

        self.is_playing = False
        self.play_timer = QTimer()
        self.play_timer.timeout.connect(self.update_playback)
        self.playhead_pos = 0

        self.auto_expand_timer.start(100)

        self.resizeDocks([self.left_dock], [200], Qt.Orientation.Horizontal)
        self.resizeDocks([self.bottom_dock], [240], Qt.Orientation.Vertical)

    def setup_central_widget(self):
        central_widget = QWidget()
        central_widget.setStyleSheet(f'background-color: {self.COLORS["background"]};')
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)

        self.graphics_view = QGraphicsView()
        self.scene = QGraphicsScene()

        self.scene.setBackgroundBrush(QColor(self.COLORS['background']))

        scene_width = self.current_measures * self.measure_width
        scene_height = 2000
        self.scene.setSceneRect(0, 0, scene_width, scene_height)
        self.graphics_view.setScene(self.scene)

        self.graphics_view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.graphics_view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        self.graphics_view.setRenderHint(self.graphics_view.renderHints().Antialiasing)

        self.graphics_view.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self.graphics_view.mousePressEvent = self.graphics_view_mouse_press
        self.graphics_view.mouseMoveEvent = self.graphics_view_mouse_move
        self.graphics_view.mouseReleaseEvent = self.graphics_view_mouse_release
        self.graphics_view.mouseDoubleClickEvent = self.on_arrange_view_double_click
        self.graphics_view.keyPressEvent = self.graphics_view_key_press

        layout.addWidget(self.graphics_view)

    @staticmethod
    def load_logo():
        """Ищет путь логотипа"""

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

    def setup_grid(self):
        for item in self.scene.items():
            if hasattr(item, 'is_grid_line'):
                self.scene.removeItem(item)

        for i in range(self.current_measures + 1):
            x = i * self.measure_width

            if i % 4 == 0:
                line = QGraphicsRectItem(x, 0, 2, self.scene.height())
                line.setBrush(QBrush(QColor(self.COLORS['surface_light'])))
                line.setPen(QPen(Qt.PenStyle.NoPen))
            else:
                line = QGraphicsRectItem(x, 0, 1, self.scene.height())
                line.setBrush(QBrush(QColor(self.COLORS['surface'])))
                line.setPen(QPen(Qt.PenStyle.NoPen))

            line.is_grid_line = True
            line.setZValue(-2)
            self.scene.addItem(line)

            if i % 4 == 0:
                text_item = QGraphicsTextItem(f'{i}')
                text_item.setDefaultTextColor(QColor(self.COLORS['text_secondary']))
                text_item.setFont(QFont('Arial', 8))
                text_item.setPos(x + 5, 5)
                text_item.is_grid_line = True
                text_item.setZValue(0)
                self.scene.addItem(text_item)

        self.update_tracks_display()

    def update_tracks_display(self):
        """Обновляет отображение всех треков"""
        self.track_labels.clear()

        # Полностью очищаем старые элементы треков
        items_to_remove = []
        for item in self.scene.items():
            if hasattr(item, 'is_track_bg') or hasattr(item, 'is_track_label'):
                items_to_remove.append(item)

        for item in items_to_remove:
            self.scene.removeItem(item)

        # Создаем элементы для всех треков, включая последний
        for i, track in enumerate(self.tracks):
            y = i * self.track_height

            # Цвет фона трека с чередованием
            if track.mute:
                track_color = QColor(self.COLORS['mute_red'])
                track_color.setAlpha(80)
            elif track.solo:
                track_color = QColor(self.COLORS['solo_yellow'])
                track_color.setAlpha(80)
            else:
                # Чередующиеся цвета для обычных треков
                if i % 2 == 0:
                    track_color = QColor(self.COLORS['surface'])  # Основной цвет
                    track_color.setAlpha(120)
                else:
                    track_color = QColor(self.COLORS['i_surface'])  # Цвет для чередования
                    track_color.setAlpha(120)

            # Фон трека
            track_bg = QGraphicsRectItem(0, y, self.scene.width(), self.track_height)
            track_bg.setBrush(QBrush(track_color))
            track_bg.setPen(QPen(Qt.PenStyle.NoPen))
            track_bg.is_track_bg = True
            track_bg.track_index = i
            track_bg.setZValue(-1)
            self.scene.addItem(track_bg)

            # Метка трека
            track_label = QGraphicsTextItem(track.name)
            track_label.setDefaultTextColor(QColor(self.COLORS['text_primary']))
            track_label.setFont(QFont('Arial', 9, QFont.Weight.Bold))
            track_label.setPos(5, y + 5)
            track_label.is_track_label = True
            track_label.track_index = i
            track_label.setZValue(1)
            self.scene.addItem(track_label)

            # Сохраняем ссылку на метку в словаре
            self.track_labels[track] = track_label

        # Гарантируем, что сцена имеет достаточную высоту для всех треков
        total_height = len(self.tracks) * self.track_height
        if total_height > self.scene.height():
            self.scene.setSceneRect(0, 0, self.scene.width(), total_height + 100)

    def update_track_name_in_view(self, track, new_name):
        """Обновляет имя трека в графическом представлении"""
        if track in self.track_labels:
            self.track_labels[track].setPlainText(new_name)

    def check_viewport(self):
        viewport = self.graphics_view.viewport()
        viewport_rect = self.graphics_view.mapToScene(viewport.rect()).boundingRect()

        if viewport_rect.right() > self.scene.width() - self.viewport_margin:
            self.expand_scene()

    def expand_scene(self):
        self.current_measures += 16
        new_width = self.current_measures * self.measure_width

        self.scene.setSceneRect(0, 0, new_width, self.scene.height())

        self.setup_grid()

        if self.playhead_line:
            current_x = self.playhead_line.line().x1()
            self.playhead_line.setLine(current_x, 0, current_x, self.scene.height())

    def setup_left_dock(self):
        self.left_dock = QDockWidget('Tracks', self)
        self.left_dock.setMinimumWidth(175)
        self.left_dock.setMaximumWidth(250)

        self.left_dock.setStyleSheet(f'''
            QDockWidget {{
                background-color: {self.COLORS['surface']};
                color: {self.COLORS['text_primary']};
                font-weight: bold;
                border: 1px solid {self.COLORS['surface_light']};
            }}
            QDockWidget::title {{
                background-color: {self.COLORS['surface']};
                color: {self.COLORS['text_primary']};
                padding: 5px;
                text-align: center;
            }}
        ''')

        self.track_scroll = QScrollArea()
        self.track_area = QWidget()

        self.track_area.setStyleSheet(f'background-color: {self.COLORS["surface"]};')

        layout = QVBoxLayout(self.track_area)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        layout.setSpacing(5)
        layout.setContentsMargins(5, 5, 5, 5)

        self.track_scroll.setWidget(self.track_area)
        self.track_scroll.setWidgetResizable(True)
        self.track_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.track_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.track_scroll.setStyleSheet(f'''
            QScrollArea {{
                background-color: {self.COLORS['surface']};
                border: none;
            }}
            QScrollBar:vertical {{
                background-color: {self.COLORS['surface_light']};
                width: 10px;
                margin: 0px;
            }}
            QScrollBar::handle:vertical {{
                background-color: {self.COLORS['accent']};
                border-radius: 5px;
            }}
        ''')

        self.track_area.mouseDoubleClickEvent = self.on_add_track

        self.left_dock.setWidget(self.track_scroll)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.left_dock)

        self.left_dock.setFeatures(QDockWidget.DockWidgetFeature.DockWidgetMovable |
                                   QDockWidget.DockWidgetFeature.DockWidgetFloatable)

    def setup_bottom_dock(self):
        self.bottom_dock = QDockWidget('Mixer', self)
        self.bottom_dock.setFixedHeight(250)

        self.bottom_dock.setStyleSheet(f'''
            QDockWidget {{
                background-color: {self.COLORS['surface']};
                color: {self.COLORS['text_primary']};
                font-weight: bold;
                border: 1px solid {self.COLORS['surface_light']};
            }}
            QDockWidget::title {{
                background-color: {self.COLORS['surface']};
                color: {self.COLORS['text_primary']};
                padding: 5px;
                text-align: center;
            }}
        ''')

        self.mixer_scroll = QScrollArea()
        self.mixer_area = QWidget()

        self.mixer_area.setStyleSheet(f'background-color: {self.COLORS["surface"]};')

        layout = QHBoxLayout(self.mixer_area)
        layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        layout.setSpacing(10)
        layout.setContentsMargins(10, 5, 10, 5)

        self.mixer_scroll.setWidget(self.mixer_area)
        self.mixer_scroll.setWidgetResizable(True)

        self.mixer_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.mixer_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.mixer_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        self.mixer_scroll.setStyleSheet(f'''
            QScrollArea {{
                background-color: {self.COLORS['surface']};
                border: none;
            }}
            QScrollBar:horizontal {{
                background-color: {self.COLORS['surface_light']};
                height: 10px;
                margin: 0px;
            }}
            QScrollBar::handle:horizontal {{
                background-color: {self.COLORS['accent']};
                border-radius: 5px;
            }}
        ''')

        self.bottom_dock.setWidget(self.mixer_scroll)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.bottom_dock)

    def setup_tool_bar(self):
        tool_bar = QToolBar('')
        tool_bar.setStyleSheet(f'''
            QToolBar {{
                background-color: {self.COLORS['surface']};
                border: none;
                padding: 5px;
                spacing: 10px;
            }}
        ''')
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, tool_bar)

        self.play_btn = QPushButton()
        self.play_btn.setFixedSize(40, 40)
        self.play_btn.setCheckable(True)
        self.update_play_button_style()
        self.play_btn.clicked.connect(self.toggle_playback)

        self.stop_btn = QPushButton()
        self.stop_btn.setFixedSize(40, 40)
        self.stop_btn.setStyleSheet(f'''
            QPushButton {{
                background-color: {self.COLORS['accent']};
                border: 2px solid {self.COLORS['surface_light']};
                border-radius: 20px;
                color: {self.COLORS['text_primary']};
                font-size: 16px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {self.COLORS['surface_light']};
                border: 2px solid {self.COLORS['text_secondary']};
            }}
            QPushButton:pressed {{
                background-color: {self.COLORS['surface_light']};
                border: 2px solid {self.COLORS['text_primary']};
            }}
        ''')
        self.stop_btn.setText('■')
        self.stop_btn.clicked.connect(self.stop_playback)

        self.play_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.stop_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        tool_bar.addWidget(self.play_btn)
        tool_bar.addWidget(self.stop_btn)

        tool_bar.addSeparator()

        tempo_label = QLabel('Tempo')
        tempo_label.setStyleSheet(f'color: {self.COLORS["text_secondary"]}; font-size: 12px;')
        tool_bar.addWidget(tempo_label)

        self.tempo_spin = QSpinBox()
        self.tempo_spin.setRange(40, 240)
        self.tempo_spin.setValue(self.project_tempo)
        self.tempo_spin.valueChanged.connect(self.on_tempo_changed)
        self.tempo_spin.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.tempo_spin.setStyleSheet(f'''
            QSpinBox {{
                background-color: {self.COLORS['surface']};
                border: 1px solid {self.COLORS['surface_light']};
                border-radius: 3px;
                color: {self.COLORS['text_primary']};
                padding: 2px 5px;
                min-width: 50px;
            }}
            QSpinBox::up-button, QSpinBox::down-button {{
                background-color: {self.COLORS['accent']};
                border: 1px solid {self.COLORS['surface_light']};
                border-radius: 2px;
                width: 15px;
            }}
        ''')
        tool_bar.addWidget(self.tempo_spin)

        bpm_label = QLabel('BPM')
        bpm_label.setStyleSheet(f'color: {self.COLORS["text_secondary"]}; font-size: 12px;')
        tool_bar.addWidget(bpm_label)

        tool_bar.addWidget(QLabel(''))

    def setup_menubar(self):
        menu_bar = self.menuBar()

        menu_bar.setStyleSheet(f'''
            QMenuBar {{
                background-color: {self.COLORS['surface']};
                color: {self.COLORS['text_primary']};
                border: none;
            }}
            QMenuBar::item {{
                background-color: {self.COLORS['surface']};
                color: {self.COLORS['text_primary']};
                padding: 5px 10px;
            }}
            QMenuBar::item:selected {{
                background-color: {self.COLORS['accent']};
            }}
            QMenu {{
                background-color: {self.COLORS['surface']};
                color: {self.COLORS['text_primary']};
                border: 1px solid {self.COLORS['surface_light']};
            }}
            QMenu::item {{
                padding: 5px 20px;
            }}
            QMenu::item:selected {{
                background-color: {self.COLORS['accent']};
            }}
        ''')

        project_menu = menu_bar.addMenu('Project')

        new_act = project_menu.addAction('New Project')
        new_act.setShortcut('Ctrl+N')
        new_act.triggered.connect(self.new_project)

        export_menu = project_menu.addMenu('Export')

        export_midi = export_menu.addAction('Export to MIDI')
        export_midi.triggered.connect(self.export_midi)

        export_wav = export_menu.addAction('Export to WAV')
        export_wav.triggered.connect(self.export_wav)

        export_mp3 = export_menu.addAction('Export to MP3')
        export_mp3.triggered.connect(self.export_mp3)

        project_menu.addSeparator()

        exit_act = project_menu.addAction('Exit')
        exit_act.setShortcut('Ctrl+Q')
        exit_act.triggered.connect(self.close)

        edit_menu = menu_bar.addMenu('Edit')

        undo_act = edit_menu.addAction('Undo')
        undo_act.setShortcut('Ctrl+Z')
        undo_act.triggered.connect(self.undo)

        edit_menu.addSeparator()

        copy_act = edit_menu.addAction('Copy')
        copy_act.setShortcut('Ctrl+C')
        copy_act.triggered.connect(self.copy_selected_midi_items)

        cut_act = edit_menu.addAction('Cut')
        cut_act.setShortcut('Ctrl+X')
        cut_act.triggered.connect(self.cut_selected_midi_items)

        past_act = edit_menu.addAction('Paste')
        past_act.setShortcut('Ctrl+V')
        past_act.triggered.connect(self.paste_midi_items)

        edit_menu.addSeparator()

        delete_act = edit_menu.addAction('Delete')
        delete_act.setShortcut('Delete')
        delete_act.triggered.connect(self.delete_selected_midi_items)

        view_menu = menu_bar.addMenu('View')

        show_mix_act = view_menu.addAction('Show/Hide Mixer')
        show_mix_act.setShortcut('Ctrl+M')
        show_mix_act.triggered.connect(self.toggle_mixer_visibility)

        show_con_act = view_menu.addAction('Show/Hide Controllers')
        show_con_act.setShortcut('Ctrl+L')
        show_con_act.triggered.connect(self.toggle_controllers_visibility)

        about_menu = menu_bar.addMenu('About')

        help_menu = about_menu.addAction('Help')
        help_menu.setShortcut('F1')
        help_menu.triggered.connect(self.show_help)

    def on_add_track(self, event):
        try:
            track, controller, mixer = self.track_manager.create_track()

            # подключаем сигналы
            track.mute_changed.connect(self.on_track_mute_changed)
            track.solo_changed.connect(self.on_track_solo_changed)
            track.name_changed.connect(lambda name: self.update_track_name_in_view(track, name))

            track.mute_changed.connect(self.update_tracks_visual_state)
            track.solo_changed.connect(self.update_tracks_visual_state)
            track.name_changed.connect(lambda name: self.update_track_name_in_view(track, name))

            self.tracks.append(track)

            layout = self.track_area.layout()
            layout.addWidget(controller)
            layout.setAlignment(controller, Qt.AlignmentFlag.AlignTop)

            mixer_layout = self.mixer_area.layout()
            mixer_layout.addWidget(mixer)
            mixer_layout.setAlignment(mixer, Qt.AlignmentFlag.AlignLeft)

            self.setup_grid()

            self.update_tracks_visual_state()

            # Обновляем графическое представление
            self.update_tracks_display()

        except Exception as e:
            print(e)

    def on_tempo_changed(self, tempo):
        if tempo < 40 or tempo > 240:
            self.show_bpm_warning()
            self.tempo_spin.setValue(self.project_tempo)
        else:
            self.project_tempo = tempo

    def on_arrange_view_double_click(self, event):
        scene_pos = self.graphics_view.mapToScene(event.pos())

        items_at_pos = self.scene.items(scene_pos)
        for item in items_at_pos:
            if isinstance(item, MidiGraphicsItem):
                item.mouseDoubleClickEvent(event)
                return

        track_index = int(scene_pos.y() // self.track_height)

        if track_index < 0 or track_index >= len(self.tracks):
            super().mouseDoubleClickEvent(event)
            return

        measure_index = int(scene_pos.x() // (self.measure_width * self.grid_size))
        x = measure_index * (self.measure_width * self.grid_size)
        y = track_index * self.track_height + 10

        self.save_history_state('Create MIDI item')

        midi_item = MidiGraphicsItem(
            track=self.tracks[track_index],
            start_time=measure_index * 4,
            duration=4.0,
            name=f'M{measure_index + 1}'
        )

        midi_item.setPos(x, y)
        midi_item.track_index = track_index
        self.scene.addItem(midi_item)
        self.tracks[track_index].midi_items.append(midi_item)

    def on_key_press(self, event):
        if event.key() == Qt.Key.Key_Delete:
            self.delete_selected_midi_items()
        elif event.key() == Qt.Key.Key_Space:
            if not self.is_button_focused():
                self.toggle_playback()
                event.accept()

    @staticmethod
    def is_button_focused():
        focused_widget = QApplication.focusWidget()
        return isinstance(focused_widget, QPushButton)

    def closeEvent(self, event):
        try:
            if hasattr(self, 'is_playing') and self.is_playing:
                self.stop_playback()

            if hasattr(self, 'sound_generator'):
                self.sound_generator.stop_all_notes()

            if self.show_exit_confirmation():
                event.accept()
            else:
                event.ignore()

        except Exception as e:
            self.show_error_message(f'close error: {str(e)}')
            event.accept()

    def toggle_playback(self):
        try:
            if self.is_playing:
                self.pause_playback()
            else:
                self.start_playback_from_current()
            self.update_play_button_style()
        except Exception as e:
            print(e)

    def start_playback_from_current(self):
        try:
            max_ticks = self.get_max_project_time()
            if max_ticks == 0:
                return

            self.prepare_playback_events()

            if not self.playback_events:
                return

            self.is_playing = True
            self.play_btn.setText('⏸️')

            self.current_event_index = 0

            self.sound_generator.stop_all_notes()

            self.update_playhead_position()

            self.play_timer.start(16)

        except Exception as e:
            print(e)

    def pause_playback(self):
        self.is_playing = False
        self.play_btn.setText('▶')
        self.play_timer.stop()

        if hasattr(self, 'sound_generator'):
            self.sound_generator.stop_all_notes()

    def prepare_playback_events(self):
        self.playback_events = []

        for track_idx, track in enumerate(self.tracks):
            for midi_idx, midi_item in enumerate(track.midi_items):
                clip_id = f"{track_idx}_{midi_idx}"
                clip_start_ticks = int(midi_item.start_time * 4 * 480)

                for note in midi_item.piano_roll_data.notes:
                    start_time = clip_start_ticks + note.start
                    self.playback_events.append({
                        'time': start_time,
                        'type': 'note_on',
                        'note': note,
                        'clip_id': clip_id
                    })

                    end_time = clip_start_ticks + note.start + note.duration
                    self.playback_events.append({
                        'time': end_time,
                        'type': 'note_off',
                        'pitch': note.pitch,
                        'clip_id': clip_id
                    })

        self.playback_events.sort(key=lambda x: x['time'])

    def start_playback(self):
        try:
            max_ticks = self.get_max_project_time()
            if max_ticks == 0:
                return

            self.prepare_playback_events()

            if not self.playback_events:
                return

            self.is_playing = True
            self.play_btn.setText('⏸️')

            if self.playhead_pos >= max_ticks:
                self.playhead_pos = 0
            self.current_event_index = 0

            self.sound_generator.stop_all_notes()

            self.update_playhead_position()

            self.play_timer.start(16)

        except Exception as e:
            print(e)

    def stop_playback(self):
        self.is_playing = False
        self.play_timer.stop()

        if hasattr(self, 'sound_generator'):
            self.sound_generator.stop_all_notes()
            self.sound_generator.reset_midi_parameters()

        self.playhead_pos = 0
        self.current_event_index = 0
        self.playback_events = []
        self.update_playhead_position()

        self.update_play_button_style()

    def stop_all_playing_notes(self):
        """Останавливает все воспроизводимые ноты"""
        if hasattr(self, 'sound_generator'):
            self.sound_generator.stop_all_notes()

    def on_track_mute_changed(self, track):
        """Вызывается когда меняется mute трека"""
        self.stop_all_playing_notes()

    def on_track_solo_changed(self, track):
        """Вызывается когда меняется solo трека"""
        self.stop_all_playing_notes()

    def update_playback(self):
        try:
            if not self.is_playing:
                return

            max_ticks = self.get_max_project_time()
            if max_ticks == 0:
                self.stop_playback()
                return

            if self.playhead_pos > max_ticks:
                self.playhead_pos = max_ticks

            if self.playhead_pos >= max_ticks:
                self.stop_playback()
                return

            # Обновляем состояния воспроизведения всех треков
            self.track_manager.update_playback_state()

            any_solo = any(track.solo for track in self.tracks)

            # УБИРАЕМ лишнюю остановку нот здесь - это дублирует логику
            # for track in self.tracks:
            #     if track.mute or (any_solo and not track.solo):
            #         for midi_item in track.midi_items:
            #             for note in midi_item.piano_roll_data.notes:
            #                 self.sound_generator.stop_note(note.pitch)

            while (self.current_event_index < len(self.playback_events) and
                   self.playback_events[self.current_event_index]['time'] <= self.playhead_pos):

                event = self.playback_events[self.current_event_index]
                track_index = int(event['clip_id'].split('_')[0])

                if 0 <= track_index < len(self.tracks):
                    track = self.tracks[track_index]

                    # Проверяем должен ли трек воспроизводиться
                    should_play = not track.mute and (not any_solo or track.solo)

                    if should_play:
                        if event['type'] == 'note_on':
                            track_instrument = track.instrument
                            if not track_instrument:
                                track_instrument = self.track_manager.get_track_instrument(track)

                            play_note = event['note']
                            original_note = event['note'].pitch

                            if track_instrument:
                                is_drum = any(drum_word in track_instrument.name.lower()
                                              for drum_word in ['drum', 'percussion', 'bongo', 'conga'])

                                if is_drum:
                                    if original_note < 48 or original_note > 72:
                                        self.current_event_index += 1
                                        continue

                                    drum_map = {
                                        72: 75, 71: 84, 70: 39, 69: 37, 68: 51, 67: 55, 66: 52,
                                        65: 49, 64: 57, 63: 42, 62: 46, 61: 44, 60: 38, 59: 40,
                                        58: 50, 57: 48, 56: 47, 55: 45, 54: 43, 53: 41, 52: 36,
                                        51: 35, 50: 54, 49: 56, 48: 58
                                    }
                                    drum_note = drum_map.get(original_note, original_note)
                                    play_note = Note(pitch=drum_note, velocity=event['note'].velocity)

                                self.sound_generator.play_note(play_note, track_instrument, track=track)

                        elif event['type'] == 'note_off':
                            self.sound_generator.stop_note(event['pitch'])

                    self.current_event_index += 1

            ticks_per_second = (self.project_tempo * 480) / 60
            self.playhead_pos += int(16 * ticks_per_second / 1000)

            playhead_visual_ticks = self.playhead_pos / 4

            pixels_per_tick = self.measure_width / 480.0
            x_pos = playhead_visual_ticks * pixels_per_tick

            if self.playhead_line:
                self.playhead_line.setLine(x_pos, 0, x_pos, self.scene.height())

        except Exception as e:
            print(e)
            self.stop_playback()

    def on_volume_changed(self, volume):
        try:
            self.master_volume = volume
            self.apply_master_volume(volume)
        except Exception as e:
            print(e)

    def apply_master_volume(self, volume):
        for track in self.tracks:
            track.volume = volume
            if hasattr(track, 'mixer_controller'):
                track.mixer_controller.volume_slider.setValue(volume)

        self.update_midi_master_volume(volume)

    def update_midi_master_volume(self, volume):
        if not hasattr(self, 'sound_generator') or not self.sound_generator.use_midi:
            return
        try:
            midi_volume = int(volume * 1.27)
            for channel in range(16):
                if channel != 9:
                    self.sound_generator.midi_out.write_short(0xB0 + channel, 7, midi_volume)
        except Exception as e:
            print(e)

    def get_max_project_time(self):
        max_time = 0
        has_notes = False

        for track in self.tracks:
            for midi_item in track.midi_items:
                if midi_item.piano_roll_data.notes:
                    has_notes = True
                    clip_start_ticks = int(midi_item.start_time * 4 * 480)
                    clip_end_time = midi_item.piano_roll_data.get_max_time()
                    clip_end_ticks = clip_start_ticks + clip_end_time
                    max_time = max(max_time, clip_end_ticks)

        if not has_notes:
            return 0

        return max_time

    def update_tracks_visual_state(self):
        """Обновляет визуальное состояние треков"""
        for item in self.scene.items():
            if hasattr(item, 'is_track_bg') and hasattr(item, 'track_index'):
                track_index = item.track_index

                if 0 <= track_index < len(self.tracks):
                    track = self.tracks[track_index]

                    # ВОЗВРАЩАЕМ СТАРУЮ ЛОГИКУ ОСТАНОВКИ НОТ
                    was_muted = getattr(track, '_was_muted', False)
                    if track.mute and not was_muted:
                        # Останавливаем все ноты при включении mute
                        if hasattr(self, 'sound_generator'):
                            self.sound_generator.stop_all_notes()

                    track._was_muted = track.mute

                    # Обновляем цвет
                    if track.mute:
                        new_color = QColor(self.COLORS['mute_red'])
                        new_color.setAlpha(80)
                    elif track.solo:
                        new_color = QColor(self.COLORS['solo_yellow'])
                        new_color.setAlpha(80)
                    else:
                        # Чередующиеся цвета
                        if track_index % 2 == 0:
                            new_color = QColor(self.COLORS['surface'])
                            new_color.setAlpha(120)
                        else:
                            new_color = QColor(self.COLORS['i_surface'])
                            new_color.setAlpha(120)

                    item.setBrush(QBrush(new_color))

    def setup_playhead(self):
        if self.playhead_line and self.playhead_line in self.scene.items():
            self.scene.removeItem(self.playhead_line)

        self.playhead_line = QGraphicsLineItem(0, 0, 0, self.scene.height())
        self.playhead_line.setPen(QPen(QColor(self.COLORS['accent']), 3))
        self.playhead_line.setZValue(10)

        self.scene.addItem(self.playhead_line)

        self.update_playhead_position()

    def update_playhead_position(self):
        if not self.playhead_line:
            return

        playhead_visual_ticks = self.playhead_pos / 4

        pixels_per_tick = self.measure_width / 480.0
        x_pos = playhead_visual_ticks * pixels_per_tick

        self.playhead_line.setLine(x_pos, 0, x_pos, self.scene.height())

    def graphics_view_mouse_press(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            self.is_dragging_playhead = True
            self.update_playhead_from_mouse(event)
            event.accept()
        elif event.button() == Qt.MouseButton.LeftButton:
            QGraphicsView.mousePressEvent(self.graphics_view, event)
        else:
            QGraphicsView.mousePressEvent(self.graphics_view, event)

    def graphics_view_mouse_move(self, event):
        if hasattr(self, 'is_dragging_playhead') and self.is_dragging_playhead:
            self.update_playhead_from_mouse(event)
            event.accept()
        else:
            QGraphicsView.mouseMoveEvent(self.graphics_view, event)

    def graphics_view_mouse_release(self, event):
        if event.button() == Qt.MouseButton.RightButton and hasattr(self, 'is_dragging_playhead'):
            self.is_dragging_playhead = False
            event.accept()
        else:
            QGraphicsView.mouseReleaseEvent(self.graphics_view, event)

    def update_playhead_from_mouse(self, event):
        scene_pos = self.graphics_view.mapToScene(event.pos())
        x_pos = max(0, scene_pos.x())

        pixels_per_tick = self.measure_width / 480.0
        new_playhead_pos = int(x_pos / pixels_per_tick) * 4

        max_ticks = self.get_max_project_time()
        if max_ticks > 0:
            new_playhead_pos = min(new_playhead_pos, max_ticks)
        else:
            new_playhead_pos = 0

        self.playhead_pos = new_playhead_pos
        self.current_event_index = 0

        if self.is_playing:
            self.prepare_playback_events()
            self.sound_generator.stop_all_notes()

        self.update_playhead_position()

    def graphics_view_key_press(self, event):
        focused_widget = QApplication.focusWidget()
        if isinstance(focused_widget, (QPushButton, QSpinBox, QSlider)):
            QGraphicsView.keyPressEvent(self.graphics_view, event)
            return

        if event.key() == Qt.Key.Key_Space:
            self.toggle_playback()
            event.accept()

        elif event.key() == Qt.Key.Key_Home:
            self.stop_playback()
            event.accept()

        elif event.key() == Qt.Key.Key_Delete:
            self.delete_selected_midi_items()
            event.accept()

        elif event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_Z:
                self.undo()
                event.accept()
            elif event.key() == Qt.Key.Key_C:
                self.copy_selected_midi_items()
                event.accept()
            elif event.key() == Qt.Key.Key_X:
                self.cut_selected_midi_items()
                event.accept()
            elif event.key() == Qt.Key.Key_V:
                self.paste_midi_items()
                event.accept()
            elif event.key() == Qt.Key.Key_Q:
                self.close()
                event.accept()
            elif event.key() == Qt.Key.Key_M:
                self.bottom_dock.setVisible(not self.bottom_dock.isVisible())
                event.accept()
            elif event.key() == Qt.Key.Key_L:
                self.left_dock.setVisible(not self.left_dock.isVisible())
                event.accept()
            elif event.key() == Qt.Key.Key_A:
                QGraphicsView.keyPressEvent(self.graphics_view, event)
            else:
                QGraphicsView.keyPressEvent(self.graphics_view, event)
        else:
            QGraphicsView.keyPressEvent(self.graphics_view, event)

    def copy_selected_midi_items(self):
        selected_items = [item for item in self.scene.selectedItems() if isinstance(item, MidiGraphicsItem)]

        if selected_items:
            item = selected_items[0]
            self.clipboard = []

            clip_data = {
                'track_index': self.tracks.index(item.track) if item.track in self.tracks else 0,
                'start_time': item.start_time,
                'duration': item.duration,
                'name': item.name,
                'piano_roll_data': self.copy_piano_roll_data(item.piano_roll_data),
                'x': item.pos().x(),
                'y': item.pos().y(),
                'width': item.rect().width(),
                'height': item.rect().height()
            }
            self.clipboard.append(clip_data)
        else:
            self.clipboard = []

    @staticmethod
    def copy_piano_roll_data(piano_roll_data):
        from core.piano_roll_data import PianoRollData, Note

        new_data = PianoRollData()
        new_data.notes = [Note(note.pitch, note.start, note.duration, note.velocity) for note in piano_roll_data.notes]
        new_data.time_signature = piano_roll_data.time_signature
        new_data.ticks_per_beat = piano_roll_data.ticks_per_beat
        new_data.total_measures = piano_roll_data.total_measures
        return new_data

    def cut_selected_midi_items(self):
        selected_items = [item for item in self.scene.selectedItems() if isinstance(item, MidiGraphicsItem)]

        if selected_items:
            item = selected_items[0]

            self.save_history_state('Cut MIDI item')

            self.copy_selected_midi_items()

            if item.track and hasattr(item.track, 'midi_items'):
                if item in item.track.midi_items:
                    item.track.midi_items.remove(item)
            self.scene.removeItem(item)

    def paste_midi_items(self):
        if not self.clipboard:
            return

        clip_data = self.clipboard[0]

        self.save_history_state('Paste MIDI item')

        for item in self.scene.selectedItems():
            item.setSelected(False)

        # Находим позицию для вставки со смещением
        playhead_visual_ticks = self.playhead_pos / 4
        pixels_per_tick = self.measure_width / 480.0
        playhead_x = playhead_visual_ticks * pixels_per_tick

        # Вычисляем смещение от оригинальной позиции
        original_x = clip_data['x']
        offset_x = playhead_x - original_x

        # Применяем выравнивание по сетке
        grid_size = self.measure_width  # или другой размер сетки
        target_x = original_x + offset_x
        target_x = round(target_x / grid_size) * grid_size  # Выравнивание по сетке

        target_track_index = clip_data['track_index']

        # Проверяем что индекс трека валидный
        if target_track_index >= len(self.tracks):
            target_track_index = 0

        target_track = self.tracks[target_track_index] if self.tracks else None

        if not target_track:
            return

        # Вычисляем новое время начала относительно playhead
        new_start_time = self.pixels_to_ticks(target_x) / 4

        new_midi_item = MidiGraphicsItem(
            track=target_track,
            start_time=new_start_time,
            duration=clip_data['duration'],
            name=self.generate_paste_name(clip_data['name'])
        )

        new_midi_item.piano_roll_data = self.copy_piano_roll_data(clip_data['piano_roll_data'])

        new_midi_item.setPos(target_x, clip_data['y'])
        new_midi_item.update_appearance()

        self.scene.addItem(new_midi_item)
        target_track.midi_items.append(new_midi_item)

        new_midi_item.setSelected(True)

    def delete_selected_midi_items(self):
        selected_items = [item for item in self.scene.selectedItems() if isinstance(item, MidiGraphicsItem)]

        if selected_items:
            item = selected_items[0]

            self.save_history_state('Delete MIDI item')

            if item.track and hasattr(item.track, 'midi_items'):
                if item in item.track.midi_items:
                    item.track.midi_items.remove(item)

            self.scene.removeItem(item)

    def save_history_state(self, description=''):
        self.history_manager.save_state(description)

    def undo(self):
        if self.history_manager.undo():
            return True
        else:
            return False

    def pixels_to_ticks(self, pixels):
        pixels_per_tick = self.measure_width / 480.0
        return int(pixels / pixels_per_tick)

    def generate_paste_name(self, original_name):
        base_name = original_name.replace("'", "").replace('"', '')

        same_name_count = 0
        for track in self.tracks:
            for midi_item in track.midi_items:
                if midi_item.name.startswith(base_name):
                    same_name_count += 1

        if same_name_count > 0:
            return f"{base_name}{same_name_count + 1}"
        else:
            return base_name

    def new_project(self):
        if self.tracks:
            if not self.show_new_project_confirmation():
                return

        self.clear_project()

        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setWindowTitle('New Project')
        msg.setText('New project created!')
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        self.setup_messagebox_style(msg)
        msg.exec()

    def toggle_mixer_visibility(self):
        self.bottom_dock.setVisible(not self.bottom_dock.isVisible())

    def toggle_controllers_visibility(self):
        self.left_dock.setVisible(not self.left_dock.isVisible())

    def show_help(self):
        about_dialog = AboutDialog(self)
        about_dialog.setStyleSheet(f'''
            QDialog {{
                background-color: {self.COLORS['background']};
                color: {self.COLORS['text_primary']};
            }}
            QLabel {{
                color: {self.COLORS['text_primary']};
                font-size: 12px;
            }}
            QTextBrowser {{
                background-color: {self.COLORS['surface']};
                border: 1px solid {self.COLORS['surface_light']};
                border-radius: 4px;
                color: {self.COLORS['text_primary']};
                padding: 10px;
                font-size: 12px;
            }}
            QPushButton {{
                background-color: {self.COLORS['accent']};
                border: 1px solid {self.COLORS['surface_light']};
                border-radius: 4px;
                color: {self.COLORS['text_primary']};
                padding: 10px 20px;
                min-width: 100px;
                font-size: 13px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {self.COLORS['surface_light']};
            }}
        ''')
        about_dialog.exec()

    def show_render_dialog(self, selected_format=None):
        dialog = QDialog(self)
        dialog.setWindowTitle('Project Rendering')
        dialog.setFixedSize(550, 250)
        dialog.setModal(True)
        self.setup_dialog_style(dialog)

        layout = QVBoxLayout(dialog)
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)

        progress_label = QLabel('Rendering progress:')
        progress_label.setStyleSheet(f'font-size: 14px; font-weight: bold;')
        layout.addWidget(progress_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(30)
        layout.addWidget(self.progress_bar)

        format_layout = QHBoxLayout()
        format_label = QLabel('Export format:')
        format_label.setStyleSheet(f'font-size: 14px; font-weight: bold;')
        format_layout.addWidget(format_label)

        self.format_combo = QComboBox()
        self.format_combo.setFixedHeight(35)
        self.format_combo.setStyleSheet(f'font-size: 13px;')

        # Добавляем все форматы, но WAV и MP3 делаем недоступными
        self.format_combo.addItem('MIDI (.mid)')  # Доступно
        self.format_combo.addItem('WAV (.wav)')  # Недоступно
        self.format_combo.addItem('MP3 (.mp3)')  # Недоступно

        # Делаем WAV и MP3 недоступными для выбора
        model = self.format_combo.model()
        model.item(1).setEnabled(False)  # WAV
        model.item(2).setEnabled(False)  # MP3

        # Устанавливаем подсказки для недоступных форматов
        self.format_combo.setItemData(1, 'Export to WAV temporarily unavailable', Qt.ItemDataRole.ToolTipRole)
        self.format_combo.setItemData(2, 'Export to MP3 temporarily unavailable', Qt.ItemDataRole.ToolTipRole)

        format_layout.addWidget(self.format_combo)
        format_layout.addStretch()
        layout.addLayout(format_layout)

        layout.addStretch()

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(15)

        render_btn = QPushButton('Rendering')
        render_btn.setFixedHeight(40)
        render_btn.setStyleSheet(f'font-size: 14px; font-weight: bold;')

        cancel_btn = QPushButton('Cancel')
        cancel_btn.setFixedHeight(40)
        cancel_btn.setStyleSheet(f'font-size: 14px; font-weight: bold;')

        render_btn.clicked.connect(lambda: self.start_render(dialog))
        cancel_btn.clicked.connect(dialog.reject)

        btn_layout.addWidget(render_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

        dialog.exec()

    @staticmethod
    def get_format_index(format_name):
        format_mapping = {
            'mid': 0,
            'wav': 1,
            'mp3': 2
        }
        return format_mapping.get(format_name, -1)

    def start_render(self, dialog):
        try:
            selected_format_text = self.format_combo.currentText()

            # Проверяем, доступен ли выбранный формат
            if 'WAV' in selected_format_text or 'MP3' in selected_format_text:
                self.show_error_message("Export to WAV and MP3 temporarily unavailable\nOnly MIDI export is available")
                return

            file_extension = self.extract_file_extension(selected_format_text)

            file_path, _ = QFileDialog.getSaveFileName(
                self,
                'Save render',
                f'project{file_extension}',
                f'*{file_extension}'
            )

            if not file_path:
                return

            # Запускаем рендеринг только для MIDI
            if file_extension == '.mid':
                self.simulate_render_progress(file_path, selected_format_text, dialog)
            else:
                self.show_error_message("Selected export format is unavailable")

        except Exception as e:
            self.show_error_message(f"Render error: {str(e)}")

    @staticmethod
    def extract_file_extension(format_text):
        import re
        match = re.search(r'\(\.(\w+)\)', format_text)
        if match:
            return f".{match.group(1)}"
        return ".mid"

    def simulate_render_progress(self, file_path, format_text, dialog):
        from PyQt6.QtCore import QTimer

        self.progress_bar.setValue(0)

        timer = QTimer()
        step = 0

        def update_progress():
            nonlocal step
            step += 1
            self.progress_bar.setValue(step * 10)

            if step >= 10:
                timer.stop()
                dialog.accept()
                self.show_render_result(file_path, format_text)

        timer.timeout.connect(update_progress)
        timer.start(200)

    def perform_render(self, file_path, file_format):
        """Выполняет рендеринг в выбранном формате"""
        from core.exportes.midi_export import MidiExporter

        try:
            if file_format.lower() == 'midi' or file_path.lower().endswith('.mid'):
                exporter = MidiExporter(self)
                return exporter.export_to_midi(file_path)
            else:
                # Для WAV/MP3
                self.show_error_message(f"Export to {file_format.upper()} temporarily unavailable")
                return False
        except Exception as e:
            print(e)
            return False

    def show_error_message(self, error_text):
        if len(error_text) > 200:
            display_text = error_text[:197] + '...'
        else:
            display_text = error_text

        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Critical)
        msg.setWindowTitle('Error!')
        msg.setText(display_text)
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        self.setup_messagebox_style(msg)
        result = msg.exec()
        if result == QMessageBox.StandardButton.Ok:
            self.close()

    def show_exit_confirmation(self):
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Question)
        msg.setWindowTitle('Exit')
        msg.setText('Exit the program?')
        msg.setStandardButtons(QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes)
        msg.setDefaultButton(QMessageBox.StandardButton.No)
        self.setup_messagebox_style(msg)
        result = msg.exec()
        return result == QMessageBox.StandardButton.Yes

    def show_bpm_warning(self):
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setWindowTitle('Warning')
        msg.setText('BPM range: 40 to 240')
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        self.setup_messagebox_style(msg)
        msg.exec()

    def show_new_project_confirmation(self):
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Question)
        msg.setWindowTitle('New Project')
        msg.setText('Close current project and create new one?')
        msg.setStandardButtons(QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes)
        msg.setDefaultButton(QMessageBox.StandardButton.No)
        self.setup_messagebox_style(msg)
        result = msg.exec()
        return result == QMessageBox.StandardButton.Yes

    def show_render_result(self, file_path, file_format):
        try:
            success = self.perform_render(file_path, file_format)

            if success:
                msg = QMessageBox(self)
                msg.setIcon(QMessageBox.Icon.Information)
                msg.setWindowTitle('Render')
                msg.setText('Render complete!')
                msg.setStandardButtons(QMessageBox.StandardButton.Ok)

                self.setup_messagebox_style(msg)

                msg.exec()
            else:
                self.show_error_message('render error: file not created')

        except Exception as e:
            self.show_error_message(f'render error: {str(e)}')

    def clear_project(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('Project Cleanup')
        dialog.setFixedSize(400, 150)
        dialog.setModal(True)
        self.setup_dialog_style(dialog)

        layout = QVBoxLayout(dialog)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        title_label = QLabel('Project cleanup...')
        title_label.setStyleSheet(f'font-weight: bold; font-size: 14px;')
        layout.addWidget(title_label)

        progress_bar = QProgressBar()
        progress_bar.setValue(0)
        layout.addWidget(progress_bar)

        info_label = QLabel('Please wait...')
        info_label.setStyleSheet(f'color: {self.COLORS["text_secondary"]}; font-size: 11px;')
        layout.addWidget(info_label)

        dialog.show()
        self.perform_clear_project(progress_bar, dialog)

    def clear_audio_engine(self):
        try:
            if hasattr(self, 'sound_generator'):
                if hasattr(self.sound_generator, 'track_processors'):
                    self.sound_generator.track_processors.clear()

                if hasattr(self.sound_generator, 'current_notes'):
                    self.sound_generator.current_notes.clear()

                self.sound_generator.reset_midi_parameters()

        except Exception as e:
            print(e)

    @staticmethod
    def clear_track_fx_database():
        try:
            from database.fx_manager import FXManager

            fx_manager = FXManager()

            with fx_manager.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM track_fx')
                conn.commit()

        except Exception as e:
            print(e)

    def perform_clear_project(self, progress_bar, dialog):
        from PyQt6.QtCore import QTimer

        steps = 10
        current_step = 0

        def next_step():
            nonlocal current_step
            current_step += 1
            progress = int((current_step / steps) * 100)
            progress_bar.setValue(progress)

            if current_step == 1:
                if self.is_playing:
                    self.stop_playback()

            elif current_step == 2:
                if hasattr(self, 'sound_generator'):
                    self.sound_generator.stop_all_notes()
                    self.sound_generator.reset_midi_parameters()

            elif current_step == 3:
                items_to_remove = []
                for item in self.scene.items():
                    if (isinstance(item, MidiGraphicsItem) or
                            hasattr(item, 'is_track_bg') or
                            hasattr(item, 'is_track_label')):
                        items_to_remove.append(item)

                for item in items_to_remove:
                    self.scene.removeItem(item)

            elif current_step == 4:
                for track in self.tracks:
                    track.midi_items.clear()
                self.tracks.clear()

                if hasattr(self, 'track_manager'):
                    self.track_manager = TrackManager()
                    self.track_manager.refresh_all_track_instruments()

            elif current_step == 5:
                self.clear_track_controllers()

            elif current_step == 6:
                self.clear_track_fx_database()

            elif current_step == 7:
                self.clear_audio_engine()

            elif current_step == 8:
                self.reset_all_project_parameters()

            elif current_step == 9:
                self.clear_all_histories()

            elif current_step == 10:
                self.setup_grid()
                self.setup_playhead()

                QTimer.singleShot(500, dialog.accept)

        for i in range(steps):
            QTimer.singleShot(i * 200, next_step)

    def reset_all_project_parameters(self):
        self.is_playing = False
        self.playhead_pos = 0
        self.current_event_index = 0
        self.playback_events = []

        self.project_tempo = 120
        if hasattr(self, 'tempo_spin'):
            self.tempo_spin.setValue(120)

        self.current_measures = 32
        self.track_height = 100
        self.measure_width = 50
        self.grid_size = 4

        self.clipboard = []

        if hasattr(self, 'play_btn'):
            self.play_btn.setText('▶')

    def clear_all_histories(self):
        if hasattr(self, 'history_manager'):
            self.history_manager.clear_history()

        if hasattr(self, 'sound_generator'):
            if hasattr(self.sound_generator, 'track_processors'):
                self.sound_generator.track_processors.clear()

            if hasattr(self.sound_generator, 'current_notes'):
                self.sound_generator.current_notes.clear()

            self.clear_audio_engine_history()

        if hasattr(self, 'data'):
            from core.piano_roll_data import PianoRollData
            self.data = PianoRollData()

    def clear_audio_engine_history(self):
        try:
            if hasattr(self.sound_generator, 'history_manager'):
                self.sound_generator.history_manager.history.clear()
                self.sound_generator.history_manager.current_index = -1

            elif hasattr(self.sound_generator, 'history'):
                self.sound_generator.history.clear()

        except Exception as e:
            print(e)

    def clear_track_controllers(self):
        layout = self.track_area.layout()
        while layout.count():
            child = layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        mixer_layout = self.mixer_area.layout()
        while mixer_layout.count():
            child = mixer_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

    def update_play_button_style(self):
        if self.is_playing:
            self.play_btn.setStyleSheet(f'''
                QPushButton {{
                    background-color: {self.COLORS['surface_light']};
                    border: 2px solid {self.COLORS['text_primary']};
                    border-radius: 20px;
                    color: {self.COLORS['text_primary']};
                    font-size: 16px;
                    font-weight: bold;
                }}
                QPushButton:hover {{
                    background-color: {self.COLORS['accent']};
                    border: 2px solid {self.COLORS['text_secondary']};
                }}
            ''')
            self.play_btn.setText('❚❚')
        else:
            self.play_btn.setStyleSheet(f'''
                QPushButton {{
                    background-color: {self.COLORS['accent']};
                    border: 2px solid {self.COLORS['surface_light']};
                    border-radius: 20px;
                    color: {self.COLORS['text_primary']};
                    font-size: 16px;
                    font-weight: bold;
                }}
                QPushButton:hover {{
                    background-color: {self.COLORS['surface_light']};
                    border: 2px solid {self.COLORS['text_secondary']};
                }}
                QPushButton:pressed {{
                    background-color: {self.COLORS['surface_light']};
                    border: 2px solid {self.COLORS['text_primary']};
                }}
            ''')
            self.play_btn.setText('▶')

    def setup_dialog_style(self, dialog):
        dialog.setStyleSheet(f'''
            QDialog {{
                background-color: {self.COLORS['background']};
                color: {self.COLORS['text_primary']};
                font-family: Arial, sans-serif;
            }}

            QLabel {{
                color: {self.COLORS['text_primary']};
                font-size: 12px;
            }}

            QProgressBar {{
                border: 1px solid {self.COLORS['surface_light']};
                border-radius: 4px;
                text-align: center;
                background-color: {self.COLORS['surface']};
                color: {self.COLORS['text_primary']};
            }}

            QProgressBar::chunk {{
                background-color: {self.COLORS['accent']};
                border-radius: 3px;
            }}

            QComboBox {{
                background-color: {self.COLORS['surface']};
                border: 1px solid {self.COLORS['surface_light']};
                border-radius: 4px;
                padding: 5px 10px;
                color: {self.COLORS['text_primary']};
                min-width: 80px;
            }}

            QComboBox::drop-down {{
                border: none;
                width: 20px;
            }}

            QComboBox::down-arrow {{
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid {self.COLORS['text_secondary']};
                width: 0px;
                height: 0px;
            }}

            QComboBox QAbstractItemView {{
                background-color: {self.COLORS['surface']};
                border: 1px solid {self.COLORS['surface_light']};
                color: {self.COLORS['text_primary']};
                selection-background-color: {self.COLORS['accent']};
            }}

            QPushButton {{
                background-color: {self.COLORS['accent']};
                border: 1px solid {self.COLORS['surface_light']};
                border-radius: 4px;
                color: {self.COLORS['text_primary']};
                padding: 8px 16px;
                font-weight: bold;
                min-width: 80px;
            }}

            QPushButton:hover {{
                background-color: {self.COLORS['surface_light']};
            }}

            QPushButton:pressed {{
                background-color: {self.COLORS['surface']};
            }}
        ''')

    def setup_messagebox_style(self, messagebox):
        messagebox.setStyleSheet(f'''
            QMessageBox {{
                background-color: {self.COLORS['background']};
                color: {self.COLORS['text_primary']};
                font-family: Arial, sans-serif;
            }}

            QMessageBox QLabel {{
                color: {self.COLORS['text_primary']};
                font-size: 12px;
                background-color: {self.COLORS['background']};
            }}

            QMessageBox QPushButton {{
                background-color: {self.COLORS['accent']};
                border: 1px solid {self.COLORS['surface_light']};
                border-radius: 4px;
                color: {self.COLORS['text_primary']};
                padding: 8px 16px;
                min-width: 80px;
                font-weight: bold;
            }}

            QMessageBox QPushButton:hover {{
                background-color: {self.COLORS['surface_light']};
            }}

            QMessageBox QPushButton:pressed {{
                background-color: {self.COLORS['surface']};
            }}
        ''')

    def export_mp3(self):
        self.show_render_dialog('mp3')

    def export_midi(self):
        self.show_render_dialog('mid')

    def export_wav(self):
        self.show_render_dialog('wav')


class MainWindowHistoryManager:

    def __init__(self, main_window):
        self.main_window = main_window
        self.history = []
        self.current_index = -1
        self.max_history = 50

    def clear_history(self):
        self.history.clear()
        self.current_index = -1

    def save_state(self, description=''):
        if self.current_index < len(self.history) - 1:
            self.history = self.history[:self.current_index + 1]

        state = {
            'description': description,
            'timestamp': time.time(),
            'midi_items': self.serialize_midi_items_state(),
            'tracks': self.serialize_tracks_state()
        }

        self.history.append(state)
        self.current_index = len(self.history) - 1

        if len(self.history) > self.max_history:
            self.history.pop(0)
            self.current_index -= 1

    def serialize_midi_items_state(self):
        midi_items_state = []

        for track in self.main_window.tracks:
            for midi_item in track.midi_items:
                item_state = {
                    'track_index': self.main_window.tracks.index(track),
                    'start_time': midi_item.start_time,
                    'duration': midi_item.duration,
                    'name': midi_item.name,
                    'x': midi_item.pos().x(),
                    'y': midi_item.pos().y(),
                    'piano_roll_data': self.serialize_piano_roll_data(midi_item.piano_roll_data)
                }
                midi_items_state.append(item_state)

        return midi_items_state

    @staticmethod
    def serialize_piano_roll_data(piano_roll_data):
        return {
            'notes': [
                {
                    'pitch': note.pitch,
                    'start': note.start,
                    'duration': note.duration,
                    'velocity': note.velocity
                }
                for note in piano_roll_data.notes
            ],
            'time_signature': piano_roll_data.time_signature,
            'ticks_per_beat': piano_roll_data.ticks_per_beat,
            'total_measures': piano_roll_data.total_measures
        }

    def serialize_tracks_state(self):
        tracks_state = []
        for track in self.main_window.tracks:
            track_state = {
                'name': track.name,
                'volume': track.volume,
                'pan': track.pan,
                'mute': track.mute,
                'solo': track.solo
            }
            tracks_state.append(track_state)
        return tracks_state

    def undo(self):
        if self.current_index > 0:
            self.current_index -= 1
            self.restore_state()
            return True
        return False

    def restore_state(self):
        if 0 <= self.current_index < len(self.history):
            state = self.history[self.current_index]

            self.clear_current_state()

            self.restore_tracks_state(state['tracks'])

            self.restore_midi_items_state(state['midi_items'])

            self.main_window.setup_grid()

    def clear_current_state(self):
        for item in self.main_window.scene.items():
            if isinstance(item, MidiGraphicsItem):
                self.main_window.scene.removeItem(item)

        for track in self.main_window.tracks:
            track.midi_items.clear()

    def restore_tracks_state(self, tracks_state):
        for i, track_state in enumerate(tracks_state):
            if i < len(self.main_window.tracks):
                track = self.main_window.tracks[i]
                track.name = track_state['name']
                track.volume = track_state['volume']
                track.pan = track_state['pan']
                track.mute = track_state['mute']
                track.solo = track_state['solo']

    def restore_midi_items_state(self, midi_items_state):
        for item_state in midi_items_state:
            track_index = item_state['track_index']
            if 0 <= track_index < len(self.main_window.tracks):
                track = self.main_window.tracks[track_index]

                midi_item = MidiGraphicsItem(
                    track=track,
                    start_time=item_state['start_time'],
                    duration=item_state['duration'],
                    name=item_state['name']
                )

                self.restore_piano_roll_data(midi_item.piano_roll_data, item_state['piano_roll_data'])

                midi_item.setPos(item_state['x'], item_state['y'])
                midi_item.update_appearance()

                self.main_window.scene.addItem(midi_item)
                track.midi_items.append(midi_item)

    @staticmethod
    def restore_piano_roll_data(piano_roll_data, serialized_data):
        from core.piano_roll_data import Note

        piano_roll_data.notes.clear()
        for note_data in serialized_data['notes']:
            note = Note(
                pitch=note_data['pitch'],
                start=note_data['start'],
                duration=note_data['duration'],
                velocity=note_data['velocity']
            )
            piano_roll_data.notes.append(note)

        piano_roll_data.time_signature = serialized_data['time_signature']
        piano_roll_data.ticks_per_beat = serialized_data['ticks_per_beat']
        piano_roll_data.total_measures = serialized_data['total_measures']

    def can_undo(self):
        return self.current_index > 0

    def get_current_state_description(self):
        if 0 <= self.current_index < len(self.history):
            return self.history[self.current_index]['description']
        return 'Initial state'
