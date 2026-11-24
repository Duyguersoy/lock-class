import unittest
from copy import deepcopy
from src.utils.class_lock import ClassLock


def item(track=1):
    return dict(trackerID=track, classId=0, classLabel='person', confidence=0.9)


class ValidationTests(unittest.TestCase):
    def test_invalid_frame_does_not_change_history(self):
        engine = ClassLock()
        engine.process([item()], 'camera', 1)
        before = deepcopy(engine.streams)
        bad = item(2)
        del bad['classLabel']
        with self.assertRaises(ValueError):
            engine.process([item(), bad], 'camera', 2)
        self.assertEqual(engine.streams, before)
        engine.process([item()], 'camera', 2)
        self.assertEqual(engine.streams['camera']['tracks'][1]['votes'][0], 2)

    def test_invalid_confidence_is_rejected(self):
        for value in (float('nan'), float('inf'), -0.1, 1.1, True):
            with self.subTest(value=value):
                engine = ClassLock()
                bad = item()
                bad['confidence'] = value
                with self.assertRaises(ValueError):
                    engine.process([bad], 'camera', 1)
                self.assertEqual(engine.streams, {})

    def test_invalid_configuration_is_rejected(self):
        for settings in ({'min_votes': 0}, {'switch_after': True},
                         {'reattach_window': -1}, {'reattach_iou': float('nan')}):
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                ClassLock(**settings)

    def test_frame_and_box_validation(self):
        for frame in (-1, True, 1.5):
            with self.assertRaises(ValueError):
                ClassLock().process([], 'camera', frame)
        bad = item()
        bad['boundingBox'] = dict(left=0, top=0, width=-1, height=2)
        with self.assertRaises(ValueError):
            ClassLock().process([bad], 'camera', 1)
