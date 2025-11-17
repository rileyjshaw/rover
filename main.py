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
    red_instrument = RedInstrument(display=display, midi=midi, channel=0)
    green_instrument = GreenInstrument(display=display, midi=midi, channel=1)
    purple_instrument = PurpleInstrument(display=display, midi=midi, channel=2)

    rover.add_instrument(red_instrument)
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
