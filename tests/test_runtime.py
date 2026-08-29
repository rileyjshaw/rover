# ruff: noqa: E402, I001, PT009

import sys
import time
import types
import unittest


_NOW = [0]


def _ticks_ms():
    return _NOW[0]


if not hasattr(time, "ticks_ms"):
    time.ticks_ms = _ticks_ms
    time.ticks_diff = lambda left, right: left - right
    time.ticks_add = lambda value, delta: value + delta


class FakePicoUnicorn:
    BUTTON_A = "button_a"
    BUTTON_B = "button_b"
    BUTTON_X = "button_x"
    BUTTON_Y = "button_y"

    def __init__(self):
        self.pressed = set()
        self.pixels = {}

    def get_width(self):
        return 16

    def get_height(self):
        return 7

    def clear(self):
        self.pixels = {}

    def set_pixel(self, x, y, r, g, b):
        self.pixels[(x, y)] = (r, g, b)

    def is_pressed(self, button):
        return button in self.pressed


fake_midi_module = types.ModuleType("midi")
fake_midi_module.sent = []
fake_midi_module.init = lambda: None
fake_midi_module.is_connected = lambda: True
fake_midi_module.send = fake_midi_module.sent.append
fake_midi_module.receive = lambda: None

fake_picounicorn_module = types.ModuleType("picounicorn")
fake_picounicorn_module.PicoUnicorn = FakePicoUnicorn
sys.modules.setdefault("midi", fake_midi_module)
sys.modules.setdefault("picounicorn", fake_picounicorn_module)

from lib.instrument import Instrument
from lib.instruments.red_instrument import RedInstrument
from lib.midi_tools import MidiController
from lib.rover import Rover
from lib.sequencer import SequencerClock
from lib.unicorn_display import UnicornDisplay


class FakeMidiController:
    def __init__(self):
        self.notes = []

    def update(self, _now=None):
        return None

    def set_channel(self, channel):
        self.channel = channel

    def play_note(self, note, velocity=None, duration_ms=None):
        self.notes.append((self.channel, note, velocity, duration_ms))


class TestInstrument(Instrument):
    def __init__(self, display, midi):
        super().__init__(display, midi)
        self.render_count = 0
        self.update_count = 0
        self.play_count = 0
        self.stop_count = 0

    def on_play(self):
        self.play_count += 1

    def on_stop(self):
        self.stop_count += 1

    def update(self, now):
        super().update(now)
        self.update_count += 1

    def render(self, _now):
        self.render_count += 1


class DisplayHarness:
    def setUp(self):
        _NOW[0] = 0
        self.display = UnicornDisplay()

    def set_buttons(self, names, now):
        _NOW[0] = now
        name_to_button = {
            "A": self.display.device.BUTTON_A,
            "B": self.display.device.BUTTON_B,
            "X": self.display.device.BUTTON_X,
            "Y": self.display.device.BUTTON_Y,
        }
        self.display.device.pressed = {name_to_button[name] for name in names}
        self.display.update_button_events(now)


class DisplayTestCase(DisplayHarness, unittest.TestCase):
    def test_combo_released_together_fires_once(self):
        calls = []
        self.display.on_press(("A", "B"), lambda: calls.append("press"))

        self.set_buttons(("A", "B"), 0)
        self.set_buttons((), 10)

        self.assertEqual(calls, ["press"])

    def test_combo_released_separately_fires_once(self):
        calls = []
        self.display.on_press(("A", "B"), lambda: calls.append("press"))

        self.set_buttons(("A", "B"), 0)
        self.set_buttons(("B",), 10)
        self.set_buttons((), 20)

        self.assertEqual(calls, ["press"])

    def test_long_press_consumes_short_press_and_repeats_hold(self):
        long_calls = []
        hold_calls = []
        press_calls = []
        self.display.on_long_press("X", lambda: long_calls.append("long"))
        self.display.on_hold("X", lambda: hold_calls.append("hold"))
        self.display.on_press("X", lambda: press_calls.append("press"))

        self.set_buttons(("X",), 0)
        self.set_buttons(("X",), 501)
        self.set_buttons(("X",), 601)
        self.set_buttons((), 602)

        self.assertEqual(long_calls, ["long"])
        self.assertEqual(hold_calls, ["hold", "hold"])
        self.assertEqual(press_calls, [])


