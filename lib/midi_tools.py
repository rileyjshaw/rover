import time

import midi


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
        if not self.is_connected():
            return  # No-op if no bluetooth connection
        self.note_on(note, velocity)
        duration = self.default_duration_ms if duration_ms is None else duration_ms
        due_time = time.ticks_add(time.ticks_ms(), duration)
        self.pending_note_off.append((self.channel, note & 0x7F, due_time))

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
