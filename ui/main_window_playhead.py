from PyQt6.QtWidgets import QGraphicsRectItem
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor, QBrush, QPen


class MainWindowPlayhead:
    """Класс для управления Playhead в главном окне"""

    def __init__(self, main_window):
        self.main_window = main_window
        self.scene = main_window.scene
        self.graphics_view = main_window.graphics_view
        self.playhead_pos = 0

        self.playhead_line = None
        self.start_marker = None

        self.play_timer = QTimer()
        self.play_timer.timeout.connect(self._update_playhead_during_playback)

        self.setup_playhead()

    def setup_playhead(self):
        """Создает визуальные элементы playhead"""

        try:
            # Основная линия playhead
            self.playhead_line = QGraphicsRectItem(0, 0, 2, self.scene.height())
            self.playhead_line.setBrush(QBrush(QColor(255, 0, 0, 200)))
            self.playhead_line.setPen(QPen(Qt.PenStyle.NoPen))
            self.playhead_line.setZValue(100)  # Поверх всех элементов
            self.playhead_line.setCursor(Qt.CursorShape.PointingHandCursor)
            self.scene.addItem(self.playhead_line)

            # Полоска в начале трека для быстрой установки в 0
            self.start_marker = QGraphicsRectItem(0, 0, 5, 20)
            self.start_marker.setBrush(QBrush(QColor(255, 0, 0, 150)))
            self.start_marker.setPen(QPen(Qt.PenStyle.NoPen))
            self.start_marker.setZValue(100)
            self.start_marker.setCursor(Qt.CursorShape.PointingHandCursor)
            self.scene.addItem(self.start_marker)

            # Обновляем позицию
            self.update_playhead_position()
        except Exception as e:
            print(e)

    def set_playhead_to_position(self, x_pos):
        """Устанавливает playhead на указанную позицию X (в пикселях)"""
        try:
            # ПРАВИЛЬНЫЙ РАСЧЕТ: 1 пиксель = X тиков
            # 1 такт = 50 пикселей, 1 такт = 1920 тиков
            # Значит: 1 пиксель = 1920 / 50 = 38.4 тика
            ticks_per_pixel = 38.4

            new_ticks = int(x_pos * ticks_per_pixel)

            # Ограничиваем максимальную позицию
            max_ticks = self._get_max_playhead_ticks()

            self.playhead_pos = max(0, min(new_ticks, max_ticks))

            # Обновляем визуал
            self.update_playhead_position()
            self.update_status_bar()

        except Exception as e:
            print(e)

    def update_playhead_position(self):
        """Обновляет визуальную позицию playhead"""
        if not self.playhead_line:
            return

        try:
            pixels_per_tick = 50.0 / 1920.0
            x_pos = self.playhead_pos * pixels_per_tick
            # Обновляем позицию линии
            self.playhead_line.setRect(x_pos, 0, 2, self.scene.height())

        except Exception as e:
            print(e)

    def _get_max_playhead_ticks(self):
        """Возвращает максимальное количество тиков для playhead"""
        try:
            # Берем размер сцены в пикселях и конвертируем в тики
            scene_width = self.scene.width()
            ticks_per_pixel = 38.4
            max_ticks = int(scene_width * ticks_per_pixel)

            # Но не меньше чем максимальное время MIDI клипов
            midi_max_ticks = self.main_window.get_max_project_time()
            final_max = max(max_ticks, midi_max_ticks)

            return final_max

        except Exception:
            return 32 * 1920  # 32 такта по умолчанию

    def update_status_bar(self):
        """Обновляет статус-бар с информацией о позиции playhead"""
        try:
            # Конвертируем тики в такты, время и тики
            ticks_per_beat = 480
            beats_per_measure = 4

            total_ticks = self.playhead_pos
            total_beats = total_ticks / ticks_per_beat
            measures = int(total_beats / beats_per_measure)
            beats = int(total_beats % beats_per_measure)
            ticks = total_ticks % ticks_per_beat

            # Время в секундах
            tempo = getattr(self.main_window, 'project_tempo', 120)
            seconds = total_ticks / (ticks_per_beat * (tempo / 60))
            minutes = int(seconds // 60)
            secs = int(seconds % 60)
            millis = int((seconds % 1) * 100)
            time_str = f'{minutes}:{secs:02d}.{millis:02d}'

            status_text = f'Такт: {measures + 1}.{beats + 1}.{ticks} | Время: {time_str} | Тики: {total_ticks}'

            if hasattr(self.main_window, 'statusBar') and self.main_window.statusBar():
                self.main_window.statusBar().showMessage(status_text)

        except Exception as e:
            print(e)

    def _update_playhead_during_playback(self):
        """Обновляет playhead во время воспроизведения"""
        if not self.main_window.is_playing:
            return

        try:
            # расчет скорости движения
            tempo = getattr(self.main_window, 'project_tempo', 120)
            ticks_per_second = (tempo * 480) / 60
            time_elapsed = 16 / 1000.0  # 16ms в секундах
            ticks_elapsed = int(time_elapsed * ticks_per_second)

            self.playhead_pos += ticks_elapsed

            max_ticks = self.main_window.get_max_project_time()  # ← ЭТО ВАЖНО!

            if self.playhead_pos >= max_ticks:
                self.playhead_pos = 0
                self.main_window.stop_playback()
                return  # ← ВАЖНО: выходим чтобы не обновлять позицию

            self.update_playhead_position()
            self.update_status_bar()
        except Exception as e:
            print(e)

    def start_playback(self):
        """Запускает обновление playhead при воспроизведении"""
        self.play_timer.start(16)  # 16ms = ~60fps

    def stop_playback(self):
        """Останавливает обновление playhead"""
        self.play_timer.stop()

    def reset_to_start(self):
        """Устанавливает playhead в начало (0)"""
        self.playhead_pos = 0
        self.update_playhead_position()
        self.update_status_bar()
