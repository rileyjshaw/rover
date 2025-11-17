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
        
        # Button hold tracking
        self.button_press_times = {}
        self.hold_threshold_ms = 500
        # Track which buttons have been held (to make hold exclusive with press)
        self.buttons_held = set()
        # Track active button combinations (to prevent single button events)
        self.active_combo = None
        self.combo_buttons = set()  # Set of button names in active combo
        self.combo_holds_triggered = set()  # Track which combos have triggered hold
        
    def getCursorPosition(self):
        """Get current cursor position as (x, y)."""
        return (self.cursor_x, self.cursor_y)
    
    def setCursorPosition(self, x, y):
        """Set cursor position, clamped to display bounds."""
        self.cursor_x = max(0, min(self.display.width - 1, x))
        self.cursor_y = max(0, min(self.display.height - 1, y))
    
    def _onLoad(self):
        """Internal method that always runs when toy is loaded. Manages state, then calls onLoad()."""
        self.is_loaded = True
        self.cursor_x = 0
        self.cursor_y = 0
        self.onLoad()
    
    def onLoad(self):
        """Called when toy is loaded. Override to initialize state."""
        pass
    
    def _onUnload(self):
        """Internal method that always runs when toy is unloaded. Manages state, then calls onUnload()."""
        self.is_loaded = False
        self.onUnload()
    
    def onUnload(self):
        """Called when toy is unloaded. Override to clean up."""
        pass
    
    def _onPlay(self):
        """Internal method that always runs when playback starts. Manages state, then calls onPlay()."""
        self.is_playing = True
        self.onPlay()
    
    def onPlay(self):
        """Called when playback starts. Override to handle play start."""
        pass
    
    def _onStop(self):
        """Internal method that always runs when playback stops. Manages state, then calls onStop()."""
        self.is_playing = False
        self.onStop()
    
    def onStop(self):
        """Called when playback stops. Override to handle stop."""
        pass
    
    def onPressA(self):
        """Called when A button is pressed. Override for custom behavior."""
        pass
    
    def onReleaseA(self):
        """Called when A button is released. Triggers onPressA if button wasn't held and not in combo."""
        # If button was held, just clear tracking and return (no press action)
        if "A" in self.buttons_held:
            self.buttons_held.discard("A")
            # Also clear from combo_buttons if it was part of a combo
            if "A" in self.combo_buttons:
                self.combo_buttons.discard("A")
                if not self.combo_buttons:
                    self.active_combo = None
            return
        # Don't trigger single button press if this button was part of a combo
        if "A" in self.combo_buttons:
            self.combo_buttons.discard("A")
            # If this was the last button in the combo, clear combo tracking
            if not self.combo_buttons:
                self.active_combo = None
            return
        # Button wasn't held and not in combo - trigger press action
        self.onPressA()
    
    def _onHoldA(self):
        """Internal method that always runs when A button is held. Manages state, then calls onHoldA()."""
        # Mark button as held to prevent press action on release
        self.buttons_held.add("A")
        self.onHoldA()
    
    def onHoldA(self):
        """Called when A button is held. Override for custom behavior."""
        pass
    
    def onPressB(self):
        """Called when B button is pressed. Override for custom behavior."""
        pass
    
    def onReleaseB(self):
        """Called when B button is released. Triggers onPressB if button wasn't held and not in combo."""
        # If button was held, just clear tracking and return (no press action)
        if "B" in self.buttons_held:
            self.buttons_held.discard("B")
            # Also clear from combo_buttons if it was part of a combo
            if "B" in self.combo_buttons:
                self.combo_buttons.discard("B")
                if not self.combo_buttons:
                    self.active_combo = None
            return
        # Don't trigger single button press if this button was part of a combo
        if "B" in self.combo_buttons:
            self.combo_buttons.discard("B")
            # If this was the last button in the combo, clear combo tracking
            if not self.combo_buttons:
                self.active_combo = None
            return
        # Button wasn't held and not in combo - trigger press action
        self.onPressB()
    
    def _onHoldB(self):
        """Internal method that always runs when B button is held. Manages state, then calls onHoldB()."""
        # Mark button as held to prevent press action on release
        self.buttons_held.add("B")
        self.onHoldB()
    
    def onHoldB(self):
        """Called when B button is held. Override for custom behavior."""
        pass
    
    def onPressX(self):
        """Called when X button is pressed. Override for custom behavior."""
        pass
    
    def onReleaseX(self):
        """Called when X button is released. Triggers onPressX if button wasn't held and not in combo."""
        # If button was held, just clear tracking and return (no press action)
        if "X" in self.buttons_held:
            self.buttons_held.discard("X")
            # Also clear from combo_buttons if it was part of a combo
            if "X" in self.combo_buttons:
                self.combo_buttons.discard("X")
                if not self.combo_buttons:
                    self.active_combo = None
            return
        # Don't trigger single button press if this button was part of a combo
        if "X" in self.combo_buttons:
            self.combo_buttons.discard("X")
            # If this was the last button in the combo, clear combo tracking
            if not self.combo_buttons:
                self.active_combo = None
            return
        # Button wasn't held and not in combo - trigger press action
        self.onPressX()
    
    def onPressY(self):
        """Called when Y button is pressed. Override for custom behavior."""
        pass
    
    def onReleaseY(self):
        """Called when Y button is released. Triggers onPressY if button wasn't held and not in combo."""
        # If button was held, just clear tracking and return (no press action)
        if "Y" in self.buttons_held:
            self.buttons_held.discard("Y")
            # Also clear from combo_buttons if it was part of a combo
            if "Y" in self.combo_buttons:
                self.combo_buttons.discard("Y")
                if not self.combo_buttons:
                    self.active_combo = None
            return
        # Don't trigger single button press if this button was part of a combo
        if "Y" in self.combo_buttons:
            self.combo_buttons.discard("Y")
            # If this was the last button in the combo, clear combo tracking
            if not self.combo_buttons:
                self.active_combo = None
            return
        # Button wasn't held and not in combo - trigger press action
        self.onPressY()
    
    def _onHoldX(self):
        """Internal method that always runs when X button is held. Manages state, then calls onHoldX()."""
        # Mark button as held to prevent press action on release
        self.buttons_held.add("X")
        self.onHoldX()
    
    def onHoldX(self):
        """Called when X button is held. Override for custom behavior."""
        pass
    
    def _onHoldY(self):
        """Internal method that always runs when Y button is held. Manages state, then calls onHoldY()."""
        # Mark button as held to prevent press action on release
        self.buttons_held.add("Y")
        self.onHoldY()
    
    def onHoldY(self):
        """Called when Y button is held. Override for custom behavior."""
        pass
    
    def onPressAB(self):
        """Called when A and B are pressed together. Override for custom behavior."""
        pass
    
    def onPressXY(self):
        """Called when X and Y are pressed together. Override for custom behavior."""
        pass
    
    def onPressAX(self):
        """Called when A and X are pressed together. Override for custom behavior."""
        pass
    
    def onPressAY(self):
        """Called when A and Y are pressed together. Override for custom behavior."""
        pass
    
    def onPressBX(self):
        """Called when B and X are pressed together. Override for custom behavior."""
        pass
    
    def onPressBY(self):
        """Called when B and Y are pressed together. Override for custom behavior."""
        pass
    
    def _onHoldAB(self):
        """Internal method that always runs when A and B are held together. Manages state, then calls onHoldAB()."""
        # Mark both buttons as held to prevent press actions
        self.buttons_held.add("A")
        self.buttons_held.add("B")
        self.onHoldAB()
    
    def onHoldAB(self):
        """Called when A and B are held together. Override for custom behavior."""
        pass
    
    def _onHoldAX(self):
        """Internal method that always runs when A and X are held together. Manages state, then calls onHoldAX()."""
        # Mark both buttons as held to prevent press actions
        self.buttons_held.add("A")
        self.buttons_held.add("X")
        self.onHoldAX()
    
    def onHoldAX(self):
        """Called when A and X are held together. Override for custom behavior."""
        pass
    
    def _onHoldAY(self):
        """Internal method that always runs when A and Y are held together. Manages state, then calls onHoldAY()."""
        # Mark both buttons as held to prevent press actions
        self.buttons_held.add("A")
        self.buttons_held.add("Y")
        self.onHoldAY()
    
    def onHoldAY(self):
        """Called when A and Y are held together. Override for custom behavior."""
        pass
    
    def _onHoldBX(self):
        """Internal method that always runs when B and X are held together. Manages state, then calls onHoldBX()."""
        # Mark both buttons as held to prevent press actions
        self.buttons_held.add("B")
        self.buttons_held.add("X")
        self.onHoldBX()
    
    def onHoldBX(self):
        """Called when B and X are held together. Override for custom behavior."""
        pass
    
    def _onHoldBY(self):
        """Internal method that always runs when B and Y are held together. Manages state, then calls onHoldBY()."""
        # Mark both buttons as held to prevent press actions
        self.buttons_held.add("B")
        self.buttons_held.add("Y")
        self.onHoldBY()
    
    def onHoldBY(self):
        """Called when B and Y are held together. Override for custom behavior."""
        pass
    
    def _onHoldXY(self):
        """Internal method that always runs when X and Y are held together. Manages state, then calls onHoldXY()."""
        # Mark both buttons as held to prevent press actions
        self.buttons_held.add("X")
        self.buttons_held.add("Y")
        self.onHoldXY()
    
    def onHoldXY(self):
        """Called when X and Y are held together. Override for custom behavior."""
        pass
    
    def onUp(self):
        """Called when navigating up. Default moves cursor up."""
        self.setCursorPosition(self.cursor_x, self.cursor_y - 1)
    
    def onDown(self):
        """Called when navigating down. Default moves cursor down."""
        self.setCursorPosition(self.cursor_x, self.cursor_y + 1)
    
    def onLeft(self):
        """Called when navigating left. Default moves cursor left."""
        self.setCursorPosition(self.cursor_x - 1, self.cursor_y)
    
    def onRight(self):
        """Called when navigating right. Default moves cursor right."""
        self.setCursorPosition(self.cursor_x + 1, self.cursor_y)
    
    def _update_cursor_pulse(self, now):
        """Update cursor pulse animation."""
        self.cursor_pulse_phase += self.cursor_pulse_speed * 16  # Assume ~60fps
        if self.cursor_pulse_phase >= 2 * math.pi:
            self.cursor_pulse_phase -= 2 * math.pi
    
    def _get_cursor_brightness(self):
        """Get cursor brightness multiplier (0.5 to 1.0) based on pulse."""
        return 0.25 + 0.25 * (1.0 + math.sin(self.cursor_pulse_phase))
    
    def _handle_button_hold(self, button, now):
        """Check if button should trigger hold event."""
        if button in self.button_press_times:
            press_time = self.button_press_times[button]
            if time.ticks_diff(now, press_time) >= self.hold_threshold_ms:
                return True
        return False
    
    def _track_button_press(self, button, now):
        """Track when a button was pressed."""
        self.button_press_times[button] = now
    
    def _clear_button_tracking(self, button):
        """Clear button tracking."""
        if button in self.button_press_times:
            del self.button_press_times[button]
    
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

