from lib.colors import COLOR_GREEN
from lib.instrument import Instrument
from lib.unicorn_display import PIXEL_SOLID

COUNT_WIDTH = 8
SEPARATOR_X = 8
NOTE_START_X = 9
NOTE_WIDTH = 7
DEFAULT_NOTE_START = 32


class GreenInstrument(Instrument):
    """Euclidean sequencer with binary input for hits per bar and note selection."""

    color = COLOR_GREEN

    def __init__(self, display, midi, channel=0):
        """
        Initialize Green Instrument Euclidean sequencer.

        Args:
            display: UnicornDisplay instance
            midi: MidiController instance
            channel: MIDI channel (0-15, default: 0)
        """
        super().__init__(display, midi)
        self.channel = channel & 0x0F
        self.rows = 7
        # Each row: first 8 bits = count (1-256), last 7 bits = MIDI note (0-127)
        # Default notes: row 0 (top) = 32, row 6 (bottom) = 38
        self.row_data = [
            [0, DEFAULT_NOTE_START + row] for row in range(self.rows)
        ]  # [count_bits, note_bits]
        self.row_total_steps = [0] * self.rows  # Track total steps across bars for each row
        self.last_step_count = None

    def _get_cursor_row(self):
        """Get the row the cursor is on."""
        return self.cursor_y

    def _is_in_count_region(self):
        """Check if cursor is in count region (first 8 bits)."""
        return self.cursor_x < COUNT_WIDTH

    def _is_in_note_region(self):
        """Check if cursor is in note region (columns 9-15, 7 bits)."""
        return NOTE_START_X <= self.cursor_x < NOTE_START_X + NOTE_WIDTH

    def on_load(self):
        """Initialize when instrument is loaded."""
        self.cursor_y = 0
        self.cursor_x = 0
        self.last_step_count = None
        self.row_total_steps = [0] * self.rows

        # X/Y are registered by the base class and dispatch to these overrides.
        self.display.on_press("A", self.on_press_a)
        self.display.on_press("B", self.on_press_b)
        self.display.on_long_press("B", self.on_long_press_b)

    def on_unload(self):
        """Unregister instrument-specific button handlers."""
        self.display.off_press("A", self.on_press_a)
        self.display.off_press("B", self.on_press_b)
        self.display.off_long_press("B", self.on_long_press_b)

    def on_play(self):
        """Reset total step counters when playback starts."""
        self.row_total_steps = [0] * self.rows
        self.last_step_count = None

    def on_press_a(self):
        """Toggle bit at cursor position."""
        row = self._get_cursor_row()
        if not (0 <= row < self.rows):
            return

        if self._is_in_count_region():
            # Toggle count bit
            bit_index = self.cursor_x
            mask = 1 << (COUNT_WIDTH - 1 - bit_index)  # MSB first
            self.row_data[row][0] ^= mask
        elif self._is_in_note_region():
            # Toggle note bit
            bit_index = self.cursor_x - NOTE_START_X
            mask = 1 << (NOTE_WIDTH - 1 - bit_index)  # MSB first
            self.row_data[row][1] ^= mask

    def on_press_b(self):
        """Clear the current row."""
        row = self._get_cursor_row()
        if 0 <= row < self.rows:
            default_note = DEFAULT_NOTE_START + row
            self.row_data[row] = [0, default_note]  # Reset to default
            self.row_total_steps[row] = 0

    def on_press_x(self):
        """Move cursor forwards (right) with looping, skipping column 8."""
        # Valid columns: 0-7 (count), 9-15 (note), skip 8 (separator)
        super().on_press_x()
        if self.cursor_x == SEPARATOR_X:
            self.cursor_x = NOTE_START_X

    def on_hold_x(self):
        """Move cursor backwards (left) with looping, skipping column 8."""
        # Valid columns: 0-7 (count), 9-15 (note), skip 8 (separator)
        super().on_hold_x()
        if self.cursor_x == SEPARATOR_X:
            self.cursor_x = COUNT_WIDTH - 1

    def on_long_press_b(self):
        """Clear the whole screen (all row data)."""
        self.clear()

    def clear(self):
        """Clear all row data."""
        # Default notes: row 0 (top) = 32, row 6 (bottom) = 38
        self.row_data = [[0, DEFAULT_NOTE_START + row] for row in range(self.rows)]
        self.row_total_steps = [0] * self.rows

    def update(self, now):
        """Update sequencer - check for step triggers based on total steps."""
        super().update(now)

        if not self.is_playing or not hasattr(self, "clock") or not self.clock.is_playing:
            return

        # Check if we should trigger notes for current step
        current_step_count = self.clock.get_step_count(now)
        elapsed_steps = (
            1 if self.last_step_count is None else current_step_count - self.last_step_count
        )
        if elapsed_steps <= 0:
            return

        for row in range(self.rows):
            count_bits = self.row_data[row][0]
            if count_bits == 0:
                continue

            self.row_total_steps[row] += elapsed_steps
            if self.row_total_steps[row] % count_bits == 0 and self.midi:
                self.midi.set_channel(self.channel)
                self.midi.play_note(self.row_data[row][1], velocity=100, duration_ms=100)

        self.last_step_count = current_step_count

    def render(self, now):
        """Render the Euclidean sequencer."""
        self.display.clear()
        r, g, b = self.color

        # Draw each row
        for row in range(self.rows):
            # Draw count region (first 8 pixels)
            count_bits = self.row_data[row][0]
            for bit in range(COUNT_WIDTH):
                x = bit
                if count_bits & (1 << (COUNT_WIDTH - 1 - bit)):
                    # Bit is set
                    self.display.set_pixel(x, row, PIXEL_SOLID, r, g, b)

            # Draw note region (columns 9-15, 7 pixels)
            note_bits = self.row_data[row][1]
            for bit in range(NOTE_WIDTH):
                x = NOTE_START_X + bit
                if note_bits & (1 << (NOTE_WIDTH - 1 - bit)):
                    # Bit is set
                    self.display.set_pixel(x, row, PIXEL_SOLID, r, g, b)

        # Draw faint vertical separator line between duration and note segments
        for row in range(self.rows):
            self.display.set_pixel(SEPARATOR_X, row, PIXEL_SOLID, 20, 30, 0)

        self.render_cursor(now)
