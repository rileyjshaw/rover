import time

import midi

NOTE_END_OFF = "OFF"
NOTE_END_HOLD = "hold"
NOTE_END_MODES = (NOTE_END_OFF, NOTE_END_HOLD)


class UnsupportedNoteEndModeError(ValueError):
    pass


def clamp(value, low=0, high=127):
    if value < low:
        return low
    if value > high:
        return high
    return value


class MidiController:
    def __init__(self, channel=0, default_velocity=100, default_duration_ms=200):
        self.channel = channel & 0x0F
        self.default_velocity = clamp(default_velocity)
        self.default_duration_ms = default_duration_ms
        self.initialized = False
        self.pending_note_off = []
        self.note_end_mode = NOTE_END_OFF
        self._held_notes = {}

    def ensure_initialized(self):
        if not self.initialized:
            midi.init()
            self.initialized = True

    def set_channel(self, channel):
        self.channel = channel & 0x0F

    def is_connected(self):
        if not self.initialized:
            return False
        return midi.is_connected()

    def send_raw(self, data):
        if not data:
            return
        self.ensure_initialized()
        midi.send(bytes(data))

    def note_on(self, note, velocity=None):
        self.ensure_initialized()
        vel = self.default_velocity if velocity is None else clamp(velocity)
        status = 0x90 | self.channel
        midi.send(bytes([status, note & 0x7F, vel]))

    def note_off(self, note, velocity=0, channel=None):
        if not self.initialized:
            return
        output_channel = self.channel if channel is None else channel & 0x0F
        status = 0x80 | output_channel
        midi.send(bytes([status, note & 0x7F, clamp(velocity)]))

    def play_note(self, note, velocity=None, duration_ms=None):
        self.play_notes((note,), velocity=velocity, duration_ms=duration_ms)

    def play_notes(self, notes, velocity=None, duration_ms=None):
        """Play one note event, preserving simultaneous notes as a chord in hold mode."""
        normalized_notes = [note & 0x7F for note in notes]
        if not normalized_notes or not self.is_connected():
            return

        channel = self.channel
        vel = self.default_velocity if velocity is None else clamp(velocity)

        if self.note_end_mode == NOTE_END_HOLD:
            self._release_held_notes(channel)

            # Repeated Note Ons for the same pitch can require matching Note Offs
            # on some receivers. Treat duplicates in one chord as a single note.
            held_notes = []
            for note in normalized_notes:
                if note in held_notes:
                    continue
                self.note_on(note, vel)
                held_notes.append(note)
            self._held_notes[channel] = held_notes
            return

        duration = self.default_duration_ms if duration_ms is None else duration_ms
        due_time = time.ticks_add(time.ticks_ms(), duration)
        for note in normalized_notes:
            self.note_on(note, vel)
            self.pending_note_off.append((channel, note, due_time))

    def _release_held_notes(self, channel):
        for note in self._held_notes.pop(channel, ()):
            self.note_off(note, channel=channel)

    def release_all_notes(self):
        """Release scheduled and held notes immediately, such as when transport stops."""
        pending = self.pending_note_off
        self.pending_note_off = []
        for channel, note, _due in pending:
            self.note_off(note, channel=channel)

        held = self._held_notes
        self._held_notes = {}
        for channel, notes in held.items():
            for note in notes:
                self.note_off(note, channel=channel)

    def set_note_end_mode(self, mode):
        if mode not in NOTE_END_MODES:
            raise UnsupportedNoteEndModeError
        if mode == self.note_end_mode:
            return

        # A mode change must not inherit timers or indefinite notes from the
        # previous behavior.
        self.release_all_notes()
        self.note_end_mode = mode

    def send_control_change(self, control, value):
        self.ensure_initialized()
        status = 0xB0 | self.channel
        midi.send(bytes([status, control & 0x7F, clamp(value)]))

    def send_program_change(self, program):
        self.ensure_initialized()
        status = 0xC0 | self.channel
        midi.send(bytes([status, program & 0x7F]))

    def send_pitch_bend(self, value):
        self.ensure_initialized()
        val = clamp(value, 0, 16383)
        lsb = val & 0x7F
        msb = (val >> 7) & 0x7F
        status = 0xE0 | self.channel
        midi.send(bytes([status, lsb, msb]))

    def receive(self):
        if not self.initialized:
            return None
        return midi.receive()

    def update(self, now=None):
        if not self.initialized or not self.pending_note_off:
            return
        if now is None:
            now = time.ticks_ms()
        remaining = []
        for channel, note, due in self.pending_note_off:
            if time.ticks_diff(now, due) >= 0:
                self.note_off(note, channel=channel)
            else:
                remaining.append((channel, note, due))
        self.pending_note_off = remaining
