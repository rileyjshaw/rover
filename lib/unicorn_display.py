import math
import time

from picounicorn import PicoUnicorn


DEFAULT_BRIGHTNESS = 128
ANIMATION_BRIGHTNESS = 255
ANIMATION_FRAME_MS = 16

# Pixel states
PIXEL_OFF = 0
PIXEL_SOLID = 1
PIXEL_BLINKING = 2


def hsv_to_rgb(h, s, v):
    if s == 0.0:
        return v, v, v
    i = int(h * 6.0)
    f = (h * 6.0) - i
    p = v * (1.0 - s)
    q = v * (1.0 - s * f)
    t = v * (1.0 - s * (1.0 - f))
    i = i % 6
    if i == 0:
        return v, t, p
    if i == 1:
        return q, v, p
    if i == 2:
        return p, v, t
    if i == 3:
        return p, q, v
    if i == 4:
        return t, p, v
    return v, p, q


FONT = [
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    [0x00],
    [0x17],
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    [0x04, 0x0E, 0x04],
    None,
    [0x04, 0x04],
    None,
    None,
    [0x1F, 0x11, 0x1F],
    [0x11, 0x1F, 0x10],
    [0x19, 0x15, 0x16],
    [0x11, 0x15, 0xF],
    [0x3, 0x4, 0x1F],
    [0x13, 0x15, 0xD],
    [0xF, 0x15, 0x1C],
    [0x1, 0x19, 0x7],
    [0x1B, 0x15, 0xB],
    [0x17, 0x15, 0xF],
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    [0x1F, 0x05, 0x1F],
    [0x1F, 0x15, 0x1B],
    [0x0E, 0x11, 0x11],
    [0x1F, 0x11, 0x1E],
    [0x1F, 0x15, 0x11],
    [0x1F, 0x05, 0x01],
    [0x1E, 0x11, 0x19],
    [0x1F, 0x04, 0x1F],
    [0x1F, 0x00],
    [0x11, 0x1F, 0x01],
    [0x1F, 0x04, 0x1B],
    [0x1F, 0x10, 0x10],
    [0x1F, 0x01, 0x1F, 0x01, 0x1E],
    [0x1F, 0x01, 0x1E],
    [0x1E, 0x11, 0x0F],
    [0x1F, 0x05, 0x07],
    [0x0E, 0x19, 0x16],
    [0x1F, 0x05, 0x1B],
    [0x16, 0x15, 0x0D],
    [0x01, 0x1F, 0x01],
    [0x0F, 0x10, 0x1F],
    [0x0F, 0x10, 0x0F],
    [0x0F, 0x18, 0x0F, 0x18, 0x0F],
    [0x1B, 0x04, 0x1B],
    [0x17, 0x14, 0x1F],
    [0x19, 0x15, 0x13],
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
]


