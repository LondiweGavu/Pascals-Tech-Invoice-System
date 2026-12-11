from datetime import date
from decimal import Decimal,InvalidOperation
def validate_invoice(f):
 issues=[]
 for k in ["supplier_name","invoice_number","invoice_date","currency","subtotal","vat_amount","total_amount"]:
  if f.get(k) is None or str(f.get(k)).strip()=="":issues.append("Missing or unreadable field: "+k.replace("_"," ")+".")
 if f.get("invoice_date"):
  try:date.fromisoformat(str(f["invoice_date"])[:10])
  except ValueError:issues.append("Invoice date is not a valid YYYY-MM-DD date.")
 nums={}
 for k in ["subtotal","vat_amount","total_amount"]:
  try:
   nums[k]=Decimal(str(f[k]))
   if nums[k]<0:issues.append(k.replace("_"," ").title()+" cannot be negative.")
  except (InvalidOperation,TypeError,ValueError):
   if f.get(k) is not None:issues.append(k.replace("_"," ").title()+" is not a valid number.")
 if len(nums)==3 and abs(nums["subtotal"]+nums["vat_amount"]-nums["total_amount"])>Decimal("0.01"):issues.append("Subtotal plus VAT does not match the invoice total (tolerance R0.01).")
 return {"valid":not issues,"issues":issues}
