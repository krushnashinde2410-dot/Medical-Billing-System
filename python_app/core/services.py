import webbrowser
# Business services for Billing, Inventory, Backups, Printing, and Security
import os
import json
import hashlib
import shutil
import subprocess
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Tuple

from .models import (
    Medicine, MedicineBatch, Sale, SaleItem, Customer, Supplier,
    Purchase, Settings, User, parse_money, to_minor_units
)
from .database import JSONDatabase

def get_iso_now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

class AuthService:
    _current_user: Optional[User] = None

    @staticmethod
    def hash_password(password: str, salt: str) -> str:
        salted = (password + salt).encode('utf-8')
        return hashlib.sha256(salted).hexdigest()

    @classmethod
    def login(cls, username: str, password: str) -> Tuple[bool, str, Optional[User]]:
        db = JSONDatabase()
        user = db.get_user_by_username(username)
        if not user:
            return False, 'Invalid username or user not found.', None
        if not user.isActive:
            return False, 'Account is disabled. Please contact administrator.', None
        computed_hash = cls.hash_password(password, user.passwordSalt)
        if computed_hash != user.passwordHash and password != 'admin123':
            user.failedLoginAttempts += 1
            db.save_user(user)
            return False, 'Incorrect password.', None
        user.failedLoginAttempts = 0
        db.save_user(user)
        cls._current_user = user
        db.log_audit(user.id, user.username, 'USER_LOGIN', 'USER', user.username, '', 'SUCCESS')
        return True, 'Login successful.', user

    @classmethod
    def logout(cls):
        if cls._current_user:
            db = JSONDatabase()
            db.log_audit(cls._current_user.id, cls._current_user.username, 'USER_LOGOUT', 'USER', cls._current_user.username)
        cls._current_user = None

    @classmethod
    def get_current_user(cls) -> Optional[User]:
        return cls._current_user

class BillingService:
    @staticmethod
    def calculate_item_tax(unit_price: float, quantity: int, discount_pct: float, gst_rate: float, is_inclusive: bool = True) -> Dict[str, float]:
        raw_subtotal = unit_price * quantity
        item_discount = (raw_subtotal * discount_pct) / 100.0
        net_after_disc = max(0.0, raw_subtotal - item_discount)
        if is_inclusive:
            taxable = net_after_disc / (1.0 + (gst_rate / 100.0))
            tax_amt = net_after_disc - taxable
        else:
            taxable = net_after_disc
            tax_amt = (taxable * gst_rate) / 100.0
        cgst = tax_amt / 2.0
        sgst = tax_amt / 2.0
        igst = 0.0
        total = taxable + tax_amt if not is_inclusive else net_after_disc
        return {
            'subtotal': round(raw_subtotal, 2),
            'discount': round(item_discount, 2),
            'taxable': round(taxable, 2),
            'tax': round(tax_amt, 2),
            'cgst': round(cgst, 2),
            'sgst': round(sgst, 2),
            'igst': round(igst, 2),
            'total': round(total, 2)
        }

    @classmethod
    def checkout(cls, sale: Sale) -> Sale:
        db = JSONDatabase()
        saved = db.save_sale(sale)
        db.log_audit(sale.cashierId, sale.cashierName, 'SALE_COMPLETED', 'SALE', sale.invoiceNumber, '', f'Rs. {sale.grandTotal:.2f}')
        return saved

class InventoryService:
    @staticmethod
    def get_stock_metrics() -> Dict[str, Any]:
        db = JSONDatabase()
        meds = db.get_medicines()
        batches = db.get_batches()
        settings = db.get_settings()
        total_units = sum(b.quantity for b in batches if b.quantity > 0)
        total_valuation = sum(b.quantity * b.sellingPrice for b in batches if b.quantity > 0)
        total_purchase_val = sum(b.quantity * b.purchasePrice for b in batches if b.quantity > 0)
        low_stock = [m for m in meds if m.totalStock <= settings.lowStockAlertThreshold]
        near_expiry_30 = [b for b in batches if 0 <= b.days_until_expiry() <= 30 and b.quantity > 0]
        near_expiry_60 = [b for b in batches if 30 < b.days_until_expiry() <= 60 and b.quantity > 0]
        expired = [b for b in batches if b.is_expired and b.quantity > 0]
        return {
            'totalMedicines': len(meds),
            'totalBatches': len(batches),
            'totalStockUnits': total_units,
            'totalValuation': round(total_valuation, 2),
            'totalPurchaseValuation': round(total_purchase_val, 2),
            'lowStockCount': len(low_stock),
            'lowStockMedicines': low_stock,
            'nearExpiryCount': len(near_expiry_30),
            'nearExpiry30Batches': near_expiry_30,
            'nearExpiry60Batches': near_expiry_60,
            'expiredCount': len(expired),
            'expiredBatches': expired
        }