class UnicornDisplay:
    def __init__(
        self,
        brightness=DEFAULT_BRIGHTNESS,
        animation_brightness=ANIMATION_BRIGHTNESS,
        animation_frame_ms=ANIMATION_FRAME_MS,
    ):
        self.device = PicoUnicorn()
        self.width = self.device.get_width()
        self.height = self.device.get_height()
        self.brightness = brightness
        self.animation_brightness = animation_brightness
        self.animation_enabled = False
        self.animation_frame_ms = animation_frame_ms
        self.animation_last_frame = time.ticks_ms()
        self.buttons = [
            self.device.BUTTON_A,
            self.device.BUTTON_B,
            self.device.BUTTON_X,
            self.device.BUTTON_Y,
        ]
        self.button_names = {
            self.device.BUTTON_A: "A",
            self.device.BUTTON_B: "B",
            self.device.BUTTON_X: "X",
            self.device.BUTTON_Y: "Y",
        }
        self._held = set()
        self._message = ""
        # Pixel state buffer: [state, r, g, b] for each pixel
        self._pixel_buffer = [[PIXEL_OFF, 0, 0, 0] for _ in range(self.width * self.height)]
        self._blink_phase = 0.0

        # Button event system
        self._long_press_threshold_ms = 500
        self._hold_interval_ms = 100  # How often to trigger hold events
        self._button_press_times = {}  # button -> press time
        self._button_combo_at_press = {}  # button -> combo that was active when pressed
        self._active_combo = None  # Current combo being tracked
        self._combo_start_time = None
        self._last_hold_trigger_time = {}  # combo -> last hold trigger time
        self._long_press_triggered = set()  # Track which combos have triggered long_press (to fire only once)
        self._blocked_until_all_released = False  # Block events until all buttons released
        self._pending_combo_release = None  # Combo waiting to trigger on release

        # Event callbacks: {normalized_combo: [callbacks]}
        self._press_callbacks = {}
        self._long_press_callbacks = {}
        self._hold_callbacks = {}

    def clear(self):
        """Clear all pixels (set to off state)."""
        self.device.clear()
        for i in range(len(self._pixel_buffer)):
            self._pixel_buffer[i] = [PIXEL_OFF, 0, 0, 0]

    def set_pixel(self, x, y, state, r=0, g=0, b=0):
        """
        Set pixel state and color.

        Args:
            x: X coordinate (0-15)
            y: Y coordinate (0-6)
            state: PIXEL_OFF, PIXEL_SOLID, or PIXEL_BLINKING
            r: Red component (0-255), required for SOLID and BLINKING
            g: Green component (0-255), required for SOLID and BLINKING
            b: Blue component (0-255), required for SOLID and BLINKING
        """
        if not (0 <= x < self.width and 0 <= y < self.height):
            return
        idx = y * self.width + x
        self._pixel_buffer[idx] = [state, r, g, b]
        self._render_pixel(x, y)

    def get_pixel(self, x, y):
        """Get pixel state and color."""
        if not (0 <= x < self.width and 0 <= y < self.height):
            return None
        idx = y * self.width + x
        return self._pixel_buffer[idx]

    def _render_pixel(self, x, y):
        """Render a single pixel based on its state."""
        if not (0 <= x < self.width and 0 <= y < self.height):
            return
        idx = y * self.width + x
        state, r, g, b = self.get_pixel(x, y)

        if state == PIXEL_OFF:
            self.device.set_pixel(x, y, 0, 0, 0)
        elif state == PIXEL_SOLID:
            self.device.set_pixel(x, y, r, g, b)
        elif state == PIXEL_BLINKING:
            # Blink: 0.3 to 1.0 brightness
            blink_brightness = 0.3 + 0.7 * (1.0 + math.sin(self._blink_phase)) / 2.0
            self.device.set_pixel(
                x,
                y,
                int(r * blink_brightness),
                int(g * blink_brightness),
                int(b * blink_brightness),
            )

    def update_pixels(self, now=None):
        """Update blinking pixels. Call this in your main loop."""
        if now is None:
            now = time.ticks_ms()
        # Update blink phase (roughly 1 second cycle)
        self._blink_phase = (now / 1000.0) * 2 * math.pi

        # Re-render all blinking pixels
        for y in range(self.height):
            for x in range(self.width):
                idx = y * self.width + x
                if self._pixel_buffer[idx][0] == PIXEL_BLINKING:
                    self._render_pixel(x, y)

    def set_message(self, text, letter_gap=1):
        filtered = []
        for char in text.upper():
            glyph = self._glyph_for(char)
            if glyph:
                filtered.append((char, glyph))
        if not filtered:
            filtered.append((" ", self._glyph_for(" ")))
        self._message = text.upper()
        self._render_text(filtered, letter_gap)

    def toggle_animation(self):
        self.animation_enabled = not self.animation_enabled
        if not self.animation_enabled:
            self.animation_last_frame = time.ticks_ms()
            self.set_message(self._message)
        return self.animation_enabled

    def set_animation(self, enabled):
        if self.animation_enabled == enabled:
            return
        self.animation_enabled = enabled
        if not enabled:
            self.set_message(self._message)

    def show_note_indicator(self, index, total_slots, color):
        slot_width = max(1, self.width // max(1, total_slots))
        start = min(self.width - slot_width, max(0, index * slot_width))
        r, g, b = color
        self.clear()
        for x in range(start, start + slot_width):
            for y in range(self.height):
                self.set_pixel(x, y, PIXEL_SOLID, r, g, b)

    def update(self, now=None):
        """Update display (animation or pixel states)."""
        if now is None:
            now = time.ticks_ms()

        # Update blinking pixels
        self.update_pixels(now)

        # Handle animation mode
        if not self.animation_enabled:
            return
        if time.ticks_diff(now, self.animation_last_frame) < self.animation_frame_ms:
            return
        hue_offset = now / 3600.0
        for x in range(self.width):
            for y in range(self.height):
                hue = hue_offset + ((x + y) / (self.width * 4))
                r, g, b = hsv_to_rgb(hue % 1.0, 1.0, 1.0)
                self.device.set_pixel(
                    x,
                    y,
                    int(r * self.animation_brightness),
                    int(g * self.animation_brightness),
                    int(b * self.animation_brightness),
                )
        self.animation_last_frame = now

    def poll_buttons(self):
        events = []
        for button in self.buttons:
            pressed = self.device.is_pressed(button)
            if pressed and button not in self._held:
                self._held.add(button)
                events.append(("press", button))
            elif not pressed and button in self._held:
                self._held.remove(button)
                events.append(("release", button))
        return events

    @property
    def held_buttons(self):
        return tuple(self._held)

    def button_name(self, button):
        return self.button_names.get(button, "?")

    def _normalize_button_combo(self, button_or_list):
        """
        Normalize button or button list to a sorted tuple of button names.

        Args:
            button_or_list: String like "A", or list/tuple like ["A", "B"]

        Returns:
            Sorted tuple of button names, e.g. ("A",) or ("A", "B")
        """
        if isinstance(button_or_list, str):
            return (button_or_list,)
        return tuple(sorted(button_or_list))

    def on_press(self, button_or_list, callback):
        """
        Register a callback for button press events.

        Args:
            button_or_list: Button name (str) or list of button names for combos
            callback: Function to call when event occurs. Called with no arguments.
        """
        combo = self._normalize_button_combo(button_or_list)
        if combo not in self._press_callbacks:
            self._press_callbacks[combo] = []
        self._press_callbacks[combo].append(callback)

    def off_press(self, button_or_list, callback):
        """
        Unregister a callback for button press events.

        Args:
            button_or_list: Button name (str) or list of button names for combos
            callback: The callback function to remove.
        """
        combo = self._normalize_button_combo(button_or_list)
        if combo in self._press_callbacks:
            try:
                self._press_callbacks[combo].remove(callback)
            except ValueError:
                pass  # Callback not in list

    def on_long_press(self, button_or_list, callback):
        """
        Register a callback for long press events.

        Long press fires once when the hold threshold is reached (like on_hold but only once).

        Args:
            button_or_list: Button name (str) or list of button names for combos
            callback: Function to call when event occurs. Called with no arguments.
        """
        combo = self._normalize_button_combo(button_or_list)
        if combo not in self._long_press_callbacks:
            self._long_press_callbacks[combo] = []
        self._long_press_callbacks[combo].append(callback)

    def off_long_press(self, button_or_list, callback):
        """
        Unregister a callback for long press events.

        Args:
            button_or_list: Button name (str) or list of button names for combos
            callback: The callback function to remove.
        """
        combo = self._normalize_button_combo(button_or_list)
        if combo in self._long_press_callbacks:
            try:
                self._long_press_callbacks[combo].remove(callback)
            except ValueError:
                pass  # Callback not in list

    def on_hold(self, button_or_list, callback):
        """
        Register a callback for hold events (periodic while held).

        Args:
            button_or_list: Button name (str) or list of button names for combos
            callback: Function to call when event occurs. Called with no arguments.
        """
        combo = self._normalize_button_combo(button_or_list)
        if combo not in self._hold_callbacks:
            self._hold_callbacks[combo] = []
        self._hold_callbacks[combo].append(callback)

    def off_hold(self, button_or_list, callback):
        """
        Unregister a callback for hold events.

        Args:
            button_or_list: Button name (str) or list of button names for combos
            callback: The callback function to remove.
        """
        combo = self._normalize_button_combo(button_or_list)
        if combo in self._hold_callbacks:
            try:
                self._hold_callbacks[combo].remove(callback)
            except ValueError:
                pass  # Callback not in list

    def _get_held_combo(self):
        """Get normalized combo of currently held buttons."""
        held_names = tuple(sorted(self.button_name(btn) for btn in self._held))
        return held_names if held_names else None

    def _trigger_callbacks(self, callbacks_dict, combo):
        """Trigger all callbacks for a given combo in reverse order (most recently added first)."""
        if combo in callbacks_dict:
            # Call handlers in reverse order (most recently added first)
            for callback in reversed(callbacks_dict[combo]):
                callback()

    def update_button_events(self, now=None):
        """
        Update button event system. Call this frequently in your main loop.

        Args:
            now: Current time in milliseconds. If None, uses time.ticks_ms()
        """
        if now is None:
            now = time.ticks_ms()

        # Poll buttons to update held state
        events = self.poll_buttons()

        # Track button press times and combos at press time
        # Also collect release events to process later (after we've used the tracking data)
        release_events = []
        for event, button in events:
            if event == "press":
                self._button_press_times[button] = now
                # Record what combo was active when this button was pressed
                # Get combo AFTER this button is added to _held (which happens in poll_buttons)
                combo_at_press = self._get_held_combo()
                self._button_combo_at_press[button] = combo_at_press if combo_at_press else (self.button_name(button),)
            elif event == "release":
                # Save release event to process later (we need the tracking data first)
                release_events.append(button)

        # Get current held combo after processing events
        current_combo = self._get_held_combo()

        # Handle hold events: if all buttons in combo are past long press threshold, trigger hold
        if current_combo:
            # Check if this is a new combo
            if current_combo != self._active_combo:
                self._active_combo = current_combo
                self._combo_start_time = now
                self._last_hold_trigger_time[current_combo] = now
                # Clear long_press tracking for new combo
                self._long_press_triggered.discard(current_combo)
            else:
                # Combo is being held - check if all buttons are past long press threshold
                all_past_threshold = True
                earliest_press_time = now

                for button in self._held:
                    if button not in self._button_press_times:
                        all_past_threshold = False
                        break
                    press_time = self._button_press_times[button]
                    if time.ticks_diff(now, press_time) < self._long_press_threshold_ms:
                        all_past_threshold = False
                        break
                    earliest_press_time = min(earliest_press_time, press_time)

                # If all buttons past threshold
                if all_past_threshold:
                    # Trigger long_press once (if not already triggered for this combo)
                    if current_combo not in self._long_press_triggered:
                        self._trigger_callbacks(self._long_press_callbacks, current_combo)
                        self._long_press_triggered.add(current_combo)

                    # Trigger hold events periodically
                    last_hold = self._last_hold_trigger_time.get(current_combo, earliest_press_time)
                    if time.ticks_diff(now, last_hold) >= self._hold_interval_ms:
                        self._trigger_callbacks(self._hold_callbacks, current_combo)
                        self._last_hold_trigger_time[current_combo] = now

        # Handle button releases: trigger press events (long_press is handled in hold section)
        for button in release_events:
            # If we're blocking events, don't process releases until all buttons are released
            if self._blocked_until_all_released:
                if not self._held:  # All buttons released
                    self._blocked_until_all_released = False
                    # Trigger pending combo release if any
                    if self._pending_combo_release:
                        combo, press_time = self._pending_combo_release
                        # Only trigger press if long_press wasn't already triggered
                        if combo not in self._long_press_triggered:
                            self._trigger_callbacks(self._press_callbacks, combo)
                        self._pending_combo_release = None
                continue

            # Get the combo that was active when this button was pressed (before cleanup)
            combo_at_press = self._button_combo_at_press.get(button)
            if not combo_at_press:
                # Clean up and continue
                if button in self._button_press_times:
                    del self._button_press_times[button]
                continue

            # Get press time before cleanup
            press_time = self._button_press_times.get(button, now)

            # Check if this was part of a combo
            if len(combo_at_press) > 1:
                # This was part of a combo
                if self._held:
                    # Other buttons still held - store for later, block further releases
                    # Find earliest press time for any button in the combo
                    earliest_press = now
                    for btn_name in combo_at_press:
                        # Find button object for this name
                        btn_obj = None
                        for k, v in self.button_names.items():
                            if v == btn_name and k in self._button_press_times:
                                btn_obj = k
                                break
                        if btn_obj:
                            earliest_press = min(earliest_press, self._button_press_times[btn_obj])

                    self._pending_combo_release = (combo_at_press, earliest_press)
                    self._blocked_until_all_released = True
                else:
                    # Last button in combo released - trigger press event only if long_press wasn't already triggered
                    if combo_at_press not in self._long_press_triggered:
                        self._trigger_callbacks(self._press_callbacks, combo_at_press)
            else:
                # Single button release - only trigger press if no other buttons were held
                # and long_press wasn't already triggered
                if not self._held and combo_at_press not in self._long_press_triggered:
                    self._trigger_callbacks(self._press_callbacks, combo_at_press)

            # Clean up tracking after we've used it
            if button in self._button_press_times:
                del self._button_press_times[button]
            if button in self._button_combo_at_press:
                del self._button_combo_at_press[button]

        # Clean up tracking for combos that are no longer active
        if not current_combo and self._active_combo:
            # Combo ended - clean up
            if self._active_combo in self._last_hold_trigger_time:
                del self._last_hold_trigger_time[self._active_combo]
            self._long_press_triggered.discard(self._active_combo)
            self._active_combo = None
            self._combo_start_time = None

    def _glyph_for(self, char):
        index = ord(char)
        if 0 <= index < len(FONT):
            return FONT[index]
        return None

    def _render_text(self, glyphs, letter_gap):
        self.device.clear()
        word_width = letter_gap * (len(glyphs) - 1)
        for _, glyph in glyphs:
            word_width += len(glyph)
        col = 0 if word_width > self.width else (self.width - word_width) // 2
        for idx, (_, glyph) in enumerate(glyphs):
            for char_x, data in enumerate(glyph):
                x = col + char_x
                if x >= self.width:
                    break
                for char_y in range(5):
                    if data & (1 << char_y):
                        y = 1 + char_y
                        r, g, b = [
                            int(c * self.brightness) for c in hsv_to_rgb(0.03 * (idx % 2), 1.0, 1.0)
                        ]
                        self.set_pixel(x, y, PIXEL_SOLID, r, g, b)
            col += len(glyph) + letter_gap
