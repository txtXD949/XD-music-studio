from PyQt6.QtWidgets import QWidget, QPushButton, QLabel, QHBoxLayout
from PyQt6.QtCore import Qt, QRect
from PyQt6.QtGui import QPainter, QColor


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


class TimelineWidget(QWidget):
    def __init__(self, data, piano_roll_window=None):
        super().__init__()
        self.data = data
        self.piano_roll_window = piano_roll_window
        self.setFixedHeight(35)
        self.ticks_per_pixel = 10

        # стиль
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {COLORS['surface']};
                border: none;
            }}
        """)

        self.layout = QHBoxLayout()
        self.layout.setContentsMargins(5, 5, 0, 5)
        self.layout.setSpacing(1)

        # октава вниз
        self.octave_down_btn = QPushButton('◀')
        self.octave_down_btn.setFixedSize(20, 20)
        self.octave_down_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['accent']};
                border: 1px solid {COLORS['surface_light']};
                border-radius: 4px;
                color: {COLORS['text_primary']};
                font-size: 12px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {COLORS['surface_light']};
            }}
            QPushButton:disabled {{
                background-color: {COLORS['background']};
                color: {COLORS['text_secondary']};
            }}
        """)

        #  октавы
        self.octave_label = QLabel('3-4')
        self.octave_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.octave_label.setFixedWidth(30)
        self.octave_label.setStyleSheet(f"""
            background-color: {COLORS['background']};
            border-radius: 4px;
            color: {COLORS['text_primary']};
            font-weight: bold;
            font-size: 11px;
            padding: 4px;
            border: 1px solid {COLORS['surface_light']};
        """)

        # октава вверх
        self.octave_up_btn = QPushButton('▶')
        self.octave_up_btn.setFixedSize(20, 20)
        self.octave_up_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['accent']};
                border: 1px solid {COLORS['surface_light']};
                border-radius: 4px;
                color: {COLORS['text_primary']};
                font-size: 12px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {COLORS['surface_light']};
            }}
            QPushButton:disabled {{
                background-color: {COLORS['background']};
                color: {COLORS['text_secondary']};
            }}
        """)

        self.layout.addWidget(self.octave_down_btn)
        self.layout.addWidget(self.octave_label)
        self.layout.addWidget(self.octave_up_btn)
        self.layout.addStretch()

        self.setLayout(self.layout)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # фон
        painter.fillRect(event.rect(), QColor(COLORS['surface']))

        width = self.width()
        beats_per_measure = self.data.time_signature[0]
        ticks_per_measure = self.data.ticks_per_beat * beats_per_measure

        measure_width = ticks_per_measure / self.ticks_per_pixel
        measures = 4

        timeline_start = 80

        for i in range(measures + 1):
            x = timeline_start + i * measure_width + 6

            painter.setPen(QColor(COLORS['text_primary']))
            painter.drawLine(int(x), 0, int(x), self.height())

            # номер такта
            measure_rect = QRect(int(x) + 2, 8, 20, 18)
            painter.fillRect(measure_rect, QColor(COLORS['background']))
            painter.setPen(QColor(COLORS['text_primary']))
            painter.drawText(measure_rect, Qt.AlignmentFlag.AlignCenter, f'{i + 1}')

            for beat in range(1, beats_per_measure):
                beat_x = x + (beat * self.data.ticks_per_beat) / self.ticks_per_pixel
                painter.setPen(QColor(COLORS['surface_light']))
                painter.drawLine(int(beat_x), 15, int(beat_x), self.height())

        # пустая область
        empty_area_start = timeline_start + measures * measure_width + 6
        painter.fillRect(int(empty_area_start), 0, width - int(empty_area_start), self.height(),
                         QColor(COLORS['background']))
        painter.setPen(QColor(COLORS['text_secondary']))
        painter.drawText(int(empty_area_start) + 10, 20, 'Empty area')

    def connect_octave_buttons(self, piano_roll_window):
        self.piano_roll_window = piano_roll_window
        self.octave_down_btn.clicked.connect(self.piano_roll_window.octave_down)
        self.octave_up_btn.clicked.connect(self.piano_roll_window.octave_up)

    def update_octave_display(self, octave_offset, is_drum=False):
        if is_drum:
            self.octave_label.setText('-')
            self.octave_down_btn.setEnabled(False)
            self.octave_up_btn.setEnabled(False)
        else:
            octave_names = {0: '1-2', 1: '3-4', 2: '5-6'}
            self.octave_label.setText(octave_names.get(octave_offset, '3-4'))
            self.octave_down_btn.setEnabled(octave_offset > 0)
            self.octave_up_btn.setEnabled(octave_offset < 2)