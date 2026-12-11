import tempfile,unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from storage import Repository
from models import LoyaltyPolicy, ValidationError, AccessDenied
class RewardsUpgradeTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=Repository(Path(self.tmp.name)/'x.sqlite3')
  self.user=self.db.create_member('Example Customer','customer001','SecureDemo123')
  self.acc=self.db.member_login('customer001','SecureDemo123')
 def tearDown(self):self.tmp.cleanup()
 def test_points_policy(self):
  self.assertEqual([LoyaltyPolicy.points_for(x) for x in [1499,1500,2999,3000,4500]],[0,10,10,20,30])
 def test_member_login(self):
  self.assertEqual(self.acc['member_id'],self.user['id'])
  with self.assertRaises(AccessDenied):self.db.member_login('customer001','wrong')
 def test_voucher_tiers_and_expiry(self):
  with self.db.connect() as c:c.execute('UPDATE members SET points=1000 WHERE id=?',(self.user['id'],))
  for points,sen in [(200,1000),(300,2500),(500,5000)]:
   v=self.db.redeem(self.acc,points);self.assertEqual(v['value_sen'],sen);self.assertTrue(v['expires_at'])
 def test_voucher_is_one_use(self):
  with self.db.connect() as c:c.execute('UPDATE members SET points=220 WHERE id=?',(self.user['id'],))
  v=self.db.redeem(self.acc,200)
  payload={'lines':[{'id':1,'qty':2}],'payment':'demo_card','member_id':self.user['id'],'voucher_code':v['code']}
  order=self.db.place_order(payload);self.assertEqual(order['discount_sen'],1190)
  with self.assertRaises(ValidationError):self.db.place_order(payload)
 def test_discount_stall_scope(self):
  self.db.set_discount(self.db.login('stall1','Demo1234!'),1,10,'Weekend')
  self.assertTrue(self.db.public_catalog()['discounts'])
  with self.assertRaises(AccessDenied):self.db.set_discount(self.db.login('stall2','Demo1234!'),1,10,'bad')
 def test_guest_feedback(self):self.assertTrue(self.db.feedback('New idea',5,'Please add more local breakfast choices')['ok'])
 def test_member_receipt_privacy(self):
  order=self.db.place_order({'lines':[{'id':1,'qty':1}],'payment':'demo_card','member_id':self.user['id']})
  o,lines=self.db.receipt(self.acc,order['id']);self.assertTrue(lines)
  another=self.db.create_member('Other','another001','AnotherDemo123')
  with self.assertRaises(AccessDenied):self.db.receipt(self.db.member_login('another001','AnotherDemo123'),order['id'])
