import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / 'docs/demo.gif'
SAMPLE = ROOT / 'docs/sample.gif'
sys.path.insert(0, str(ROOT / 'scripts'))
import check_demo


class DemoTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='demo tests ')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.readme = self.root / 'README.md'
        self.gif = self.root / 'docs/demo file.gif'
        self.gif.parent.mkdir()
        shutil.copyfile(DEMO, self.gif)

    def test_actual_demo(self):
        result = check_demo.check(DEMO, ROOT / 'README.md')
        self.assertEqual(result['embeds'], 1)
        self.assertEqual(result['issues'], [])
        self.assertEqual(result['decode'], 'unchecked')
        self.assertEqual(result['bytes'], DEMO.stat().st_size)
        self.assertGreater(result['seconds'], 0)
        self.assertGreater(result['frames'], 1)

    def test_short_animation_only_warns(self):
        with patch.object(check_demo, 'inspect_gif', return_value=dict(
                bytes=123, frames=2, seconds=1.8, zero_delay_frames=0, loop_extension=0)):
            result = check_demo.check(SAMPLE)
            self.assertEqual(result['issues'], [])
            self.assertTrue(result['warnings'])

    def test_truncated_or_wrong_format(self):
        data = SAMPLE.read_bytes()
        for damaged in [b'not a gif', data[:6], data[:14], data[:200],
                        data[:-1], data + b'junk', data[:6] + b'\0\0' + data[8:]]:
            with self.assertRaises(ValueError):
                check_demo.inspect_gif(io.BytesIO(damaged))

    def test_clock_and_frame_bounds(self):
        data = SAMPLE.read_bytes()
        report = check_demo.inspect_gif(io.BytesIO(data))
        self.assertGreater(report['seconds'], 0)
        self.assertGreater(report['frames'], 1)
        with self.assertRaisesRegex(ValueError, "outside"):
            check_demo.inspect_gif(io.BytesIO(data[:6] + b'\1\0' + data[8:]))

    def test_strict_size_boundary(self):
        for size, fails in [(7_999_999, False), (8_000_000, True)]:
            with patch.object(check_demo, 'inspect_gif', return_value=dict(
                    bytes=size, frames=2, seconds=15, zero_delay_frames=0, loop_extension=0)):
                self.assertEqual(bool(check_demo.check(self.gif)['issues']), fails)

    def test_html_and_markdown(self):
        for image in ['![Demo](<docs/demo file.gif>)', '![Demo](./docs/demo%20file.gif?raw=1)',
                      '<img alt="Demo"\n src="docs/demo file.gif">']:
            self.readme.write_text(image)
            self.assertEqual(check_demo.embeds(self.readme, self.gif), [True])

    def test_examples_and_external_images(self):
        self.readme.write_text("""````md
```
![example](<docs/demo file.gif>)
````
~~~html
<img alt="sample" src="docs/demo file.gif"/>
~~~
`![example](<docs/demo file.gif>)`
<!-- ![example](<docs/demo file.gif>) -->
![other](https://example.org/docs/demo%20file.gif)
[link only](<docs/demo file.gif>)
""")
        self.assertEqual(check_demo.embeds(self.readme, self.gif), [])

    def test_each_embed_needs_alt(self):
        self.readme.write_text('<img src="docs/demo file.gif">\n![ok](<docs/demo file.gif>)')
        self.assertIn('alt text', check_demo.check(self.gif, self.readme)['issues'][0])

    def test_cli_status(self):
        self.readme.write_text('missing')
        for gif, status in [(self.gif, 1), (self.root / 'missing', 2)]:
            result = subprocess.run([sys.executable, ROOT / 'scripts/check_demo.py', gif,
                                     '--readme', self.readme], capture_output=True, text=True)
            self.assertEqual(result.returncode, status)
            self.assertTrue(json.loads(result.stdout))

    @unittest.skipUnless(shutil.which('ffmpeg'), 'ffmpeg unavailable')
    def test_decode(self):
        self.assertEqual(check_demo.check(DEMO, decode=True)['decode'], 'passed')
