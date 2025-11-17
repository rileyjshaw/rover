import time
import math


class Instrument:
    """Base class for MIDI sequencer instruments with default implementations."""

    def __init__(self, display, midi):
        """
        Initialize instrument with display and MIDI controller.

        Args:
            display: UnicornDisplay instance
            midi: MidiController instance
        """
        self.display = display
        self.midi = midi
        self.cursor_x = 0
        self.cursor_y = 0
        self.is_loaded = False
        self.is_playing = False
        self.cursor_pulse_phase = 0.0
        self.cursor_pulse_speed = 0.005  # radians per ms

    def get_cursor_position(self):
        """Get current cursor position as (x, y)."""
        return (self.cursor_x, self.cursor_y)

    def set_cursor_position(self, x, y):
        """Set cursor position, clamped to display bounds."""
        self.cursor_x = max(0, min(self.display.width - 1, x))
        self.cursor_y = max(0, min(self.display.height - 1, y))

    def _on_load(self):
        """Internal method that always runs when toy is loaded. Manages state, then calls on_load()."""
        self.is_loaded = True
        self.cursor_x = 0
        self.cursor_y = 0
        # Register default X/Y cursor movement handlers
        self._register_default_cursor_handlers()
        self.on_load()

    def _register_default_cursor_handlers(self):
        """Register default cursor movement handlers for X and Y buttons."""
        self.display.on_press("X", self.on_press_x)
        self.display.on_press("Y", self.on_press_y)
        self.display.on_hold("X", self.on_hold_x)
        self.display.on_hold("Y", self.on_hold_y)

    def on_load(self):
        """Called when toy is loaded. Override to initialize state."""
        pass

    def _on_unload(self):
        """Internal method that always runs when toy is unloaded. Manages state, then calls on_unload()."""
        self.display.off_press("X", self.on_press_x)
        self.display.off_press("Y", self.on_press_y)
        self.display.off_hold("X", self.on_hold_x)
        self.display.off_hold("Y", self.on_hold_y)
        self.is_loaded = False
        self.on_unload()

    def on_unload(self):
        """Called when toy is unloaded. Override to clean up."""
        pass

    def _on_play(self):
        """Internal method that always runs when playback starts. Manages state, then calls on_play()."""
        self.is_playing = True
        self.on_play()

    def on_play(self):
        """Called when playback starts. Override to handle play start."""
        pass

    def _on_stop(self):
        """Internal method that always runs when playback stops. Manages state, then calls on_stop()."""
        self.is_playing = False
        self.on_stop()

    def on_stop(self):
        """Called when playback stops. Override to handle stop."""
        pass

    def on_press_x(self):
        """Called when X button is pressed. Default moves cursor right with looping."""
        self.cursor_x = (self.cursor_x + 1) % self.display.width

    def on_press_y(self):
        """Called when Y button is pressed. Default moves cursor down with looping."""
        self.cursor_y = (self.cursor_y + 1) % self.display.height

    def on_hold_x(self):
        """Called when X button is held. Default decreases cursor_x with looping."""
        self.cursor_x = (self.cursor_x - 1) % self.display.width

    def on_hold_y(self):
        """Called when Y button is held. Default decreases cursor_y with looping."""
        self.cursor_y = (self.cursor_y - 1) % self.display.height

    def _update_cursor_pulse(self, now):
        """Update cursor pulse animation."""
        self.cursor_pulse_phase += self.cursor_pulse_speed * 16  # Assume ~60fps
        if self.cursor_pulse_phase >= 2 * math.pi:
            self.cursor_pulse_phase -= 2 * math.pi

    def get_cursor_brightness(self):
        """Get pulsing cursor brightness."""
        return 0.02 + 0.24 * (1.0 + math.sin(self.cursor_pulse_phase))

    def render_cursor(self, now):
        """
        Render the cursor, adopting the color of the pixel beneath it and brightening it.
        Subclasses can override this for custom cursor rendering.

        Args:
            now: Current time in milliseconds (from time.ticks_ms())
        """
        from lib.unicorn_display import PIXEL_SOLID

        cursor_brightness = self.get_cursor_brightness()
        # Default to white cursor if no pixel found
        cursor_r = cursor_g = cursor_b = min(255, int(255 * cursor_brightness))

        pixel = self.display.get_pixel(self.cursor_x, self.cursor_y)
        if pixel is not None:
            # Adopt the pixel color and brighten it
            pixel_r, pixel_g, pixel_b = pixel[1], pixel[2], pixel[3]
            cursor_r = min(255, int(pixel_r + (255 - pixel_r) * cursor_brightness))
            cursor_g = min(255, int(pixel_g + (255 - pixel_g) * cursor_brightness))
            cursor_b = min(255, int(pixel_b + (255 - pixel_b) * cursor_brightness))

        # Ensure cursor position is within bounds
        if 0 <= self.cursor_x < self.display.width and 0 <= self.cursor_y < self.display.height:
            self.display.set_pixel(
                self.cursor_x, self.cursor_y, PIXEL_SOLID, cursor_r, cursor_g, cursor_b
            )


    def update(self, now):
        """
        Update method called every frame. Override for sequencer logic.

        Args:
            now: Current time in milliseconds (from time.ticks_ms())
        """
        self._update_cursor_pulse(now)

    def render(self, now):
        """
        Render method called every frame. Override to draw toy-specific visuals.
        Base implementation handles cursor pulsing.

        Args:
            now: Current time in milliseconds (from time.ticks_ms())
        """
        # Base class doesn't render anything by default
        # Subclasses should override this
        pass

    def clear(self):
        """Clear the toy's pattern. Override for custom clear behavior."""
        pass
