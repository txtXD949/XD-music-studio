from PyQt6.QtCore import QObject, pyqtSignal


class Track(QObject):
    """Дорожка с сигналами для синхронизации"""

    # сигналы
    volume_changed = pyqtSignal(int)
    pan_changed = pyqtSignal(int)
    mute_changed = pyqtSignal(bool)
    solo_changed = pyqtSignal(bool)
    name_changed = pyqtSignal(str)
    instrument_changed = pyqtSignal(object)
    fx_changed = pyqtSignal(list)

    def __init__(self, name=None):
        super().__init__()
        self._name = name or 'Track'
        self.id = self._generate_id()
        self._pan = 0
        self._volume = 50
        self._mute = False
        self._solo = False
        self.should_play = True
        self.midi_items = []
        self._instrument = None
        self.effects = []
        self.track_manager = None


    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        if self._name != value:
            self._name = value
            self.name_changed.emit(value)

    @property
    def volume(self):
        return self._volume

    @volume.setter
    def volume(self, value):
        if self._volume != value:
            self._volume = value
            self.volume_changed.emit(value)

    @property
    def pan(self):
        return self._pan

    @pan.setter
    def pan(self, value):
        if self._pan != value:
            self._pan = value
            self.pan_changed.emit(value)

    @property
    def mute(self):
        return self._mute

    @mute.setter
    def mute(self, value):
        if self._mute != value:
            self._mute = value
            self.mute_changed.emit(value)

    @property
    def solo(self):
        return self._solo

    @solo.setter
    def solo(self, value):
        if self._solo != value:
            self._solo = value
            self.solo_changed.emit(value)

    @property
    def instrument(self):
        return self._instrument

    @instrument.setter
    def instrument(self, value):
        if self._instrument != value:
            self._instrument = value
            self.instrument_changed.emit(value)

    def update_playback_state(self):
        """Обновляет состояние воспроизведения дорожки"""
        if self.track_manager:
            any_solo = any(t.solo for t in self.track_manager.tracks)
            self.should_play = not self.mute and (self.solo or not any_solo)
        else:
            # Если нет track_manager, используем упрощенную логику
            self.should_play = not self.mute

    def add_effect(self, effect):
        """Добавляет эффект на дорожку"""
        if effect not in self.effects:
            self.effects.append(effect)
            self.fx_changed.emit(self.effects)

    def clear_effects(self):
        """Очищает все эффекты"""
        self.effects.clear()
        self.fx_changed.emit(self.effects)

    @staticmethod
    def instant_stop_all_notes(sound_generator):
        """Мгновенно останавливает все ноты на дорожке"""
        if hasattr(sound_generator, 'stop_all_notes'):
            sound_generator.stop_all_notes()

    @staticmethod
    def _generate_id():
        """Генерирует уникальный ID для трека"""
        import time
        import random
        return int(time.time() * 1000) + random.randint(1, 1000)
