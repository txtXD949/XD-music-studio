class Note:
    """Модель ноты"""

    def __init__(self, pitch=60, start=0, duration=480, velocity=80):
        self.pitch = pitch
        self.start = start
        self.duration = duration
        self.velocity = velocity

    def copy(self):
        return Note(self.pitch, self.start, self.duration, self.velocity)

    def __repr__(self):
        return f'Note(pitch={self.pitch}, start={self.start}, duration={self.duration})'


class PianoRollData:
    """Ноты, мелодии"""

    def __init__(self):
        self.notes = []
        self.time_signature = (4, 4)
        self.ticks_per_beat = 480
        self.total_measures = 4

    def add_note(self, note):
        self.notes.append(note)

    def remove_note(self, note):
        if note in self.notes:
            self.notes.remove(note)

    def clear_all_notes(self):
        self.notes.clear()

    def get_notes_playing_at(self, time_ticks):
        """Возвращает ноты, которые играют в указанное время"""
        playing_notes = []
        for note in self.notes:
            if note.start < time_ticks < note.start + note.duration:
                playing_notes.append(note)
        return playing_notes

    def get_max_time(self):
        return self.total_measures * self.time_signature[0] * self.ticks_per_beat


    def get_max_playback_time(self):
        """Возвращает максимальное время воспроизведения (4 такта)"""
        beats_per_measure = self.time_signature[0]
        ticks_per_measure = self.ticks_per_beat * beats_per_measure
        return 4 * ticks_per_measure  # 4 такта
