NOTES = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
SCALE_TYPES = ["M", "m", "Do", "Ph", "Ly", "Mi", "Lo", "DRUM", "CHRO"]

DEFAULT_KEY_INDEX = 5  # F
DEFAULT_SCALE_TYPE_INDEX = 0  # Major
MELODIC_ROOT_NOTE = 60  # C4
DRUM_ROOT_NOTE = 36  # General MIDI bass drum

DRUM_SCALE_INDEX = 7
CHROMATIC_SCALE_INDEX = 8

# Major, natural minor, then the five remaining diatonic modes.
SCALE_INTERVALS = (
    (0, 2, 4, 5, 7, 9, 11),
    (0, 2, 3, 5, 7, 8, 10),
    (0, 2, 3, 5, 7, 9, 10),
    (0, 1, 3, 5, 7, 8, 10),
    (0, 2, 4, 6, 7, 9, 11),
    (0, 2, 4, 5, 7, 9, 10),
    (0, 1, 3, 5, 6, 8, 10),
)


def build_scale_notes(key_index, scale_type_index, count):
    """Build ascending MIDI notes for one of Rover's global scales."""
    if count <= 0:
        return []

    scale_type_index %= len(SCALE_TYPES)
    if scale_type_index == DRUM_SCALE_INDEX:
        return [DRUM_ROOT_NOTE + index for index in range(count)]
    if scale_type_index == CHROMATIC_SCALE_INDEX:
        return [MELODIC_ROOT_NOTE + index for index in range(count)]

    root = MELODIC_ROOT_NOTE + (key_index % len(NOTES))
    intervals = SCALE_INTERVALS[scale_type_index]
    notes = []
    octave_offset = 0
    while len(notes) < count:
        for interval in intervals:
            notes.append(root + octave_offset + interval)
            if len(notes) == count:
                break
        octave_offset += 12
    return notes
