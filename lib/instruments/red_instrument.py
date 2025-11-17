import time

from lib.instrument import Instrument
from lib.unicorn_display import PIXEL_OFF, PIXEL_SOLID


# Default drum note mapping (GM drum kit)
DRUM_NOTES = [
    36,  # Kick
    38,  # Snare
    42,  # Hi-Hat Closed
    46,  # Hi-Hat Open
    49,  # Crash
    51,  # Ride
    45,  # Tom
]


class RedInstrument(Instrument):
    """Step sequencer with 7 rows (drum sounds) and 16 columns (16th notes)."""
    
    color = (255, 0, 0)  # Red
    
    def __init__(self, display, midi, drum_notes=None):
        """
        Initialize Red Instrument step sequencer.
        
        Args:
            display: UnicornDisplay instance
            midi: MidiController instance
            drum_notes: List of MIDI note numbers for each row (default: DRUM_NOTES)
        """
        super().__init__(display, midi)
        self.drum_notes = drum_notes if drum_notes else DRUM_NOTES.copy()
        # Pattern states: 0 = off, 1 = on, 2 = end marker
        self.pattern = [[0] * 16 for _ in range(7)]  # 7 rows, 16 columns
        self.row_positions = [0] * 7  # Independent playhead position for each row
        self.last_step = -1
        
    def onLoad(self):
        """Initialize when toy is loaded."""
        super().onLoad()
        self.cursor_x = 0
        self.cursor_y = 0
        self.last_step = -1
        self.row_positions = [0] * 7  # Reset all row playheads
    
    def onPlay(self):
        """Reset row playheads when playback starts."""
        super().onPlay()
        self.row_positions = [0] * 7
        self.last_step = -1
    
    def onPressA(self):
        """Cycle step at cursor position: off -> on -> end -> off."""
        if 0 <= self.cursor_y < len(self.pattern) and 0 <= self.cursor_x < len(self.pattern[0]):
            current = self.pattern[self.cursor_y][self.cursor_x]
            # Cycle: 0 (off) -> 1 (on) -> 2 (end) -> 0 (off)
            self.pattern[self.cursor_y][self.cursor_x] = (current + 1) % 3
    
    def onPressB(self):
        """Clear the current row."""
        if 0 <= self.cursor_y < len(self.pattern):
            self.pattern[self.cursor_y] = [0] * 16
    
    def onPressX(self):
        """Move cursor forwards (right) with looping."""
        self.cursor_x = (self.cursor_x + 1) % 16
    
    def onPressY(self):
        """Move cursor down with looping."""
        self.cursor_y = (self.cursor_y + 1) % len(self.pattern)
    
    def onHoldA(self):
        """Turn off the note below cursor (set to 0)."""
        if 0 <= self.cursor_y < len(self.pattern) and 0 <= self.cursor_x < len(self.pattern[0]):
            self.pattern[self.cursor_y][self.cursor_x] = 0
    
    def onHoldB(self):
        """Clear the whole screen (all patterns)."""
        self.clear()
    
    def onHoldX(self):
        """Move cursor to X=0."""
        self.cursor_x = 0
    
    def onHoldY(self):
        """Move cursor to Y=0."""
        self.cursor_y = 0
    
    def clear(self):
        """Clear all steps in the pattern."""
        self.pattern = [[0] * 16 for _ in range(7)]
        self.last_step = -1
        self.row_positions = [0] * 7
    
    def update(self, now):
        """Update sequencer - advance independent row playheads and trigger notes with precise timing."""
        super().update(now)
        
        if not self.is_playing or not hasattr(self, 'clock') or not self.clock.is_playing:
            return
        
        # Get current step with precise timing
        current_step = self.clock.get_current_step(now)
        
        # Only process on step transitions to ensure precise timing
        if current_step != self.last_step:
            # Handle initial state: trigger notes at starting positions (0) on first step
            if self.last_step == -1:
                # First step after starting - trigger notes at initial positions only
                # Don't advance playheads yet - they start at 0
                for row in range(min(7, len(self.pattern))):
                    if row >= len(self.row_positions):
                        continue
                    pos = self.row_positions[row]  # Should be 0
                    # Trigger note immediately if position 0 is "on" (state 1)
                    if row < len(self.drum_notes) and self.pattern[row][pos] == 1:
                        note = self.drum_notes[row]
                        if hasattr(self, 'midi') and self.midi:
                            # Send note immediately - play_note is non-blocking
                            self.midi.play_note(note, velocity=100, duration_ms=100)
            else:
                # Subsequent steps - advance each row's playhead independently
                # Process all rows immediately to maintain tight timing
                for row in range(min(7, len(self.pattern))):
                    if row >= len(self.row_positions):
                        continue
                    
                    # Advance to next step
                    pos = self.row_positions[row]
                    pos = (pos + 1) % 16
                    
                    # Check if new position has an end marker
                    if self.pattern[row][pos] == 2:
                        # Hit end marker - loop back to beginning
                        pos = 0
                    
                    # Update playhead position immediately
                    self.row_positions[row] = pos
                    
                    # Trigger note immediately if this position is "on" (state 1)
                    # Note: play_note is non-blocking and sends note_on immediately
                    if row < len(self.drum_notes) and self.pattern[row][pos] == 1:
                        note = self.drum_notes[row]
                        if hasattr(self, 'midi') and self.midi:
                            # Send note immediately - play_note is non-blocking
                            self.midi.play_note(note, velocity=100, duration_ms=100)
            
            # Update last_step after processing all rows to maintain precise timing
            self.last_step = current_step
        
    def render(self, now):
        """Render the step sequencer pattern with independent row playheads."""
        self.display.clear()
        r, g, b = self.color
        
        # Calculate blink phase for end markers (blink every ~500ms)
        blink_phase = (now // 250) % 2  # 0 or 1
        
        # Draw pattern
        for row in range(min(7, len(self.pattern))):
            row_pos = self.row_positions[row] if row < len(self.row_positions) else -1
            
            for col in range(16):
                state = self.pattern[row][col]
                
                if state == 0:
                    # Off - don't draw
                    pass
                elif state == 1:
                    # On - show in instrument color
                    # Make current playhead position brighter
                    if col == row_pos:
                        brightness = 1.0
                    else:
                        brightness = 0.6
                    self.display.set_pixel(
                        col, row, PIXEL_SOLID,
                        int(r * brightness),
                        int(g * brightness),
                        int(b * brightness)
                    )
                elif state == 2:
                    # End marker - blinking
                    if blink_phase == 1:
                        # Blink on
                        if col == row_pos:
                            brightness = 1.0
                        else:
                            brightness = 0.6
                        self.display.set_pixel(
                            col, row, PIXEL_SOLID,
                            int(r * brightness),
                            int(g * brightness),
                            int(b * brightness)
                        )
                    # When blink_phase == 0, don't draw (off)
        
        # Draw cursor with pulsing - always white
        cursor_brightness = self._get_cursor_brightness()
        cursor_r = int(255 * cursor_brightness)
        cursor_g = int(255 * cursor_brightness)
        cursor_b = int(255 * cursor_brightness)
        
        # Draw cursor (always white)
        if (0 <= self.cursor_y < len(self.pattern) and 
            0 <= self.cursor_x < 16):
            self.display.set_pixel(
                self.cursor_x, self.cursor_y, PIXEL_SOLID,
                cursor_r, cursor_g, cursor_b
            )

