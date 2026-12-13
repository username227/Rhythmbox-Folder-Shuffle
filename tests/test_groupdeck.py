"""Unit tests for the playlist-free group engine. No GI required."""
import importlib.util
import random
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    'folder_groupdeck', Path(__file__).resolve().parents[1] / 'foldershuffle' / 'groupdeck.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
GroupDeck = module.GroupDeck


class DeckTests(unittest.TestCase):
    def setUp(self):
        self.groups = {'a': ['a1', 'a2'], 'b': ['b1', 'b2'], 'c': ['c1', 'c2']}
        self.d = GroupDeck('Music', self.groups)
        self.yes = lambda u: True

    def next(self, d=None):
        d = self.d if d is None else d
        c = d.candidate(self.yes)
        self.assertTrue(d.commit(c, c[2]))
        return c[2]

    def test_complete_folder_order(self):
        self.assertEqual([self.next() for _ in range(6)], ['a1','a2','b1','b2','c1','c2'])
        self.assertFalse(self.d.pending)

    def test_preview_does_not_advance(self):
        before = self.d.serialize()
        self.assertEqual(self.d.candidate(self.yes), self.d.candidate(self.yes))
        self.assertEqual(self.d.serialize(), before)

    def test_wrong_song_does_not_commit(self):
        before = self.d.serialize()
        self.assertFalse(self.d.commit(self.d.candidate(self.yes), 'b1'))
        self.assertEqual(self.d.serialize(), before)

    def test_group_promotion_preserves_interrupted_tail(self):
        self.next()
        c = self.d.candidate(self.yes, group='c')
        self.assertTrue(self.d.commit(c, 'c1'))
        self.assertEqual([self.next() for _ in range(4)], ['c2','a2','b1','b2'])

    def test_previous_forward(self):
        self.next()
        self.next()
        self.next()
        c = self.d.candidate(self.yes, previous=True)
        self.assertTrue(self.d.commit(c, 'a2'))
        self.assertEqual(self.next(), 'b1')
        self.assertEqual(self.next(), 'b2')

    def test_resume_after_serialize(self):
        self.next()
        self.next()
        restored = GroupDeck.restore(self.d.serialize())
        c = restored.candidate(self.yes, resume=True)
        self.assertEqual(c[2], 'a2')
        self.assertTrue(restored.commit(c, 'a2'))
        self.assertEqual(self.next(restored), 'b1')

    def test_reshuffle_membership(self):
        self.next()
        new = self.d.reshuffle(random.Random(9))
        self.assertEqual(new.groups, self.d.groups)
        self.assertFalse(new.history)
        self.assertNotEqual(new.generation, self.d.generation)

    def test_missing_track_not_lost(self):
        c = self.d.candidate(lambda u: u != 'a1')
        self.assertTrue(self.d.commit(c, 'a2'))
        self.assertIn('a1', self.d.remaining('a'))
        self.assertEqual(self.next(), 'a1')

    def test_next_cycle_no_adjacent_group_repeat(self):
        for _ in range(6):
            self.next()
        old_gen = self.d.generation
        c = self.d.candidate(self.yes)
        self.assertNotEqual(c[1], 'c')
        self.assertTrue(self.d.commit(c, c[2]))
        self.assertNotEqual(self.d.generation, old_gen)
        self.assertEqual(len(self.d.history), 1)

    def test_all_offline_does_not_consume(self):
        self.assertIsNone(self.d.candidate(lambda u: False))
        self.assertEqual(len(self.d.heard), 0)
        self.assertEqual(len(self.d.pending), 3)

    def test_invalid_state_rejected(self):
        with self.assertRaises(ValueError):
            GroupDeck('Music', {'a':['same'], 'b':['same']})
        state = self.d.serialize()
        state['pending'] = ['a']
        with self.assertRaises(ValueError):
            GroupDeck.restore(state)

    def test_large_library(self):
        groups = {str(i): [f'{i}/{j}' for j in range(10)] for i in range(4000)}
        deck = GroupDeck.create('Music', groups, random.Random(19))
        actual = [self.next(deck) for _ in range(40000)]
        self.assertEqual(len(set(actual)), 40000)
        self.assertEqual(actual, [u for k in deck.order for u in groups[k]])
        self.assertEqual(GroupDeck.restore(deck.serialize()).current, actual[-1])


if __name__ == '__main__':
    unittest.main()
