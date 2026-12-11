"""R1-R8 teaching domain. Prices are stored in integer sen."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from math import ceil

class HubError(Exception): pass
class ValidationError(HubError): pass
class StockError(HubError): pass
class AccessDenied(HubError): pass

@dataclass
class Stall:
    id:int
    name:str
    category:str
    def label(self): return self.name

class MenuItem:
    currency='RM'
    def __init__(self,id,name,price_sen,stock,stall_id):
        self.id=id;self.name=name;self.stall_id=stall_id
        self.price_sen=price_sen;self.stock=stock
    @property
    def price_sen(self):return self._price_sen
    @price_sen.setter
    def price_sen(self,v):
        if not isinstance(v,int) or v<0:raise ValidationError('Price must be non-negative integer sen')
        self._price_sen=v
    @property
    def stock(self):return self._stock
    @stock.setter
    def stock(self,v):
        if not isinstance(v,int) or v<0:raise ValidationError('Stock must be non-negative integer')
        self._stock=v
    @classmethod
    def from_row(cls,row):return cls(row['id'],row['name'],row['price_sen'],row['stock'],row['stall_id'])
    @staticmethod
    def money(sen):return f'RM {sen/100:.2f}'

@dataclass
class BasketLine:
    item:MenuItem
    quantity:int
    def subtotal(self):return self.item.price_sen*self.quantity

class Basket:
    def __init__(self):self.lines=[]
    def add(self,item,quantity=1):
        if quantity<1:raise ValidationError('Quantity must be positive')
        self.lines.append(BasketLine(item,quantity))
    def subtotal(self):return sum(line.subtotal() for line in self.lines)

class Fulfillment(ABC):
    @abstractmethod
    def fee(self):pass
    @abstractmethod
    def instructions(self):pass
class SelfCollect(Fulfillment):
    def fee(self):return 0
    def instructions(self):return 'Collect at the named stall counter after READY.'
class TableDelivery(Fulfillment):
    def __init__(self,table):
        if not isinstance(table,int) or not 1<=table<=80:raise ValidationError('Table must be 1–80')
        self.table=table
    def fee(self):return 100
    def instructions(self):return f'Deliver to table {self.table}.'

class PaymentMethod(ABC):
    @abstractmethod
    def label(self):pass
    @abstractmethod
    def confirm(self,amount_sen):pass
import time

class DemoQRPayment(PaymentMethod):
    EXPIRY_SECONDS = 30

    def __init__(self, created_at=None):
        self.created_at = float(created_at) if created_at is not None else time.time()

    def label(self):
        return 'Demo QR'

    def remaining_seconds(self):
        elapsed = time.time() - self.created_at
        return max(0, int(self.EXPIRY_SECONDS - elapsed))

    def is_expired(self):
        return (time.time() - self.created_at) > self.EXPIRY_SECONDS

    def confirm(self, amount_sen):
        if self.is_expired():
            raise ValidationError('QR code expired after 30 seconds. Please generate a new QR code.')
        return {
            'paid': True,
            'mode': 'SIMULATED_QR',
            'amount_sen': amount_sen,
            'expires_in': self.remaining_seconds()
        }
class DemoCardPayment(PaymentMethod):
    def label(self):return 'Demo card'
    def confirm(self,amount_sen):return {'paid':True,'mode':'SIMULATED_CARD','amount_sen':amount_sen}
class CounterPayment(PaymentMethod):
    def label(self):return 'Pay at counter'
    def confirm(self,amount_sen):return {'paid':False,'mode':'COUNTER_PENDING','amount_sen':amount_sen}
class DigitalPayment:
    def __init__(self, payment_id, payment_amount, payment_date):
        self.payment_id = payment_id
        self.payment_amount = payment_amount
        self.payment_date = payment_date
        self.payment_status = "Pending"

    def process_payment(self):
        print("Processing digital payment...")
        self.payment_status = "Successful"

    def confirm_payment(self):
        return self.payment_status == "Successful"

    def cancel_payment(self):
        self.payment_status = "Cancelled"
        print("Payment cancelled.")


class CashPayment(DigitalPayment):
    def __init__(self, id, amount, date, cash_received):
        super().__init__(id, amount, date)
        self.cash_received = cash_received
        self.change_amount = 0.0

    def make_payment(self):
        if self.cash_received >= self.payment_amount:
            self.change_amount = self.calculate_change()
            self.payment_status = "Successful"
            print("Cash payment successful!")
        else:
            self.payment_status = "Failed"
            print("Insufficient cash received.")

    def calculate_change(self):
        return self.cash_received - self.payment_amount

    def display_payment(self):
        print("Payment ID:", self.payment_id)
        print("Payment Amount: RM", self.payment_amount)
        print("Cash Received: RM", self.cash_received)
        print("Change: RM", self.change_amount)
class LoyaltyPolicy:
    @staticmethod
    def points_for(sen):return (sen//1500)*10
    @classmethod
    def voucher_discount(cls,points):return 500 if points>=50 else 0

import secrets
import datetime


class eWalletPayment(PaymentMethod):
    SUPPORTED_WALLETS = ('SarawakPay', 'Touch n Go', 'GrabPay', 'Boost', 'ShopeePay')

    def __init__(self, provider='SarawakPay', account_ref=''):
        self.provider = provider
        self.account_ref = account_ref.strip()
        self.transaction_id = None

    @property
    def provider(self):
        return self._provider

    @provider.setter
    def provider(self, value):
        if value not in self.SUPPORTED_WALLETS:
            raise ValidationError(f"Unsupported e-Wallet. Choose from: {', '.join(self.SUPPORTED_WALLETS)}")
        self._provider = value

    def label(self):
        return f"e-Wallet ({self.provider})"

    def confirm(self, amount_sen):
        if not isinstance(amount_sen, int) or amount_sen < 0:
            raise ValidationError('Payment amount must be non-negative integer sen')
        self.transaction_id = f"EW-{secrets.token_hex(4).upper()}"
        return {
            'paid': True,
            'mode': f"EWALLET_{self.provider.upper().replace(' ', '_')}",
            'provider': self.provider,
            'transaction_id': self.transaction_id,
            'amount_sen': amount_sen
        }


class Receipt:
    def __init__(self, order_data, line_items):
        if not order_data:
            raise ValidationError('Order data is required to generate a receipt')
        self.reference = order_data['reference']
        self.issued_at = order_data['created_at']
        self.payment_status = order_data['payment_status']
        self.payment_mode = order_data['payment_mode']
        self.fulfillment_mode = order_data.get('mode', 'pickup')
        self.table_number = order_data.get('table_number')
        self.subtotal_sen = int(order_data['subtotal_sen'])
        self.discount_sen = int(order_data.get('discount_sen', 0))
        self.fee_sen = int(order_data['fee_sen', 0] if False else order_data.get('fee_sen', 0))
        self.total_sen = int(order_data['total_sen'])
        self.items = list(line_items)

    @property
    def item_count(self):
        return sum(int(item['quantity']) for item in self.items)

    def format_amount(self, sen):
        return MenuItem.money(sen)

    def to_text_lines(self):
        service_info = (
            f"Table Delivery (Table {self.table_number})"
            if self.fulfillment_mode == "table" and self.table_number
            else "Self-Collection at Counter"
        )
        lines = [
            f"Receipt Ref : {self.reference}",
            f"Issued At   : {self.issued_at}",
            f"Service     : {service_info}",
            f"Payment     : {self.payment_status} via {self.payment_mode}",
            "--------------------------------------------"
        ]
        for item in self.items:
            line_total = int(item['price_sen']) * int(item['quantity'])
            lines.append(f"{item['name']} (x{item['quantity']}) - {self.format_amount(line_total)}")

        lines.extend([
            "--------------------------------------------",
            f"Total Items : {self.item_count}",
            f"Subtotal    : {self.format_amount(self.subtotal_sen)}",
            f"Discount    : -{self.format_amount(self.discount_sen)}",
            f"Delivery Fee: {self.format_amount(self.fee_sen)}",
            f"GRAND TOTAL : {self.format_amount(self.total_sen)}"
        ])
        return lines

    def to_dict(self):
        return {
            'reference': self.reference,
            'issued_at': self.issued_at,
            'payment_status': self.payment_status,
            'payment_mode': self.payment_mode,
            'item_count': self.item_count,
            'total_rm': self.format_amount(self.total_sen),
            'items': self.items
        }
