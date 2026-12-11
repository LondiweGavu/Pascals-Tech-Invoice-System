import pandas as pd
import plotly.express as px
import streamlit as st
from pathlib import Path
from dotenv import load_dotenv
from modules.database import init_db, get_invoices, get_counts, save_invoice, update_review
from modules.extraction import process_invoice
from modules.validation import validate_invoice

load_dotenv()
ROOT=Path(__file__).parent
UPLOAD_DIR=ROOT/"data"/"invoices"
UPLOAD_DIR.mkdir(parents=True,exist_ok=True)
init_db()
st.set_page_config(page_title="Pascals Tech | Invoice Studio",page_icon="🌿",layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
html,body,[class*="css"]{font-family:'DM Sans',sans-serif;color:#26352E}
.stApp{background:linear-gradient(135deg,#FAF8F2,#F3F7F1)}
h1,h2,h3{font-family:'Manrope',sans-serif;color:#26352E}
[data-testid="stSidebar"]{background:#E7EFE8;border-right:1px solid #D6E2D8}
[data-testid="stSidebar"] *{color:#314A3B}
.hero{background:linear-gradient(115deg,#496957,#789681);padding:28px 32px;border-radius:22px;color:white;margin-bottom:22px}
.hero h1{color:white!important;margin:0}.hero p{color:#F0F5F0;margin:8px 0 0}
.metric{background:white;border:1px solid #E5EAE3;border-radius:18px;padding:17px;min-height:105px}
.metric small{color:#758278;font-weight:600}.metric strong{display:block;color:#2E4939;font:800 2rem Manrope;margin-top:5px}
div.stButton>button{border-radius:12px;background:#6F8F7A;color:white;border:1px solid #6F8F7A;font-weight:700}
[data-testid="stFileUploader"]{background:white;border:1.5px dashed #A8BBAA;border-radius:16px}
</style>""",unsafe_allow_html=True)
def hero(t,s): st.markdown(f'<div class="hero"><h1>{t}</h1><p>{s}</p></div>',unsafe_allow_html=True)
def metric(t,v,e): st.markdown(f'<div class="metric"><small>{e} &nbsp;{t}</small><strong>{v}</strong></div>',unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## 🌿 PASCALS TECH")
    st.caption("INVOICE INTELLIGENCE STUDIO")
    st.divider()
    page=st.radio("WORKSPACE",["Dashboard","Upload invoices","Review queue","Invoice history","Reports"])
    st.divider()
    st.caption("OCR · AI extraction · Validation · Exception review")
    st.caption("Week 3 · Tech Career Accelerator")

records=get_invoices(); counts=get_counts()
if page=="Dashboard":
    hero("Your invoice workspace","A calmer, smarter way to process supplier invoices.")
    cols=st.columns(5)
    for c,(t,v,e) in zip(cols,[("Invoices received",counts["total"],"📄"),("Approved",counts["approved"],"🌱"),("Rejected",counts["rejected"],"⛔"),("Needs attention",counts["exception"],"🔎"),("Duplicate flags",counts["duplicates"],"🔁")]):
        with c: metric(t,v,e)
    st.write("")
    left,right=st.columns([1.5,1])
    with left:
        st.subheader("Recent invoice activity")
        if records:
            df=pd.DataFrame(records[:10]); cols=[x for x in ["filename","supplier_name","invoice_number","invoice_date","total_amount","status"] if x in df]
            st.dataframe(df[cols],use_container_width=True,hide_index=True)
        else: st.info("No invoices yet. Upload your first invoice to get started.")
    with right:
        st.subheader("Processing snapshot")
        if counts["total"]:
            d=pd.DataFrame({"Status":["Approved","Needs attention","Rejected"],"Invoices":[counts["approved"],counts["exception"],counts["rejected"]]})
            fig=px.pie(d,names="Status",values="Invoices",hole=.6,color_discrete_sequence=["#789681","#E9B99E","#C98279"])
            fig.update_layout(margin=dict(t=5,b=5,l=5,r=5),paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig,use_container_width=True)
        else: st.info("Your insights will appear after your first upload.")
    st.caption("AI/OCR results should be checked by finance staff before payment decisions.")
elif page=="Upload invoices":
    hero("Upload invoices","Add PDF or image invoices. Extraction and checks happen automatically.")
    st.markdown("**Supported formats:** PDF · PNG · JPG · JPEG · TIFF")
    uploads=st.file_uploader("Choose invoice files",type=["pdf","png","jpg","jpeg","tif","tiff"],accept_multiple_files=True)
    if uploads:
        st.write(f"**{len(uploads)} file(s) selected**")
        for f in uploads: st.caption(f"📎 {f.name} · {f.size:,} bytes")
        if st.button("✨ Process selected invoices",type="primary",use_container_width=True):
            progress=st.progress(0); outcomes=[]
            for i,f in enumerate(uploads):
                try:
                    result=process_invoice(f,UPLOAD_DIR)
                    check=validate_invoice(result["fields"])
                    result["validation_issues"]=check["issues"]
                    result["status"]="Exception" if check["issues"] else "Pending review"
                    result["filename"]=f.name
                    invoice_id,duplicate=save_invoice(result)
                    if duplicate: update_review(invoice_id,status="Exception",notes="Possible duplicate invoice detected.")
                    outcomes.append((f.name,"Exception" if duplicate or check["issues"] else "Pending review",result["extraction_method"],check["issues"]+ (["Possible duplicate invoice detected."] if duplicate else [])))
                except Exception as ex: outcomes.append((f.name,"Processing error","—",[str(ex)]))
                progress.progress((i+1)/len(uploads))
            st.subheader("Processing results")
            for name,status,method,issues in outcomes:
                with st.expander(f"{'🌱' if status=='Pending review' else '🔎'} {name} — {status}",expanded=bool(issues)):
                    st.caption("Extraction: "+method)
                    for issue in issues: st.warning(issue)
                    if not issues: st.success("No automated validation issues detected. Ready for accountant review.")
            st.success("Batch complete. Open Review Queue to inspect records.")
            st.rerun()
    st.info("Digital PDFs are read with PyMuPDF. Scanned PDFs and images are read locally with Tesseract OCR. If configured, OpenRouter's free router structures the extracted text. No paid model fallback is configured.")
elif page=="Review queue":
    hero("Review queue","Inspect extracted records, correct OCR errors and record accountant decisions.")
    queue=[r for r in records if r["status"] not in ("Approved","Rejected")]
    if not queue: st.success("Your review queue is clear. Upload invoices to begin.")
    for r in queue:
        with st.expander(f"🔎 {r['filename']} · {r['status']} · ID {r['id']}"):
            st.write(f"**Supplier:** {r.get('supplier_name') or 'Not detected'} | **Invoice:** {r.get('invoice_number') or 'Not detected'}")
            for issue in r.get("validation_issues",[]): st.warning(issue)
            st.caption(f"Extraction: {r.get('extraction_method','Unknown')} · {r.get('created_at','')}")
            a,b=st.columns(2)
            with a:
                if st.button("Approve",key=f"a{r['id']}"): update_review(r["id"],status="Approved",notes="Approved by reviewer"); st.rerun()
            with b:
                if st.button("Reject",key=f"r{r['id']}"): update_review(r["id"],status="Rejected",notes="Rejected by reviewer"); st.rerun()
            with st.form(f"edit{r['id']}"):
                st.caption("Correct extracted fields only. This does not create a new invoice.")
                x,y=st.columns(2)
                supplier=x.text_input("Supplier",r.get("supplier_name") or "")
                number=y.text_input("Invoice number",r.get("invoice_number") or "")
                x,y,z=st.columns(3)
                date=x.text_input("Invoice date (YYYY-MM-DD)",r.get("invoice_date") or "")
                currency=y.text_input("Currency",r.get("currency") or "ZAR")
                total=z.number_input("Total amount",min_value=0.0,value=float(r.get("total_amount") or 0),step=1.0)
                if st.form_submit_button("Save extraction corrections"):
                    update_review(r["id"],fields={"supplier_name":supplier,"invoice_number":number,"invoice_date":date,"currency":currency,"total_amount":total},status="Exception",notes="Extraction corrected; re-check invoice.")
                    st.rerun()
elif page=="Invoice history":
    hero("Invoice history","Search and export previously processed invoices.")
    term=st.text_input("Search supplier, invoice number or filename")
    found=[r for r in records if term.lower() in " ".join(str(r.get(k,"")) for k in ["supplier_name","invoice_number","filename"]).lower()] if term else records
    if found:
        df=pd.DataFrame(found); cols=[x for x in ["id","filename","supplier_name","invoice_number","invoice_date","currency","subtotal","vat_amount","total_amount","status","created_at"] if x in df]
        st.dataframe(df[cols],use_container_width=True,hide_index=True)
        st.download_button("⬇️ Download CSV",df[cols].to_csv(index=False).encode(),"pascals_invoice_history.csv","text/csv")
    else: st.info("No matching invoices found.")
else:
    hero("Reports & insights","Understand processing outcomes and recurring exceptions.")
    if records:
        df=pd.DataFrame(records); a,b=st.columns(2)
        with a:
            st.subheader("Invoice status")
            d=df["status"].value_counts().rename_axis("Status").reset_index(name="Invoices")
            st.plotly_chart(px.bar(d,x="Status",y="Invoices",color="Status",color_discrete_sequence=["#789681","#E9B99E","#C98279"]),use_container_width=True)
        with b:
            st.subheader("Invoice values")
            if "total_amount" in df:
                values=pd.to_numeric(df["total_amount"],errors="coerce").dropna()
                if not values.empty: st.plotly_chart(px.histogram(values,nbins=12,color_discrete_sequence=["#789681"]),use_container_width=True)
                else: st.info("No extracted totals yet.")
        st.write(f"**{counts['exception']}** invoice(s) currently need attention.")
    else: st.info("Reports will appear after invoices have been processed.")
st.divider()
st.caption("Pascals Tech · AI Invoice Processing & Exception Review System")
