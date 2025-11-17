import random
import time

from lib.midi_tools import MidiController
from lib.unicorn_display import UnicornDisplay


C2_MAJOR_NOTES = [36, 38, 40, 41, 43, 45, 47, 48]
NOTE_NAMES = {
    36: "C2",
    38: "D2",
    40: "E2",
    41: "F2",
    43: "G2",
    45: "A2",
    47: "B2",
    48: "C3",
}
NOTE_COLORS = [
    (255, 0, 0),
    (255, 128, 0),
    (255, 255, 0),
    (0, 255, 0),
    (0, 255, 255),
    (0, 128, 255),
    (128, 0, 255),
    (255, 0, 255),
]
NOTE_INTERVAL_MS = 1000


class DemoApp:
    def __init__(self):
        self.display = UnicornDisplay()
        self.midi = MidiController()
        self.midi.ensure_initialized()
        self.display.set_message("READY")
        self.last_note_tick = time.ticks_ms()
        self.active_combo = None

    def run(self):
        while True:
            now = time.ticks_ms()
            self.display.update(now)
            self.midi.update()
            self._handle_inputs()
            self._auto_notes(now)

    def _handle_inputs(self):
        events = self.display.poll_buttons()
        held = tuple(sorted(self.display.held_buttons))
        if len(held) >= 2:
            if held != self.active_combo:
                self.active_combo = held
                names = tuple(sorted(self.display.button_name(btn) for btn in held))
                self._handle_combo(names)
            return
        if self.active_combo is not None and len(held) < 2:
            self.active_combo = None
        for event, button in events:
            if event == "release" and button not in self.display.held_buttons:
                self._handle_single(button)

    def _handle_single(self, button):
        name = self.display.button_name(button)
        self.display.set_message(name)
        if name == "A":
            self._play_random_note(indicator=True)

    def _handle_combo(self, combo_names):
        if combo_names == ("A", "B"):
            self.display.set_message("A+B")
            self._play_random_note(indicator=True)
        elif combo_names == ("A", "X"):
            self.display.set_message("A+X")
            self.midi.send_control_change(1, 64)
        elif combo_names == ("A", "Y"):
            self.display.set_message("A+Y")
            self.midi.send_program_change(random.randint(0, 10))
        elif combo_names == ("B", "X"):
            enabled = self.display.toggle_animation()
            self.display.set_message("ANIM" if enabled else "TEXT")
        elif combo_names == ("B", "Y"):
            self.display.set_message("B+Y")
            self.midi.send_control_change(74, 90)
        elif combo_names == ("X", "Y"):
            self.display.set_message("X+Y")
            self.midi.send_pitch_bend(8192)

    def _auto_notes(self, now):
        if not self.midi.is_connected():
            return
        if time.ticks_diff(now, self.last_note_tick) >= NOTE_INTERVAL_MS:
            self._play_random_note(indicator=True)
            self.last_note_tick = now

    def _play_random_note(self, indicator=False):
        note = random.choice(C2_MAJOR_NOTES)
        self.midi.play_note(note, velocity=110, duration_ms=200)
        if indicator:
            index = C2_MAJOR_NOTES.index(note)
            color = NOTE_COLORS[index % len(NOTE_COLORS)]
            self.display.show_note_indicator(index, len(C2_MAJOR_NOTES), color)
        note_name = NOTE_NAMES.get(note, str(note))
        print("MIDI note:", note_name, note)


DemoApp().run()

