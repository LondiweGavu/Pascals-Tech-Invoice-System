import json,sqlite3
from pathlib import Path
from datetime import datetime
DB=Path(__file__).resolve().parents[1]/"database"/"invoices.db"
def connect():
 DB.parent.mkdir(parents=True,exist_ok=True); c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init_db():
 with connect() as c:
  c.execute("""CREATE TABLE IF NOT EXISTS invoices(id INTEGER PRIMARY KEY AUTOINCREMENT,filename TEXT NOT NULL,file_path TEXT,file_hash TEXT,supplier_name TEXT,invoice_number TEXT,invoice_date TEXT,currency TEXT,subtotal REAL,vat_amount REAL,total_amount REAL,extraction_method TEXT,extracted_text TEXT,status TEXT NOT NULL,validation_issues TEXT,review_notes TEXT,created_at TEXT NOT NULL)""")
  c.execute("CREATE INDEX IF NOT EXISTS idx_hash ON invoices(file_hash)")
def save_invoice(r):
 f=r["fields"]
 with connect() as c:
  dupe=c.execute("SELECT id FROM invoices WHERE file_hash=?",(r["file_hash"],)).fetchone()
  if not dupe and f.get("supplier_name") and f.get("invoice_number"):
   dupe=c.execute("SELECT id FROM invoices WHERE lower(trim(supplier_name))=lower(trim(?)) AND lower(trim(invoice_number))=lower(trim(?))",(f["supplier_name"],f["invoice_number"])).fetchone()
  issues=r.get("validation_issues",[])
  if dupe: issues.append("Possible duplicate invoice detected.")
  cur=c.execute("""INSERT INTO invoices(filename,file_path,file_hash,supplier_name,invoice_number,invoice_date,currency,subtotal,vat_amount,total_amount,extraction_method,extracted_text,status,validation_issues,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",(r["filename"],r["file_path"],r["file_hash"],f.get("supplier_name"),f.get("invoice_number"),f.get("invoice_date"),f.get("currency"),f.get("subtotal"),f.get("vat_amount"),f.get("total_amount"),r["extraction_method"],r.get("extracted_text","")[:20000],"Exception" if dupe or issues else r.get("status","Pending review"),json.dumps(issues),datetime.now().isoformat(timespec="seconds")))
  return cur.lastrowid,bool(dupe)
def _dict(row):
 d=dict(row)
 try:d["validation_issues"]=json.loads(d.get("validation_issues") or "[]")
 except Exception:d["validation_issues"]=[]
 return d
def get_invoices():
 with connect() as c: rows=c.execute("SELECT * FROM invoices ORDER BY id DESC").fetchall()
 return [_dict(x) for x in rows]
def update_review(i,status=None,notes=None,fields=None):
 changes=[]; vals=[]
 if status is not None:changes.append("status=?");vals.append(status)
 if notes is not None:changes.append("review_notes=?");vals.append(notes)
 for k,v in (fields or {}).items():
  if k in {"supplier_name","invoice_number","invoice_date","currency","total_amount"}:changes.append(k+"=?");vals.append(v)
 if changes:
  vals.append(i)
  with connect() as c:c.execute("UPDATE invoices SET "+",".join(changes)+" WHERE id=?",vals)
def get_counts():
 rows=get_invoices()
 return {"total":len(rows),"approved":sum(x["status"]=="Approved" for x in rows),"rejected":sum(x["status"]=="Rejected" for x in rows),"exception":sum(x["status"] not in ("Approved","Rejected") for x in rows),"duplicates":sum(any("duplicate" in str(z).lower() for z in x["validation_issues"]) for x in rows)}
