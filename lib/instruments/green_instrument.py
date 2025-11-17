import time

from lib.instrument import Instrument
from lib.unicorn_display import PIXEL_OFF, PIXEL_SOLID


class GreenInstrument(Instrument):
    """Euclidean sequencer with binary input for hits per bar and note selection."""

    color = (0, 200, 0)  # Green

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
        self.row_data = [[0, 32 + row] for row in range(self.rows)]  # [count_bits, note_bits]
        self.row_total_steps = [0] * self.rows  # Track total steps across bars for each row
        self.current_step = 0
        self.last_step = -1

    def _get_cursor_row(self):
        """Get the row the cursor is on."""
        return self.cursor_y

    def _get_cursor_bit_index(self):
        """Get the bit index within the current row (0-14)."""
        return self.cursor_x

    def _is_in_count_region(self):
        """Check if cursor is in count region (first 8 bits)."""
        return self.cursor_x < 8

    def _is_in_note_region(self):
        """Check if cursor is in note region (columns 9-15, 7 bits)."""
        return 9 <= self.cursor_x <= 15

    def on_load(self):
        """Initialize when instrument is loaded."""
        super().on_load()
        self.cursor_y = 0
        self.cursor_x = 0
        self.current_step = 0
        self.last_step = -1
        self.row_total_steps = [0] * self.rows

        # Register button handlers (Y is handled by base class defaults, X is overridden)
        self.display.on_press("A", self.on_press_a)
        self.display.on_press("B", self.on_press_b)
        self.display.on_press("X", self.on_press_x)
        self.display.on_hold("X", self.on_hold_x)
        self.display.on_long_press("B", self.on_long_press_b)

    def on_unload(self):
        """Clean up when instrument is unloaded."""
        # Unregister button handlers
        self.display.off_press("A", self.on_press_a)
        self.display.off_press("B", self.on_press_b)
        self.display.off_press("X", self.on_press_x)
        self.display.off_hold("X", self.on_hold_x)
        self.display.off_long_press("B", self.on_long_press_b)
        super().on_unload()

    def on_play(self):
        """Reset total step counters when playback starts."""
        super().on_play()
        self.row_total_steps = [0] * self.rows
        self.last_step = -1

    def on_press_a(self):
        """Toggle bit at cursor position."""
        row = self._get_cursor_row()
        if not (0 <= row < self.rows):
            return

        if self._is_in_count_region():
            # Toggle count bit
            bit_index = self.cursor_x
            mask = 1 << (7 - bit_index)  # MSB first
            self.row_data[row][0] ^= mask
        elif self._is_in_note_region():
            # Toggle note bit
            bit_index = self.cursor_x - 9  # Note region starts at column 9
            mask = 1 << (6 - bit_index)  # MSB first
            self.row_data[row][1] ^= mask

    def on_press_b(self):
        """Clear the current row."""
        row = self._get_cursor_row()
        if 0 <= row < self.rows:
            default_note = 32 + row  # Row 0 = 32, row 6 = 38
            self.row_data[row] = [0, default_note]  # Reset to default
            self.row_total_steps[row] = 0

    def on_press_x(self):
        """Move cursor forwards (right) with looping, skipping column 8."""
        # Valid columns: 0-7 (count), 9-15 (note), skip 8 (separator)
        super().on_press_x()
        if self.cursor_x == 8:
            self.cursor_x = 9

    def on_hold_x(self):
        """Move cursor backwards (left) with looping, skipping column 8."""
        # Valid columns: 0-7 (count), 9-15 (note), skip 8 (separator)
        if self.cursor_x == 8:
            self.cursor_x = 7

    def on_long_press_b(self):
        """Clear the whole screen (all row data)."""
        self.clear()

    def clear(self):
        """Clear all row data."""
        # Default notes: row 0 (top) = 32, row 6 (bottom) = 38
        self.row_data = [[0, 32 + row] for row in range(self.rows)]
        self.row_total_steps = [0] * self.rows

    def _get_note_for_row(self, row):
        """Get MIDI note number for a row."""
        if 0 <= row < self.rows:
            return self.row_data[row][1]
        # Fallback: default note based on row (32 + row)
        return 32 + row if 0 <= row < 7 else 60

    def update(self, now):
        """Update sequencer - check for step triggers based on total steps."""
        super().update(now)

        if not self.is_playing or not hasattr(self, "clock") or not self.clock.is_playing:
            return

        # Check if we should trigger notes for current step
        current_step = self.clock.get_current_step(now)

        if current_step != self.last_step:
            # New step - increment total steps and check if we should play
            for row in range(self.rows):
                count_bits = self.row_data[row][0]

                # Skip if count is 0 (no hits)
                if count_bits == 0:
                    continue

                # Increment total steps for this row
                self.row_total_steps[row] += 1

                # Play when total_steps % count == 0
                if self.row_total_steps[row] % count_bits == 0:
                    note = self._get_note_for_row(row)
                    if hasattr(self, "midi") and self.midi:
                        self.midi.set_channel(self.channel)
                        self.midi.play_note(note, velocity=100, duration_ms=100)

            self.last_step = current_step

    def render(self, now):
        """Render the Euclidean sequencer."""
        self.display.clear()
        r, g, b = self.color

        # Get current playing step
        current_step = -1
        if hasattr(self, "clock") and self.clock and self.clock.is_playing:
            current_step = self.clock.get_current_step(now)

        # Draw each row
        for row in range(self.rows):
            # Draw count region (first 8 pixels)
            count_bits = self.row_data[row][0]
            for bit in range(8):
                x = bit
                if count_bits & (1 << (7 - bit)):
                    # Bit is set
                    self.display.set_pixel(x, row, PIXEL_SOLID, r, g, b)

            # Draw note region (columns 9-15, 7 pixels)
            note_bits = self.row_data[row][1]
            for bit in range(7):
                x = 9 + bit
                if note_bits & (1 << (6 - bit)):
                    # Bit is set
                    self.display.set_pixel(x, row, PIXEL_SOLID, r, g, b)

        # Draw faint vertical separator line between duration and note segments
        for row in range(self.rows):
            self.display.set_pixel(8, row, PIXEL_SOLID, 20, 30, 0)

        self.render_cursor(now)
