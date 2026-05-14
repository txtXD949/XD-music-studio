class AudioProcessor:
    """Обработчик аудио-эффектов в реальном времени"""

    def __init__(self):
        self.volume = 1.0
        self.pan = 0.0

    @staticmethod
    def apply_volume(note_data, track_volume):
        """Применяет громкость дорожки - ИСПРАВЛЕННАЯ ВЕРСИЯ"""
        if track_volume <= 25:
            volume_factor = 0.6 + (track_volume / 25.0) * 0.4
        else:
            volume_factor = 1.0 + ((track_volume - 25) / 75.0) * 0.6

        new_velocity = int(note_data['velocity'] * volume_factor)
        note_data['velocity'] = max(20, new_velocity)
        return note_data

    @staticmethod
    def apply_distortion(note_data):
        """Дисторшн - сильно увеличиваем громкость"""
        new_velocity = min(127, int(note_data['velocity'] * 1.8))
        note_data['velocity'] = max(60, new_velocity)
        return note_data

    @staticmethod
    def apply_reverb(note_data):
        """Реверберация"""
        new_velocity = min(127, int(note_data['velocity'] * 1.3))
        note_data['velocity'] = new_velocity
        return note_data

    @staticmethod
    def apply_chorus(note_data):
        """Хорус"""
        new_velocity = min(127, int(note_data['velocity'] * 1.2))
        note_data['velocity'] = new_velocity
        return note_data

    @staticmethod
    def apply_delay(note_data):
        """Дилэй"""
        new_velocity = min(127, int(note_data['velocity'] * 1.15))
        note_data['velocity'] = new_velocity
        return note_data

    @staticmethod
    def apply_compressor(note_data):
        """Компрессор"""
        if note_data['velocity'] > 80:
            note_data['velocity'] = 80
        elif note_data['velocity'] < 40:
            note_data['velocity'] = 50
        return note_data

    def process_note(self, note_data, effects):
        """Обрабатывает ноту через цепочку эффектов - ИСПРАВЛЕННАЯ ВЕРСИЯ"""
        real_effects = [effect for effect in effects if effect.type == 'effect']

        # громкость
        track_volume = self.volume * 100
        note_data = self.apply_volume(note_data, track_volume)

        # эффекты
        for effect in real_effects:
            effect_name = effect.name.lower()

            if 'distortion' in effect_name or 'overdrive' in effect_name or 'fuzz' in effect_name:
                note_data = self.apply_distortion(note_data)
            elif 'reverb' in effect_name:
                note_data = self.apply_reverb(note_data)
            elif 'chorus' in effect_name:
                note_data = self.apply_chorus(note_data)
            elif 'delay' in effect_name or 'echo' in effect_name:
                note_data = self.apply_delay(note_data)
            elif 'compressor' in effect_name:
                note_data = self.apply_compressor(note_data)
            elif 'limiter' in effect_name:
                note_data['velocity'] = min(70, note_data['velocity'])

        note_data['velocity'] = max(20, min(127, note_data['velocity']))

        return note_data
