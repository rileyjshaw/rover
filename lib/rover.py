import time

from lib.instrument import Instrument
from lib.sequencer import SequencerClock


class Rover:
    """Main controller for managing MIDI sequencer instruments."""

    def __init__(self, display, midi, bpm=80):
        """
        Initialize Rover with display, MIDI controller, and BPM.

        Args:
            display: UnicornDisplay instance
            midi: MidiController instance
            bpm: Initial BPM
        """
        self.display = display
        self.midi = midi
        self.clock = SequencerClock(bpm=bpm)
        self.instruments = []
        self.current_instrument_index = 0
        self.is_playing = False

        # Menu state
        self.menu_active = False
        self.menu_type = None  # 'global_settings', 'instrument_settings', 'clear', 'play_stop', 'available_ay', 'available_bx'
        self._menu_auto_close_time = None

        # Register global button handlers
        self._register_global_handlers()

    def add_instrument(self, instrument):
        """Add an instrument to the collection."""
        if isinstance(instrument, Instrument):
            self.instruments.append(instrument)

    def load(self, instrument_index=None):
        """
        Load an instrument by index. If None, loads current_instrument_index.

        Args:
            instrument_index: Index of instrument to load, or None for current
        """
        if instrument_index is not None:
            self.current_instrument_index = (
                instrument_index % len(self.instruments) if self.instruments else 0
            )

        if not self.instruments:
            return

        # Unload current instrument if any
        if 0 <= self.current_instrument_index < len(self.instruments):
            current = self.instruments[self.current_instrument_index]
            if current.is_loaded:
                current._on_unload()

        # Load new instrument
        self.current_instrument_index = self.current_instrument_index % len(self.instruments)
        instrument = self.instruments[self.current_instrument_index]
        # Give instrument access to clock and midi
        instrument.clock = self.clock
        instrument.midi = self.midi
        instrument._on_load()

    def get_current_instrument(self):
        """Get the currently loaded instrument."""
        if not self.instruments or not (0 <= self.current_instrument_index < len(self.instruments)):
            return None
        return self.instruments[self.current_instrument_index]

    def toggle_play(self):
        """Toggle play/stop state."""
        if self.is_playing:
            self.stop()
        else:
            self.play()

    def play(self, now=None):
        """Start playback."""
        if now is None:
            now = time.ticks_ms()
        self.is_playing = True
        self.clock.start(now)
        for instrument in self.instruments:
            if instrument.is_loaded:
                instrument.is_playing = True
                instrument._on_play()

    def stop(self):
        """Stop playback."""
        self.is_playing = False
        self.clock.stop()
        for instrument in self.instruments:
            if instrument.is_loaded:
                instrument.is_playing = False
                instrument._on_stop()

    def pause(self):
        """Pause playback (maintains position)."""
        if self.is_playing:
            self.is_playing = False
            self.clock.pause()
            for instrument in self.instruments:
                if instrument.is_loaded:
                    instrument.is_playing = False
                    instrument.on_stop()

    def resume(self, now=None):
        """Resume playback."""
        # Resume even if we think we're playing (handles pause/resume)
        self.is_playing = True
        self.clock.resume(now)
        for instrument in self.instruments:
            if instrument.is_loaded:
                instrument.is_playing = True
                instrument.on_play()

    def next_instrument(self):
        """Switch to next instrument."""
        if len(self.instruments) <= 1:
            return
        # Remember if we were playing
        was_playing = self.is_playing
        # Pause current instrument
        if self.is_playing:
            self.pause()
        # Load next instrument
        self.load((self.current_instrument_index + 1) % len(self.instruments))
        # Resume if we were playing
        if was_playing:
            self.resume()

    def clear_current_instrument(self):
        """Clear the current instrument's pattern."""
        instrument = self.get_current_instrument()
        if instrument:
            instrument.clear()

    def _register_global_handlers(self):
        """Register global button event handlers."""
        # Combo handlers
        self.display.on_press(("A", "B"), self.toggle_play_and_show_menu)
        self.display.on_long_press(("A", "B"), self.open_global_settings)
        self.display.on_long_press(("X", "Y"), self.switch_to_next_instrument)
        self.display.on_long_press(("A", "X"), self.open_instrument_settings)
        self.display.on_long_press(("B", "X"), self.clear_instrument_and_show_menu)
        self.display.on_long_press(("A", "Y"), self.open_available_menu)

        # Single button handlers for menu navigation
        self.display.on_press("B", self.exit_menu)
        self.display.on_press("X", self.increase_tempo)
        self.display.on_hold("X", self.increase_tempo)
        self.display.on_press("Y", self.decrease_tempo)
        self.display.on_hold("Y", self.decrease_tempo)

    def toggle_play_and_show_menu(self):
        """Toggle play/stop and show play_stop menu."""
        now = time.ticks_ms()
        self.toggle_play()
        self.menu_active = True
        self.menu_type = "play_stop"
        status = "PLAY" if self.is_playing else "STOP"
        self.display.set_message(status)
        # Auto-close play_stop menu after a short delay
        self._menu_auto_close_time = now + 1000  # Close after 1 second

    def open_global_settings(self):
        """Open global settings menu (BPM, etc.)."""
        self.menu_active = True
        self.menu_type = "global_settings"
        # Show current BPM number
        self.display.set_message(str(int(self.clock.bpm)))

    def switch_to_next_instrument(self):
        """Switch to the next instrument."""
        self.next_instrument()

    def open_instrument_settings(self):
        """Open instrument settings menu."""
        self.menu_active = True
        self.menu_type = "instrument_settings"
        self.display.set_message("SET")

    def clear_instrument_and_show_menu(self):
        """Clear current instrument and show clear menu."""
        self.clear_current_instrument()
        self.menu_active = True
        self.menu_type = "clear"
        self.display.set_message("CLR")

    def open_available_menu(self):
        """Open available menu."""
        self.menu_active = True
        self.menu_type = "available_ay"
        self.display.set_message("HI")

    def exit_menu(self):
        """Exit menu if active."""
        if self.menu_active:
            self.menu_active = False
            self.menu_type = None

    def increase_tempo(self):
        """Increase tempo if in global_settings menu."""
        if self.menu_active and self.menu_type == "global_settings":
            new_bpm = min(240, int(self.clock.bpm) + 1)
            self.clock.set_bpm(new_bpm)
            self.display.set_message(str(int(self.clock.bpm)))

    def decrease_tempo(self):
        """Decrease tempo if in global_settings menu."""
        if self.menu_active and self.menu_type == "global_settings":
            new_bpm = max(1, int(self.clock.bpm) - 1)
            self.clock.set_bpm(new_bpm)
            self.display.set_message(str(int(self.clock.bpm)))

    def run(self):
        """Main run loop."""
        while True:
            now = time.ticks_ms()

            # Update MIDI controller
            self.midi.update()

            # Update display (handles blinking pixels)
            self.display.update(now)

            # Check if menu should auto-close
            if self.menu_active and self.menu_type == "play_stop" and self._menu_auto_close_time:
                if time.ticks_diff(now, self._menu_auto_close_time) >= 0:
                    self.menu_active = False
                    self.menu_type = None
                    self._menu_auto_close_time = None

            # Always update sequencer clock if playing (even when menu is active)
            if self.is_playing:
                self.clock.get_current_step(now)

            # Always update current instrument (so it continues playing in background)
            instrument = self.get_current_instrument()
            if instrument:
                # Ensure instrument has clock reference
                if not hasattr(instrument, "clock"):
                    instrument.clock = self.clock
                instrument.update(now)

                # Only render instrument if menu is not active
                if not self.menu_active:
                    instrument.render(now)

            # Update button event system (triggers callbacks)
            self.display.update_button_events(now)

            # Small delay to prevent tight loop
            time.sleep_ms(16)  # ~60fps
