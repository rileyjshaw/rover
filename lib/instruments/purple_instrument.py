from lib.colors import COLOR_PURPLE
from lib.instrument import Instrument
from lib.unicorn_display import PIXEL_BLINKING, PIXEL_SOLID

GRID_WIDTH = 16
GRID_HEIGHT = 7
STEP_OFF = 0
STEP_ON = 1
STEP_END = 2
DEFAULT_NOTE = 60


class PurpleInstrument(Instrument):
    """Polyrhythm sequencer with variable-length sequences."""

    color = COLOR_PURPLE

    def __init__(self, display, midi, channel=0):
        """
        Initialize Purple Instrument polyrhythm sequencer.

        Args:
            display: UnicornDisplay instance
            midi: MidiController instance
            channel: MIDI channel (0-15, default: 0)
        """
        super().__init__(display, midi)
        self.channel = channel & 0x0F
        # Pattern storage: linear array representing the grid left-to-right, top-to-bottom
        # 0 = off, 1 = on, 2 = sequence end marker
        self.pattern = [STEP_OFF] * (GRID_WIDTH * GRID_HEIGHT)
        self.sequence_notes = []  # MIDI note for each sequence (indexed by sequence number)
        self.sequence_starts = []  # Start positions of each sequence
        self.sequence_ends = []  # End positions of each sequence
        self.last_step_count = None
        self._parse_sequences()

    def _pos_to_index(self, x, y):
        """Convert (x, y) position to linear index."""
        if 0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT:
            return y * GRID_WIDTH + x
        return -1

    def _index_to_pos(self, index):
        """Convert linear index to (x, y) position."""
        if 0 <= index < len(self.pattern):
            return (index % GRID_WIDTH, index // GRID_WIDTH)
        return (0, 0)

    def _parse_sequences(self):
        """Parse pattern to extract sequences (marked by end markers)."""
        self.sequence_starts = []
        self.sequence_ends = []

        current_start = 0
        for i in range(len(self.pattern)):
            if self.pattern[i] == STEP_END:
                if current_start < i:
                    # Found a sequence
                    self.sequence_starts.append(current_start)
                    self.sequence_ends.append(i)
                    # Initialize note if needed
                    seq_idx = len(self.sequence_starts) - 1
                    if seq_idx >= len(self.sequence_notes):
                        self.sequence_notes.append(DEFAULT_NOTE)
                current_start = i + 1

        # Handle sequence that goes to end without marker
        if current_start < len(self.pattern):
            has_any_note = any(
                self.pattern[i] == STEP_ON for i in range(current_start, len(self.pattern))
            )
            if has_any_note:
                self.sequence_starts.append(current_start)
                self.sequence_ends.append(len(self.pattern))
                seq_idx = len(self.sequence_starts) - 1
                if seq_idx >= len(self.sequence_notes):
                    self.sequence_notes.append(DEFAULT_NOTE)

    def on_load(self):
        """Initialize when toy is loaded."""
        self.cursor_x = 0
        self.cursor_y = 0
        # Register button handlers (X/Y are handled by base class defaults)
        self.display.on_press("A", self.on_press_a)
        self.display.on_press("B", self.on_press_b)
        self.display.on_long_press("A", self.on_long_press_a)
        self.display.on_long_press("B", self.on_long_press_b)

    def on_unload(self):
        """Unregister instrument-specific button handlers."""
        self.display.off_press("A", self.on_press_a)
        self.display.off_press("B", self.on_press_b)
        self.display.off_long_press("A", self.on_long_press_a)
        self.display.off_long_press("B", self.on_long_press_b)

    def on_play(self):
        """Reset sequence timing when playback starts."""
        self.last_step_count = None

    def on_press_a(self):
        """Cycle step at cursor position: off -> on -> end -> off."""
        idx = self._pos_to_index(self.cursor_x, self.cursor_y)
        if idx < 0:
            return

        # Cycle: 0 (off) -> 1 (on) -> 2 (end) -> 0 (off)
        self.pattern[idx] = (self.pattern[idx] + 1) % 3
        self._parse_sequences()

    def on_press_b(self):
        """Clear the current row."""
        if 0 <= self.cursor_y < GRID_HEIGHT:
            # Clear all pixels in the current row
            for x in range(GRID_WIDTH):
                idx = self._pos_to_index(x, self.cursor_y)
                if idx >= 0:
                    self.pattern[idx] = STEP_OFF
            self._parse_sequences()

    def on_long_press_a(self):
        """Turn off the note below cursor (set to 0)."""
        idx = self._pos_to_index(self.cursor_x, self.cursor_y)
        if idx >= 0:
            self.pattern[idx] = STEP_OFF
            self._parse_sequences()

    def on_long_press_b(self):
        """Clear the whole screen (all patterns)."""
        self.clear()

    def clear(self):
        """Clear all patterns."""
        self.pattern = [STEP_OFF] * (GRID_WIDTH * GRID_HEIGHT)
        self.sequence_notes = []
        self.last_step_count = None
        self._parse_sequences()

    def update(self, now):
        """Update sequencer - advance sequence positions."""
        super().update(now)

        # Blink phase is now handled by UnicornDisplay

        if not self.is_playing or not hasattr(self, "clock") or not self.clock.is_playing:
            return

        current_step_count = self.clock.get_step_count(now)
        if current_step_count == self.last_step_count:
            return

        for seq_idx in range(len(self.sequence_starts)):
            start = self.sequence_starts[seq_idx]
            end = self.sequence_ends[seq_idx]
            if start >= end:
                continue

            seq_pos = (current_step_count % (end - start)) + start
            if (
                self.pattern[seq_pos] == STEP_ON
                and seq_idx < len(self.sequence_notes)
                and self.midi
            ):
                self.midi.set_channel(self.channel)
                self.midi.play_note(self.sequence_notes[seq_idx], velocity=100, duration_ms=100)

        self.last_step_count = current_step_count

    def render(self, now):
        """Render the polyrhythm sequencer."""
        self.display.clear()
        r, g, b = self.color

        # Draw pattern
        for i in range(len(self.pattern)):
            x, y = self._index_to_pos(i)
            state = self.pattern[i]

            if state == STEP_ON:
                self.display.set_pixel(x, y, PIXEL_SOLID, r, g, b)
            elif state == STEP_END:
                self.display.set_pixel(x, y, PIXEL_BLINKING, r, g, b)

        self.render_cursor(now)
