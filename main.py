# Adapted from pi-pico-rover/main.py for our pico_unicorn module API
# For ongoing notes, see https://www.notion.so/5419a44446ef431a9dcf8a7355ca0292?v=0bc06bdada404a119e5fbece5cf7b4c3&p=eb0388e8198e4be49c3032fa9afd7f84&pm=s

import pico_unicorn
import re
import time

# import usb_midi
# import adafruit_midi
# from adafruit_midi.note_on          import NoteOn
# from adafruit_midi.note_off         import NoteOff

# midi = adafruit_midi.MIDI(midi_out=usb_midi.ports[1], out_channel=0)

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
# TODO: I'm still creating this font. Capitals are from https://www.lexaloffle.com/bbs/?tid=43321,
# it might be nicer to use some nicer inspiration though:
# https://twitter.com/shyliest/status/1555710195124371456
# https://www.lexaloffle.com/bbs/?tid=50873
font = [
	None,  # 0x00 (nul)
	None,  # 0x01 (soh)
	None,  # 0x02 (stx)
	None,  # 0x03 (etx)
	None,  # 0x04 (eot)
	None,  # 0x05 (enq)
	None,  # 0x06 (ack)
	None,  # 0x07 (bel)
	None,  # 0x08 (bs)
	None,  # 0x09 (tab)
	None,  # 0x0A (lf)
	None,  # 0x0B (vt)
	None,  # 0x0C (np)
	None,  # 0x0D (cr)
	None,  # 0x0E (so)
	None,  # 0x0F (si)
	None,  # 0x10 (dle)
	None,  # 0x11 (dc1)
	None,  # 0x12 (dc2)
	None,  # 0x13 (dc3)
	None,  # 0x14 (dc4)
	None,  # 0x15 (nak)
	None,  # 0x16 (syn)
	None,  # 0x17 (etb)
	None,  # 0x18 (can)
	None,  # 0x19 (em)
	None,  # 0x1A (eof)
	None,  # 0x1B (esc)
	None,  # 0x1C (fs)
	None,  # 0x1D (gs)
	None,  # 0x1E (rs)
	None,  # 0x1F (us)
	[0x00],  # 0x20 (space)
	[0x17],  # 0x21 !
	None,  # 0x22 "
	None,  # 0x23 #
	None,  # 0x24 $
	None,  # 0x25 %
	None,  # 0x26 &
	None,  # 0x27 '
	None,  # 0x28 (
	None,  # 0x29 )
	None,  # 0x2A *
	[0x4,0xe,0x4],  # 0x2B +
	None,  # 0x2C ,
	[0x4,0x4],  # 0x2D -
	None,  # 0x2E .
	None,  # 0x2F /
	[0x1f,0x11,0x1f],  # 0x30 0
	[0x11,0x1f,0x10],  # 0x31 1
	None,  # 0x32 2
	None,  # 0x33 3
	None,  # 0x34 4
	None,  # 0x35 5
	None,  # 0x36 6
	None,  # 0x37 7
	None,  # 0x38 8
	None,  # 0x39 9
	None,  # 0x3A :
	None,  # 0x3B ;
	None,  # 0x3C <
	None,  # 0x3D =
	None,  # 0x3E >
	None,  # 0x3F ?
	None,  # 0x40 @
	[0x1f,0x5,0x1f],              # 0x41 A
	[0x1f,0x15,0x1b],  # 0x42 B
	[0xe,0x11,0x11],  # 0x43 C
	[0x1f,0x11,0x1e],  # 0x44 D
	[0x1f,0x15,0x11],  # 0x45 E
	[0x1f,0x5,0x1],  # 0x46 F
	[0x1e,0x11,0x19],  # 0x47 G
	[0x1f,0x4,0x1f],  # 0x48 H
	[0x1f,0x0],  # 0x49 I
	[0x11,0x1f,0x1],  # 0x4A J
	[0x1f,0x4,0x1b],  # 0x4B K
	[0x1f,0x10,0x10],  # 0x4C L
	[0x1f,0x1,0x1f,0x1,0x1e ],  # 0x4D M
	[0x1f,0x1,0x1e],  # 0x4E N
	[0x1e,0x11,0xf],  # 0x4F O
	[0x1f,0x5,0x7],  # 0x50 P
	[0xe,0x19,0x16],  # 0x51 Q
	[0x1f,0x5,0x1b],  # 0x52 R
	[0x16,0x15,0xd],  # 0x53 S
	[0x1,0x1f,0x1],  # 0x54 T
	[0xf,0x10,0x1f],  # 0x55 U
	[0xf,0x10,0xf],  # 0x56 V
	[0xf,0x18,0xf,0x18,0xf],  # 0x57 W
	[0x1b,0x4,0x1b],  # 0x58 X
	[0x17,0x14,0x1f],  # 0x59 Y
	[0x19,0x15,0x13],  # 0x5A Z
	None,  # 0x5B [
	None,  # 0x5C backslash
	None,  # 0x5D ]
	None,  # 0x5E ^
	None,  # 0x5F _
	None,  # 0x60 `
	None,  # 0x61 a
	None,  # 0x62 b
	None,  # 0x63 c
	None,  # 0x64 d
	None,  # 0x65 e
	None,  # 0x66 f
	None,  # 0x67 g
	None,  # 0x68 h
	None,  # 0x69 i
	None,  # 0x6A j
	None,  # 0x6B k
	None,  # 0x6C l
	None,  # 0x6D m
	None,  # 0x6E n
	None,  # 0x6F o
	None,  # 0x70 p
	None,  # 0x71 q
	None,  # 0x72 r
	None,  # 0x73 s
	None,  # 0x74 t
	None,  # 0x75 u
	None,  # 0x76 v
	None,  # 0x77 w
	None,  # 0x78 x
	None,  # 0x79 y
	None,  # 0x7A z
]

