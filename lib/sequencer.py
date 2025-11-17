import time


class SequencerClock:
    """BPM-based sequencer clock for timing MIDI events."""
    
    def __init__(self, bpm=120, steps_per_beat=4):
        """
        Initialize sequencer clock.
        
        Args:
            bpm: Beats per minute (default 120)
            steps_per_beat: Number of steps per beat (default 4 for 16th notes)
        """
        self.bpm = bpm
        self.steps_per_beat = steps_per_beat
        self.steps_per_bar = steps_per_beat * 4  # Assume 4/4 time
        self.start_time = None
        self.is_playing = False
        self.current_step = 0
        self.last_step_time = None
    
    def set_bpm(self, bpm):
        """Set BPM and recalculate timing."""
        self.bpm = max(12, min(240, bpm))  # Clamp to reasonable range
        if self.is_playing:
            # Adjust start time to maintain current position
            if self.last_step_time is not None:
                elapsed = time.ticks_diff(time.ticks_ms(), self.last_step_time)
                step_duration = self.get_step_duration_ms()
                steps_elapsed = elapsed / step_duration
                self.current_step = int(self.current_step + steps_elapsed) % self.steps_per_bar
                self.last_step_time = time.ticks_ms()
    
    def get_step_duration_ms(self):
        """Get duration of one step in milliseconds."""
        beat_duration_ms = 60000.0 / self.bpm
        return beat_duration_ms / self.steps_per_beat
    
    def start(self, now=None):
        """Start the sequencer clock."""
        if now is None:
            now = time.ticks_ms()
        self.start_time = now
        self.last_step_time = now
        self.is_playing = True
        self.current_step = 0
    
    def stop(self):
        """Stop the sequencer clock."""
        self.is_playing = False
        self.start_time = None
        self.last_step_time = None
    
    def pause(self):
        """Pause the sequencer clock (maintains position)."""
        self.is_playing = False
    
    def resume(self, now=None):
        """Resume the sequencer clock."""
        if now is None:
            now = time.ticks_ms()
        if self.start_time is None:
            self.start(now)
        else:
            self.is_playing = True
            self.last_step_time = now
    
    def get_current_step(self, now=None):
        """
        Get the current step number (0 to steps_per_bar - 1).
        
        Args:
            now: Current time in milliseconds. If None, uses time.ticks_ms()
        
        Returns:
            Current step number
        """
        if not self.is_playing or self.start_time is None:
            return self.current_step
        
        if now is None:
            now = time.ticks_ms()
        
        elapsed = time.ticks_diff(now, self.start_time)
        step_duration = self.get_step_duration_ms()
        step = int(elapsed / step_duration) % self.steps_per_bar
        
        self.current_step = step
        return step
    
    def is_step_triggered(self, step, now=None):
        """
        Check if a specific step should be triggered this frame.
        Returns True only on the transition to that step.
        
        Args:
            step: Step number to check
            now: Current time in milliseconds
        
        Returns:
            True if this step just started, False otherwise
        """
        current = self.get_current_step(now)
        if current == step:
            if now is None:
                now = time.ticks_ms()
            if self.last_step_time is None:
                self.last_step_time = now
                return True
            # Check if we've crossed into this step
            step_duration = self.get_step_duration_ms()
            elapsed_since_last = time.ticks_diff(now, self.last_step_time)
            if elapsed_since_last >= step_duration:
                self.last_step_time = now
                return True
        return False
    
    def get_step_time(self, step):
        """
        Get the absolute time when a step should occur.
        
        Args:
            step: Step number
        
        Returns:
            Time in milliseconds relative to start_time
        """
        step_duration = self.get_step_duration_ms()
        return step * step_duration

