from random import getrandbits

from lib.colors import COLOR_BLUE
from lib.instrument import Instrument
from lib.scales import DEFAULT_KEY_INDEX, DEFAULT_SCALE_TYPE_INDEX, build_scale_notes
from lib.unicorn_display import PIXEL_SOLID

GRID_WIDTH = 16
GRID_HEIGHT = 7
RANDOM_BITS = GRID_HEIGHT - 1

# A hit occurs when all masked random bits are zero. From top to bottom these
# masks produce 1/64, 1/32, 1/16, 1/8, 1/4, 1/2, and 1 probabilities without
# performing exponentiation or division in the playback loop.
PLAY_MASKS = (0b111111, 0b011111, 0b001111, 0b000111, 0b000011, 0b000001, 0)


class BlueInstrument(Instrument):
    """Probabilistic chord sequencer whose columns ascend through the current scale."""

    color = COLOR_BLUE

    def __init__(self, display, midi, channel=0, randbits=getrandbits):
        super().__init__(display, midi)
        self.channel = channel & 0x0F
        self.points = [None] * GRID_WIDTH
        self.last_step_count = None
        self._randbits = randbits
        self.scale_provider = None
        self._scale_signature = None
        self.notes = []
        self._refresh_notes()

    def _refresh_notes(self):
        provider = getattr(self, "scale_provider", None)
        if provider is None:
            signature = (DEFAULT_KEY_INDEX, DEFAULT_SCALE_TYPE_INDEX)
        else:
            signature = (provider.scale_key_index, provider.scale_type_index)

        if signature == self._scale_signature:
            return
        if provider is None:
            self.notes = build_scale_notes(signature[0], signature[1], GRID_WIDTH)
        else:
            self.notes = provider.get_scale_notes(GRID_WIDTH)
        self._scale_signature = signature

    def on_load(self):
        """Register point editing controls."""
        self.cursor_x = 0
        self.cursor_y = 0
        self.display.on_press("A", self.on_press_a)
        self.display.on_press("B", self.on_press_b)
        self.display.on_long_press("B", self.on_long_press_b)

    def on_unload(self):
        """Unregister point editing controls."""
        self.display.off_press("A", self.on_press_a)
        self.display.off_press("B", self.on_press_b)
        self.display.off_long_press("B", self.on_long_press_b)

    def on_play(self):
        """Start the probability sequence from the current clock step."""
        self.last_step_count = None

    def on_press_a(self):
        """Place a point, replacing any point already in the cursor's column."""
        if 0 <= self.cursor_x < GRID_WIDTH and 0 <= self.cursor_y < GRID_HEIGHT:
            self.points[self.cursor_x] = self.cursor_y

    def on_press_b(self):
        """Clear the cursor's column."""
        if 0 <= self.cursor_x < GRID_WIDTH:
            self.points[self.cursor_x] = None

    def on_long_press_b(self):
        """Clear all columns."""
        self.clear()

    def clear(self):
        """Remove every probability point."""
        self.points = [None] * GRID_WIDTH

    def _play_step(self):
        if not self.midi:
            return

        channel_selected = False
        for column, point_y in enumerate(self.points):
            if point_y is None:
                continue

            # Every populated column gets its own fresh random value, including
            # the deterministic bottom row (whose zero mask always succeeds).
            if (self._randbits(RANDOM_BITS) & PLAY_MASKS[point_y]) != 0:
                continue

            if not channel_selected:
                self.midi.set_channel(self.channel)
                channel_selected = True
            self.midi.play_note(self.notes[column], velocity=100, duration_ms=100)

    def update(self, now):
        """Run a fresh independent probability trial on every elapsed clock step."""
        super().update(now)

        if not self.is_playing or not hasattr(self, "clock") or not self.clock.is_playing:
            return

        self._refresh_notes()
        current_step_count = self.clock.get_step_count(now)
        elapsed_steps = (
            1 if self.last_step_count is None else current_step_count - self.last_step_count
        )
        if elapsed_steps <= 0:
            return

        for _ in range(elapsed_steps):
            self._play_step()
        self.last_step_count = current_step_count

    def render(self, now):
        """Render one blue point per populated column."""
        self.display.clear()
        red, green, blue = self.color
        for column, point_y in enumerate(self.points):
            if point_y is not None:
                self.display.set_pixel(column, point_y, PIXEL_SOLID, red, green, blue)
        self.render_cursor(now)
