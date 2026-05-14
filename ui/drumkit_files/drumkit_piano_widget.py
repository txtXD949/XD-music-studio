from PyQt6.QtCore import QTimer
from core.piano_roll_data import Note
from ui.pianoroll_files.piano_widget import PianoWidget


class DrumPianoWidget(PianoWidget):
    def __init__(self, sound_generator):
        super().__init__(sound_generator)

        self.drum_mapping = {
            72: (75, "Claves"),      # C5 -> Claves
            71: (84, "Bell"),        # B4 -> Bell
            70: (39, "Hand Clap"),   # A#4 -> Hand Clap
            69: (37, "Side Stick"),  # A4 -> Side Stick
            68: (51, "Ride"),        # G#4 -> Ride
            67: (55, "Splash"),      # G4 -> Splash
            66: (52, "China"),       # F#4 -> China
            65: (49, "Crash 1"),     # F4 -> Crash 1
            64: (57, "Crash 2"),     # E4 -> Crash 2
            63: (42, "Close Hi-Hat"), # D#4 -> Close Hi-Hat
            62: (46, "Open Hi-Hat"),  # D4 -> Open Hi-Hat
            61: (44, "Pedal Hi-Hat"), # C#4 -> Pedal Hi-Hat
            60: (38, "Snare Drum"),   # C4 -> Snare Drum
            59: (40, "E-Snare Drum"), # B3 -> E-Snare Drum
            58: (50, "High Tom"),     # A#3 -> High Tom
            57: (48, "High-Mid Tom"), # A3 -> High-Mid Tom
            56: (47, "Low-Mid Tom"),  # G#3 -> Low-Mid Tom
            55: (45, "Low Tom"),      # G3 -> Low Tom
            54: (43, "High Floor Tom"), # F#3 -> High Floor Tom
            53: (41, "Low Floor Tom"),  # F3 -> Low Floor Tom
            52: (36, "Kick Drum 1"),   # E3 -> Kick Drum 1
            51: (35, "Kick Drum 2"),   # D#3 -> Kick Drum 2
            50: (54, "Tambourine"),    # D3 -> Tambourine
            49: (56, "Cowbell"),       # C#3 -> Cowbell
            48: (58, "Vibraslap"),     # C3 -> Vibraslap
        }

        self.grid_to_drum_mapping = {
            72: 75, 71: 84, 70: 39, 69: 37, 68: 51, 67: 55, 66: 52,
            65: 49, 64: 57, 63: 42, 62: 46, 61: 44, 60: 38, 59: 40,
            58: 50, 57: 48, 56: 47, 55: 45, 54: 43, 53: 41, 52: 36,
            51: 35, 50: 54, 49: 56, 48: 58
        }

    def convert_note_for_playback(self, note):
        """Для проигрывания - преобразует ноту piano roll в GM барабанную ноту"""
        return self.grid_to_drum_mapping.get(note, note)

    def get_drum_note_for_grid(self, grid_note):
        """Для расстановки нот в grid"""
        return self.grid_to_drum_mapping.get(grid_note, grid_note)

    def play_piano_note(self, note):
        """Для нажатия клавиш - преобразует и играет правильную барабанную ноту"""
        mapping = self.get_drum_mapping()
        if note in mapping:
            drum_note, drum_name = mapping[note]
            test_note = Note(pitch=drum_note, velocity=80)
            if self.track_instrument:
                self.sound_generator.play_note(test_note, self.track_instrument)

        self.pressed_keys.add(note)
        self.update()
        QTimer.singleShot(300, lambda: self.stop_piano_note(note))

    def get_drum_mapping(self):
        """Возвращает полное соответствие нот для проигрывания"""
        return self.drum_mapping