class RoverTestCase(DisplayHarness, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.midi = FakeMidiController()
        self.rover = Rover(self.display, self.midi, bpm=120)
        self.first = TestInstrument(self.display, self.midi)
        self.second = TestInstrument(self.display, self.midi)
        self.rover.add_instrument(self.first)
        self.rover.add_instrument(self.second)
        self.rover.load(0)

    def test_play_menu_auto_close_never_strands_cursor_handler(self):
        self.set_buttons(("A", "B"), 0)
        self.set_buttons((), 10)
        self.assertTrue(self.rover.is_playing)
        self.assertTrue(self.rover.menu_active)

        self.rover.update(1010)
        self.assertFalse(self.rover.menu_active)
        self.set_buttons(("X",), 1020)
        self.set_buttons((), 1030)
        self.assertEqual(self.first.cursor_x, 1)

        self.set_buttons(("A", "B"), 1100)
        self.set_buttons((), 1110)
        self.assertFalse(self.rover.is_playing)
        self.rover.update(2110)
        self.set_buttons(("X",), 2120)
        self.set_buttons((), 2130)
        self.assertEqual(self.first.cursor_x, 2)

    def test_back_from_settings_restores_cursor_handler(self):
        self.set_buttons(("A", "B"), 0)
        self.set_buttons(("A", "B"), 501)
        self.set_buttons((), 502)
        self.assertEqual(self.rover.menu_type, "global_settings")

        self.set_buttons(("B",), 600)
        self.set_buttons((), 610)
        self.assertFalse(self.rover.menu_active)
        self.set_buttons(("X",), 620)
        self.set_buttons((), 630)
        self.assertEqual(self.first.cursor_x, 1)

    def test_switching_instruments_unloads_previous_handlers(self):
        self.rover.play(0)
        self.rover.next_instrument()

        self.assertFalse(self.first.is_loaded)
        self.assertTrue(self.second.is_loaded)
        self.assertTrue(self.first.is_playing)
        self.assertTrue(self.second.is_playing)
        self.assertEqual(self.first.play_count, 1)
        self.assertEqual(self.second.play_count, 1)
        self.assertEqual(len(self.display._press_callbacks[("X",)]), 1)

        self.set_buttons(("X",), 0)
        self.set_buttons((), 10)
        self.assertEqual(self.first.cursor_x, 0)
        self.assertEqual(self.second.cursor_x, 1)

    def test_all_instruments_update_while_only_current_instrument_renders(self):
        self.rover.play(0)
        self.rover.update(0)

        self.assertEqual(self.first.update_count, 1)
        self.assertEqual(self.second.update_count, 1)
        self.assertEqual(self.first.render_count, 1)
        self.assertEqual(self.second.render_count, 0)

    def test_all_instruments_stop_together(self):
        self.rover.play(0)
        self.rover.stop()

        self.assertFalse(self.first.is_playing)
        self.assertFalse(self.second.is_playing)
        self.assertEqual(self.first.stop_count, 1)
        self.assertEqual(self.second.stop_count, 1)

    def test_registration_order_assigns_midi_channels(self):
        self.assertEqual(self.first.channel, 0)
        self.assertEqual(self.second.channel, 1)

    def test_each_sequencer_plays_on_its_ordered_channel(self):
        display = UnicornDisplay()
        midi = FakeMidiController()
        rover = Rover(display, midi, bpm=120)
        first = RedInstrument(display, midi, channel=9)
        second = RedInstrument(display, midi, channel=9)
        first.pattern[0][0] = 1
        second.pattern[0][0] = 1
        rover.add_instrument(first)
        rover.add_instrument(second)
        rover.load(0)

        rover.play(0)
        rover.update(0)

        self.assertEqual(
            midi.notes,
            [(0, 47, 100, 100), (1, 47, 100, 100)],
        )

    def test_reopening_then_exiting_menu_leaves_no_override_behind(self):
        self.rover.open_global_settings()
        self.rover.open_global_settings()
        self.rover.exit_menu()

        self.set_buttons(("X",), 0)
        self.set_buttons((), 10)
        self.assertEqual(self.first.cursor_x, 1)


class SequencerClockTestCase(unittest.TestCase):
    def test_step_boundaries_are_derived_from_absolute_elapsed_time(self):
        clock = SequencerClock(bpm=120, steps_per_beat=4)
        clock.start(1000)

        self.assertEqual(clock.get_current_step(1124), 0)
        self.assertEqual(clock.get_current_step(1125), 1)
        self.assertEqual(clock.get_current_step(2999), 15)
        self.assertEqual(clock.get_current_step(3000), 0)

    def test_pause_resume_preserves_fractional_step_phase(self):
        clock = SequencerClock(bpm=120, steps_per_beat=4)
        clock.start(1000)
        clock.pause(1180)

        self.assertEqual(clock.get_current_step(4000), 1)
        clock.resume(5000)
        self.assertEqual(clock.get_current_step(5069), 1)
        self.assertEqual(clock.get_current_step(5070), 2)

    def test_tempo_change_preserves_fractional_step_phase(self):
        clock = SequencerClock(bpm=120, steps_per_beat=4)
        clock.start(1000)
        clock.set_bpm(60, now=1180)

        self.assertEqual(clock.get_current_step(1319), 1)
        self.assertEqual(clock.get_current_step(1320), 2)

    def test_long_run_has_no_cumulative_interval_drift(self):
        clock = SequencerClock(bpm=70, steps_per_beat=4)
        clock.start(0)

        self.assertEqual(clock.get_step_count(10 * 60 * 1000), 2800)


class InstrumentTimingTestCase(DisplayHarness, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.midi = FakeMidiController()
        self.instrument = RedInstrument(self.display, self.midi)
        self.instrument.clock = SequencerClock(bpm=120)
        self.instrument._on_load()
        self.instrument.clock.start(0)
        self.instrument._on_play()

    def test_playheads_resynchronize_after_skipped_updates(self):
        self.instrument.update(0)
        self.instrument.update(375)

        self.assertEqual(self.instrument.row_positions, [3] * 7)
        self.assertEqual(self.instrument.clock.current_step, 3)


class MidiControllerTestCase(unittest.TestCase):
    def setUp(self):
        _NOW[0] = 0
        fake_midi_module.sent.clear()

    def test_note_off_uses_the_channel_that_started_the_note(self):
        controller = MidiController(channel=2)
        controller.ensure_initialized()
        controller.play_note(60, duration_ms=100)
        controller.set_channel(7)
        controller.update(100)

        self.assertEqual(fake_midi_module.sent[0], bytes([0x92, 60, 100]))
        self.assertEqual(fake_midi_module.sent[1], bytes([0x82, 60, 0]))


if __name__ == "__main__":
    unittest.main()
