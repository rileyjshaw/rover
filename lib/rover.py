import time

from lib.instrument import Instrument
from lib.sequencer import SequencerClock


class Rover:
    """Main controller for managing MIDI sequencer instruments."""
    
    def __init__(self, display, midi, bpm=120):
        """
        Initialize Rover with display, MIDI controller, and BPM.
        
        Args:
            display: UnicornDisplay instance
            midi: MidiController instance
            bpm: Initial BPM (default 120)
        """
        self.display = display
        self.midi = midi
        self.clock = SequencerClock(bpm=bpm)
        self.instruments = []
        self.current_instrument_index = 0
        self.is_playing = False
        self.active_combo = None
        self.combo_start_time = None
        self.hold_threshold_ms = 500
        self.global_holds_triggered = set()  # Track which global combos have triggered hold
        
        # Menu state
        self.menu_active = False
        self.menu_type = None  # 'global_settings', 'instrument_settings', 'clear', 'play_stop', 'available_ay', 'available_bx'
        self._menu_auto_close_time = None
        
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
            self.current_instrument_index = instrument_index % len(self.instruments) if self.instruments else 0
        
        if not self.instruments:
            return
        
        # Unload current instrument if any
        if 0 <= self.current_instrument_index < len(self.instruments):
            current = self.instruments[self.current_instrument_index]
            if current.is_loaded:
                current._onUnload()
        
        # Load new instrument
        self.current_instrument_index = self.current_instrument_index % len(self.instruments)
        instrument = self.instruments[self.current_instrument_index]
        # Give instrument access to clock and midi
        instrument.clock = self.clock
        instrument.midi = self.midi
        instrument._onLoad()
    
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
                instrument._onPlay()
    
    def stop(self):
        """Stop playback."""
        self.is_playing = False
        self.clock.stop()
        for instrument in self.instruments:
            if instrument.is_loaded:
                instrument.is_playing = False
                instrument._onStop()
    
    def pause(self):
        """Pause playback (maintains position)."""
        if self.is_playing:
            self.is_playing = False
            self.clock.pause()
            for instrument in self.instruments:
                if instrument.is_loaded:
                    instrument.is_playing = False
                    instrument.onStop()
    
    def resume(self, now=None):
        """Resume playback."""
        # Resume even if we think we're playing (handles pause/resume)
        self.is_playing = True
        self.clock.resume(now)
        for instrument in self.instruments:
            if instrument.is_loaded:
                instrument.is_playing = True
                instrument.onPlay()
    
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
    
    def _handle_global_controls_hold(self, combo_names, now):
        """Handle global button combinations on hold."""
        if combo_names == ("A", "B"):
            # Global settings menu (BPM, etc.)
            self.menu_active = True
            self.menu_type = "global_settings"
            # Show current BPM number
            self.display.set_message(str(int(self.clock.bpm)))
        elif combo_names == ("X", "Y"):
            # Next instrument
            self.next_instrument()
        elif combo_names == ("A", "X"):
            # Instrument settings
            self.menu_active = True
            self.menu_type = "instrument_settings"
            self.display.set_message("SET")
        elif combo_names == ("B", "X"):
            # Clear current instrument
            self.clear_current_instrument()
            self.menu_active = True
            self.menu_type = "clear"
            self.display.set_message("CLR")
        elif combo_names == ("A", "Y"):
            # Available
            self.menu_active = True
            self.menu_type = "available_ay"
            self.display.set_message("AVAIL")
    
    def _handle_global_controls_press(self, combo_names, now):
        """Handle global button combinations on press (click)."""
        if combo_names == ("A", "B"):
            # Play/stop
            self.toggle_play()
            self.menu_active = True
            self.menu_type = "play_stop"
            status = "PLAY" if self.is_playing else "STOP"
            self.display.set_message(status)
            # Auto-close play_stop menu after a short delay
            self._menu_auto_close_time = now + 1000  # Close after 1 second
    
    def _handle_button_events(self, events, now):
        """Process button events and delegate to current instrument or handle globally."""
        held = tuple(sorted(self.display.held_buttons))
        
        # Track global combos separately from instrument combos
        if len(held) >= 2:
            names = tuple(sorted(self.display.button_name(btn) for btn in held))
            
            # Check for global combo holds (these take precedence)
            # Check if combo has been held long enough
            if held != self.active_combo:
                self.active_combo = held
                self.combo_start_time = now
                # Clear previous combo hold tracking if switching combos
                if names in self.global_holds_triggered:
                    self.global_holds_triggered.discard(names)
            else:
                # Combo is being held - check if hold threshold reached
                if names not in self.global_holds_triggered and self.combo_start_time is not None:
                    elapsed = time.ticks_diff(now, self.combo_start_time)
                    if elapsed >= self.hold_threshold_ms:
                        # Mark as triggered and trigger global hold controls
                        self.global_holds_triggered.add(names)
                        self._handle_global_controls_hold(names, now)
        else:
            # No combo - check if a global combo just ended
            if self.active_combo is not None:
                old_held = self.active_combo
                old_names = tuple(sorted(self.display.button_name(btn) for btn in old_held))
                
                # Check if it was a quick press (not held)
                # Only trigger press if it wasn't held
                if old_names not in self.global_holds_triggered:
                    if self.combo_start_time is not None:
                        elapsed = time.ticks_diff(now, self.combo_start_time)
                        if elapsed < self.hold_threshold_ms:
                            # Quick press - trigger global press controls
                            self._handle_global_controls_press(old_names, now)
                
                # Clear global hold tracking
                self.global_holds_triggered.discard(old_names)
                self.active_combo = None
                self.combo_start_time = None
                # Close menu when buttons are released (except for play_stop which auto-closes)
                if self.menu_active and self.menu_type != "play_stop":
                    # Keep menu open for a moment, will close on next button press
                    pass
        
        # If menu is active, handle menu navigation/exit
        if self.menu_active:
            for event, button in events:
                if event == "press":
                    name = self.display.button_name(button)
                    if name == "B":
                        # Back/exit menu
                        self.menu_active = False
                        self.menu_type = None
                    elif self.menu_type == "global_settings" and name == "X":
                        # Increase tempo
                        new_bpm = min(240, int(self.clock.bpm) + 1)
                        self.clock.set_bpm(new_bpm)
                        self.display.set_message(str(int(self.clock.bpm)))
                    elif self.menu_type == "global_settings" and name == "Y":
                        # Decrease tempo
                        new_bpm = max(12, int(self.clock.bpm) - 1)
                        self.clock.set_bpm(new_bpm)
                        self.display.set_message(str(int(self.clock.bpm)))
            return  # Don't delegate to instrument when menu is active
        
        # Delegate individual button events to current instrument
        instrument = self.get_current_instrument()
        if not instrument:
            return
        
        # Skip instrument combo handling if this is a global combo
        global_combos = {("A", "B"), ("X", "Y"), ("A", "X"), ("B", "X"), ("A", "Y")}
        is_global_combo = len(held) >= 2 and tuple(sorted(self.display.button_name(btn) for btn in held)) in global_combos
        
        # Check for button combinations first (combos take precedence)
        if is_global_combo:
            # Global combo - don't process as instrument combo
            return
        if len(held) >= 2:
            names = tuple(sorted(self.display.button_name(btn) for btn in held))
            # Track combo in instrument
            if instrument.active_combo != held:
                # Clear previous combo hold tracking if switching combos
                if instrument.active_combo is not None:
                    old_combo_names = tuple(sorted(instrument.combo_buttons))
                    instrument.combo_holds_triggered.discard(old_combo_names)
                instrument.active_combo = held
                instrument.combo_buttons = set(names)
                # Track press time for all buttons in combo
                for button in held:
                    instrument._track_button_press(button, now)
            
            # Check for combo hold (only trigger once)
            if names not in instrument.combo_holds_triggered:
                combo_held_long_enough = True
                for button in held:
                    if not instrument._handle_button_hold(button, now):
                        combo_held_long_enough = False
                        break
                
                if combo_held_long_enough:
                    # Mark combo hold as triggered
                    instrument.combo_holds_triggered.add(names)
                    # Trigger combo hold method
                    if names == ("A", "B"):
                        instrument._onHoldAB()
                    elif names == ("A", "X"):
                        instrument._onHoldAX()
                    elif names == ("A", "Y"):
                        instrument._onHoldAY()
                    elif names == ("B", "X"):
                        instrument._onHoldBX()
                    elif names == ("B", "Y"):
                        instrument._onHoldBY()
                    elif names == ("X", "Y"):
                        instrument._onHoldXY()
        else:
            # No combo active - check if a combo just ended
            if instrument.active_combo is not None:
                # Combo was active but now we have < 2 buttons held
                # Check if all combo buttons have been released
                current_held_names = set(self.display.button_name(btn) for btn in held)
                combo_all_released = not any(name in current_held_names for name in instrument.combo_buttons)
                
                if combo_all_released:
                    # All combo buttons released - trigger combo press if not held
                    old_names = tuple(sorted(instrument.combo_buttons))
                    
                    # Check if combo was held
                    combo_was_held = any(name in instrument.buttons_held for name in old_names)
                    if not combo_was_held:
                        # Trigger combo press
                        if old_names == ("A", "B"):
                            instrument.onPressAB()
                        elif old_names == ("A", "X"):
                            instrument.onPressAX()
                        elif old_names == ("A", "Y"):
                            instrument.onPressAY()
                        elif old_names == ("B", "X"):
                            instrument.onPressBX()
                        elif old_names == ("B", "Y"):
                            instrument.onPressBY()
                        elif old_names == ("X", "Y"):
                            instrument.onPressXY()
                    
                    # Clear combo tracking (but don't clear buttons_held - let release handlers do that)
                    for name in old_names:
                        instrument.combo_buttons.discard(name)
                        # Don't clear buttons_held here - individual release handlers will check and clear it
                    instrument.active_combo = None
                    instrument.combo_buttons = set()
                    # Clear combo hold tracking for this combo
                    instrument.combo_holds_triggered.discard(old_names)
                else:
                    # Some combo buttons still held - keep tracking
                    pass
        
        # Handle individual button events (only if not in combo)
        for event, button in events:
            name = self.display.button_name(button)
            
            # Skip if this button is part of an active combo
            if name in instrument.combo_buttons:
                continue
            
            if event == "press":
                # Only track press time - onPress will be called on release if not held
                instrument._track_button_press(button, now)
            elif event == "release":
                instrument._clear_button_tracking(button)
                # onRelease will trigger onPress if button wasn't held
                if name == "A":
                    instrument.onReleaseA()
                elif name == "B":
                    instrument.onReleaseB()
                elif name == "X":
                    instrument.onReleaseX()
                elif name == "Y":
                    instrument.onReleaseY()
        
        # Check for single button hold events (only if not in combo)
        for button in held:
            name = self.display.button_name(button)
            # Skip if this button is part of an active combo
            if name in instrument.combo_buttons:
                continue
            if instrument._handle_button_hold(button, now):
                if name == "A":
                    instrument._onHoldA()
                elif name == "B":
                    instrument._onHoldB()
                elif name == "X":
                    instrument._onHoldX()
                elif name == "Y":
                    instrument._onHoldY()
    
    def run(self):
        """Main run loop."""
        while True:
            now = time.ticks_ms()
            
            # Update MIDI controller
            self.midi.update()
            
            # Disable animation when instruments are active
            if self.display.animation_enabled:
                self.display.set_animation(False)
            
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
                if not hasattr(instrument, 'clock'):
                    instrument.clock = self.clock
                instrument.update(now)
                
                # Only render instrument if menu is not active
                if not self.menu_active:
                    instrument.render(now)
            
            # Handle button events
            events = self.display.poll_buttons()
            if events or self.display.held_buttons:
                self._handle_button_events(events, now)
            
            # Small delay to prevent tight loop
            time.sleep_ms(16)  # ~60fps