# The Rover class initializes the device and provides a simple interface for
# responding to button clicks.
class Rover:
	def __init__(self):
		# Initialize the Pico Unicorn and clear the display.
		# Our API uses module functions, not a class instance
		#
		#   pico_unicorn.init()
		#   pico_unicorn.set_pixel(x, y, r, g, b)
		#   pico_unicorn.set_pixel_value(x, y, value)
		#   pico_unicorn.is_pressed(button)
		#   pico_unicorn.get_width()
		#   pico_unicorn.get_height()
		#   pico_unicorn.clear()
		#
		print("Initializing Pico Unicorn...")
		print("(Note: This may hang if hardware isn't connected)")
		# Try to initialize - this creates the PicoUnicorn instance
		# The constructor does all hardware setup (PIO, DMA, etc.)
		# If it hangs, the hardware may not be connected or resources are in use
		try:
			pico_unicorn.init()
			print("✓ Unicorn initialized")
		except Exception as e:
			print(f"⚠ Warning: Unicorn init failed: {e}")
			print("Continuing anyway - some functions may not work")
		except KeyboardInterrupt:
			print("⚠ Init interrupted - hardware may not be connected")
			print("Continuing anyway - some functions may not work")
		
		### Config ###
		self.brightness = DEFAULT_BRIGHTNESS  # 0-255
		# Use constants directly (always available, don't require init)
		self.w = pico_unicorn.WIDTH
		self.h = pico_unicorn.HEIGHT

		# Button constants: 0=A, 1=B, 2=X, 3=Y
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

		### Mutable state ###
		# Initialize the set of buttons that are currently held down as empty.
		# This way if any buttons are held on startup, they will just be
		# handled by the regular press handlers during the first `update` pass.
		self.held_buttons = set()
		self.is_in_combo = False
		self.is_animating = False

		### Final initialization ###
		self.write("WORK")
		print("Device initialized.")

	def play_note(self):
		pass
		# midi.send(NoteOn(60, 120))
		# time.sleep(0.1)
		# midi.send(NoteOff(60, 120))

	def write(self, text, letter_gap = 0):
		pico_unicorn.clear()
		text = disallowed_chars.sub("", text)

		word_width = letter_gap * (len(text) - 1)
		for char in text:
			word_width += len(font[ord(char)])

		col = 0 if word_width > self.w else (self.w - word_width) // 2
		for i, char in enumerate(text):
			glyph = font[ord(char)]
			for char_x, data in enumerate(glyph):
				x = col + char_x
				if x >= self.w:
					return
				for char_y in range(5):
					if not data & 1 << char_y:
						continue
					y = 1 + char_y
					r, g, b = [int(c * self.brightness) for c in hsv_to_rgb(0.03 * (i % 2), 1.0, 1.0)]
					pico_unicorn.set_pixel(x, y, r, g, b)
			col += len(glyph) + letter_gap

	def toggle_animation(self):
		self.is_animating = not self.is_animating
		if self.is_animating:
			self.brightness = ANIMATION_BRIGHTNESS
		else:
			pico_unicorn.clear()
			self.brightness = DEFAULT_BRIGHTNESS
			self.write("B+X")

	def update_animation(self):
		t = time.ticks_ms()
		if self.is_animating:  # Formerly, if time.ticks_diff(t, self.t_last_pressed) < ANIMATION_DURATION_MS:
			# Display a rainbow across Pico Unicorn
			for x in range(self.w):
				for y in range(self.h):
					r, g, b = [int(c * self.brightness) for c in hsv_to_rgb(t / 3600 + ((x + y) / self.w / 4), 1.0, 1.0)]
					pico_unicorn.set_pixel(x, y, r, g, b)
			# TODO: Only use async sleeps. Button handling should not need to wait for a sleep.
			time.sleep(1.0 / 60)
		else:
			self.is_animating = False
			pico_unicorn.clear()
			self.brightness = DEFAULT_BRIGHTNESS

	def update(self):
		if self.is_animating:
			self.update_animation()

		# Trigger event callbacks based on button state.
		for button in self.buttons:
			if (pico_unicorn.is_pressed(button) and button not in self.held_buttons):
				self.__handle_raw_press(button)
			elif (not pico_unicorn.is_pressed(button) and button in self.held_buttons):
				self.__handle_raw_release(button)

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
		# For now, we only handle two-button combos.
		if len(self.held_buttons) > 2:
			return

		self.is_in_combo = True

		# Respond to different button combos.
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

# Eventually, create a Toy class that can access some of Rover's methods.
# class Toy:

rover = Rover()
while True:
	rover.update()

