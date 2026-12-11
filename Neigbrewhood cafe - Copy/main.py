"""Single entry point: browser GUI + API. For classroom use on trusted networks."""
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlparse,parse_qs
from pathlib import Path
from threading import Thread
from socket import socket,AF_INET,SOCK_DGRAM
import json,secrets,base64,io,mimetypes,os,webbrowser,sys,argparse,datetime
import qrcode
from PIL import Image,ImageOps
from models import HubError,ValidationError,AccessDenied,Receipt
from storage import Repository
ROOT=Path(__file__).resolve().parent
DB=Repository();SESSIONS={}
class Handler(BaseHTTPRequestHandler):
 server_version='SantapanStudio/1.0'
 def log_message(self,*args):pass
 def send(self,status=200,data=None,ctype='application/json'):
  raw=json.dumps(data,ensure_ascii=False).encode() if ctype=='application/json' else data
  self.send_response(status);self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(raw)
 def read_json(self):
  size=int(self.headers.get('Content-Length','0'))
  if size>4_000_000:raise ValidationError('File too large')
  return json.loads(self.rfile.read(size) or b'{}')
 def account(self):
  token=self.headers.get('X-Session','');account=SESSIONS.get(token)
  if not account:raise AccessDenied('Please sign in first')
  return account
 def pdf(self,title,rows):
  from reportlab.pdfgen import canvas
  from reportlab.lib.pagesizes import A4
  out=io.BytesIO();c=canvas.Canvas(out,pagesize=A4);w,h=A4;y=h-55
  c.setFillColorRGB(.07,.30,.26);c.rect(0,h-88,w,88,fill=1,stroke=0)
  c.setFillColorRGB(1,1,1);c.setFont('Helvetica-Bold',19);c.drawString(45,h-51,'NEIGHBREWHOOD CAFE')
  c.setFillColorRGB(0,0,0);c.setFont('Helvetica-Bold',13);y=h-116;c.drawString(45,y,title[:78]);y-=28
  for line in rows:
   if y<60:c.showPage();y=h-60
   c.setFont('Helvetica',9);c.drawString(45,y,str(line).encode('latin-1','replace').decode('latin-1')[:115]);y-=16
  c.setFont('Helvetica-Oblique',8);c.drawString(45,35,'Educational simulation - no real money collected')
  c.save();return out.getvalue()
 def route(self):
  p=urlparse(self.path).path
  if self.command=='GET':
   if p=='/api/catalog':return self.send(data=DB.public_catalog())
   if p=='/api/order':return self.send(data=DB.order(parse_qs(urlparse(self.path).query).get('token',[''])[0]) or {'error':'Order not found'})
   if p=='/api/member/dashboard':
    acc=self.account()
    if acc['role']!='member':raise AccessDenied('Member login required')
    return self.send(data=DB.member_dashboard(acc))
   if p=='/api/finance/pdf':
    acc=self.account()
    if acc['role'] not in ('admin','stall'):raise AccessDenied('Staff only')
    day=parse_qs(urlparse(self.path).query).get('day',[datetime.date.today().isoformat()])[0]
    rows=DB.finance(acc,day)
    summary=['DAILY FINANCE REPORT  '+day,'Records: '+str(len(rows)),'Paid rows are DEMO ONLY']
    total=0
    for r in rows:
     line_total=r['quantity']*r['price_sen'];total+=line_total
     summary.append(f"{r['reference']} | stall {r['stall_id']} | {r['name']} x {r['quantity']} | RM {line_total/100:.2f} | {r['payment_status']}")
    summary.insert(3,f'Gross line sales (before discounts): RM {total/100:.2f}')
    return self.send(data=self.pdf('Daily sales & audit',summary),ctype='application/pdf')
   if p=='/api/receipt/pdf':
    query=parse_qs(urlparse(self.path).query)
    if query.get('token'):
     o=DB.order(query['token'][0])
     if not o:raise AccessDenied('Invalid receipt token')
     lines=o['lines']
    else:
     acc=self.account();oid=int(query.get('id',['0'])[0]);o,lines=DB.receipt(acc,oid)
    receipt_doc=Receipt(o,lines)
    return self.send(data=self.pdf('Official Purchase Receipt',receipt_doc.to_text_lines()),ctype='application/pdf')
   if p=='/api/staff/orders':return self.send(data=DB.staff_orders(self.account()))
   if p=='/api/staff/feedback':return self.send(data=DB.feedback_list(self.account()))
   if p=='/api/network':
    ips=['127.0.0.1']
    try:
     s=socket(AF_INET,SOCK_DGRAM);s.connect(('10.255.255.255',1));ip=s.getsockname()[0];s.close()
     if ip!='127.0.0.1':ips.append(ip)
    except OSError:pass
    return self.send(data={'addresses':[f'http://{ip}:{self.server.server_port}/' for ip in ips]})
   if p=='/api/qr':
    text=parse_qs(urlparse(self.path).query).get('url',[''])[0]
    if not text.startswith(('http://','https://')) or len(text)>500:raise ValidationError('Invalid QR address')
    out=io.BytesIO();qrcode.make(text).save(out,format='PNG');return self.send(data=out.getvalue(),ctype='image/png')
   if p=='/':p='/index.html'
   if p.startswith('/static/'):
    f=(ROOT/p.lstrip('/')).resolve()
    if not f.is_relative_to((ROOT/'static').resolve()):raise ValidationError('Invalid path')
   elif p=='/index.html':f=ROOT/'static'/'index.html'
   else:return self.send(404,{'error':'Not found'})
   if not f.is_file():return self.send(404,{'error':'File missing'})
   return self.send(data=f.read_bytes(),ctype=mimetypes.guess_type(f.name)[0] or 'application/octet-stream')
  obj=self.read_json()
  if p=='/api/member/login':
   account=DB.member_login(str(obj.get('username','')),str(obj.get('password','')))
   token=secrets.token_urlsafe(32);SESSIONS[token]=account
   return self.send(data={'session':token,'account':account})
  if p=='/api/member/redeem':
   acc=self.account()
   if acc['role']!='member':raise AccessDenied('Member only')
   return self.send(data=DB.redeem(acc,int(obj['points'])))
  if p=='/api/feedback':
   acc=SESSIONS.get(self.headers.get('X-Session',''))
   return self.send(data=DB.feedback(str(obj.get('category','Other')),int(obj.get('rating',5)),str(obj.get('message','')),acc.get('member_id') if acc and acc['role']=='member' else None))
  if p=='/api/staff/discount':
   acc=self.account()
   if acc['role'] not in ('admin','stall'):raise AccessDenied('Staff only')
   return self.send(data=DB.set_discount(acc,int(obj['stall_id']),int(obj['percent']),str(obj.get('description',''))))
  if p=='/api/login':
   account=DB.login(str(obj.get('username','')),str(obj.get('password','')));token=secrets.token_urlsafe(32);SESSIONS[token]=account
   return self.send(data={'session':token,'account':account})
  if p=='/api/logout':SESSIONS.pop(self.headers.get('X-Session',''),None);return self.send(data={'ok':True})
  if p=='/api/member':return self.send(data=DB.create_member(str(obj.get('name','')),str(obj.get('username','')),str(obj.get('password',''))))
  if p=='/api/order':
   acc=SESSIONS.get(self.headers.get('X-Session',''))
   if obj.get('member_id') or obj.get('voucher_code'):
    if not acc or acc['role']!='member':raise AccessDenied('Sign in to your member account for points and vouchers')
    if obj.get('member_id')!=acc['member_id']:raise AccessDenied('Member account does not match')
   return self.send(data=DB.place_order(obj))
  if p=='/api/staff/update':return self.send(data=DB.staff_update(self.account(),int(obj['ticket_id']),obj['action']))
  if p=='/api/staff/menu':
   DB.update_menu(self.account(),int(obj['item_id']),obj.get('price_sen'),obj.get('stock'));return self.send(data={'ok':True})
  if p=='/api/staff/photo':
   account=self.account();item_id=int(obj['item_id']);payload=obj.get('data','')
   if len(payload)>3_000_000:raise ValidationError('Image too large')
   raw=base64.b64decode(payload.split(',')[-1],validate=True)
   im=Image.open(io.BytesIO(raw));im.verify();im=Image.open(io.BytesIO(raw));im=ImageOps.exif_transpose(im).convert('RGB')
   DB.set_photo(account,item_id,str(obj.get('credit') or 'Student-provided photograph')[:120])
   im.thumbnail((1000,850));im.save(ROOT/'static'/'photos'/f'custom_{item_id}.jpg',quality=88)
   return self.send(data={'ok':True,'url':f'/static/photos/custom_{item_id}.jpg'})
  return self.send(404,{'error':'Route not found'})
 def do_GET(self):
  try:self.route()
  except (HubError,ValueError,KeyError,TypeError,json.JSONDecodeError) as ex:self.send(400,{'error':str(ex)})
 def do_POST(self):
  try:self.route()
  except (HubError,ValueError,KeyError,TypeError,json.JSONDecodeError) as ex:self.send(400,{'error':str(ex)})

