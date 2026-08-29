import time

MIN_BPM = 1
DEFAULT_BPM = 70  # The optimum pulse; the rhythm of your heart (youtu.be/mTGI15msfrE?t=76)
MAX_BPM = 240

# Keep the time anchor comfortably inside the ticks_ms wrap-safe comparison window.
_REANCHOR_INTERVAL_MS = 60 * 60 * 1000


class SequencerClock:
    """Monotonic BPM clock whose musical phase survives pauses and tempo changes."""

    def __init__(self, bpm=DEFAULT_BPM, steps_per_beat=4):
        if steps_per_beat <= 0:
            raise ValueError

        self.bpm = self._clamp_bpm(bpm)
        self.steps_per_beat = steps_per_beat
        self.steps_per_bar = steps_per_beat * 4
        self.start_time = None
        self.is_playing = False
        self.current_step = 0
        self.last_step_time = None

        # Position is expressed in steps at start_time. Re-anchoring this pair
        # preserves fractional-step phase without accumulating interval drift.
        self._position_steps = 0.0
        self._last_triggered_step_count = None

    @staticmethod
    def _clamp_bpm(bpm):
        return max(MIN_BPM, min(MAX_BPM, bpm))

    def _position_at(self, now):
        if not self.is_playing or self.start_time is None:
            return self._position_steps
        elapsed_ms = time.ticks_diff(now, self.start_time)
        return self._position_steps + elapsed_ms / self.get_step_duration_ms()

    def _reanchor_if_needed(self, now, position):
        if time.ticks_diff(now, self.start_time) >= _REANCHOR_INTERVAL_MS:
            self._position_steps = position
            self.start_time = now

    def set_bpm(self, bpm, now=None):
        """Set BPM without moving the playhead or losing its fractional phase."""
        new_bpm = self._clamp_bpm(bpm)
        if new_bpm == self.bpm:
            return

        if self.is_playing:
            if now is None:
                now = time.ticks_ms()
            self._position_steps = self._position_at(now)
            self.start_time = now

        self.bpm = new_bpm

    def get_step_duration_ms(self):
        """Get the duration of one step in milliseconds."""
        return 60000.0 / (self.bpm * self.steps_per_beat)

    def start(self, now=None):
        """Start from step zero."""
        if now is None:
            now = time.ticks_ms()
        self.start_time = now
        self.last_step_time = now
        self.is_playing = True
        self.current_step = 0
        self._position_steps = 0.0
        self._last_triggered_step_count = None

    def stop(self):
        """Stop and discard the current timeline."""
        self.is_playing = False
        self.start_time = None
        self.last_step_time = None
        self.current_step = 0
        self._position_steps = 0.0
        self._last_triggered_step_count = None

    def pause(self, now=None):
        """Pause while preserving the exact fractional-step position."""
        if not self.is_playing:
            return
        if now is None:
            now = time.ticks_ms()
        self._position_steps = self._position_at(now)
        self.current_step = int(self._position_steps) % self.steps_per_bar
        self.start_time = now
        self.is_playing = False

    def resume(self, now=None):
        """Resume from the phase captured by pause()."""
        if self.is_playing:
            return
        if now is None:
            now = time.ticks_ms()
        if self.start_time is None:
            self.start(now)
            return
        self.start_time = now
        self.last_step_time = now
        self.is_playing = True

    def get_step_count(self, now=None):
        """Get the zero-based, non-wrapping step count for this timeline."""
        if now is None:
            now = time.ticks_ms()
        position = self._position_at(now)
        if self.is_playing:
            self._reanchor_if_needed(now, position)
        step_count = max(0, int(position))
        self.current_step = step_count % self.steps_per_bar
        return step_count

    def get_current_step(self, now=None):
        """Get the current step number within the bar."""
        self.get_step_count(now)
        return self.current_step

    def is_step_triggered(self, step, now=None):
        """Return true once when the requested step is newly reached."""
        step %= self.steps_per_bar
        step_count = self.get_step_count(now)
        if step_count % self.steps_per_bar != step:
            return False
        if step_count == self._last_triggered_step_count:
            return False
        self._last_triggered_step_count = step_count
        self.last_step_time = time.ticks_ms() if now is None else now
        return True

    def get_step_time(self, step):
        """Get a step's offset in milliseconds from the start of a bar."""
        return step * self.get_step_duration_ms()
