# ruff: noqa: E402, I001, PT009

import sys
import time
import types
import unittest
from pathlib import Path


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

from lib.colors import COLOR_BLUE, COLOR_GREEN
from lib.instrument import Instrument
from lib.instruments.blue_instrument import PLAY_MASKS, BlueInstrument
from lib.instruments.red_instrument import RedInstrument
from lib.midi_tools import NOTE_END_HOLD, NOTE_END_OFF, MidiController
from lib.rover import Rover
from lib.sequencer import SequencerClock
from lib.unicorn_display import UnicornDisplay


class FakeMidiController:
    def __init__(self):
        self.notes = []
        self.note_end_mode = NOTE_END_OFF
        self.release_count = 0

    def update(self, _now=None):
        return None

    def set_channel(self, channel):
        self.channel = channel

    def play_note(self, note, velocity=None, duration_ms=None):
        self.notes.append((self.channel, note, velocity, duration_ms))

    def set_note_end_mode(self, mode):
        self.note_end_mode = mode

    def release_all_notes(self):
        self.release_count += 1


class TestInstrument(Instrument):
    color = COLOR_GREEN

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
    def test_ripple_staggers_diagonals_and_restores_buffer(self):
        color = (10, 20, 30)
        self.display.set_pixel(0, 0, 1, 1, 2, 3)
        self.display.start_ripple(color, now=0)

        self.display.update(250)
        self.assertTrue(self.display.ripple_active)
        self.assertEqual(self.display.device.pixels[(0, 0)], color)
        self.assertEqual(self.display.device.pixels[(5, 0)], (0, 0, 0))

        self.display.update(300)
        self.assertEqual(self.display.device.pixels[(1, 0)], color)
        self.assertEqual(self.display.device.pixels[(0, 1)], color)

        self.display.update(1550)
        self.assertFalse(self.display.ripple_active)
        self.assertEqual(self.display.device.pixels[(0, 0)], (1, 2, 3))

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

    def test_first_instrument_ripples_on_boot(self):
        self.assertTrue(self.display.ripple_active)

        self.rover.update(250)

        self.assertEqual(self.display.device.pixels[(0, 0)], COLOR_GREEN)

    def test_each_instrument_change_restarts_ripple_in_incoming_color(self):
        self.second.color = COLOR_BLUE
        _NOW[0] = 100

        self.rover.next_instrument()
        self.rover.update(350)

        self.assertTrue(self.display.ripple_active)
        self.assertEqual(self.display.device.pixels[(0, 0)], COLOR_BLUE)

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

    def test_note_end_settings_page_switches_between_off_and_hold(self):
        self.rover.open_global_settings()
        self.rover.cycle_settings_page()
        self.rover.cycle_settings_page()

        self.assertEqual(self.display._message, NOTE_END_OFF)

        self.rover.settings_x_action()
        self.assertEqual(self.rover.note_end_mode, NOTE_END_HOLD)
        self.assertEqual(self.midi.note_end_mode, NOTE_END_HOLD)
        self.assertEqual(self.display._message, NOTE_END_HOLD)

        self.rover.settings_y_action()
        self.assertEqual(self.rover.note_end_mode, NOTE_END_OFF)
        self.assertEqual(self.midi.note_end_mode, NOTE_END_OFF)

    def test_stopping_releases_sounding_notes(self):
        self.rover.play(0)

        self.rover.stop()

        self.assertEqual(self.midi.release_count, 1)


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


