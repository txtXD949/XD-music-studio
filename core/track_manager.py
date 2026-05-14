from database.fx_manager import FXManager


class TrackManager:
    """Управление треками"""
    def __init__(self):
        self.tracks = []
        self.controller_widgets = []
        self.mixers = []
        self.fx_manager = FXManager()

    def get_unique_track_name(self, base_name='Track'):
        """Генерирует уникальное имя для дорожки"""
        existing_names = [track.name for track in self.tracks]

        if base_name not in existing_names:
            return base_name

        counter = 1
        while True:
            new_name = f'{base_name} {counter}'
            if new_name not in existing_names:
                return new_name
            counter += 1

    def create_track(self, name=None):
        from ui.controller import Controller
        from ui.mixer import Mixer
        from .track import Track

        # генерируем уникальное имя если не указано
        if name is None:
            name = self.get_unique_track_name()

        # создаем Track объект с ссылкой на track_manager
        track = Track(name)  # Передаем self (TrackManager)

        # создаем ControllerWidget
        controller = Controller(track)

        # создаем Mixer с этим Track
        mixer = Mixer(track)

        # добавляем в списки
        self.tracks.append(track)
        self.controller_widgets.append(controller)
        self.mixers.append(mixer)

        return track, controller, mixer

    def update_playback_state(self):
        """Обновляет состояние воспроизведения всех треков с учетом mute/solo"""
        # Проверяем, есть ли хоть одна дорожка в solo
        any_solo = any(track.solo for track in self.tracks)

        for track in self.tracks:
            if any_solo:
                track.should_play = track.solo and not track.mute
            else:
                track.should_play = not track.mute

    def update_all_playback_states(self):
        """Обновляет состояние воспроизведения всех треков"""
        any_solo = any(track.solo for track in self.tracks)

        for track in self.tracks:
            if any_solo:
                track.should_play = track.solo and not track.mute
            else:
                track.should_play = not track.mute

    def get_playable_tracks(self):
        """Возвращает список дорожек, которые должны воспроизводиться"""
        self.update_playback_state()
        return [track for track in self.tracks if track.should_play]

    def get_track_instrument(self, track):
        """Возвращает инструмент дорожки из FX"""
        try:
            track_id = getattr(track, 'id', 0)
            if track_id == 0:
                for i, t in enumerate(self.tracks):
                    if t == track:
                        track_id = i + 1
                        track.id = track_id
                        break

            track_fx = self.fx_manager.get_track_fx(track_id)

            for fx in track_fx:
                if fx.type == 'instrument':
                    track.instrument = fx
                    return fx

            track.instrument = None
            return

        except Exception:
            track.instrument = None
            return

    def refresh_all_track_instruments(self):
        """Принудительно обновляет инструменты для всех дорожек"""
        for track in self.tracks:
            self.get_track_instrument(track)

    def update_track_instrument(self, track):
        """Обновляет инструмент для дорожки и очищает ноты если нужно"""

        old_instrument = track.instrument
        new_instrument = self.get_track_instrument(track)

        was_drum = old_instrument and any(drum_word in old_instrument.name.lower()
                                          for drum_word in ['drum'])
        is_drum = new_instrument and any(drum_word in new_instrument.name.lower()
                                         for drum_word in ['drum'])

        if is_drum and not was_drum:
            self._force_cleanup_track_drum_notes(track)

        return new_instrument

    @staticmethod
    def _force_cleanup_track_drum_notes(track):
        """СИЛЬНАЯ очистка нот вне барабанного диапазона для всех MIDI-клипов дорожки"""
        if not hasattr(track, 'midi_items'):
            return

        total_cleaned = 0

        for midi_item in track.midi_items:
            if hasattr(midi_item, 'piano_roll_data'):
                data = midi_item.piano_roll_data
                if hasattr(data, 'notes'):

                    notes_to_keep = []
                    for note in data.notes:
                        if 48 <= note.pitch <= 72:
                            notes_to_keep.append(note)
                        else:
                            total_cleaned += 1

                    data.notes.clear()
                    data.notes.extend(notes_to_keep)

                    if hasattr(midi_item, 'update_appearance'):
                        midi_item.update_appearance()
