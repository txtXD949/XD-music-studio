from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QDial, QPushButton, QSlider, QFrame)
from PyQt6.QtCore import Qt

from core import Track


COLORS = {
    'background': '#3B3A4A',
    'surface': '#252330',
    'surface_light': '#575669',
    'accent': '#595168',
    'text_primary': '#FFFFFF',
    'text_secondary': '#A1A2AB',
}


class Mixer(QWidget):
    def __init__(self, track: Track):
        super().__init__()
        self.track = track
        self._updating_from_track = False
        self.init_ui()
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)

        # сигналы
        self.track.volume_changed.connect(self.on_track_volume_changed)
        self.track.pan_changed.connect(self.on_track_pan_changed)
        self.track.mute_changed.connect(self.on_track_mute_changed)
        self.track.solo_changed.connect(self.on_track_solo_changed)
        self.track.name_changed.connect(self.on_track_name_changed)
        self.track.fx_changed.connect(self.on_track_fx_changed)

    def init_ui(self):
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {COLORS['surface']};
                color: {COLORS['text_primary']};
                font-family: 'Segoe UI', Arial;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 6, 4, 6)
        layout.setSpacing(4)

        self.setMinimumHeight(220)
        self.setMaximumHeight(240)
        self.setMinimumWidth(80)
        self.setMaximumWidth(90)

        master_channel = self.add_channel()
        layout.addWidget(master_channel)
        layout.addStretch()

    def add_channel(self):
        """Создание современного канала микшера"""
        channel = QFrame()
        channel.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['background']};
                border-radius: 6px;
                border: 1px solid {COLORS['surface_light']};
            }}
        """)
        channel.setFixedWidth(82)

        layout = QVBoxLayout(channel)
        layout.setContentsMargins(6, 8, 6, 8)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Название трека
        self.label = QLabel(self.track.name)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setStyleSheet(f"""
            QLabel {{
                color: {COLORS['text_primary']};
                font-weight: bold;
                font-size: 11px;
                background-color: {COLORS['surface_light']};
                border-radius: 3px;
                padding: 2px 4px;
            }}
        """)
        self.label.setFixedHeight(20)
        layout.addWidget(self.label)

        # Слайдер громкости
        volume_container = QVBoxLayout()
        volume_container.setSpacing(3)
        volume_container.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.volume_label = QLabel(f'{self.track.volume}%')
        self.volume_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.volume_label.setStyleSheet(f"font-size: 9px; color: {COLORS['text_secondary']};")
        self.volume_label.setFixedHeight(10)
        volume_container.addWidget(self.volume_label)

        self.volume_slider = QSlider(Qt.Orientation.Vertical)
        self.volume_slider.setFixedSize(20, 60)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(self.track.volume)
        self.volume_slider.setStyleSheet(self.get_slider_style())
        volume_container.addWidget(self.volume_slider)

        layout.addLayout(volume_container)

        # Панорама
        pan_container = QVBoxLayout()
        pan_container.setSpacing(3)
        pan_container.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.pan_dial = QDial()
        self.pan_dial.setFixedSize(25, 25)
        self.pan_dial.setRange(-100, 100)
        self.pan_dial.setValue(self.track.pan)
        self.pan_dial.setStyleSheet(f"""
            QDial {{
                background-color: {COLORS['surface']};
                border: 2px solid {COLORS['surface_light']};
                border-radius: 18px;
            }}
            QDial::handle {{
                background-color: {COLORS['accent']};
                border: 2px solid {COLORS['text_primary']};
                border-radius: 4px;
                width: 6px;
                height: 6px;
            }}
        """)
        pan_container.addWidget(self.pan_dial)

        self.pan_label = QLabel(self.format_pan(self.track.pan))
        self.pan_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pan_label.setStyleSheet(f"font-size: 9px; color: {COLORS['text_secondary']};")
        self.pan_label.setFixedHeight(10)
        pan_container.addWidget(self.pan_label)

        layout.addLayout(pan_container)

        # Кнопки управления
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(4)
        buttons_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.mute_button = QPushButton('M')
        self.mute_button.setFixedSize(24, 24)
        self.mute_button.setCheckable(True)
        self.mute_button.setChecked(self.track.mute)
        self.mute_button.setStyleSheet(self.get_mixer_mute_style(self.track.mute))

        self.solo_button = QPushButton('S')
        self.solo_button.setFixedSize(24, 24)
        self.solo_button.setCheckable(True)
        self.solo_button.setChecked(self.track.solo)
        self.solo_button.setStyleSheet(self.get_mixer_solo_style(self.track.solo))

        buttons_layout.addWidget(self.mute_button)
        buttons_layout.addWidget(self.solo_button)
        layout.addLayout(buttons_layout)

        # Кнопка FX
        self.fx_button = QPushButton('FX')
        self.fx_button.setFixedSize(30, 18)
        self.fx_button.setStyleSheet(self.get_mixer_fx_style())
        layout.addWidget(self.fx_button, alignment=Qt.AlignmentFlag.AlignCenter)

        # Подключаем обработчики
        self.volume_slider.valueChanged.connect(self.on_volume_changed)
        self.pan_dial.valueChanged.connect(self.on_pan_changed)
        self.mute_button.clicked.connect(self.on_mute_toggled)
        self.solo_button.clicked.connect(self.on_solo_toggled)
        self.fx_button.clicked.connect(self.on_fx_clicked)

        return channel

    @staticmethod
    def get_slider_style():
        return f"""
            QSlider::groove:vertical {{
                border: 1px solid {COLORS['surface_light']};
                background: {COLORS['surface']};
                width: 4px;
                border-radius: 2px;
            }}
            QSlider::handle:vertical {{
                background: {COLORS['accent']};
                border: 1px solid {COLORS['text_primary']};
                height: 10px;
                width: 12px;
                margin: 0 -4px;
                border-radius: 6px;
            }}
            QSlider::add-page:vertical {{
                background: {COLORS['surface_light']};
                border-radius: 2px;
            }}
            QSlider::sub-page:vertical {{
                background: #4CAF50;
                border-radius: 2px;
            }}
        """

    @staticmethod
    def get_mixer_mute_style(active):
        if active:
            return f"""
                QPushButton {{
                    background-color: #F44336;
                    color: white;
                    border: none;
                    border-radius: 3px;
                    font-weight: bold;
                    font-size: 9px;
                }}
            """
        return f"""
            QPushButton {{
                background-color: {COLORS['surface_light']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['accent']};
                border-radius: 3px;
                font-size: 9px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['accent']};
            }}
        """

    @staticmethod
    def get_mixer_solo_style(active):
        if active:
            return f"""
                QPushButton {{
                    background-color: #FFEB3B;
                    color: black;
                    border: none;
                    border-radius: 3px;
                    font-weight: bold;
                    font-size: 9px;
                }}
            """
        return f"""
            QPushButton {{
                background-color: {COLORS['surface_light']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['accent']};
                border-radius: 3px;
                font-size: 9px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['accent']};
            }}
        """

    def get_mixer_fx_style(self):
        base_style = f"""
            QPushButton {{
                background-color: {COLORS['surface_light']};
                color: {COLORS['text_primary']};
                border: none;
                border-radius: 3px;
                font-size: 9px;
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

    def on_track_name_changed(self, name):
        self.label.setText(name)

    def on_track_volume_changed(self, value):
        if not self._updating_from_track:
            self._updating_from_track = True
            self.volume_slider.setValue(value)
            self.volume_label.setText(f'{value}%')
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
            self.mute_button.setStyleSheet(self.get_mixer_mute_style(muted))
            self._updating_from_track = False

    def on_track_solo_changed(self, soloed):
        if not self._updating_from_track:
            self._updating_from_track = True
            self.solo_button.setChecked(soloed)
            self.solo_button.setStyleSheet(self.get_mixer_solo_style(soloed))
            self._updating_from_track = False

    def on_volume_changed(self, value):
        if not self._updating_from_track:
            self.track.volume = value
            self.update_volume_display(value)

    def update_volume_display(self, value):
        if value > 80:
            self.volume_label.setStyleSheet(f"font-size: 9px; color: #F44336; font-weight: bold;")
        elif value > 50:
            self.volume_label.setStyleSheet(f"font-size: 9px; color: #FF9800;")
        else:
            self.volume_label.setStyleSheet(f"font-size: 9px; color: {COLORS['text_secondary']};")

    def on_pan_changed(self, value):
        if not self._updating_from_track:
            self.track.pan = value
            self.pan_label.setText(self.format_pan(value))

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

    def on_track_fx_changed(self):
        self.fx_button.setStyleSheet(self.get_mixer_fx_style())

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
                self.fx_button.setStyleSheet(self.get_mixer_fx_style())
            dialog.fx_selected.connect(on_fx_applied)
            dialog.exec()

        except Exception as e:
            print(e)

    @staticmethod
    def format_pan(value):
        if value == 0:
            return 'C'
        return f'{("L", "R")[value > 0]}{abs(value)}%'