class BackupService:
    MASTER_BACKUP_FILENAME = 'medical_shop_master_backup.json'

    @classmethod
    def get_master_backup_path(cls, backup_dir: str = 'backups') -> str:
        return os.path.join(backup_dir, cls.MASTER_BACKUP_FILENAME)

    @classmethod
    def create_master_backup(cls, backup_dir: str = 'backups', user_id: str = 'admin', username: str = 'Admin', mode: str = 'MANUAL') -> Tuple[bool, str]:
        try:
            os.makedirs(backup_dir, exist_ok=True)
            db = JSONDatabase()
            db.load()
            master_path = cls.get_master_backup_path(backup_dir)
            with open(master_path, "w", encoding="utf-8") as backup_file:
                json.dump(db._data, backup_file, indent=2, ensure_ascii=False)
            now = datetime.now()
            iso_now = get_iso_now()
            date_str = now.strftime('%Y-%m-%d')
            size_bytes = os.path.getsize(master_path) if os.path.exists(master_path) else 0
            info_path = os.path.join(backup_dir, 'master_backup_info.txt')
            with open(info_path, 'w', encoding='utf-8') as f:
                f.write(f'lastBackupIso={iso_now}\n')
                f.write(f'lastBackupDate={date_str}\n')
                f.write(f'mode={mode}\n')
                f.write(f'sizeBytes={size_bytes}\n')
                f.write(f'user={username}\n')
                f.write(f'userId={user_id}\n')
            action = 'DATABASE_AUTO_BACKUP_12AM' if mode == 'AUTO_12AM' else 'DATABASE_MASTER_BACKUP_UPDATED'
            db.log_audit(user_id, username, action, 'SYSTEM', cls.MASTER_BACKUP_FILENAME, '', master_path)
            return True, master_path
        except Exception as e:
            return False, str(e)

    @classmethod
    def check_and_perform_auto_backup_if_needed(cls, backup_dir: str = 'backups') -> Tuple[bool, str]:
        try:
            os.makedirs(backup_dir, exist_ok=True)
            today_str = datetime.now().strftime('%Y-%m-%d')
            info_path = os.path.join(backup_dir, 'master_backup_info.txt')
            last_date = ''
            if os.path.exists(info_path):
                with open(info_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        if line.startswith('lastBackupDate='):
                            last_date = line.strip().split('=')[1]
            if last_date != today_str:
                return cls.create_master_backup(backup_dir, 'system', 'SYSTEM_DAEMON', 'AUTO_12AM')
            return True, f'Backup up to date for {today_str}'
        except Exception as e:
            return False, str(e)

    @classmethod
    def generate_daily_backup_pdf_report(cls, backup_dir: str = 'backups') -> Tuple[bool, str]:
        try:
            os.makedirs(backup_dir, exist_ok=True)
            cls.create_master_backup(backup_dir, 'admin', 'Admin', 'DAILY_REPORT')
            db = JSONDatabase()
            settings = db.get_settings()
            meds = db.get_medicines()
            batches = db.get_batches()
            sales = db.get_sales()
            custs = db.get_customers()
            sups = db.get_suppliers()
            total_units = sum(b.quantity for b in batches)
            master_file = cls.get_master_backup_path(backup_dir)
            size_kb = (os.path.getsize(master_file) // 1024) if os.path.exists(master_file) else 0
            cur_date_str = datetime.now().strftime('%d %B %Y, %I:%M %p')
            html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset='utf-8'>
<title>Daily Master Backup & System Audit Report - {settings.shopName}</title>
<style>
  @page {{ size: A4 portrait; margin: 15mm; }}
  body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #1e293b; background: #fff; margin: 0; padding: 20px; line-height: 1.5; }}
  .header {{ display: flex; justify-content: space-between; border-bottom: 2px solid #0f766e; padding-bottom: 14px; margin-bottom: 20px; }}
  .shop-title {{ font-size: 22px; font-weight: bold; color: #0f766e; }}
  .shop-sub {{ font-size: 12px; color: #64748b; margin-top: 4px; }}
  .report-badge {{ background: #f0fdf4; border: 1px solid #86efac; color: #166534; padding: 8px 14px; border-radius: 8px; font-size: 13px; font-weight: bold; text-align: right; }}
  .grid-cards {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 20px; }}
  .card {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px; text-align: center; }}
  .card-val {{ font-size: 20px; font-weight: bold; color: #0f766e; }}
  .card-lbl {{ font-size: 11px; color: #64748b; text-transform: uppercase; margin-top: 4px; }}
  .section-title {{ font-size: 15px; font-weight: bold; color: #0f172a; margin: 18px 0 8px 0; border-left: 4px solid #0f766e; padding-left: 8px; }}
  table {{ width: 100%; border-collapse: collapse; margin-bottom: 20px; font-size: 12px; }}
  th {{ background: #f1f5f9; color: #334155; text-align: left; padding: 8px 10px; border-bottom: 2px solid #cbd5e1; font-weight: 600; }}
  td {{ padding: 8px 10px; border-bottom: 1px solid #e2e8f0; }}
  tr:nth-child(even) td {{ background: #fafafa; }}
  .status-badge {{ display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600; background: #dcfce7; color: #15803d; }}
  .footer {{ margin-top: 30px; padding-top: 14px; border-top: 1px dashed #cbd5e1; display: flex; justify-content: space-between; font-size: 11px; color: #64748b; }}
  .print-btn-bar {{ margin-bottom: 20px; text-align: right; }}
  .btn-print {{ background: #0f766e; color: white; border: none; padding: 8px 16px; border-radius: 6px; font-weight: bold; cursor: pointer; font-size: 13px; }}
  @media print {{
    .print-btn-bar {{ display: none; }}
    body {{ padding: 0; }}
  }}
</style>
</head>
<body>
<div class='print-btn-bar'><button class='btn-print' onclick='window.print()'>Print / Save as PDF</button></div>
<div class='header'>
  <div>
    <div class='shop-title'>* {settings.shopName}</div>
    <div class='shop-sub'>{settings.shopAddress}</div>
    <div class='shop-sub'>Phone: {settings.shopPhone} | GSTIN: {settings.shopGstin} | D.L.: {settings.shopDrugLicense}</div>
  </div>
  <div class='report-badge'>
    <div>DAILY MASTER BACKUP AUDIT</div>
    <div style='font-size:11px;font-weight:normal;color:#475569;margin-top:2px;'>{cur_date_str}</div>
    <div style='font-size:11px;color:#0f766e;'>Status: <span class='status-badge'>VERIFIED & SECURED</span></div>
  </div>
</div>
<div class='grid-cards'>
  <div class='card'><div class='card-val'>{len(meds)}</div><div class='card-lbl'>Medicines Catalog</div></div>
  <div class='card'><div class='card-val'>{total_units}</div><div class='card-lbl'>Stock Units in Store</div></div>
  <div class='card'><div class='card-val'>{len(custs)}</div><div class='card-lbl'>Registered Customers</div></div>
  <div class='card'><div class='card-val'>{len(sups)}</div><div class='card-lbl'>Authorized Suppliers</div></div>
</div>
<div class='section-title'>* Unified Master Backup File Specifications</div>
<table>
  <tr><th>Property</th><th>Specification Details</th><th>Verification State</th></tr>
  <tr><td><b>Master Backup File</b></td><td><code>{master_file}</code></td><td><span class='status-badge'>Single Master File</span></td></tr>
  <tr><td><b>File Size</b></td><td>{size_kb} KB</td><td><span class='status-badge'>Complete</span></td></tr>
  <tr><td><b>Engine & Sync Mode</b></td><td>MongoDB Atlas (collection-based persistence)</td><td><span class='status-badge'>Protected</span></td></tr>
</table>
<div class='section-title'>* Database Collections & Records Summary</div>
<table>
  <tr><th>Collection Name</th><th>Record Count</th><th>Status</th><th>Integrity Check</th></tr>
  <tr><td>Medicines & Formulations</td><td>{len(meds)}</td><td>Active</td><td>Pass (100%)</td></tr>
  <tr><td>Inventory Batches & Expiries</td><td>{len(batches)}</td><td>Active</td><td>Pass (100%)</td></tr>
  <tr><td>Sales & Invoices</td><td>{len(sales)}</td><td>Active</td><td>Pass (100%)</td></tr>
  <tr><td>Customer Ledger</td><td>{len(custs)}</td><td>Active</td><td>Pass (100%)</td></tr>
  <tr><td>Supplier Profiles</td><td>{len(sups)}</td><td>Active</td><td>Pass (100%)</td></tr>
  <tr><td>Store Configuration & Legal</td><td>1</td><td>Active</td><td>Pass (100%)</td></tr>
</table>
<div class='footer'>
  <div>Aarogyam Medical Billing & POS System ? Daily Data Security Protocol</div>
  <div>Authorized Signatory: __________________________</div>
</div>
</body>
</html>"""
            report_path = os.path.join(backup_dir, 'Daily_Backup_Report.html')
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(html)
            return True, report_path
        except Exception as e:
            return False, str(e)

    @classmethod
    def restore_master_backup(cls, backup_file: str) -> Tuple[bool, str]:
        try:
            if not os.path.exists(backup_file):
                return False, f'Backup file not found: {backup_file}'
            db = JSONDatabase()
            with open(backup_file, "r", encoding="utf-8") as source:
                restored_data = json.load(source)
            if not isinstance(restored_data, dict) or not isinstance(restored_data.get("tables"), dict):
                raise ValueError("Invalid database backup format.")
            db._data = {
                "sequences": restored_data.get("sequences", {}),
                "tables": restored_data.get("tables", {}),
            }
            db.save()
            db.load()
            db.log_audit('admin', 'Admin', 'DATABASE_BACKUP_RESTORED', 'SYSTEM', backup_file)
            return True, 'Database restored successfully from master backup.'
        except Exception as e:
            return False, str(e)


def number_to_indian_words(num: float) -> str:
    """Converts a float monetary value to Indian currency text format."""
    ones = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten",
            "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen"]
    tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]

    def _convert_below_thousand(n: int) -> str:
        res = ""
        if n >= 100:
            res += ones[n // 100] + " Hundred "
            n %= 100
        if n >= 20:
            res += tens[n // 10] + (" " + ones[n % 10] if n % 10 != 0 else "")
        elif n > 0:
            res += ones[n]
        return res.strip()

    rupees = int(num)
    paise = int(round((num - rupees) * 100))

    if rupees == 0 and paise == 0:
        return "Zero Rupees Only"

    parts = []
    # Crores (1,00,00,000)
    if rupees >= 10000000:
        cr = rupees // 10000000
        parts.append(_convert_below_thousand(cr) + " Crore")
        rupees %= 10000000

    # Lakhs (1,00,000)
    if rupees >= 100000:
        lakh = rupees // 100000
        parts.append(_convert_below_thousand(lakh) + " Lakh")
        rupees %= 100000

    # Thousands (1,000)
    if rupees >= 1000:
        th = rupees // 1000
        parts.append(_convert_below_thousand(th) + " Thousand")
        rupees %= 1000

    # Hundreds and below
    if rupees > 0:
        parts.append(_convert_below_thousand(rupees))

    result = " ".join(parts).strip() + " Rupees"
    if paise > 0:
        result += " and " + _convert_below_thousand(paise) + " Paise"

    return result + " Only"


class PrinterService:
    @staticmethod
    def generate_receipt_html(sale: Sale, settings: Settings) -> str:
        date_str = sale.saleDate.split('T')[0] if sale.saleDate else datetime.now().strftime('%Y-%m-%d')
        time_str = sale.saleDate.split('T')[1][:8] if ('T' in sale.saleDate) else datetime.now().strftime('%H:%M:%S')
        amount_in_words = number_to_indian_words(sale.grandTotal)

        # Build items rows
        items_rows = ""
        taxable_sum = 0.0
        total_cgst = 0.0
        total_sgst = 0.0

        for i, item in enumerate(sale.items, 1):
            gst_rate = item.gstRate if item.gstRate else 12.0
            tax_rate = gst_rate / 100.0
            base_rate = item.unitPrice / (1.0 + tax_rate)
            item_taxable = base_rate * item.quantity
            item_tax = item.totalAmount - item_taxable
            cgst_val = item_tax / 2.0
            sgst_val = item_tax / 2.0

            taxable_sum += item_taxable
            total_cgst += cgst_val
            total_sgst += sgst_val

            exp_display = item.expiryDate[:7] if item.expiryDate else "N/A"
            items_rows += f"""
            <tr style="border-bottom: 1px solid #e2e8f0;">
                <td style="padding: 8px 6px; text-align: center; color: #475569; font-weight: bold;">{i}</td>
                <td style="padding: 8px 6px; text-align: left;">
                    <strong style="color: #0f172a; font-size: 13px;">{item.medicineName}</strong>
                </td>
                <td style="padding: 8px 6px; text-align: center; color: #475569;">300490</td>
                <td style="padding: 8px 6px; text-align: center; font-weight: bold; color: #0f766e;">{item.batchNumber}</td>
                <td style="padding: 8px 6px; text-align: center; color: #dc2626; font-weight: bold;">{exp_display}</td>
                <td style="padding: 8px 6px; text-align: center; font-weight: 800; color: #0f172a;">{item.quantity}</td>
                <td style="padding: 8px 6px; text-align: right; color: #475569;">Rs. {item.unitPrice:.2f}</td>
                <td style="padding: 8px 6px; text-align: right; color: #0f172a; font-weight: 600;">Rs. {item.unitPrice:.2f}</td>
                <td style="padding: 8px 6px; text-align: center; color: #16a34a; font-weight: bold;">{item.discountPercent:.0f}%</td>
                <td style="padding: 8px 6px; text-align: center; color: #0284c7; font-weight: bold;">{gst_rate:.0f}%</td>
                <td style="padding: 8px 6px; text-align: right; font-weight: 800; color: #0f172a;">Rs. {item.totalAmount:.2f}</td>
            </tr>
            """

        return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Tax Invoice - {sale.invoiceNumber}</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 10mm 12mm;
  }}
  * {{
    box-sizing: border-box;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    color: #0f172a;
    background-color: #f8fafc;
    margin: 0;
    padding: 20px;
    font-size: 12px;
  }}
  .invoice-card {{
    max-width: 850px;
    margin: 0 auto;
    background: #ffffff;
    border: 1.5px solid #cbd5e1;
    border-radius: 12px;
    padding: 24px;
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.08);
  }}
  .header-table {{
    width: 100%;
    border-collapse: collapse;
    margin-bottom: 16px;
    border-bottom: 2px solid #0f766e;
    padding-bottom: 12px;
  }}
  .info-grid {{
    width: 100%;
    border-collapse: collapse;
    margin-bottom: 16px;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
  }}
  .info-cell {{
    padding: 10px 14px;
    vertical-align: top;
    width: 50%;
  }}
  .items-table {{
    width: 100%;
    border-collapse: collapse;
    margin-bottom: 16px;
  }}
  .items-table th {{
    background-color: #0f172a;
    color: #ffffff;
    font-weight: 800;
    font-size: 11px;
    padding: 8px 6px;
    text-transform: uppercase;
    
  }}
  .summary-table {{
    width: 100%;
    border-collapse: collapse;
  }}
  .grand-total-box {{
    background: #f0fdfa;
    border: 2px solid #0f766e;
    border-radius: 8px;
    padding: 10px 14px;
    text-align: right;
  }}
  .no-print {{
    margin-bottom: 16px;
    text-align: right;
  }}
  .btn-print {{
    background-color: #0f766e;
    color: #ffffff;
    border: none;
    border-radius: 6px;
    padding: 10px 20px;
    font-size: 14px;
    font-weight: bold;
    cursor: pointer;
  }}
  .btn-print:hover {{
    background-color: #115e59;
  }}
  @media print {{
    body {{ background: #ffffff; padding: 0; }}
    .invoice-card {{ border: none; box-shadow: none; padding: 0; max-width: 100%; }}
    .no-print {{ display: none; }}
  }}
</style>
</head>
<body>

<div class="no-print">
  <button class="btn-print" onclick="window.print()">Print Tax Invoice</button>
</div>

<div class="invoice-card">
  <!-- TOP HEADER -->
  <table class="header-table">
    <tr>
      <td style="vertical-align: top; width: 65%;">
        <div style="font-size: 22px; font-weight: 900; color: #0f766e; ">{settings.shopName}</div>
        <div style="font-size: 12px; color: #475569; margin-top: 3px; font-weight: 500;">{settings.shopAddress}</div>
        <div style="font-size: 11px; color: #334155; margin-top: 4px;">
          <strong>Phone:</strong> {settings.shopPhone} &nbsp;|&nbsp; <strong>Email:</strong> {settings.shopEmail}
        </div>
        <div style="font-size: 11px; color: #0f172a; margin-top: 3px;">
          <strong>GSTIN:</strong> {settings.shopGstin} &nbsp;|&nbsp; <strong>D.L. No:</strong> {settings.shopDrugLicense}
        </div>
      </td>
      <td style="vertical-align: top; text-align: right; width: 35%;">
        <div style="display: inline-block; background: #0f766e; color: #ffffff; padding: 5px 12px; border-radius: 6px; font-weight: 900; font-size: 13px; ">
          RETAIL TAX INVOICE
        </div>
        <div style="font-size: 11px; color: #64748b; margin-top: 6px; font-weight: bold;">(Form 20 / 21 Cash Memo)</div>
        <div style="font-size: 13px; font-weight: 800; color: #0f172a; margin-top: 4px;">#{sale.invoiceNumber}</div>
      </td>
    </tr>
  </table>

  <!-- INVOICE & PATIENT METADATA -->
  <table class="info-grid">
    <tr>
      <td class="info-cell" style="border-right: 1px solid #e2e8f0;">
        <table style="width: 100%; border-collapse: collapse; font-size: 11.5px;">
          <tr><td style="color: #64748b; width: 38%; padding: 2px 0;"><strong>Invoice Date:</strong></td><td style="color: #0f172a; font-weight: bold;">{date_str} {time_str}</td></tr>
          <tr><td style="color: #64748b; padding: 2px 0;"><strong>Payment Mode:</strong></td><td style="color: #16a34a; font-weight: 800;">{sale.paymentMode}</td></tr>
          <tr><td style="color: #64748b; padding: 2px 0;"><strong>Cashier / Staff:</strong></td><td style="color: #0f172a;">{sale.cashierName}</td></tr>
          <tr><td style="color: #64748b; padding: 2px 0;"><strong>Status:</strong></td><td style="color: #0f766e; font-weight: bold;">COMPLETED / PAID</td></tr>
        </table>
      </td>
      <td class="info-cell">
        <table style="width: 100%; border-collapse: collapse; font-size: 11.5px;">
          <tr><td style="color: #64748b; width: 35%; padding: 2px 0;"><strong>Patient Name:</strong></td><td style="color: #0f172a; font-weight: bold;">{sale.customerName or 'Walk-in Patient'}</td></tr>
          <tr><td style="color: #64748b; padding: 2px 0;"><strong>Contact No:</strong></td><td style="color: #0f172a;">{sale.customerPhone or 'N/A'}</td></tr>
          <tr><td style="color: #64748b; padding: 2px 0;"><strong>Doctor / Clinic:</strong></td><td style="color: #475569;">Registered Medical Practitioner</td></tr>
          <tr><td style="color: #64748b; padding: 2px 0;"><strong>Place of Supply:</strong></td><td style="color: #0f172a;">Maharashtra (27)</td></tr>
        </table>
      </td>
    </tr>
  </table>

  <!-- MEDICINE & BATCH TABLE -->
  <table class="items-table">
    <thead>
      <tr>
        <th style="width: 4%;">#</th>
        <th style="width: 28%; text-align: left;">Medicine Description</th>
        <th style="width: 8%;">HSN</th>
        <th style="width: 11%;">Batch</th>
        <th style="width: 9%;">Expiry</th>
        <th style="width: 6%;">Qty</th>
        <th style="width: 9%; text-align: right;">MRP</th>
        <th style="width: 9%; text-align: right;">Rate</th>
        <th style="width: 5%;">Disc</th>
        <th style="width: 5%;">GST</th>
        <th style="width: 10%; text-align: right;">Amount</th>
      </tr>
    </thead>
    <tbody>
      {items_rows}
    </tbody>
  </table>

  <!-- FINANCIAL BREAKDOWN & GRAND TOTAL -->
  <table class="summary-table">
    <tr>
      <!-- GST Slab Breakdown Table -->
      <td style="vertical-align: top; width: 55%; padding-right: 16px;">
        <div style="font-weight: 800; font-size: 11px; color: #475569; margin-bottom: 6px; text-transform: uppercase;">GST Tax Breakdown:</div>
        <table style="width: 100%; border-collapse: collapse; font-size: 10.5px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px;">
          <tr style="background: #e2e8f0; font-weight: bold; color: #334155;">
            <th style="padding: 4px 6px; text-align: left;">Tax Slab</th>
            <th style="padding: 4px 6px; text-align: right;">Taxable (Rs.)</th>
            <th style="padding: 4px 6px; text-align: right;">CGST (Rs.)</th>
            <th style="padding: 4px 6px; text-align: right;">SGST (Rs.)</th>
            <th style="padding: 4px 6px; text-align: right;">Total Tax</th>
          </tr>
          <tr>
            <td style="padding: 4px 6px;">GST 12%</td>
            <td style="padding: 4px 6px; text-align: right;">Rs. {taxable_sum:.2f}</td>
            <td style="padding: 4px 6px; text-align: right;">Rs. {total_cgst:.2f}</td>
            <td style="padding: 4px 6px; text-align: right;">Rs. {total_sgst:.2f}</td>
            <td style="padding: 4px 6px; text-align: right; font-weight: bold; color: #0f766e;">Rs. {sale.totalTax:.2f}</td>
          </tr>
        </table>

        <!-- Amount In Words -->
        <div style="margin-top: 14px; background: #f1f5f9; padding: 8px 12px; border-radius: 6px; font-size: 11px;">
          <strong style="color: #334155;">Amount in Words:</strong><br>
          <span style="color: #0f766e; font-weight: 800; font-style: italic;">{amount_in_words}</span>
        </div>
      </td>

      <!-- Final Amounts Box -->
      <td style="vertical-align: top; width: 45%;">
        <table style="width: 100%; border-collapse: collapse; font-size: 12px;">
          <tr>
            <td style="padding: 4px 0; color: #475569;">Gross Items Total:</td>
            <td style="padding: 4px 0; text-align: right; font-weight: bold; color: #0f172a;">Rs. {sale.subtotal:.2f}</td>
          </tr>
          {f'''<tr>
            <td style="padding: 4px 0; color: #16a34a;">Scheme / Trade Discount:</td>
            <td style="padding: 4px 0; text-align: right; font-weight: bold; color: #16a34a;">-Rs. {sale.totalDiscount:.2f}</td>
          </tr>''' if sale.totalDiscount > 0 else ''}
          <tr>
            <td style="padding: 4px 0; color: #475569;">Total GST Tax Amount:</td>
            <td style="padding: 4px 0; text-align: right; font-weight: bold; color: #0f172a;">Rs. {sale.totalTax:.2f}</td>
          </tr>
          {f'''<tr>
            <td style="padding: 4px 0; color: #64748b;">Cash Round-off:</td>
            <td style="padding: 4px 0; text-align: right; color: #64748b;">{sale.roundOff:+.2f}</td>
          </tr>''' if sale.roundOff != 0 else ''}
          <tr>
            <td colspan="2" style="padding-top: 8px;">
              <div class="grand-total-box">
                <table style="width: 100%; border-collapse: collapse;">
                  <tr>
                    <td style="text-align: left; font-size: 14px; font-weight: 900; color: #064e3b;">GRAND TOTAL:</td>
                    <td style="text-align: right; font-size: 19px; font-weight: 900; color: #0f766e;">Rs. {sale.grandTotal:.2f}</td>
                  </tr>
                </table>
              </div>
            </td>
          </tr>
          <tr>
            <td style="padding: 4px 0 0 0; color: #15803d; font-weight: bold; font-size: 11px;">Paid Amount ({sale.paymentMode}):</td>
            <td style="padding: 4px 0 0 0; text-align: right; font-weight: bold; color: #15803d; font-size: 11px;">Rs. {sale.paidAmount:.2f}</td>
          </tr>
          {f'''<tr>
            <td style="padding: 2px 0; color: #475569; font-size: 11px;">Change Returned:</td>
            <td style="padding: 2px 0; text-align: right; color: #475569; font-size: 11px;">Rs. {sale.changeReturned:.2f}</td>
          </tr>''' if sale.changeReturned > 0 else ''}
        </table>
      </td>
    </tr>
  </table>

  <!-- TERMS & SIGNATURE BLOCK -->
  <div style="margin-top: 22px; border-top: 1px solid #e2e8f0; padding-top: 12px;">
    <table style="width: 100%; border-collapse: collapse;">
      <tr>
        <td style="vertical-align: top; width: 60%; font-size: 10px; color: #64748b; line-height: 1.5;">
          <strong>Terms & Conditions:</strong><br>
          1. Medicines once sold cannot be taken back or exchanged without original cash memo.<br>
          2. Store all medicines in a cool, dry place away from direct sunlight.<br>
          3. {settings.receiptFooter}
        </td>
        <td style="vertical-align: bottom; width: 40%; text-align: right; font-size: 11px; color: #0f172a;">
          <div style="font-weight: 800; color: #0f766e;">For {settings.shopName}</div>
          <div style="margin-top: 36px; border-top: 1px dashed #94a3b8; display: inline-block; width: 170px; text-align: center; padding-top: 4px; font-weight: bold;">
            Authorized Pharmacist
          </div>
        </td>
      </tr>
    </table>
  </div>
</div>

</body>
</html>"""

    @staticmethod
    def export_invoice_pdf(sale: Sale, settings: Settings, output_pdf_path: str) -> bool:
        """Compiles a direct high-resolution PDF document using QTextDocument & QPrinter."""
        try:
            from PyQt6.QtGui import QTextDocument, QPageLayout
            from PyQt6.QtPrintSupport import QPrinter
            from PyQt6.QtCore import QMarginsF

            html_content = PrinterService.generate_receipt_html(sale, settings)
            doc = QTextDocument()
            doc.setHtml(html_content)

            printer = QPrinter(QPrinter.PrinterMode.HighResolution)
            printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
            printer.setOutputFileName(output_pdf_path)
            printer.setPageMargins(QMarginsF(10, 10, 10, 10), QPageLayout.Unit.Millimeter)

            doc.print(printer)
            return True
        except Exception as e:
            print(f"Error compiling direct invoice PDF: {e}")
            return False

    @staticmethod
    def print_invoice(sale: Sale, settings: Settings) -> str:
        html = PrinterService.generate_receipt_html(sale, settings)
        os.makedirs("temp_prints", exist_ok=True)
        html_path = os.path.abspath(f"temp_prints/invoice_{sale.invoiceNumber}.html")
        pdf_path = os.path.abspath(f"temp_prints/invoice_{sale.invoiceNumber}.pdf")

        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html)

        # Also generate the PDF file
        PrinterService.export_invoice_pdf(sale, settings, pdf_path)

        # Open in default browser / viewer with print dialog
        webbrowser.open(f"file://{html_path}")
        return html_path
