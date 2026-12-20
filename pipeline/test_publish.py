"""Fast checks for the release guard. No Git mutation or external credentials."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_publish import check, MiB


class Publish(unittest.TestCase):
    def test_private(self):
        for name in ('STORY.html','studio/sound/cue.js','studio/sound/demo.WAV','film-study/work/a.jpg',
                     'output/tools/test.py','private/notes.md','.env.test','a/secret.key','film/rain.blend'):
            self.assertTrue(check(name, 1, {'story.html', 'studio/sound/cue.js'}), name)
        self.assertTrue(check('readme.md',52,set(),b'ghp_'+b'x'*40))
        self.assertTrue(check('notes.md',32,set(),b'/home/'+b'demo/private'))
        self.assertTrue(check('notes.md',32,set(),b'C:\\'+b'Users\\demo\\music'))
        self.assertIsNone(check('assets/rain.png',3*MiB,set()))

    def test_proxy(self):
        self.assertIsNone(check('film/rain-preview.mp4',4*MiB,set()))
        self.assertTrue(check('film/rain-preview.mp4',6*MiB,set()))
        self.assertTrue(check('movie.MP4',500,set()))
        self.assertTrue(check('huge.bin',13*MiB,set()))
        self.assertIsNone(check('film/rain.portable.blend',2*MiB,set()))
