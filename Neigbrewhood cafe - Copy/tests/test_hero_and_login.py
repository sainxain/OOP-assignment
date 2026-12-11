from pathlib import Path
import unittest, tempfile
from storage import Repository

class HeroLoginTests(unittest.TestCase):
 def test_hero_has_no_floating_emoji(self):
  js=(Path(__file__).parents[1]/'static/app.js').read_text()
  self.assertIn('hero-gallery',js)
  self.assertNotIn('class="float f1"',js)
 def test_demo_staff_password(self):
  with tempfile.TemporaryDirectory() as d:
   db=Repository(Path(d)/'demo.sqlite3')
   self.assertEqual(db.login('admin','1234')['role'],'admin')
   self.assertEqual(db.login('stall1','1234')['role'],'stall')
   with self.assertRaises(Exception):db.member_login('test','1234')
