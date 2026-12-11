import pytest
from modules.validation import validate_invoice
valid={"supplier_name":"Demo Supplies","invoice_number":"INV-1001","invoice_date":"2026-12-01","currency":"ZAR","subtotal":1000,"vat_amount":150,"total_amount":1150}
@pytest.mark.parametrize("change",[
{"supplier_name":None},{"invoice_number":None},{"invoice_date":None},{"currency":None},{"subtotal":None},{"vat_amount":None},{"total_amount":None},
{"invoice_date":"2026-99-99"},{"subtotal":-1},{"vat_amount":-1},{"total_amount":-1},{"total_amount":1200},{"subtotal":900},
{"vat_amount":200},{"supplier_name":""},{"invoice_number":""},{"invoice_date":"not-a-date"},{"currency":""},{"subtotal":"abc"}])
def test_invalid(change):
 d=valid.copy();d.update(change);assert not validate_invoice(d)["valid"]
def test_valid():assert validate_invoice(valid)["valid"]
def test_rounding():
 d=valid.copy();d["total_amount"]=1150.01;assert validate_invoice(d)["valid"]
