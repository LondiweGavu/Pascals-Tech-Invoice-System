import os,re,json,hashlib
from pathlib import Path
from io import BytesIO
from datetime import datetime
import requests,fitz,pytesseract
from PIL import Image
from dotenv import load_dotenv
load_dotenv()
def configure_tesseract():
 for p in [os.getenv("TESSERACT_CMD","").strip(),r"C:\Program Files\Tesseract-OCR\tesseract.exe",r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"]:
  if p and Path(p).exists():pytesseract.pytesseract.tesseract_cmd=p;return
def ocr(img):
 configure_tesseract(); return pytesseract.image_to_string(img,config="--oem 3 --psm 6")
def read_document(data,suffix):
 output=[];method="Tesseract OCR"
 if suffix==".pdf":
  for p in fitz.open(stream=data,filetype="pdf"):
   text=p.get_text("text").strip()
   if len(text)>40:output.append(text);method="PyMuPDF text extraction"
   else:
    pix=p.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False);output.append(ocr(Image.open(BytesIO(pix.tobytes("png")))));method="Tesseract OCR on PDF pages"
 else:output.append(ocr(Image.open(BytesIO(data)).convert("RGB")))
 return "\n".join(output).strip(),method
def money(v):
 if v is None:return None
 try:
  s=re.sub(r"[^0-9,.-]","",str(v))
  if "," in s and "." in s:s=s.replace(",","")
  elif "," in s:
   p=s.split(",");s="".join(p) if len(p[-1])==3 else ".".join(p)
  return round(float(s),2)
 except:return None
def local_fields(t):
 def find(p):
  m=re.search(p,t,re.I|re.M);return m.group(1).strip() if m else None
 supplier=next((x.strip() for x in t.splitlines() if len(x.strip())>3),None)
 number=find(r"(?:invoice\s*(?:no|number|#)?|tax invoice\s*(?:no|number)?)\s*[:#-]?\s*([A-Z0-9][A-Z0-9/-]{2,})")
 raw=find(r"(?:invoice\s*date|date)\s*[:#-]?\s*(\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{4})")
 d=None
 if raw:
  for fmt in ("%Y-%m-%d","%Y/%m/%d","%d/%m/%Y","%d-%m-%Y","%m/%d/%Y"):
   try:d=datetime.strptime(raw,fmt).date().isoformat();break
   except ValueError:pass
 def amount(labels):
  for label in labels:
   m=re.search(rf"{label}\s*[: ]\s*(?:R|ZAR)?\s*([0-9][0-9,]*\.?[0-9]{{0,2}})",t,re.I)
   if m:return money(m.group(1))
 return {"supplier_name":supplier,"invoice_number":number,"invoice_date":d,"currency":"ZAR" if re.search(r"\b(R|ZAR)\b",t,re.I) else None,"subtotal":amount(["subtotal","sub-total"]),"vat_amount":amount([r"VAT(?:\s*\(?15%?\)?)?","tax"]),"total_amount":amount([r"grand\s*total",r"total\s*due",r"amount\s*due","total"])}
def ai_fields(text):
 key=os.getenv("OPENROUTER_API_KEY","").strip()
 if not key:return None,"OpenRouter not configured; local OCR parsing used."
 prompt="Extract invoice fields from OCR text. Return ONLY JSON keys supplier_name, invoice_number, invoice_date (YYYY-MM-DD), currency, subtotal, vat_amount, total_amount. Use null if absent; never guess. Amounts numeric.\n\n"+text[:14000]
 res=requests.post("https://openrouter.ai/api/v1/chat/completions",headers={"Authorization":"Bearer "+key,"Content-Type":"application/json","X-Title":"Pascals Tech Invoice Studio"},json={"model":"openrouter/free","messages":[{"role":"user","content":prompt}],"temperature":0},timeout=90)
 if res.status_code!=200:raise RuntimeError(f"OpenRouter free router unavailable ({res.status_code}); no paid fallback used.")
 msg=res.json()["choices"][0]["message"]["content"];m=re.search(r"\{.*\}",msg,re.S)
 if not m:raise ValueError("AI response did not contain JSON.")
 f=json.loads(m.group(0))
 for k in ["subtotal","vat_amount","total_amount"]:f[k]=money(f.get(k))
 return f,"Tesseract/PyMuPDF + OpenRouter free model"
def process_invoice(upload,folder):
 data=upload.getvalue();suffix=Path(upload.name).suffix.lower()
 if suffix not in {".pdf",".png",".jpg",".jpeg",".tif",".tiff"}:raise ValueError("Unsupported file format.")
 digest=hashlib.sha256(data).hexdigest();target=Path(folder)/(digest[:16]+"_"+Path(upload.name).name);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
 text,method=read_document(data,suffix)
 if not text:raise ValueError("No readable text detected. Try a clearer or higher-resolution scan.")
 fields=local_fields(text)
 try:
  ai,ai_method=ai_fields(text)
  if ai:fields=ai;method=ai_method
  elif ai_method:method+=" · "+ai_method
 except Exception as e:method+=" · AI unavailable; local OCR retained ("+str(e)[:100]+")"
 return {"filename":upload.name,"file_path":str(target),"file_hash":digest,"fields":fields,"extracted_text":text,"extraction_method":method}
