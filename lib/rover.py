import time

from lib.colors import COLOR_BLUE, COLOR_GREEN, COLOR_ORANGE, COLOR_RED
from lib.instrument import Instrument
from lib.midi_tools import NOTE_END_HOLD, NOTE_END_MODES, NOTE_END_OFF
from lib.scales import (
    DEFAULT_KEY_INDEX,
    DEFAULT_SCALE_TYPE_INDEX,
    NOTES,
    SCALE_TYPES,
    build_scale_notes,
)
from lib.sequencer import DEFAULT_BPM, MAX_BPM, MIN_BPM, SequencerClock

MENU_AUTO_CLOSE_MS = 1000
RENDER_INTERVAL_MS = 16
LOOP_SLEEP_MS = 1


class Rover:
    """Main controller for managing MIDI sequencer instruments."""

    def __init__(self, display, midi, bpm=DEFAULT_BPM):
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
        self.menu_type = None
        self._menu_auto_close_time = None

        # Global settings: scale
        self.scale_key_index = DEFAULT_KEY_INDEX
        self.scale_type_index = DEFAULT_SCALE_TYPE_INDEX

        # Global settings: note endings
        midi_note_end_mode = getattr(self.midi, "note_end_mode", NOTE_END_OFF)
        self.note_end_mode = (
            midi_note_end_mode if midi_note_end_mode in NOTE_END_MODES else NOTE_END_OFF
        )

        # Global settings pages
        self.settings_pages = ["tempo", "scale", "note_end"]
        self.current_settings_page_index = 0

        self._registered_menu_type = None
        self._last_render_time = None

        # Register global button handlers
        self._register_global_handlers()

    def add_instrument(self, instrument):
        """Add an instrument to the collection."""
        if isinstance(instrument, Instrument):
            # Registration order is the track order and therefore the MIDI channel.
            # MIDI channel numbers on the wire are zero-based and limited to 16.
            instrument.channel = len(self.instruments) & 0x0F
            instrument.clock = self.clock
            instrument.midi = self.midi
            if hasattr(instrument, "scale_provider"):
                instrument.scale_provider = self
            self.instruments.append(instrument)
            if self.is_playing:
                instrument._on_play()

    def get_scale_notes(self, count):
        """Return ascending MIDI notes in the current global scale."""
        return build_scale_notes(self.scale_key_index, self.scale_type_index, count)

    def load(self, instrument_index=None):
        """
        Load an instrument by index. If None, loads current_instrument_index.

        Args:
            instrument_index: Index of instrument to load, or None for current
        """
        if not self.instruments:
            return

        target_index = self.current_instrument_index
        if instrument_index is not None:
            target_index = instrument_index % len(self.instruments)

        current = self.get_current_instrument()
        if current and current.is_loaded:
            current._on_unload()

        self.current_instrument_index = target_index % len(self.instruments)
        instrument = self.instruments[self.current_instrument_index]
        instrument._on_load()
        self.display.start_ripple(getattr(instrument, "color", (255, 255, 255)))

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
            instrument._on_play()

    def stop(self):
        """Stop playback."""
        self.is_playing = False
        self.clock.stop()
        for instrument in self.instruments:
            instrument._on_stop()
        self._release_all_notes()

    def pause(self, now=None):
        """Pause playback (maintains position)."""
        if self.is_playing:
            self.is_playing = False
            self.clock.pause(now)
            for instrument in self.instruments:
                instrument.is_playing = False
            self._release_all_notes()

    def resume(self, now=None):
        """Resume playback."""
        if self.is_playing:
            return
        if self.clock.start_time is None:
            self.play(now)
            return
        self.is_playing = True
        self.clock.resume(now)
        for instrument in self.instruments:
            instrument.is_playing = True

    def next_instrument(self):
        """Switch to next instrument."""
        if len(self.instruments) <= 1:
            return
        self.load((self.current_instrument_index + 1) % len(self.instruments))

    def clear_current_instrument(self):
        """Clear the current instrument's pattern."""
        instrument = self.get_current_instrument()
        if instrument:
            instrument.clear()

    def _register_global_handlers(self):
        """Register global button event handlers."""
        # Combo handlers (these work regardless of menu state)
        self.display.on_press(("A", "B"), self.toggle_play_and_show_menu)
        self.display.on_long_press(("A", "B"), self.open_global_settings)
        self.display.on_long_press(("X", "Y"), self.switch_to_next_instrument)
        self.display.on_long_press(("A", "X"), self.open_instrument_settings)
        self.display.on_long_press(("B", "X"), self.clear_instrument_and_show_menu)
        self.display.on_long_press(("A", "Y"), self.open_available_menu)

        # Note: Single button handlers are registered/unregistered when menus open/close

    def toggle_play_and_show_menu(self):
        """Toggle play/stop and show play_stop menu."""
        now = time.ticks_ms()
        self.toggle_play()
        self._open_menu("play_stop")
        status = "PLAY" if self.is_playing else "STOP"
        self.display.set_message(status)
        self._menu_auto_close_time = time.ticks_add(now, MENU_AUTO_CLOSE_MS)

    def open_global_settings(self):
        """Open global settings menu (BPM, scale, etc.)."""
        self._open_menu("global_settings")
        self.current_settings_page_index = 0
        self._render_current_settings_page()

    def switch_to_next_instrument(self):
        """Switch to the next instrument."""
        self.next_instrument()
        if self.menu_active:
            self.exit_menu()

    def open_instrument_settings(self):
        """Open instrument settings menu."""
        self._open_menu("instrument_settings")
        self.display.set_message("SET")

    def clear_instrument_and_show_menu(self):
        """Clear current instrument and show clear menu."""
        self.clear_current_instrument()
        self._open_menu("clear")
        self.display.set_message("CLR")

    def open_available_menu(self):
        """Open available menu."""
        self._open_menu("available_ay")
        self.display.set_message("HI")

    def _open_menu(self, menu_type):
        """Open a menu with a fresh, exactly-once input override layer."""
        self._unregister_menu_listeners()
        self.menu_active = True
        self.menu_type = menu_type
        self._menu_auto_close_time = None
        self._register_menu_listeners()

    def exit_menu(self):
        """Exit menu if active."""
        self._unregister_menu_listeners()
        self.menu_active = False
        self.menu_type = None
        self._menu_auto_close_time = None

    def cycle_settings_page(self):
        """Cycle through settings pages with A button."""
        if self.menu_active and self.menu_type == "global_settings":
            self.current_settings_page_index = (self.current_settings_page_index + 1) % len(
                self.settings_pages
            )
            self._render_current_settings_page()

    def settings_x_action(self):
        """Handle X button action for current settings page."""
        if not (self.menu_active and self.menu_type == "global_settings"):
            return

        page = self.settings_pages[self.current_settings_page_index]
        if page == "tempo":
            # Increase tempo
            new_bpm = min(MAX_BPM, int(self.clock.bpm) + 1)
            self.clock.set_bpm(new_bpm)
            self._render_current_settings_page()
        elif page == "scale":
            # Cycle through notes
            self.scale_key_index = (self.scale_key_index + 1) % len(NOTES)
            self._render_current_settings_page()
        elif page == "note_end":
            self._change_note_end_mode(1)

    def settings_y_action(self):
        """Handle Y button action for current settings page."""
        if not (self.menu_active and self.menu_type == "global_settings"):
            return

        page = self.settings_pages[self.current_settings_page_index]
        if page == "tempo":
            # Decrease tempo
            new_bpm = max(MIN_BPM, int(self.clock.bpm) - 1)
            self.clock.set_bpm(new_bpm)
            self._render_current_settings_page()
        elif page == "scale":
            # Cycle through scale types
            self.scale_type_index = (self.scale_type_index + 1) % len(SCALE_TYPES)
            self._render_current_settings_page()
        elif page == "note_end":
            self._change_note_end_mode(-1)

    def _change_note_end_mode(self, offset):
        mode_index = NOTE_END_MODES.index(self.note_end_mode)
        self.note_end_mode = NOTE_END_MODES[(mode_index + offset) % len(NOTE_END_MODES)]
        if hasattr(self.midi, "set_note_end_mode"):
            self.midi.set_note_end_mode(self.note_end_mode)
        self._render_current_settings_page()

    def _release_all_notes(self):
        if hasattr(self.midi, "release_all_notes"):
            self.midi.release_all_notes()

    def _render_current_settings_page(self):
        """Render the current settings page with appropriate colors."""
        if not (self.menu_active and self.menu_type == "global_settings"):
            return

        page = self.settings_pages[self.current_settings_page_index]

        if page == "tempo":
            # Show tempo in blue
            text = str(int(self.clock.bpm))
            self.display.set_message(text, colors=COLOR_BLUE)
        elif page == "scale":
            scale_type = SCALE_TYPES[self.scale_type_index]

            # Special scales (DRUM, CHRO) don't show the key, just the scale name in green
            if scale_type in ["DRUM", "CHRO"]:
                text = scale_type
                self.display.set_message(text, colors=COLOR_GREEN)
            else:
                # Regular scales: key (red) + scale type (orange)
                key = NOTES[self.scale_key_index]
                text = key + scale_type

                # Create color list: red for key characters, orange for scale type characters
                colors = [COLOR_RED if i < len(key) else COLOR_ORANGE for i in range(len(text))]
                self.display.set_message(text, colors=colors)
        elif page == "note_end":
            color = COLOR_GREEN if self.note_end_mode == NOTE_END_HOLD else COLOR_RED
            self.display.set_message(self.note_end_mode, colors=color)

    def _register_menu_listeners(self):
        """Override instrument button handlers while a menu is visible."""
        self._registered_menu_type = self.menu_type
        if self.menu_type == "global_settings":
            self.display.on_press("A", self.cycle_settings_page)
            self.display.on_press("B", self.exit_menu)
            self.display.on_press("X", self.settings_x_action)
            self.display.on_hold("X", self.settings_x_action)
            self.display.on_press("Y", self.settings_y_action)
            self.display.on_hold("Y", self.settings_y_action)
        else:
            for button in ("A", "X", "Y"):
                self.display.on_press(button, self._ignore_menu_input)
            self.display.on_press("B", self.exit_menu)
            self.display.on_hold("X", self._ignore_menu_input)
            self.display.on_hold("Y", self._ignore_menu_input)

        for button in ("A", "B", "X", "Y"):
            self.display.on_long_press(button, self._ignore_menu_input)

    def _ignore_menu_input(self):
        """Consume a button gesture that has no meaning in the active menu."""

    def _unregister_menu_listeners(self):
        """Unregister all menu-specific button listeners."""
        if self._registered_menu_type is None:
            return

        if self._registered_menu_type == "global_settings":
            self.display.off_press("A", self.cycle_settings_page)
            self.display.off_press("B", self.exit_menu)
            self.display.off_press("X", self.settings_x_action)
            self.display.off_hold("X", self.settings_x_action)
            self.display.off_press("Y", self.settings_y_action)
            self.display.off_hold("Y", self.settings_y_action)
        else:
            for button in ("A", "X", "Y"):
                self.display.off_press(button, self._ignore_menu_input)
            self.display.off_press("B", self.exit_menu)
            self.display.off_hold("X", self._ignore_menu_input)
            self.display.off_hold("Y", self._ignore_menu_input)

        for button in ("A", "B", "X", "Y"):
            self.display.off_long_press(button, self._ignore_menu_input)
        self._registered_menu_type = None

    def update(self, now=None):
        """Run one controller iteration; separated from run() for deterministic testing."""
        if now is None:
            now = time.ticks_ms()

        self.midi.update(now)
        self.display.update_button_events(now)

        if (
            self.menu_active
            and self.menu_type == "play_stop"
            and self._menu_auto_close_time is not None
            and time.ticks_diff(now, self._menu_auto_close_time) >= 0
        ):
            self.exit_menu()

        for instrument in self.instruments:
            instrument.update(now)

        instrument = self.get_current_instrument()

        if (
            self._last_render_time is None
            or time.ticks_diff(now, self._last_render_time) >= RENDER_INTERVAL_MS
        ):
            if instrument and not self.menu_active:
                instrument.render(now)
            self.display.update(now)
            self._last_render_time = now

    def run(self):
        """Run timing updates at 1 ms resolution and render at roughly 60 FPS."""
        while True:
            self.update(time.ticks_ms())
            time.sleep_ms(LOOP_SLEEP_MS)
