from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QDial, QPushButton, QLineEdit, QFrame, QMenu)
from PyQt6.QtCore import Qt
from core import Track
import sys

COLORS = {
    'background': '#3B3A4A',
    'surface': '#252330',
    'surface_light': '#575669',
    'accent': '#595168',
    'text_primary': '#FFFFFF',
    'text_secondary': '#A1A2AB',
}


class Controller(QWidget):
    """Современный контроллер дорожки"""

    def __init__(self, track: Track):
        super().__init__()
        self.track = track
        self._updating_from_track = False
        self.init_ui()
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setWindowFlag(Qt.WindowType.WindowCloseButtonHint, False)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)

        # сигналы трека
        self.track.volume_changed.connect(self.on_track_volume_changed)
        self.track.pan_changed.connect(self.on_track_pan_changed)
        self.track.mute_changed.connect(self.on_track_mute_changed)
        self.track.solo_changed.connect(self.on_track_solo_changed)
        self.track.name_changed.connect(self.on_track_name_changed)
        self.track.fx_changed.connect(self.on_track_fx_changed)

        # Контекстное меню
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)

    def init_ui(self):
        # Основной стиль
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {COLORS['surface']};
                color: {COLORS['text_primary']};
                font-family: 'Segoe UI', Arial;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)
        self.setMinimumWidth(160)
        self.setMaximumWidth(180)

        master_track = self.create_track()
        layout.addWidget(master_track)
        layout.addStretch()

    def create_track(self):
        """Создание современного контроллера"""
        track_widget = QFrame()
        track_widget.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['background']};
                border-radius: 8px;
                border: 1px solid {COLORS['surface_light']};
            }}
        """)

        layout = QVBoxLayout(track_widget)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # Заголовок с названием трека
        header_layout = QHBoxLayout()

        self.label = QLabel(self.track.name)
        self.label.setStyleSheet(f"""
            QLabel {{
                color: {COLORS['text_primary']};
                font-weight: bold;
                font-size: 12px;
                padding: 2px;
            }}
        """)
        self.label.mouseDoubleClickEvent = lambda event: self.rename_track(self.label)
        header_layout.addWidget(self.label)

        # Кнопка FX в заголовке
        self.fx_button = QPushButton('FX')
        self.fx_button.setFixedSize(28, 20)
        self.fx_button.setStyleSheet(self.get_fx_button_style())
        self.fx_button.clicked.connect(self.on_fx_clicked)
        header_layout.addWidget(self.fx_button)

        layout.addLayout(header_layout)

        # Основные контроллеры
        controls_layout = QHBoxLayout()
        controls_layout.setSpacing(12)

        # Громкость
        volume_section = QVBoxLayout()
        volume_section.setSpacing(4)
        volume_section.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.volume_dial = QDial()
        self.volume_dial.setRange(0, 100)
        self.volume_dial.setValue(self.track.volume)
        self.volume_dial.setFixedSize(42, 42)
        self.volume_dial.setStyleSheet(self.get_dial_style())
        self.volume_dial.wheelEvent = lambda event: None

        self.volume_label = QLabel(f'{self.track.volume}%')
        self.volume_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.volume_label.setStyleSheet(f"font-size: 10px; color: {COLORS['text_secondary']};")
        self.update_volume_display(self.track.volume)

        volume_section.addWidget(self.volume_dial)
        volume_section.addWidget(self.volume_label)
        controls_layout.addLayout(volume_section)

        # Панорама
        pan_section = QVBoxLayout()
        pan_section.setSpacing(4)
        pan_section.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.pan_dial = QDial()
        self.pan_dial.setRange(-100, 100)
        self.pan_dial.setValue(self.track.pan)
        self.pan_dial.setFixedSize(42, 42)
        self.pan_dial.setStyleSheet(self.get_dial_style())
        self.pan_dial.wheelEvent = lambda event: None

        self.pan_label = QLabel(self.format_pan(self.track.pan))
        self.pan_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pan_label.setStyleSheet(f"font-size: 10px; color: {COLORS['text_secondary']};")

        pan_section.addWidget(self.pan_dial)
        pan_section.addWidget(self.pan_label)
        controls_layout.addLayout(pan_section)

        layout.addLayout(controls_layout)

        # Кнопки Mute/Solo
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(6)

        self.mute_button = QPushButton('MUTE')
        self.mute_button.setFixedHeight(24)
        self.mute_button.setCheckable(True)
        self.mute_button.setChecked(self.track.mute)
        self.mute_button.setStyleSheet(self.get_mute_button_style(self.track.mute))

        self.solo_button = QPushButton('SOLO')
        self.solo_button.setFixedHeight(24)
        self.solo_button.setCheckable(True)
        self.solo_button.setChecked(self.track.solo)
        self.solo_button.setStyleSheet(self.get_solo_button_style(self.track.solo))

        buttons_layout.addWidget(self.mute_button)
        buttons_layout.addWidget(self.solo_button)
        layout.addLayout(buttons_layout)

        # Подключаем обработчики
        self.volume_dial.valueChanged.connect(self.on_volume_changed)
        self.pan_dial.valueChanged.connect(self.on_pan_changed)
        self.mute_button.clicked.connect(self.on_mute_toggled)
        self.solo_button.clicked.connect(self.on_solo_toggled)

        return track_widget

    @staticmethod
    def get_dial_style():
        return f"""
            QDial {{
                background-color: {COLORS['surface']};
                border: 2px solid {COLORS['surface_light']};
                border-radius: 21px;
            }}
            QDial::handle {{
                background-color: {COLORS['accent']};
                border: 2px solid {COLORS['text_primary']};
                border-radius: 6px;
                width: 8px;
                height: 8px;
            }}
        """

    def get_fx_button_style(self):
        base_style = f"""
            QPushButton {{
                background-color: {COLORS['surface_light']};
                color: {COLORS['text_primary']};
                border: none;
                border-radius: 4px;
                font-size: 10px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {COLORS['accent']};
            }}
        """
        if self.track.effects:
            return base_style + f"""
                QPushButton {{
                    background-color: #4CAF50;
                }}
            """
        return base_style

    @staticmethod
    def get_mute_button_style(active):
        if active:
            return f"""
                QPushButton {{
                    background-color: #F44336;
                    color: white;
                    border: none;
                    border-radius: 4px;
                    font-size: 10px;
                    font-weight: bold;
                }}
            """
        return f"""
            QPushButton {{
                background-color: {COLORS['surface_light']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['accent']};
                border-radius: 4px;
                font-size: 10px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['accent']};
            }}
        """

    @staticmethod
    def get_solo_button_style(active):
        if active:
            return f"""
                QPushButton {{
                    background-color: #FFEB3B;
                    color: black;
                    border: none;
                    border-radius: 4px;
                    font-size: 10px;
                    font-weight: bold;
                }}
            """
        return f"""
            QPushButton {{
                background-color: {COLORS['surface_light']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['accent']};
                border-radius: 4px;
                font-size: 10px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['accent']};
            }}
        """

    def on_track_volume_changed(self, value):
        if not self._updating_from_track:
            self._updating_from_track = True
            self.volume_dial.setValue(value)
            self.volume_label.setText(f"{value}%")
            self.update_volume_display(value)
            self._updating_from_track = False

    def on_track_pan_changed(self, value):
        if not self._updating_from_track:
            self._updating_from_track = True
            self.pan_dial.setValue(value)
            self.pan_label.setText(self.format_pan(value))
            self._updating_from_track = False

    def on_track_mute_changed(self, muted):
        if not self._updating_from_track:
            self._updating_from_track = True
            self.mute_button.setChecked(muted)
            self.mute_button.setStyleSheet(self.get_mute_button_style(muted))
            self._updating_from_track = False

    def on_track_solo_changed(self, soloed):
        if not self._updating_from_track:
            self._updating_from_track = True
            self.solo_button.setChecked(soloed)
            self.solo_button.setStyleSheet(self.get_solo_button_style(soloed))
            self._updating_from_track = False

    def on_track_name_changed(self, name):
        self.label.setText(name)

    def on_volume_changed(self, value):
        if not self._updating_from_track:
            self.track.volume = value
            self.update_volume_display(value)

    def update_volume_display(self, value):
        if value > 80:
            self.volume_label.setStyleSheet(f"font-size: 10px; color: #F44336; font-weight: bold;")
        elif value > 50:
            self.volume_label.setStyleSheet(f"font-size: 10px; color: #FF9800;")
        else:
            self.volume_label.setStyleSheet(f"font-size: 10px; color: {COLORS['text_secondary']};")

    def on_pan_changed(self, value):
        if not self._updating_from_track:
            self.track.pan = value

    def on_mute_toggled(self):
        muted = self.mute_button.isChecked()
        self.track.mute = muted
        # Обновляем состояния через track_manager
        if hasattr(self.track, 'track_manager') and self.track.track_manager:
            self.track.track_manager.update_playback_state()

    def on_solo_toggled(self):
        soloed = self.solo_button.isChecked()
        self.track.solo = soloed
        # Обновляем состояния через track_manager
        if hasattr(self.track, 'track_manager') and self.track.track_manager:
            self.track.track_manager.update_playback_state()

    def rename_track(self, label):
        def apply_rename():
            new_name = line_edit.text().strip()
            if new_name:
                self.track.name = new_name
            layout.replaceWidget(line_edit, label)
            label.show()
            line_edit.deleteLater()

        line_edit = QLineEdit(self.track.name)
        line_edit.setStyleSheet(f"""
            QLineEdit {{
                background-color: {COLORS['surface_light']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['accent']};
                border-radius: 4px;
                padding: 2px 4px;
            }}
        """)
        line_edit.selectAll()
        line_edit.editingFinished.connect(apply_rename)

        layout = label.parent().layout()
        layout.replaceWidget(label, line_edit)
        label.hide()
        line_edit.setFocus()

    def on_fx_clicked(self):
        from ui.fx_dialog import FXDialog
        from database.fx_manager import FXManager

        try:
            fx_manager = FXManager()

            if not hasattr(self.track, 'id'):
                self.track.id = hash(self.track.name) % 1000

            track_manager = None
            parent = self.parent()
            while parent and not track_manager:
                if hasattr(parent, 'track_manager'):
                    track_manager = parent.track_manager
                    break
                parent = parent.parent()

            dialog = FXDialog(self.track, fx_manager, self)

            if track_manager:
                dialog.track_manager = track_manager

            def on_fx_applied(fx_list):
                self.track.effects = fx_list
                self.fx_button.setStyleSheet(self.get_fx_button_style())

            dialog.fx_selected.connect(on_fx_applied)
            dialog.exec()

        except Exception as e:
            print(e)

    def on_track_fx_changed(self):
        self.fx_button.setStyleSheet(self.get_fx_button_style())

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            # Сохраняем позицию клика
            self.last_click_pos = event.pos()
            self.show_context_menu(self.last_click_pos)
            event.accept()
        else:
            super().mousePressEvent(event)

    def show_context_menu(self, pos):
        """Показывает контекстное меню"""
        menu = QMenu(self)

        delete_clips_action = menu.addAction('Delete MIDI clips from track')
        delete_clips_action.triggered.connect(self.delete_track_clips)

        delete_track_action = menu.addAction('Delete track')
        delete_track_action.triggered.connect(self.delete_track)

        menu.setStyleSheet(f"""
            QMenu {{
                background-color: {COLORS['surface']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['surface_light']};
                border-radius: 4px;
            }}
            QMenu::item {{
                padding: 8px 16px;
                background-color: transparent;
            }}
            QMenu::item:selected {{
                background-color: {COLORS['accent']};
            }}
        """)

        # Используем сохраненную позицию
        global_pos = self.mapToGlobal(pos)
        menu.exec(global_pos)

    def delete_track_clips(self):
        """Удаляет все MIDI-клипы с дорожки"""
        try:
            main_window = self.find_main_window()
            if not main_window:
                return

            # Кастомное подтверждение
            if not self.show_delete_confirmation(
                    'Delete MIDI Clips',
                    f"Are you sure you want to delete all MIDI clips from track '{self.track.name}'?"
            ):
                return

            main_window.save_history_state('Delete track clips')

            # Удаляем все MIDI-клипы с этой дорожки
            clips_to_remove = list(self.track.midi_items)

            for midi_item in clips_to_remove:
                if midi_item in self.track.midi_items:
                    self.track.midi_items.remove(midi_item)
                if midi_item in main_window.scene.items():
                    main_window.scene.removeItem(midi_item)

            main_window.setup_grid()

        except Exception as e:
            print(e)

    def delete_track(self):
        """Удаляет дорожку полностью"""
        try:
            main_window = self.find_main_window()
            if not main_window:
                return

            # Кастомное подтверждение
            if not self.show_delete_confirmation(
                    "Delete Track",
                    f"Are you sure you want to delete track '{self.track.name}'?\n\nThis action cannot be undone."
            ):
                return

            main_window.save_history_state('Delete track')

            # Находим индекс этой дорожки
            track_index = -1
            for i, track in enumerate(main_window.tracks):
                if track == self.track:
                    track_index = i
                    break

            if track_index == -1:
                return

            # Удаляем все MIDI-клипы с дорожки и со сцены
            clips_to_remove = list(self.track.midi_items)
            for midi_item in clips_to_remove:
                if midi_item in self.track.midi_items:
                    self.track.midi_items.remove(midi_item)
                if midi_item in main_window.scene.items():
                    main_window.scene.removeItem(midi_item)

            # Удаляем дорожку из track_manager
            if hasattr(main_window, 'track_manager'):
                track_manager = main_window.track_manager

                # Находим индексы для удаления
                for i in range(len(track_manager.tracks) - 1, -1, -1):
                    if track_manager.tracks[i] == self.track:
                        # Удаляем из всех списков track_manager
                        track_manager.tracks.pop(i)
                        if i < len(track_manager.controller_widgets):
                            track_manager.controller_widgets.pop(i).deleteLater()
                        if i < len(track_manager.mixers):
                            track_manager.mixers.pop(i).deleteLater()
                        break

            # Удаляем из основного списка tracks в MainWindow
            if track_index < len(main_window.tracks):
                main_window.tracks.pop(track_index)

            # Полностью очищаем и пересоздаем отображение треков
            self.force_redraw_tracks(main_window)

        except Exception as e:
            print(e)

    @staticmethod
    def force_redraw_tracks(main_window):
        """Полностью перерисовывает все треки и их MIDI-клипы"""
        # Полностью очищаем все элементы треков со сцены
        items_to_remove = []
        for item in main_window.scene.items():
            if (hasattr(item, 'is_track_bg') or
                    hasattr(item, 'is_track_label') or
                    hasattr(item, 'is_grid_line')):
                items_to_remove.append(item)

        for item in items_to_remove:
            main_window.scene.removeItem(item)

        # Пересоздаем сетку и треки
        main_window.setup_grid()

        # Перепозиционируем все MIDI-клипы для всех дорожек
        for i, track in enumerate(main_window.tracks):
            track_y = i * main_window.track_height + 10
            for midi_item in track.midi_items:
                current_x = midi_item.pos().x()
                midi_item.setPos(current_x, track_y)

        # Принудительно обновляем отображение
        main_window.graphics_view.viewport().update()

    @staticmethod
    def shift_tracks_down(main_window, deleted_index):
        """Сдвигает дорожки выше удаленной вниз"""
        # Обновляем позиции MIDI-клипов на дорожках выше удаленной
        for i in range(deleted_index, len(main_window.tracks)):
            track = main_window.tracks[i]
            new_y = i * main_window.track_height + 10

            for midi_item in track.midi_items:
                current_pos = midi_item.pos()
                midi_item.setPos(current_pos.x(), new_y)

    def find_main_window(self):
        """Находит главное окно через родительские виджеты"""
        parent = self.parent()
        while parent:
            if parent.__class__.__name__ == 'MainWindow':
                return parent
            parent = parent.parent()
        return None

    def show_delete_confirmation(self, title, message):
        """Показывает кастомный диалог подтверждения"""
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton

        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.setFixedSize(350, 160)
        dialog.setModal(True)

        # Стилизация диалога в общем стиле приложения
        dialog.setStyleSheet(f'''
            QDialog {{
                background-color: {COLORS['background']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['surface_light']};
                border-radius: 8px;
            }}
        ''')

        layout = QVBoxLayout(dialog)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        # Текст сообщения
        label = QLabel(message)
        label.setStyleSheet(f'''
            QLabel {{
                color: {COLORS['text_primary']};
                font-size: 13px;
                padding: 10px;
                background-color: transparent;
            }}
        ''')
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setWordWrap(True)
        layout.addWidget(label)

        # Кнопки
        button_layout = QHBoxLayout()
        button_layout.setSpacing(15)
        button_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        yes_button = QPushButton('Yes')
        yes_button.setFixedSize(90, 35)
        yes_button.setStyleSheet(f'''
            QPushButton {{
                background-color: {COLORS['accent']};
                border: 1px solid {COLORS['surface_light']};
                border-radius: 6px;
                color: {COLORS['text_primary']};
                font-weight: bold;
                font-size: 12px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['surface_light']};
                border: 1px solid {COLORS['text_secondary']};
            }}
            QPushButton:pressed {{
                background-color: {COLORS['surface']};
            }}
        ''')

        no_button = QPushButton('No')
        no_button.setFixedSize(90, 35)
        no_button.setStyleSheet(f'''
            QPushButton {{
                background-color: {COLORS['accent']};
                border: 1px solid {COLORS['surface_light']};
                border-radius: 6px;
                color: {COLORS['text_primary']};
                font-weight: bold;
                font-size: 12px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['surface_light']};
                border: 1px solid {COLORS['text_secondary']};
            }}
            QPushButton:pressed {{
                background-color: {COLORS['surface']};
            }}
        ''')

        yes_button.clicked.connect(dialog.accept)
        no_button.clicked.connect(dialog.reject)

        # Устанавливаем фокус на кнопку "Нет" для безопасности
        no_button.setDefault(True)

        button_layout.addWidget(yes_button)
        button_layout.addWidget(no_button)

        layout.addLayout(button_layout)

        return dialog.exec() == QDialog.DialogCode.Accepted

    @staticmethod
    def format_pan(value):
        if value == 0:
            return 'C'
        return f'{("L", "R")[value > 0]}{abs(value)}%'
