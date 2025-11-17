import time

from picounicorn import PicoUnicorn


DEFAULT_BRIGHTNESS = 128
ANIMATION_BRIGHTNESS = 255
ANIMATION_FRAME_MS = 16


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
    None, None, None, None, None, None, None, None,
    None, None, None, None, None, None, None, None,
    None, None, None, None, None, None, None, None,
    None, None, None, None, None, None, None, None,
    [0x00], [0x17], None, None, None, None, None, None,
    None, None, None, [0x04, 0x0E, 0x04], None, [0x04, 0x04], None, None,
    [0x1F, 0x11, 0x1F], [0x11, 0x1F, 0x10], None, None, None, None, None, None,
    None, None, None, None, None, None, None, None,
    None, [0x1F, 0x05, 0x1F], [0x1F, 0x15, 0x1B], [0x0E, 0x11, 0x11],
    [0x1F, 0x11, 0x1E], [0x1F, 0x15, 0x11], [0x1F, 0x05, 0x01], [0x1E, 0x11, 0x19],
    [0x1F, 0x04, 0x1F], [0x1F, 0x00], [0x11, 0x1F, 0x01], [0x1F, 0x04, 0x1B],
    [0x1F, 0x10, 0x10], [0x1F, 0x01, 0x1F, 0x01, 0x1E], [0x1F, 0x01, 0x1E], [0x1E, 0x11, 0x0F],
    [0x1F, 0x05, 0x07], [0x0E, 0x19, 0x16], [0x1F, 0x05, 0x1B], [0x16, 0x15, 0x0D],
    [0x01, 0x1F, 0x01], [0x0F, 0x10, 0x1F], [0x0F, 0x10, 0x0F], [0x0F, 0x18, 0x0F, 0x18, 0x0F],
    [0x1B, 0x04, 0x1B], [0x17, 0x14, 0x1F], [0x19, 0x15, 0x13], None, None, None, None, None,
    None, None, None, None, None, None, None, None,
    None, None, None, None, None, None, None, None,
    None, None, None, None, None, None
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
        self.set_message("READY")

    def clear(self):
        self.device.clear()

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
        self.device.clear()
        for x in range(start, start + slot_width):
            for y in range(self.height):
                self.device.set_pixel(x, y, r, g, b)

    def update(self, now=None):
        if not self.animation_enabled:
            return
        if now is None:
            now = time.ticks_ms()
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
                            int(c * self.brightness)
                            for c in hsv_to_rgb(0.03 * (idx % 2), 1.0, 1.0)
                        ]
                        self.device.set_pixel(x, y, r, g, b)
            col += len(glyph) + letter_gap