def launch(port=8795,open_browser=True,lan=True):
 global DB
 DB=Repository()
 host='0.0.0.0' if lan else '127.0.0.1';server=ThreadingHTTPServer((host,port),Handler)
 thread=Thread(target=server.serve_forever,daemon=True);thread.start()
 url=f'http://127.0.0.1:{server.server_port}/'
 if open_browser:
  import shutil
  chrome=next((p for p in [r'C:\Program Files\Google\Chrome\Application\chrome.exe',r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe'] if Path(p).is_file()),None)
  if chrome:webbrowser.register('chrome_custom',None,webbrowser.BackgroundBrowser(chrome));webbrowser.get('chrome_custom').open(url)
  else:webbrowser.open(url)
 print('NeighBrewHood Cafe is running:',url,'\nKeep Jupyter kernel running.');return server
with open("models.py", "r", encoding="utf-8") as f:
    code = f.read()

start = code.index("    def to_text_lines(self):")
end = code.index("    def to_dict(self):")

clean_method = '''    def to_text_lines(self):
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

'''

fixed_code = code[:start] + clean_method + code[end:]
compile(fixed_code, "models.py", "exec")

with open("models.py", "w", encoding="utf-8") as f:
    f.write(fixed_code)

print("Fixed and compiled cleanly! Run your launch cell now.")