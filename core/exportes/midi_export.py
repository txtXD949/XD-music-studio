from midiutil import MIDIFile


class MidiExporter:
    """Класс для экспорта проекта в MIDI файл с учетом всех параметров микшера"""

    def __init__(self, main_window):
        self.main_window = main_window
        self.tracks = main_window.tracks
        self.project_tempo = main_window.project_tempo

        # Маппинг барабанных нот
        self.drum_map = {
            72: 75, 71: 84, 70: 39, 69: 37, 68: 51, 67: 55, 66: 52,
            65: 49, 64: 57, 63: 42, 62: 46, 61: 44, 60: 38, 59: 40,
            58: 50, 57: 48, 56: 47, 55: 45, 54: 43, 53: 41, 52: 36,
            51: 35, 50: 54, 49: 56, 48: 58
        }

    def export_to_midi(self, file_path):
        """Экспортирует весь проект в MIDI файл со всеми параметрами"""
        try:
            # Создаем MIDI файл с треками для каждого трека + темп-трек
            midi = MIDIFile(numTracks=len(self.tracks) + 1)

            # Добавляем темп на первый трек
            midi.addTempo(track=0, time=0, tempo=self.project_tempo)

            # Экспортируем каждый трек с его микшерскими параметрами
            for track_idx, track in enumerate(self.tracks):
                self._export_track_with_mix(midi, track, track_idx + 1)

            # Сохраняем файл
            with open(file_path, 'wb') as output_file:
                midi.writeFile(output_file)
            return True

        except Exception as e:
            print(e)
            return False

    def _export_track_with_mix(self, midi, track, midi_track_num):
        """Экспортирует один трек со всеми параметрами микшера"""
        try:
            # Определяем канал (9 для барабанов в 0-based = канал 10 в 1-based)
            is_drum = self._is_drum_track(track)
            channel = 9 if is_drum else (midi_track_num - 1) % 15  # избегаем канал 9 для не-барабанов

            # Устанавливаем инструмент (программу)
            if not is_drum and track.instrument and hasattr(track.instrument, 'soundfont_preset'):
                program = track.instrument.soundfont_preset
                midi.addProgramChange(midi_track_num, channel, 0, program)

            # ГРОМКОСТЬ трека (MIDI Control Change 7)
            track_volume = max(0, min(127, int(track.volume * 1.27)))
            midi.addControllerEvent(midi_track_num, channel, 0, 7, track_volume)

            # ПАНОРАМА трека (MIDI Control Change 10)
            pan_value = max(0, min(127, 64 + int(track.pan * 0.63)))
            midi.addControllerEvent(midi_track_num, channel, 0, 10, pan_value)

            # ЭФФЕКТЫ трека (если есть)
            self._apply_track_effects(midi, track, midi_track_num, channel)

            # MUTE логика - если трек заглушен, устанавливаем громкость 0
            if track.mute:
                midi.addControllerEvent(midi_track_num, channel, 0, 7, 0)

            # Добавляем все ноты из всех клипов трека
            for midi_item in track.midi_items:
                self._export_midi_item(midi, midi_item, midi_track_num, channel, is_drum)

        except Exception as e:
            print(e)

    @staticmethod
    def _apply_track_effects(midi, track, midi_track_num, channel):
        """Применяет эффекты дорожки через MIDI Control Change"""
        if not hasattr(track, 'effects') or not track.effects:
            return

        for effect in track.effects:
            effect_name = effect.name.lower()

            if 'reverb' in effect_name:
                midi.addControllerEvent(midi_track_num, channel, 0, 91, 80)  # Reverb
            elif 'chorus' in effect_name:
                midi.addControllerEvent(midi_track_num, channel, 0, 93, 70)  # Chorus
            elif 'delay' in effect_name or 'echo' in effect_name:
                midi.addControllerEvent(midi_track_num, channel, 0, 94, 60)  # Delay

    def _export_midi_item(self, midi, midi_item, midi_track_num, channel, is_drum):
        """Экспортирует один MIDI клип"""
        try:
            # Время начала клипа в тактах
            clip_start_beats = midi_item.start_time

            for note in midi_item.piano_roll_data.notes:
                # Абсолютное время ноты в тактах
                note_start_beats = clip_start_beats + (note.start / 480.0)
                note_duration_beats = note.duration / 480.0

                # Для барабанов используем тот же маппинг, что и при воспроизведении
                pitch = note.pitch
                if is_drum:
                    pitch = self._map_drum_note(pitch)

                # Для барабанов делаем короткую длительность (как в реальном воспроизведении)
                duration = note_duration_beats
                if is_drum:
                    duration = max(0.1, min(note_duration_beats, 0.5))

                # Добавляем ноту с учетом velocity
                midi.addNote(
                    track=midi_track_num,
                    channel=channel,
                    pitch=pitch,
                    time=note_start_beats,
                    duration=duration,
                    volume=note.velocity  # Учитываем velocity каждой ноты
                )

        except Exception as e:
            print(e)

    def _map_drum_note(self, original_pitch):
        """Преобразует ноту барабана используя тот же маппинг, что и при воспроизведении"""
        return self.drum_map.get(original_pitch, original_pitch)

    @staticmethod
    def _is_drum_track(track):
        """Проверяет, является ли трек барабанным (используем ту же логику, что и в воспроизведении)"""
        if track.instrument and hasattr(track.instrument, 'name'):
            drum_keywords = ['drum', 'percussion', 'bongo', 'conga', 'drums']
            instrument_name = track.instrument.name.lower()
            return any(keyword in instrument_name for keyword in drum_keywords)
        return False

    def get_total_duration(self):
        """Возвращает общую длительность проекта в тактах"""
        max_duration = 0
        for track in self.tracks:
            for midi_item in track.midi_items:
                item_end = midi_item.start_time + (midi_item.piano_roll_data.get_max_time() / 480.0)
                max_duration = max(max_duration, item_end)
        return max_duration