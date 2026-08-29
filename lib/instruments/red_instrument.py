from lib.colors import COLOR_RED
from lib.instrument import Instrument
from lib.unicorn_display import PIXEL_SOLID

GRID_WIDTH = 16
GRID_HEIGHT = 7
STEP_OFF = 0
STEP_ON = 1
STEP_END = 2
DIM_BRIGHTNESS = 0.6

# Default drum note mapping (C lydian)
DRUM_NOTES = [
    47,  # Mid tom
    45,  # Low tom
    43,  # High tom
    42,  # Hi-Hat Closed
    40,  # Electric snare
    38,  # Acoustic snare
    36,  # Kick
]


class RedInstrument(Instrument):
    """Step sequencer with 7 rows (drum sounds) and 16 columns (16th notes)."""

    color = COLOR_RED

    def __init__(self, display, midi, channel=0):
        """
        Initialize Red Instrument step sequencer.

        Args:
            display: UnicornDisplay instance
            midi: MidiController instance
            channel: MIDI channel (0-15, default: 0)
        """
        super().__init__(display, midi)
        self.drum_notes = DRUM_NOTES.copy()
        self.channel = channel & 0x0F
        # Pattern states: 0 = off, 1 = on, 2 = end marker
        self.pattern = [[STEP_OFF] * GRID_WIDTH for _ in range(GRID_HEIGHT)]
        self.row_positions = [0] * GRID_HEIGHT
        self.last_step_count = None

    def on_load(self):
        """Initialize when toy is loaded."""
        self.cursor_x = 0
        self.cursor_y = 0
        self.last_step_count = None
        self.row_positions = [0] * GRID_HEIGHT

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
        """Reset row playheads when playback starts."""
        self.row_positions = [0] * GRID_HEIGHT
        self.last_step_count = None

    def on_press_a(self):
        """Cycle step at cursor position: off -> on -> end -> off."""
        if 0 <= self.cursor_y < len(self.pattern) and 0 <= self.cursor_x < len(self.pattern[0]):
            current = self.pattern[self.cursor_y][self.cursor_x]
            # Cycle: 0 (off) -> 1 (on) -> 2 (end) -> 0 (off)
            self.pattern[self.cursor_y][self.cursor_x] = (current + 1) % 3

    def on_press_b(self):
        """Clear the current row."""
        if 0 <= self.cursor_y < len(self.pattern):
            self.pattern[self.cursor_y] = [STEP_OFF] * GRID_WIDTH

    def on_long_press_a(self):
        """Turn off the note below cursor (set to 0)."""
        if 0 <= self.cursor_y < len(self.pattern) and 0 <= self.cursor_x < len(self.pattern[0]):
            self.pattern[self.cursor_y][self.cursor_x] = STEP_OFF

    def on_long_press_b(self):
        """Clear the whole screen (all patterns)."""
        self.clear()

    def clear(self):
        """Clear all steps in the pattern."""
        self.pattern = [[STEP_OFF] * GRID_WIDTH for _ in range(GRID_HEIGHT)]
        self.last_step_count = None
        self.row_positions = [0] * GRID_HEIGHT

    def _play_row_note(self, row, position):
        if row < len(self.drum_notes) and self.pattern[row][position] == STEP_ON and self.midi:
            self.midi.set_channel(self.channel)
            self.midi.play_note(self.drum_notes[row], velocity=100, duration_ms=100)

    def _advance_rows(self, step_count):
        for row in range(GRID_HEIGHT):
            position = self.row_positions[row]
            for _ in range(step_count):
                position = (position + 1) % GRID_WIDTH
                if self.pattern[row][position] == STEP_END:
                    position = 0
            self.row_positions[row] = position
            self._play_row_note(row, position)

    def update(self, now):
        """Advance independent row playheads on clock step transitions."""
        super().update(now)

        if not self.is_playing or not hasattr(self, "clock") or not self.clock.is_playing:
            return

        current_step_count = self.clock.get_step_count(now)
        if self.last_step_count is None:
            for row in range(GRID_HEIGHT):
                self._play_row_note(row, self.row_positions[row])
            self.last_step_count = current_step_count
            return

        elapsed_steps = current_step_count - self.last_step_count
        if elapsed_steps <= 0:
            return
        self._advance_rows(elapsed_steps)
        self.last_step_count = current_step_count

    def render(self, now):
        """Render the step sequencer pattern with independent row playheads."""
        self.display.clear()
        r, g, b = self.color

        # Calculate blink phase for end markers (blink every ~500ms)
        blink_phase = (now // 250) % 2  # 0 or 1

        # Draw pattern
        for row in range(GRID_HEIGHT):
            row_pos = self.row_positions[row]

            for col in range(GRID_WIDTH):
                state = self.pattern[row][col]
                visible = state == STEP_ON or (state == STEP_END and blink_phase)
                if not visible:
                    continue
                brightness = 1.0 if col == row_pos else DIM_BRIGHTNESS
                self.display.set_pixel(
                    col,
                    row,
                    PIXEL_SOLID,
                    int(r * brightness),
                    int(g * brightness),
                    int(b * brightness),
                )

        self.render_cursor(now)
