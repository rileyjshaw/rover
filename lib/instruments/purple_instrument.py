import math
import time

from lib.instrument import Instrument
from lib.unicorn_display import PIXEL_OFF, PIXEL_SOLID, PIXEL_BLINKING


class PurpleInstrument(Instrument):
    """Polyrhythm sequencer with variable-length sequences."""
    
    color = (128, 0, 255)  # Purple
    
    def __init__(self, display, midi):
        """
        Initialize Purple Instrument polyrhythm sequencer.
        
        Args:
            display: UnicornDisplay instance
            midi: MidiController instance
        """
        super().__init__(display, midi)
        # Pattern storage: linear array representing the grid left-to-right, top-to-bottom
        # 0 = off, 1 = on, 2 = sequence end marker
        self.pattern = [0] * (16 * 7)  # 16x7 grid
        self.sequence_notes = []  # MIDI note for each sequence (indexed by sequence number)
        self.sequence_starts = []  # Start positions of each sequence
        self.sequence_ends = []  # End positions of each sequence
        self.sequence_positions = []  # Current playback position for each sequence
        self.last_step = -1
        self._parse_sequences()
        self.blink_phase = 0.0
    
    def _pos_to_index(self, x, y):
        """Convert (x, y) position to linear index."""
        if 0 <= x < 16 and 0 <= y < 7:
            return y * 16 + x
        return -1
    
    def _index_to_pos(self, index):
        """Convert linear index to (x, y) position."""
        if 0 <= index < len(self.pattern):
            return (index % 16, index // 16)
        return (0, 0)
    
    def _parse_sequences(self):
        """Parse pattern to extract sequences (marked by end markers)."""
        self.sequence_starts = []
        self.sequence_ends = []
        self.sequence_positions = []
        
        current_start = 0
        for i in range(len(self.pattern)):
            if self.pattern[i] == 2:  # End marker
                if current_start < i:
                    # Found a sequence
                    self.sequence_starts.append(current_start)
                    self.sequence_ends.append(i)
                    self.sequence_positions.append(current_start)
                    # Initialize note if needed
                    seq_idx = len(self.sequence_starts) - 1
                    if seq_idx >= len(self.sequence_notes):
                        self.sequence_notes.append(60)  # Default note
                current_start = i + 1
        
        # Handle sequence that goes to end without marker
        if current_start < len(self.pattern):
            has_any_note = any(self.pattern[i] == 1 for i in range(current_start, len(self.pattern)))
            if has_any_note:
                self.sequence_starts.append(current_start)
                self.sequence_ends.append(len(self.pattern))
                self.sequence_positions.append(current_start)
                seq_idx = len(self.sequence_starts) - 1
                if seq_idx >= len(self.sequence_notes):
                    self.sequence_notes.append(60)
    
    def onLoad(self):
        """Initialize when toy is loaded."""
        super().onLoad()
        self.cursor_x = 0
        self.cursor_y = 0
        self.last_step = -1
        # Reset all sequence positions
        self.sequence_positions = [start for start in self.sequence_starts]
    
    def onPressA(self):
        """Cycle step at cursor position: off -> on -> end -> off."""
        idx = self._pos_to_index(self.cursor_x, self.cursor_y)
        if idx < 0:
            return
        
        # Cycle: 0 (off) -> 1 (on) -> 2 (end) -> 0 (off)
        self.pattern[idx] = (self.pattern[idx] + 1) % 3
        self._parse_sequences()
    
    def onPressB(self):
        """Clear the current row."""
        if 0 <= self.cursor_y < 7:
            # Clear all pixels in the current row
            for x in range(16):
                idx = self._pos_to_index(x, self.cursor_y)
                if idx >= 0:
                    self.pattern[idx] = 0
            self._parse_sequences()
    
    def onPressX(self):
        """Move cursor forwards (right) with looping."""
        self.cursor_x = (self.cursor_x + 1) % 16
    
    def onPressY(self):
        """Move cursor down with looping."""
        self.cursor_y = (self.cursor_y + 1) % 7
    
    def onHoldA(self):
        """Turn off the note below cursor (set to 0)."""
        idx = self._pos_to_index(self.cursor_x, self.cursor_y)
        if idx >= 0:
            self.pattern[idx] = 0
            self._parse_sequences()
    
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
        """Clear all patterns."""
        self.pattern = [0] * (16 * 7)
        self.sequence_notes = []
        self.last_step = -1
        self._parse_sequences()
    
    def onPlay(self):
        """Reset sequence positions when playback starts."""
        super().onPlay()
        self.sequence_positions = [start for start in self.sequence_starts]
    
    def update(self, now):
        """Update sequencer - advance sequence positions."""
        super().update(now)
        
        # Blink phase is now handled by UnicornDisplay
        
        if not self.is_playing or not hasattr(self, 'clock') or not self.clock.is_playing:
            return
        
        # Check if we should trigger notes for current step
        current_step = self.clock.get_current_step(now)
        
        # Only trigger on step transitions
        if current_step != self.last_step:
            # Update each sequence independently
            for seq_idx in range(len(self.sequence_starts)):
                if seq_idx >= len(self.sequence_positions):
                    continue
                
                start = self.sequence_starts[seq_idx]
                end = self.sequence_ends[seq_idx]
                
                if start >= end:
                    continue
                
                # Calculate position within sequence based on current step
                seq_length = end - start
                if seq_length == 0:
                    continue
                
                # Map global step to sequence position
                seq_pos = (current_step % seq_length) + start
                
                if 0 <= seq_pos < len(self.pattern) and self.pattern[seq_pos] == 1:
                    # Trigger note for this sequence
                    if seq_idx < len(self.sequence_notes):
                        note = self.sequence_notes[seq_idx]
                        if hasattr(self, 'midi') and self.midi:
                            self.midi.play_note(note, velocity=100, duration_ms=100)
            
            self.last_step = current_step
    
    def render(self, now):
        """Render the polyrhythm sequencer."""
        self.display.clear()
        r, g, b = self.color
        
        # Draw pattern
        for i in range(len(self.pattern)):
            x, y = self._index_to_pos(i)
            state = self.pattern[i]
            
            if state == 1:  # Note on
                self.display.set_pixel(x, y, PIXEL_SOLID, r, g, b)
            elif state == 2:  # End marker - blinking
                self.display.set_pixel(x, y, PIXEL_BLINKING, r, g, b)
            # state == 0: off, don't draw
        
        # Draw cursor with pulsing (throbbing)
        cursor_brightness = self._get_cursor_brightness()
        cursor_r = int(r * cursor_brightness)
        cursor_g = int(g * cursor_brightness)
        cursor_b = int(b * cursor_brightness)
        
        idx = self._pos_to_index(self.cursor_x, self.cursor_y)
        if idx >= 0 and self.pattern[idx] == 1:
            # Cursor on active note - invert
            self.display.set_pixel(
                self.cursor_x, self.cursor_y, PIXEL_SOLID,
                255 - cursor_r, 255 - cursor_g, 255 - cursor_b
            )
        else:
            self.display.set_pixel(
                self.cursor_x, self.cursor_y, PIXEL_SOLID,
                cursor_r, cursor_g, cursor_b
            )

