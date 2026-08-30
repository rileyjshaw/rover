import math
import time

from picounicorn import PicoUnicorn

DEFAULT_BRIGHTNESS = 128
ANIMATION_BRIGHTNESS = 255
ANIMATION_FRAME_MS = 16
RIPPLE_PIXEL_MS = 500
RIPPLE_DELAY_MS = 50
RGB_CHANNELS = 3
HSV_GREEN_TO_CYAN = 2
HSV_CYAN_TO_BLUE = 3
HSV_BLUE_TO_MAGENTA = 4

# Pixel states
PIXEL_OFF = 0
PIXEL_SOLID = 1
PIXEL_BLINKING = 2


def hsv_to_rgb(h, s, v):  # noqa: PLR0911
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
    if i == HSV_GREEN_TO_CYAN:
        return p, v, t
    if i == HSV_CYAN_TO_BLUE:
        return p, q, v
    if i == HSV_BLUE_TO_MAGENTA:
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
    [0xA, 0x1F, 0xA],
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
    [0x1F, 0x05, 0x1F],  # A
    [0x1F, 0x15, 0x1B],
    [0x0E, 0x11, 0x11],
    [0x1F, 0x11, 0x0E],
    [0x1F, 0x15, 0x11],
    [0x1F, 0x05, 0x01],
    [0xE, 0x11, 0x1D],
    [0x1F, 0x04, 0x1F],
    [0x1F, 0x00],  # I
    [0x11, 0x1F, 0x01],
    [0x1F, 0x04, 0x1B],
    [0x1F, 0x10, 0x10],
    [0x1F, 0x01, 0x1F, 0x01, 0x1E],  # M
    [0x1F, 0x01, 0x1E],
    [0x1E, 0x11, 0x0F],
    [0x1F, 0x05, 0x07],
    [0x0E, 0x19, 0x16],
    [0x1F, 0x05, 0x1B],
    [0x16, 0x15, 0x0D],
    [0x01, 0x1F, 0x01],
    [0x0F, 0x10, 0x1F],
    [0x0F, 0x10, 0x0F],
    [0x0F, 0x18, 0x0F, 0x18, 0x0F],  # W
    [0x1B, 0x04, 0x1B],
    [0x17, 0x14, 0x1F],
    [0x19, 0x15, 0x13],
    None,
    None,
    None,
    None,
    None,
    None,
    [0xC, 0x12, 0x1E],  # a
    [0x1F, 0x12, 0xC],
    [0xC, 0x12, 0x12],
    [0xC, 0x12, 0x1F],
    [0xC, 0x1A, 0x14],
    None,
    None,
    [0x1F, 0x4, 0x18],  # h
    [0x1A],
    None,
    None,
    [0x11, 0x1F, 0x10],  # l
    [0x1E, 0x4, 0x1E],  # m
    [0x1E, 0x2, 0x1C],  # n
    [0xC, 0x12, 0xC],  # o
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    [0x3, 0x14, 0xF],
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
        self._ripple_color = None
        self._ripple_start_time = None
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
        self._button_press_times = {}
        self._active_combo = None
        self._gesture_combo = None
        self._gesture_consumed = False
        self._gesture_releasing = False
        self._last_hold_trigger_time = None

        # Event callbacks: {normalized_combo: [callbacks]}
        self._press_callbacks = {}
        self._long_press_callbacks = {}
        self._hold_callbacks = {}

    def clear(self):
        """Clear all pixels (set to off state)."""
        self.device.clear()
        for i in range(len(self._pixel_buffer)):
            self._pixel_buffer[i] = [PIXEL_OFF, 0, 0, 0]

    def set_pixel(self, x, y, state, r=0, g=0, b=0):  # noqa: PLR0913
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

    def set_message(self, text, letter_gap=1, colors=(255, 0, 0)):
        """
        Set message text to display.

        Args:
            text: Text to display
            letter_gap: Gap between letters
            colors: Color specification. Default is red (255, 0, 0).
                    If a single tuple (r, g, b), uses that color for all characters.
                    If a list of (r, g, b) tuples, one per character.
        """
        filtered = []
        for char in text:
            glyph = self._glyph_for(char)
            if glyph:
                filtered.append((char, glyph))
        if not filtered:
            filtered.append((" ", self._glyph_for(" ")))
        self._message = text
        self._render_text(filtered, letter_gap, colors)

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

    @property
    def ripple_active(self):
        """Return whether an instrument-change ripple is in progress."""
        return self._ripple_start_time is not None

    def start_ripple(self, color, now=None):
        """Start a diagonally staggered ripple in the incoming instrument's color."""
        if now is None:
            now = time.ticks_ms()
        self._ripple_color = color
        self._ripple_start_time = now

    def _render_buffer(self):
        """Restore the buffered page before drawing a transient animation frame."""
        for y in range(self.height):
            for x in range(self.width):
                self._render_pixel(x, y)

    def _update_ripple(self, now):
        """Draw one frame of the current instrument-change ripple."""
        if not self.ripple_active:
            return

        elapsed_ms = max(0, time.ticks_diff(now, self._ripple_start_time))
        final_pixel_delay = (self.width + self.height - 2) * RIPPLE_DELAY_MS
        if elapsed_ms >= final_pixel_delay + RIPPLE_PIXEL_MS:
            self._ripple_color = None
            self._ripple_start_time = None
            self._render_buffer()
            return

        self._render_buffer()
        red, green, blue = self._ripple_color
        for y in range(self.height):
            for x in range(self.width):
                pixel_elapsed_ms = elapsed_ms - (x + y) * RIPPLE_DELAY_MS
                if not 0 <= pixel_elapsed_ms < RIPPLE_PIXEL_MS:
                    continue
                brightness = math.sin(math.pi * pixel_elapsed_ms / RIPPLE_PIXEL_MS)
                self.device.set_pixel(
                    x,
                    y,
                    int(red * brightness),
                    int(green * brightness),
                    int(blue * brightness),
                )

    def update(self, now=None):
        """Update display (animation or pixel states)."""
        if now is None:
            now = time.ticks_ms()

        # Update blinking pixels
        self.update_pixels(now)

        # Handle animation mode
        if not self.animation_enabled:
            self._update_ripple(now)
            return
        if time.ticks_diff(now, self.animation_last_frame) >= self.animation_frame_ms:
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
        self._update_ripple(now)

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
        self._remove_callback(self._press_callbacks, combo, callback)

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
        self._remove_callback(self._long_press_callbacks, combo, callback)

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
        self._remove_callback(self._hold_callbacks, combo, callback)

    @staticmethod
    def _remove_callback(callbacks_dict, combo, callback):
        callbacks = callbacks_dict.get(combo)
        if callbacks and callback in callbacks:
            callbacks.remove(callback)
            if not callbacks:
                del callbacks_dict[combo]

    def _get_held_combo(self):
        """Get normalized combo of currently held buttons."""
        held_names = tuple(sorted(self.button_name(btn) for btn in self._held))
        return held_names if held_names else None

    def _trigger_callbacks(self, callbacks_dict, combo):
        """Trigger the most recent callback for a given combo (most recently added first)."""
        if callbacks_dict.get(combo):
            callbacks_dict[combo][-1]()

    def _reset_button_gesture(self):
        self._button_press_times.clear()
        self._active_combo = None
        self._gesture_combo = None
        self._gesture_consumed = False
        self._gesture_releasing = False
        self._last_hold_trigger_time = None

    def _record_button_events(self, events, now):
        pressed_buttons = []
        released_buttons = []
        for event, button in events:
            if event == "press":
                self._button_press_times[button] = now
                pressed_buttons.append(button)
            elif event == "release":
                released_buttons.append(button)

        if pressed_buttons:
            pressed_names = {self.button_name(button) for button in pressed_buttons}
            previous_names = set(self._gesture_combo or ())
            self._gesture_combo = tuple(sorted(previous_names | pressed_names))
        return bool(released_buttons)

    def _update_held_gesture(self, current_combo, now):
        if current_combo != self._active_combo:
            self._active_combo = current_combo
            self._last_hold_trigger_time = now

        all_past_threshold = all(
            button in self._button_press_times
            and time.ticks_diff(now, self._button_press_times[button])
            >= self._long_press_threshold_ms
            for button in self._held
        )
        if not all_past_threshold:
            return

        if not self._gesture_consumed:
            self._trigger_callbacks(self._long_press_callbacks, current_combo)
            self._gesture_consumed = True
        if time.ticks_diff(now, self._last_hold_trigger_time) >= self._hold_interval_ms:
            self._trigger_callbacks(self._hold_callbacks, current_combo)
            self._last_hold_trigger_time = now

    def update_button_events(self, now=None):
        """
        Update button event system. Call this frequently in your main loop.

        Args:
            now: Current time in milliseconds. If None, uses time.ticks_ms()
        """
        if now is None:
            now = time.ticks_ms()

        events = self.poll_buttons()
        buttons_released = self._record_button_events(events, now)
        current_combo = self._get_held_combo()

        # Once any button is released, wait for the whole gesture to end. This
        # prevents a combo from degrading into an unrelated single-button event.
        if buttons_released and current_combo:
            self._gesture_releasing = True

        if current_combo and not self._gesture_releasing:
            self._update_held_gesture(current_combo, now)

        if buttons_released and not current_combo:
            if not self._gesture_consumed and self._gesture_combo:
                self._trigger_callbacks(self._press_callbacks, self._gesture_combo)
            self._reset_button_gesture()

    def _glyph_for(self, char):
        index = ord(char)
        if 0 <= index < len(FONT):
            return FONT[index]
        return None

    def _render_text(self, glyphs, letter_gap, colors):
        """
        Render text glyphs with specified colors.

        Args:
            glyphs: List of (char, glyph) tuples
            letter_gap: Gap between letters
            colors: If a tuple (r, g, b), uses that color for all characters.
                    If a list of (r, g, b) tuples, one per character.
        """
        self.clear()
        word_width = letter_gap * (len(glyphs) - 1)
        for _, glyph in glyphs:
            word_width += len(glyph)
        col = 0 if word_width > self.width else (self.width - word_width) // 2
        for idx, (_, glyph) in enumerate(glyphs):
            # Determine color for this character
            if isinstance(colors, tuple) and len(colors) == RGB_CHANNELS:
                # Single color for all characters
                r, g, b = [int(c * self.brightness / 255.0) for c in colors]
            elif isinstance(colors, list) and idx < len(colors):
                # Per-character colors
                color = colors[idx]
                if isinstance(color, tuple) and len(color) == RGB_CHANNELS:
                    r, g, b = [int(c * self.brightness / 255.0) for c in color]
                else:
                    # Invalid color in list, use red as fallback
                    r, g, b = [int(c * self.brightness / 255.0) for c in (255, 0, 0)]
            else:
                # Invalid colors format, use red as fallback
                r, g, b = [int(c * self.brightness / 255.0) for c in (255, 0, 0)]

            for char_x, data in enumerate(glyph):
                x = col + char_x
                if x >= self.width:
                    break
                for char_y in range(5):
                    if data & (1 << char_y):
                        y = 1 + char_y
                        self.set_pixel(x, y, PIXEL_SOLID, r, g, b)
            col += len(glyph) + letter_gap
