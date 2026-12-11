import unittest,tempfile,pathlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from models import *
from storage import Repository
class SystemTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=Repository(pathlib.Path(self.tmp.name)/'test.sqlite3')
 def tearDown(self):self.tmp.cleanup()
 def test_catalog(self):
  x=self.db.public_catalog();self.assertEqual((len(x['stalls']),len(x['items'])),(8,48))
 def test_menu_encapsulation(self):
  x=MenuItem(1,'Laksa',950,8,1)
  with self.assertRaises(ValidationError):x.price_sen=-50
 def test_basket(self):
  b=Basket();b.add(MenuItem(1,'Tea',400,10,1),2);self.assertEqual(b.subtotal(),800)
 def test_fulfillment(self):
  self.assertEqual(SelfCollect().fee(),0);self.assertEqual(TableDelivery(12).fee(),100)
  with self.assertRaises(ValidationError):TableDelivery(88)
 def test_payment_polymorphism(self):
  self.assertFalse(CounterPayment().confirm(1000)['paid']);self.assertTrue(DemoQRPayment().confirm(1000)['paid'])
 def test_login(self):
  self.assertEqual(self.db.login('stall1','Demo1234!')['stall_id'],1)
  with self.assertRaises(AccessDenied):self.db.login('stall1','bad')
 def test_multistall_queue(self):
  o=self.db.place_order({'lines':[{'id':1,'qty':2},{'id':37,'qty':1}],'mode':'pickup','payment':'demo_qr'})
  self.assertEqual(len(o['tickets']),2);self.assertEqual(o['status'],'QUEUED')
  self.assertEqual(len(o['lines']),2)
 def test_counter_sequence(self):
  o=self.db.place_order({'lines':[{'id':1,'qty':1}],'mode':'table','table':12,'payment':'counter'})
  self.assertEqual(o['status'],'AWAITING_PAYMENT');t=o['tickets'][0]
  with self.assertRaises(ValidationError):self.db.staff_update(self.db.login('stall1','Demo1234!'),t['id'],'READY')
  staff=self.db.login('stall1','Demo1234!')
  for a in ('PAY','PREPARING','READY','COLLECTED'):self.db.staff_update(staff,t['id'],a)
  self.assertEqual(self.db.order(o['token'])['status'],'COLLECTED')
 def test_isolation(self):
  o=self.db.place_order({'lines':[{'id':1,'qty':1}],'payment':'demo_card'})
  with self.assertRaises(AccessDenied):self.db.staff_update(self.db.login('stall2','Demo1234!'),o['tickets'][0]['id'],'PREPARING')
 def test_stock(self):
  with self.assertRaises(ValidationError):self.db.place_order({'lines':[{'id':1,'qty':21}]})
 def test_member_points(self):
  member=self.db.create_member('Student Tester','student_tester','Testing123!');self.db.place_order({'lines':[{'id':1,'qty':2}],'member_id':member['id'],'payment':'demo_card'})
  self.assertEqual(self.db.member(member['id'])['points'],10)
 def test_private_menu(self):
  with self.assertRaises(AccessDenied):self.db.update_menu(self.db.login('stall2','Demo1234!'),1,price_sen=700)
 def test_payment_fee(self):
  o=self.db.place_order({'lines':[{'id':1,'qty':1}],'mode':'table','table':5,'payment':'demo_qr'});self.assertEqual(o['total_sen'],955)
if __name__=='__main__':unittest.main()
