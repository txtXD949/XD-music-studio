import pygame
import pygame.midi
import time

from .audio_processor import AudioProcessor


class SoundGenerator:
    """Создание звука"""

    def __init__(self):
        self.current_notes = {}
        self.use_midi = False
        self.midi_out = None
        self.current_instrument = 0
        self.track_processors = {}
        self.setup_audio()

    def setup_audio(self):
        """Настройка MIDI"""
        try:
            pygame.midi.quit()
            pygame.midi.init()

            if pygame.midi.get_count() > 0:
                try:
                    self.midi_out = pygame.midi.Output(0)
                    self.use_midi = True
                    print('✓')
                except Exception as e:
                    print(e)
                    self.use_midi = False
            else:
                print('✗')
                self.use_midi = False

        except Exception as e:
            print(e)
            self.use_midi = False

    def play_note(self, note, instrument=None, channel=0, track=None):
        """Воспроизведение ноты с учетом эффектов дорожки и обще громкости"""
        if not self.use_midi or not self.midi_out:
            return

        try:
            # данные нот
            note_data = {
                'pitch': note.pitch,
                'velocity': note.velocity,
                'instrument': instrument,
                'channel': channel
            }

            if track:
                note_data = self.apply_track_effects(note_data, track)

            # канал для барабанов
            use_channel = note_data['channel']
            if instrument and 'drum' in instrument.name.lower():
                use_channel = 9

            if instrument and hasattr(instrument, 'soundfont_preset'):
                program = instrument.soundfont_preset
                self.midi_out.set_instrument(program, use_channel)

                # панорама громкости через MIDI CC
                if track:
                    pan_value = max(0, min(127, 64 + int(track.pan * 0.63)))
                    self.midi_out.write_short(0xB0 + use_channel, 10, pan_value)
                    track_volume_value = max(10, min(127, int(track.volume * 0.7 + 30)))
                    self.midi_out.write_short(0xB0 + use_channel, 7, track_volume_value)
                    self.apply_midi_effects(track.effects, use_channel)

                # воспроизведение ноты
                self.midi_out.note_on(note_data['pitch'], max(40, min(127, note_data['velocity'])), use_channel)
                self.current_notes[note.pitch] = time.time()

        except Exception:
            self.use_midi = False
            self.midi_out = None

    def stop_note(self, pitch):
        """Остановка ноты"""
        if not self.use_midi or not self.midi_out:
            return

        try:
            for channel in range(16):
                self.midi_out.note_off(pitch, 0, channel)

            if pitch in self.current_notes:
                del self.current_notes[pitch]

        except Exception as e:
            print(e)

    def stop_all_notes(self):
        """Останавливает все ноты"""
        if not self.use_midi or not self.midi_out:
            return

        try:
            for pitch in list(self.current_notes.keys()):
                for channel in range(16):
                    self.midi_out.note_off(pitch, 0, channel)
            self.current_notes.clear()
        except Exception as e:
            print(e)

    @staticmethod
    def get_note_name(pitch):
        note_names = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
        return f'{note_names[pitch % 12]}{(pitch // 12) - 1}'

    def setup_track_processor(self, track):
        """Настраивает процессор эффектов для дорожки"""
        track_id = getattr(track, 'id', id(track))
        if track_id not in self.track_processors:
            self.track_processors[track_id] = AudioProcessor()

    def apply_track_effects(self, note_data, track):
        """Применяет эффекты дорожки к данным ноты"""
        if not track:
            return note_data

        track_id = getattr(track, 'id', id(track))

        if track_id not in self.track_processors:
            self.track_processors[track_id] = AudioProcessor()

        processor = self.track_processors[track_id]

        # Обновляем параметры процессора
        processor.volume = track.volume / 100.0
        processor.pan = track.pan / 100.0

        # Обрабатываем ноту
        processed_data = processor.process_note(note_data, track.effects)

        return processed_data

    def apply_midi_effects(self, effects, channel):
        """Применяет эффекты через MIDI Control Change"""
        if not effects:
            return

        # фильтруем на эффекты
        real_effects = [e for e in effects if e.type == 'effect']

        if not real_effects:
            return

        for effect in real_effects:
            effect_name = effect.name.lower()

            if 'reverb' in effect_name:
                # reverb
                self.midi_out.write_short(0xB0 + channel, 91, 100)

            elif 'chorus' in effect_name:
                # chorus
                self.midi_out.write_short(0xB0 + channel, 93, 90)

            elif 'delay' in effect_name or 'echo' in effect_name:
                # delay
                self.midi_out.write_short(0xB0 + channel, 94, 80)

            elif 'phaser' in effect_name:
                # phaser
                self.midi_out.write_short(0xB0 + channel, 95, 70)

    @staticmethod
    def apply_effect(note_data, effect):
        """Применяет конкретный эффект"""
        effect_name = effect.name.lower()

        if 'reverb' in effect_name:
            # reverb emul
            note_data['velocity'] = min(127, int(note_data['velocity'] * 1.1))
        elif 'delay' in effect_name or 'echo' in effect_name:
            # delay emul
            pass
        elif 'chorus' in effect_name:
            # chorus emul
            note_data['velocity'] = min(127, int(note_data['velocity'] * 1.05))
        elif 'distortion' in effect_name or 'overdrive' in effect_name:
            # dist emul
            note_data['velocity'] = min(127, int(note_data['velocity'] * 1.2))

        return note_data

    def reset_midi_parameters(self):
        """Сбрасывает все MIDI параметры к значениям по умолчанию"""
        if not self.use_midi or not self.midi_out:
            return

        try:
            # сброс
            for channel in range(16):
                self.midi_out.write_short(0xB0 + channel, 7, 100)
                self.midi_out.write_short(0xB0 + channel, 10, 64)
                self.midi_out.write_short(0xB0 + channel, 91, 0)
                self.midi_out.write_short(0xB0 + channel, 93, 0)
                self.midi_out.write_short(0xB0 + channel, 94, 0)
                self.midi_out.write_short(0xB0 + channel, 95, 0)
                self.midi_out.write_short(0xB0 + channel, 92, 0)

            for channel in range(16):
                self.midi_out.write_short(0xB0 + channel, 121, 0)

        except Exception as e:
            print(e)


class HistoryManager:
    """История действий в Pianoroll"""

    def __init__(self, data):
        self.data = data
        self.history = []
        self.current_index = -1
        self.max_history = 50

    def save_state(self, description=''):
        """Сохраняет текущее состояние"""
        if self.current_index < len(self.history) - 1:
            self.history = self.history[:self.current_index + 1]

        state = {
            'notes': [note.copy() for note in self.data.notes],
            'description': description
        }
        self.history.append(state)
        self.current_index = len(self.history) - 1

        if len(self.history) > self.max_history:
            self.history.pop(0)
            self.current_index -= 1

    def undo(self):
        """Отменяет последнее действие"""
        if self.current_index > 0:
            self.current_index -= 1
            self.restore_state()
            return True
        return False

    def restore_state(self):
        """Восстанавливает состояние из истории"""
        if 0 <= self.current_index < len(self.history):
            state = self.history[self.current_index]
            self.data.notes = [note.copy() for note in state['notes']]
