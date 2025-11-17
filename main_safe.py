# Safe version that skips init() if it hangs
# Use this if main.py hangs on pico_unicorn.init()

import pico_unicorn
import re
import time

ANIMATION_DURATION_MS = 5000
DEFAULT_BRIGHTNESS = 128
ANIMATION_BRIGHTNESS = 255

# From CPython Lib/colorsys.py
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
	if i == 5:
		return v, p, q

disallowed_chars = re.compile('[^A-Z01! +-]+')

# Font data (same as main.py)
font = [
	None, None, None, None, None, None, None, None,
	None, None, None, None, None, None, None, None,
	None, None, None, None, None, None, None, None,
	None, None, None, None, None, None, None, None,
	[0x00],  # space
	[0x17],  # !
	None, None, None, None, None, None, None, None,
	None, [0x4,0xe,0x4],  # +
	None, [0x4,0x4],  # -
	None, None, None, None, None, None, None, None,
	None, None, None, None, None, None, None, None,
	None, None, None, None, None, None, None, None,
	None, None, None, None, None, None, None, None,
	None, [0x1f,0x5,0x1f],  # A
	[0x1f,0x15,0x1b],  # B
	[0xe,0x11,0x11],  # C
	[0x1f,0x11,0x1e],  # D
	[0x1f,0x15,0x11],  # E
	[0x1f,0x5,0x1],  # F
	[0x1e,0x11,0x19],  # G
	[0x1f,0x4,0x1f],  # H
	[0x1f,0x0],  # I
	[0x11,0x1f,0x1],  # J
	[0x1f,0x4,0x1b],  # K
	[0x1f,0x10,0x10],  # L
	[0x1f,0x1,0x1f,0x1,0x1e],  # M
	[0x1f,0x1,0x1e],  # N
	[0x1e,0x11,0xf],  # O
	[0x1f,0x5,0x7],  # P
	[0xe,0x19,0x16],  # Q
	[0x1f,0x5,0x1b],  # R
	[0x16,0x15,0xd],  # S
	[0x1,0x1f,0x1],  # T
	[0xf,0x10,0x1f],  # U
	[0xf,0x10,0xf],  # V
	[0xf,0x18,0xf,0x18,0xf],  # W
	[0x1b,0x4,0x1b],  # X
	[0x17,0x14,0x1f],  # Y
	[0x19,0x15,0x13],  # Z
]

class Rover:
	def __init__(self):
		print("Initializing Rover...")
		
		# Try to initialize - uncomment the next line if you know hardware is connected
		# Or set INIT_HARDWARE = True at the top of this file
		INIT_HARDWARE = False  # Set to True if hardware is connected
		
		if INIT_HARDWARE:
			print("Attempting hardware initialization...")
			try:
				pico_unicorn.init()
				print("✓ Unicorn initialized")
			except Exception as e:
				print(f"⚠ Init failed: {e}")
				print("Continuing without hardware...")
		else:
			# SKIP init() to avoid hang - set INIT_HARDWARE = True if hardware is connected
			print("⚠ Skipping pico_unicorn.init() - set INIT_HARDWARE = True if hardware connected")
		
		self.brightness = DEFAULT_BRIGHTNESS
		# Use constants directly (always available, don't require init)
		self.w = pico_unicorn.WIDTH
		self.h = pico_unicorn.HEIGHT

		self.BUTTON_A = pico_unicorn.BUTTON_A
		self.BUTTON_B = pico_unicorn.BUTTON_B
		self.BUTTON_X = pico_unicorn.BUTTON_X
		self.BUTTON_Y = pico_unicorn.BUTTON_Y
		
		self.buttons = [self.BUTTON_A, self.BUTTON_B, self.BUTTON_X, self.BUTTON_Y]
		self.button_names = {
			self.BUTTON_A: "A",
			self.BUTTON_B: "B",
			self.BUTTON_X: "X",
			self.BUTTON_Y: "Y",
		}

		self.held_buttons = set()
		self.is_in_combo = False
		self.is_animating = False

		# Skip write() since init() wasn't called
		print("Device initialized (without hardware init)")

	def write(self, text, letter_gap = 0):
		try:
			pico_unicorn.clear()
		except:
			pass
		text = disallowed_chars.sub("", text)

		word_width = letter_gap * (len(text) - 1)
		for char in text:
			if font[ord(char)]:
				word_width += len(font[ord(char)])

		col = 0 if word_width > self.w else (self.w - word_width) // 2
		for i, char in enumerate(text):
			glyph = font[ord(char)]
			if not glyph:
				continue
			for char_x, data in enumerate(glyph):
				x = col + char_x
				if x >= self.w:
					return
				for char_y in range(5):
					if not data & 1 << char_y:
						continue
					y = 1 + char_y
					r, g, b = [int(c * self.brightness) for c in hsv_to_rgb(0.03 * (i % 2), 1.0, 1.0)]
					try:
						pico_unicorn.set_pixel(x, y, r, g, b)
					except:
						pass
			col += len(glyph) + letter_gap

	def toggle_animation(self):
		self.is_animating = not self.is_animating
		if self.is_animating:
			self.brightness = ANIMATION_BRIGHTNESS
		else:
			try:
				pico_unicorn.clear()
			except:
				pass
			self.brightness = DEFAULT_BRIGHTNESS
			self.write("B+X")

	def update_animation(self):
		t = time.ticks_ms()
		if self.is_animating:
			for x in range(self.w):
				for y in range(self.h):
					r, g, b = [int(c * self.brightness) for c in hsv_to_rgb(t / 3600 + ((x + y) / self.w / 4), 1.0, 1.0)]
					try:
						pico_unicorn.set_pixel(x, y, r, g, b)
					except:
						pass
			time.sleep(1.0 / 60)
		else:
			self.is_animating = False
			try:
				pico_unicorn.clear()
			except:
				pass
			self.brightness = DEFAULT_BRIGHTNESS

	def update(self):
		if self.is_animating:
			self.update_animation()

		for button in self.buttons:
			try:
				pressed = pico_unicorn.is_pressed(button)
				if pressed and button not in self.held_buttons:
					self.__handle_raw_press(button)
				elif not pressed and button in self.held_buttons:
					self.__handle_raw_release(button)
			except:
				pass

	def __handle_raw_press(self, button):
		self.held_buttons.add(button)
		if len(self.held_buttons) > 1:
			self.handle_combo_press(button)

	def __handle_raw_release(self, button):
		self.held_buttons.remove(button)
		if len(self.held_buttons) == 0:
			if self.is_in_combo:
				self.is_in_combo = False
			else:
				self.handle_single_press(button)

	def handle_single_press(self, button):
		self.write(self.button_names[button])

	def handle_combo_press(self, _latest_button):
		if len(self.held_buttons) > 2:
			return

		self.is_in_combo = True

		if self.BUTTON_A in self.held_buttons:
			if self.BUTTON_B in self.held_buttons:
				self.write("A+B")
			elif self.BUTTON_X in self.held_buttons:
				self.write("A+X")
			elif self.BUTTON_Y in self.held_buttons:
				self.write("A+Y")
		elif self.BUTTON_B in self.held_buttons:
			if self.BUTTON_X in self.held_buttons:
				self.toggle_animation()
			elif self.BUTTON_Y in self.held_buttons:
				self.write("B+Y")
		elif self.BUTTON_X in self.held_buttons:
			if self.BUTTON_Y in self.held_buttons:
				self.write("X+Y")

rover = Rover()
while True:
	rover.update()

