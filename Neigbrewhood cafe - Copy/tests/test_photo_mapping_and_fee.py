import unittest,json
from pathlib import Path
from models import TableDelivery,SelfCollect
ROOT=Path(__file__).resolve().parents[1]
class PhotoFeeTests(unittest.TestCase):
 def test_one_ringgit(self):
  self.assertEqual(TableDelivery(12).fee(),100)
  self.assertEqual(SelfCollect().fee(),0)
 def test_each_menu_has_unique_filename(self):
  items=json.loads((ROOT/'catalog.json').read_text())['items']
  self.assertEqual(len(items),48)
  self.assertEqual(len({x['image'] for x in items}),48)
  self.assertTrue(all((ROOT/'static/photos'/x['image']).is_file() for x in items))
 def test_juices_are_different_and_named(self):
  items={x['name']:x for x in json.loads((ROOT/'catalog.json').read_text())['items']}
  self.assertIn('Watermelon_juice',items['Watermelon Juice']['photo_url'])
  self.assertIn('Orange_Juice',items['Orange Juice']['photo_url'])
