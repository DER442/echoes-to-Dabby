"""MIDI pitch -> physical key on an 88-key piano (A0..C8)."""
from config import LOWEST_KEY, HIGHEST_KEY, WHITE_KEY_WIDTH_M

_WHITE_PCS = {0, 2, 4, 5, 7, 9, 11}

def is_black(pitch: int) -> bool:
    return pitch % 12 not in _WHITE_PCS

def key_index(pitch: int) -> int:
    if not LOWEST_KEY <= pitch <= HIGHEST_KEY:
        raise ValueError(f"pitch {pitch} outside piano range")
    return pitch - LOWEST_KEY

def _white_below(pitch: int) -> int:
    return sum(1 for q in range(LOWEST_KEY, pitch) if not is_black(q))

_CENTER = 26 * WHITE_KEY_WIDTH_M  # 52 white keys

def key_x(pitch: int) -> float:
    """Lateral centre of the key in metres, 0 = middle of the keyboard."""
    key_index(pitch)
    w = _white_below(pitch)
    x = (w + 0.5) * WHITE_KEY_WIDTH_M if not is_black(pitch) else w * WHITE_KEY_WIDTH_M
    return x - _CENTER