class BlueInstrumentTestCase(DisplayHarness, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.midi = FakeMidiController()
        self.random_values = []

        def randbits(bits):
            self.assertEqual(bits, 6)
            return self.random_values.pop(0)

        self.instrument = BlueInstrument(self.display, self.midi, randbits=randbits)
        self.instrument.clock = SequencerClock(bpm=120)
        self.instrument._on_load()
        self.instrument.clock.start(0)
        self.instrument._on_play()

    def test_a_replaces_the_point_in_a_column_and_b_clears_it(self):
        self.instrument.set_cursor_position(3, 5)
        self.instrument.on_press_a()
        self.instrument.set_cursor_position(3, 1)
        self.instrument.on_press_a()

        self.assertEqual(self.instrument.points[3], 1)
        self.assertEqual(sum(point is not None for point in self.instrument.points), 1)

        self.instrument.on_press_b()
        self.assertIsNone(self.instrument.points[3])

    def test_long_b_clears_every_column(self):
        self.instrument.points[0] = 6
        self.instrument.points[15] = 0

        self.instrument.on_long_press_b()

        self.assertEqual(self.instrument.points, [None] * 16)

    def test_each_point_gets_an_independent_masked_trial(self):
        self.instrument.points[:5] = [6, 5, 5, 0, 0]
        self.random_values[:] = [63, 0, 1, 0, 1]

        self.instrument.update(0)

        self.assertEqual(
            self.midi.notes,
            [
                (0, 65, 100, 100),
                (0, 67, 100, 100),
                (0, 70, 100, 100),
            ],
        )
        self.assertEqual(self.random_values, [])

    def test_row_masks_have_the_requested_probabilities(self):
        hit_counts = [
            sum((random_value & mask) == 0 for random_value in range(64)) for mask in PLAY_MASKS
        ]

        self.assertEqual(hit_counts, [1, 2, 4, 8, 16, 32, 64])

    def test_no_points_consume_no_randomness_and_play_no_notes(self):
        self.instrument.update(0)

        self.assertEqual(self.random_values, [])
        self.assertEqual(self.midi.notes, [])

    def test_current_rover_scale_controls_column_notes(self):
        rover = Rover(self.display, self.midi, bpm=120)
        instrument = BlueInstrument(self.display, self.midi, randbits=lambda _bits: 0)
        rover.scale_key_index = 0
        rover.scale_type_index = 0
        rover.add_instrument(instrument)
        instrument.points[7] = 6

        rover.play(0)
        rover.update(0)

        self.assertEqual(self.midi.notes, [(0, 72, 100, 100)])

    def test_skipped_clock_steps_get_distinct_trials(self):
        self.instrument.points[0] = 5
        self.random_values[:] = [1]
        self.instrument.update(0)
        self.random_values[:] = [0, 1, 0]

        self.instrument.update(375)

        self.assertEqual(len(self.midi.notes), 2)
        self.assertEqual(self.random_values, [])


class UploadScriptTestCase(unittest.TestCase):
    def test_upload_script_recursively_copies_library_tree(self):
        project_root = Path(__file__).resolve().parents[1]
        upload_script = (project_root / "upload.sh").read_text()

        self.assertIn('fs cp -r "$SCRIPT_DIR/lib" :', upload_script)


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

    def test_hold_releases_the_previous_chord_before_starting_the_next(self):
        controller = MidiController(channel=2)
        controller.ensure_initialized()
        controller.set_note_end_mode(NOTE_END_HOLD)

        controller.play_notes((60, 64), duration_ms=100)
        controller.update(1000)
        controller.play_notes((62, 65), duration_ms=100)

        self.assertEqual(
            fake_midi_module.sent,
            [
                bytes([0x92, 60, 100]),
                bytes([0x92, 64, 100]),
                bytes([0x82, 60, 0]),
                bytes([0x82, 64, 0]),
                bytes([0x92, 62, 100]),
                bytes([0x92, 65, 100]),
            ],
        )
        self.assertEqual(controller.pending_note_off, [])

    def test_release_all_notes_ends_a_held_chord(self):
        controller = MidiController(channel=3)
        controller.ensure_initialized()
        controller.set_note_end_mode(NOTE_END_HOLD)
        controller.play_notes((60, 64))

        controller.release_all_notes()

        self.assertEqual(fake_midi_module.sent[-2], bytes([0x83, 60, 0]))
        self.assertEqual(fake_midi_module.sent[-1], bytes([0x83, 64, 0]))


if __name__ == "__main__":
    unittest.main()
