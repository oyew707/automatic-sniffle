"""
-------------------------------------------------------
Helper Module for Lexicographic ordering of playlist
song positions.
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""

# Imports
from typing import Optional
import string

# Constants
ALPHANUMERIC = string.digits + string.ascii_lowercase
BASE = len(ALPHANUMERIC)

class InsertionError(Exception):
    """Custom exception raised due to a problem during the insertion process."""
    pass 

def _idx_to_char(idx: int) -> str:
    """
    -------------------------------------------------------
    Gets the character corresponding to the given index in the alphanumeric set.
    -------------------------------------------------------
    Parameters:
        idx - index of the character in the alphanumeric set (int)
    Returns:
        char - character corresponding to the given index (str)
    -------------------------------------------------------
    """
    assert -BASE < idx < BASE, f"Index {idx} is out of bounds for alphanumeric set."
    return ALPHANUMERIC[idx]


def _char_to_idx(char: str) -> int:
    """
    -------------------------------------------------------
    Gets the index of the given character in the alphanumeric set.
    -------------------------------------------------------
    Parameters:
        char - character in the alphanumeric set (str)
    Returns:
        idx - index of the character in the alphanumeric set (int)
    -------------------------------------------------------
    """
    assert char in ALPHANUMERIC, f"Character {char} is not in the alphanumeric set."
    return ALPHANUMERIC.index(char)


def next_position(current_position: Optional[str]) -> str:
    """
    -------------------------------------------------------
    Calculates the next position in the lexicographic ordering.
    Useful for inserting a new song to a playlist
    -------------------------------------------------------
    Parameters:
        current_position - the current position of the song in the playlist (str or None)
    Returns:
        next_pos - the next position greater than the current position (str)
    -------------------------------------------------------
    """
    assert current_position is None or all(c in ALPHANUMERIC for c in current_position), \
        f"Current position {current_position!r} contains invalid characters."
    if current_position is None:
        return _idx_to_char(BASE // 2)

    last_char = current_position[-1]
    if last_char == ALPHANUMERIC[-1]:  # If the last character is the maximum
        # Append the first character to increase length
        return current_position + _idx_to_char(0)
    
    # Increment the last character
    return current_position[:-1] + _idx_to_char(_char_to_idx(last_char) + 1)


def position_between(pos1: Optional[str], pos2: Optional[str]) -> str:
    """
    -------------------------------------------------------
    Calculates the position between two given positions in the lexicographic ordering.
    Useful for inserting or moving a song between two existing songs in a playlist.
    -------------------------------------------------------
    Parameters:
       pos1 - the position before the target (str or None)
       pos2 - the position after the target (str or None)
    Returns:
        mid_pos - a position that is lexicographically between pos1 and pos2 (str)
    -------------------------------------------------------
    """
    assert pos1 or pos2, "At least one of pos1 or pos2 must be provided."
    if pos1 is None and pos2 is None:
        return _idx_to_char(BASE // 2)
    elif pos2 is None:
        return next_position(pos1)
    elif pos1 is None:
        # If pos1 is None, we are inserting at the very beginning.
        # We need a position < pos2.
        s2 = pos2
        if _char_to_idx(s2[0]) > 0:
            return _idx_to_char(0)
        else:
            # If pos2 starts with 0, we need something like "0" + next_position(None)
            # but that would be > pos2. This case usually implies rebalancing is needed.
            raise InsertionError(f"Cannot determine a position before {pos2!r}. Rebalance needed.")

    assert pos1 < pos2, "pos1 must be less than pos2 for a valid position between them."

    s1, s2 = pos1, pos2
    prefix = ""
    i = 0
    while True:
        b_idx = _char_to_idx(s1[i]) if i < len(s1) else None
        a_idx = _char_to_idx(s2[i]) if i < len(s2) else None

        if b_idx is None and a_idx is None:
            raise InsertionError(f"No room between {pos1!r} and {pos2!r}; rebalance needed.")

        if b_idx is None:
            if a_idx > 0:
                return prefix + _idx_to_char(0)
            # If a_idx is 0, we are in a case like "0" vs "00"
            prefix += _idx_to_char(0)
            i += 1
            continue

        if a_idx - b_idx > 1:
            mid = b_idx + (a_idx - b_idx) // 2
            return prefix + _idx_to_char(mid)

        if a_idx - b_idx == 1:
            prefix += _idx_to_char(b_idx)
            i += 1
            rest = s1[i:] if i < len(s1) else None
            return prefix + next_position(rest)

        # a_idx == b_idx
        prefix += _idx_to_char(b_idx)
        i += 1
    
