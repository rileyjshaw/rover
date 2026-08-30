# Rover

Rover is a BLE MIDI sequencer multitool made with Raspberry Pi Pico W. You can make your own without soldering.

## Parts list

- [Raspberry Pi Pico W with headers](https://shop.pimoroni.com/products/raspberry-pi-pico-w?variant=40059369652307)
- [Pimoroni Pico Unicorn Pack](https://shop.pimoroni.com/products/pico-unicorn-pack?variant=32369501306963)

## The sequencers

Rover runs all sequencers at once from a shared clock, with one clock step per sixteenth note. Changing the visible sequencer only changes which one you are editing; the others continue to play. Each sequencer sends on its own MIDI channel.

In every sequencer, press **X** or **Y** to move the cursor right or down, and hold either button to move left or up. Press **A + B** together to start or stop playback, and hold **X + Y** to move to the next sequencer.

Hold **A + B** to open the global settings. Use **X** and **Y** to change the selected setting, press **A** to switch to the next setting, and press **B** to exit.

### Red: step sequencer

Each row is an independent 16-step pattern with a fixed drum note. The columns are sixteenth notes; the seven rows play MIDI notes 47, 45, 43, 42, 40, 38, and 36 from top to bottom.

Press **A** to cycle the selected cell through off, hit, and blinking loop-end states. A hit plays when its row's playhead reaches it. A loop-end cell sends that row back to the first column, so every row can have a different pattern length. Press **B** to clear the current row, hold **A** to turn off the selected cell, or hold **B** to clear the entire sequencer.

### Blue: probability sequencer

Each column represents one ascending note in the current global scale. Its row sets the chance that the note will play on each sixteenth note: from top to bottom the probabilities are 1/64, 1/32, 1/16, 1/8, 1/4, 1/2, and always. Every populated column gets an independent roll, so several notes can fire together as a chord.

Press **A** to place a point in the selected column, replacing any point already there. Press **B** to clear that column, or hold **B** to clear every column.

### Green: binary pulse sequencer

Each row defines an independent repeating note. The eight pixels left of the divider encode an unsigned binary interval, most-significant bit first; a value of _n_ plays once every _n_ sixteenth notes, while zero disables the row. The seven pixels to the right encode the MIDI note from 0–127 in the same way.

Press **A** to toggle the selected bit. Press **B** to reset the current row to an interval of zero and its default note (MIDI 32–38 from top to bottom), or hold **B** to reset every row. The cursor skips the divider automatically.

### Purple: polyrhythm sequencer

Purple treats the whole 16 × 7 grid as one 112-step path, read left to right and then top to bottom. Blinking loop-end cells divide that path into independent sequences. Each sequence loops at its own length and plays MIDI note 60 (middle C) on its active cells, creating overlapping rhythms that continually move in and out of phase.

Press **A** to cycle the selected cell through off, hit, and blinking loop-end states. Press **B** to clear the current row, hold **A** to turn off the selected cell, or hold **B** to clear the entire sequencer.

## License

MIT. This project integrates code from:

- [MicroPython](https://github.com/micropython/micropython) (MIT)
- [Pimoroni Pico libraries](https://github.com/pimoroni/pimoroni-pico) (MIT)
- [rppicomidi/ble-midi2usbhost](https://github.com/rppicomidi/ble-midi2usbhost) (MIT)

## References

- [MicroPython Documentation](https://docs.micropython.org/)
- [MicroPython C Modules Guide](https://docs.micropython.org/en/latest/develop/cmodules.html)
- [Pimoroni Pico Documentation](https://github.com/pimoroni/pimoroni-pico)
