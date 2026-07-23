"""
-------------------------------------------------------
Test file for song_ordering.py
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""
# Imports
import unittest
from app.utils.song_ordering import InsertionError, next_position, position_between

# Constants

class TestLexicographicOrdering(unittest.TestCase):
    """
    -------------------------------------------------------
    Test class for the lexicographic ordering functions in song_ordering.py
    -------------------------------------------------------
    """
    def test_next_position(self):
        """
        -------------------------------------------------------
        Test the next_position function with various cases.
        -------------------------------------------------------
        """

        # Test cases
        test_cases = [
            (None, 'i'),
            ('0', '1'),
            ('9', 'a'),
            ('z', 'z0'),
            ('00', '01'),
            ('0z', '0z0'),
            ('zz', 'zz0'),
        ]

        for current, expected in test_cases:
            with self.subTest(current_position=current):
                result = next_position(current)
                self.assertEqual(result, expected, f"Failed for current_position={current}")
                self.assertGreater(result, current or '')
    def test_next_position_edge_cases(self):
        """
        -------------------------------------------------------
        Test the next_position function with edge cases.
        -------------------------------------------------------
        """

        # Edge cases
        edge_cases = [
            ("!", AssertionError),  # Non alphanumeric character
            (0, TypeError),  # Integer input
            ("", IndexError),  # Empty string
        ]

        for current, expected_exception in edge_cases:
            with self.subTest(current_position=current):
                with self.assertRaises(expected_exception):
                    next_position(current)
                    
    def test_position_between(self):
        """
        -------------------------------------------------------
        Test the position_between function with various cases.
        -------------------------------------------------------
        """

        # Test cases
        test_cases = [
            ('0', '1', '0i'),
            ('1', '2', '1i'),
            ("", "1", "0"),
            ('a', 'b', 'ai'),
            ('00', '01', '00i'),
            (None, '1', '0'),
            ('a', None, 'b'),
        ]

        for pos1, pos2, expected in test_cases:
            with self.subTest(pos1=pos1, pos2=pos2):
                result = position_between(pos1, pos2)
                self.assertEqual(result, expected, f"Failed for pos1={pos1}, pos2={pos2}")
                self.assertGreater(result, pos1) if pos1 is not None else True
                self.assertLess(result, pos2) if pos2 is not None else True
                
    def test_position_between_edge_cases(self):
        """
        -------------------------------------------------------
        Test the position_between function with edge cases.
        -------------------------------------------------------
        """

        # Edge cases
        edge_cases = [
            ("!", "1", AssertionError),  # Non alphanumeric character
            (0, 1, TypeError),  # Integer input
            ("1", "", AssertionError),  # Empty string
            ("1", "1", AssertionError),  # Same positions
            ("0", "00", InsertionError),  # No room between positions
            (None, None, AssertionError),  # Both positions are None
            ("1", "0", AssertionError),  # pos1 is greater than pos2
        ]

        for pos1, pos2, expected_exception in edge_cases:
            with self.subTest(pos1=pos1, pos2=pos2):
                with self.assertRaises(expected_exception):
                    position_between(pos1, pos2)
                    
if __name__ == "__main__":
    unittest.main()