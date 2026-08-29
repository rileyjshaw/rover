from lib.instruments.blue_instrument import BlueInstrument
from lib.instruments.green_instrument import GreenInstrument
from lib.instruments.purple_instrument import PurpleInstrument
from lib.instruments.red_instrument import RedInstrument
from lib.midi_tools import MidiController
from lib.rover import Rover
from lib.unicorn_display import UnicornDisplay


def main():
    """Initialize and run the MIDI sequencer instruments system."""
    # Initialize display and MIDI
    display = UnicornDisplay()
    midi = MidiController()
    midi.ensure_initialized()

    # Create Rover controller
    rover = Rover(display, midi)

    # Create and register instruments
    red_instrument = RedInstrument(display=display, midi=midi)
    blue_instrument = BlueInstrument(display=display, midi=midi)
    green_instrument = GreenInstrument(display=display, midi=midi)
    purple_instrument = PurpleInstrument(display=display, midi=midi)

    rover.add_instrument(red_instrument)
    rover.add_instrument(blue_instrument)
    rover.add_instrument(green_instrument)
    rover.add_instrument(purple_instrument)

    # Load first instrument
    rover.load(0)

    # Start playing automatically
    rover.play()

    # Start main loop
    rover.run()


if __name__ == "__main__":
    main()
