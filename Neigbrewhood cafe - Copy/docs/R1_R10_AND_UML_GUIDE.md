# SANTAPAN SARAWAK — R1–R10 OOP source map

| Requirement | Classes and direct source examples |
|---|---|
| R1 Classes and objects | `Stall`, `MenuItem`, `Basket`, `BasketLine` in `models.py` |
| R2 Constructors / state | `MenuItem.__init__`, `Basket.__init__`, `Repository.__init__`, `TableDelivery.__init__` |
| R3 Encapsulation | `MenuItem._price_sen` and `MenuItem._stock` controlled with `@property` setters. Single underscore = Python non-public convention. |
| R4 Abstraction | `PaymentMethod(ABC)` and `Fulfillment(ABC)` abstract methods |
| R5 Inheritance | `DemoQRPayment`, `DemoCardPayment`, `CounterPayment` inherit `PaymentMethod`; `SelfCollect`, `TableDelivery` inherit `Fulfillment`; exceptions inherit `HubError` |
| R6 Polymorphism | `confirm(amount_sen)` differs by payment subclass; `fee()` and `instructions()` differ by fulfilment subclass |
| R7 Static / class | `MenuItem.money()` (static), `MenuItem.from_row()` (class), `LoyaltyPolicy.points_for()` (static), `LoyaltyPolicy.voucher_discount()` (class) |
| R8 Exceptions | `ValidationError`, `StockError`, `AccessDenied` derived from `HubError`; HTTP error handling in `Handler` |
| R9 GUI | browser UI in `static/index.html`, `style.css`, `app.js`; real event handlers for pages, cart, staff, FAQ, QR and help |
| R10 Organisation | separate `main.py`, `models.py`, `storage.py`, `catalog.json`, `static/`, `tests/` |

## UML class diagram skeleton (actual source)

```
Handler ..> Repository : invokes API operations
Repository ..> LoyaltyPolicy : credits points
Repository ..> ValidationError : raises
Repository ..> StockError : raises
Repository ..> AccessDenied : raises
Stall 1 ---- 0..* MenuItem : database stall_id
Basket 1 *---- 0..* BasketLine : composition
BasketLine --> 1 MenuItem : points to
PaymentMethod <|-- DemoQRPayment
PaymentMethod <|-- DemoCardPayment
PaymentMethod <|-- CounterPayment
Fulfillment <|-- SelfCollect
Fulfillment <|-- TableDelivery
HubError <|-- ValidationError
HubError <|-- StockError
HubError <|-- AccessDenied
```

In the running persistence schema, `orders`, `order_lines`, `queue_tickets`, `stalls`, `menu`, `accounts`, `members`, `events` and `photo_credits` are **SQLite tables**, not Python model classes. Each order has 1..* order lines and 1..* per-stall queue tickets. Each queue ticket belongs to one order and one stall.

### UML visibility
- `+` public: `+ add()`, `+ subtotal()`, `+ place_order()`
- `-` non-public/internal Python convention: `- _price_sen`, `- _stock`, `- _init_schema()`
- Hollow triangle points toward abstract superclass.
- Dashed arrow denotes dependency; do not invent multiplicity for dependency.
- Composition filled diamond at `Basket` toward `BasketLine`.

### Suggested university demonstration
1. Run the notebook to open Chrome.
2. Add laksa from Stall 1 and juice from Stall 7.
3. Choose table 12 and simulated QR payment.
4. See **two separate** queue tickets; show the reference and prices.
5. Log in as `stall1`, move its ticket QUEUED -> PREPARING -> READY.
6. Check customer page; one ticket may be READY while the other is not.
7. Log in as `stall7`, complete the second ticket.
8. Demonstrate an invalid login, out-of-stock validation and restricted cross-stall edit.
9. Replace a menu photograph without altering `mainfile.ipynb` or `main.py`.
10. Discuss how real photography, genuine menus, real payments and production security would differ.
