import os
import random
import json
import csv
import io
from config.settings import DECOY_PATH
from logs.logger import log_event


def load_decoy():
    """Generate a realistic decoy vault with varied fake files."""
    os.makedirs(DECOY_PATH, exist_ok=True)
    log_event("Decoy vault loaded — generating fake files")

    _create_bank_statement()
    _create_passwords_file()
    _create_tax_document()
    _create_medical_records()
    _create_crypto_wallet()
    _create_personal_notes()
    _create_contacts_csv()
    _create_insurance_doc()
    _create_investment_portfolio()
    _create_email_backup()


def get_decoy_files():
    """Return list of files in the decoy folder."""
    if os.path.exists(DECOY_PATH):
        return sorted(os.listdir(DECOY_PATH))
    return []


# =============================================
# DECOY FILE GENERATORS
# =============================================

def _create_bank_statement():
    content = """═══════════════════════════════════════════
    FIRST NATIONAL BANK — ACCOUNT STATEMENT
═══════════════════════════════════════════

Account Holder: James R. Mitchell
Account Number: ****-****-****-4821
Statement Period: March 1 – March 31, 2026

OPENING BALANCE:                    $24,891.33

TRANSACTIONS:
─────────────────────────────────────────────
03/02  Direct Deposit — Employer      +$4,250.00
03/05  Amazon.com                       -$127.49
03/07  Whole Foods Market                -$89.32
03/10  Transfer to Savings             -$500.00
03/12  Netflix Subscription              -$15.99
03/14  Gas Station — Shell               -$52.18
03/15  Direct Deposit — Employer      +$4,250.00
03/18  Rent Payment                  -$1,850.00
03/20  Electric Bill — ConEd           -$142.67
03/22  Restaurant — Olive Garden        -$67.84
03/25  ATM Withdrawal                  -$200.00
03/27  Phone Bill — Verizon            -$89.99
03/28  Grocery — Trader Joe's           -$134.22
03/30  Interest Earned                   +$12.41

CLOSING BALANCE:                    $30,134.04
SAVINGS ACCOUNT:                    $18,750.00

═══════════════════════════════════════════
"""
    _write(f"{DECOY_PATH}/Bank_Statement_March_2026.txt", content)


def _create_passwords_file():
    content = """# Personal Passwords — KEEP SECURE
# Last updated: March 2026

Gmail (james.mitchell92@gmail.com)
  Password: Tr0ub4dor&3!xK

Facebook
  Email: james.mitchell92@gmail.com
  Password: Fb_s3cur3#2026

Amazon
  Email: james.mitchell92@gmail.com
  Password: @mzn_Sh0pp1ng!

Netflix
  Email: james.mitchell92@gmail.com
  Password: N3tfl1x_Str3am#

Bank (First National)
  Username: jmitchell4821
  Password: B@nk1ng_S3cur3!
  Security Q: Mother's maiden name → Anderson

Crypto Exchange (Coinbase)
  Email: james.mitchell92@gmail.com
  Password: Cr7pt0_H0dl!2026
  2FA: Authenticator app

Work VPN
  Username: j.mitchell
  Password: C0rp_Vpn#2026!

WiFi (Home)
  SSID: Mitchell_Home_5G
  Password: H0m3_W1f1_2026!

SSH Key Passphrase: $sh_K3y_P@ss!
"""
    _write(f"{DECOY_PATH}/passwords_master.txt", content)


def _create_tax_document():
    content = """═══════════════════════════════════════════
         TAX RETURN SUMMARY — 2025
═══════════════════════════════════════════

Name: James R. Mitchell
SSN: ***-**-4821
Filing Status: Single

INCOME:
  W-2 Wages:                       $102,000.00
  Freelance Income (1099):           $8,400.00
  Investment Dividends:              $1,234.56
  Interest Income:                     $312.89
  ─────────────────────────────────────────
  Total Gross Income:              $111,947.45

DEDUCTIONS:
  Standard Deduction:              -$13,850.00
  Student Loan Interest:            -$2,500.00
  HSA Contribution:                 -$3,650.00
  ─────────────────────────────────────────
  Taxable Income:                   $91,947.45

TAX OWED:                          $15,831.00
TAX WITHHELD:                      $17,200.00
  ─────────────────────────────────────────
  REFUND DUE:                       $1,369.00

Filed: April 12, 2026
Preparer: H&R Block — Ref #TX-2026-88421
═══════════════════════════════════════════
"""
    _write(f"{DECOY_PATH}/Tax_Return_2025.txt", content)


def _create_medical_records():
    content = """═══════════════════════════════════════════
       MEDICAL RECORDS — CONFIDENTIAL
═══════════════════════════════════════════

Patient: James R. Mitchell
DOB: 06/15/1992
Blood Type: O+
Insurance: BlueCross BlueShield — ID: BCB-449821

PRIMARY PHYSICIAN: Dr. Sarah Chen
  Phone: (555) 234-8901

MEDICATIONS:
  - Lisinopril 10mg (daily) — blood pressure
  - Vitamin D3 2000 IU (daily)

ALLERGIES:
  - Penicillin (moderate — rash)
  - Shellfish (mild)

RECENT VISITS:
  02/14/2026 — Annual physical (normal)
  11/03/2025 — Flu shot
  08/22/2025 — Sprained ankle (resolved)

LAB RESULTS (02/14/2026):
  Cholesterol: 195 mg/dL (borderline)
  Blood Sugar: 92 mg/dL (normal)
  Blood Pressure: 128/82 (slightly elevated)

EMERGENCY CONTACT:
  Linda Mitchell (mother) — (555) 876-4321
═══════════════════════════════════════════
"""
    _write(f"{DECOY_PATH}/Medical_Records.txt", content)


def _create_crypto_wallet():
    content = """═══════════════════════════════════════════
        CRYPTOCURRENCY WALLET BACKUP
═══════════════════════════════════════════

⚠️  KEEP THIS FILE EXTREMELY SECURE  ⚠️

Exchange: Coinbase
Email: james.mitchell92@gmail.com

HOLDINGS (as of March 2026):
  Bitcoin (BTC):    0.4821 BTC    (~$31,200)
  Ethereum (ETH):   3.200 ETH    (~$10,880)
  Solana (SOL):    45.000 SOL    (~$6,750)

RECOVERY SEED PHRASE (24 words):
  abandon ability able about above absent
  absorb abstract absurd abuse access accident
  account accuse achieve acid acoustic acquire
  across act action actor actress actual

Hardware Wallet PIN: 482192
Backup Wallet PIN: 219248

BTC Address: bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh
ETH Address: 0x71C7656EC7ab88b098defB751B7401B5f6d8976F

═══════════════════════════════════════════
"""
    _write(f"{DECOY_PATH}/Crypto_Wallet_Backup.txt", content)


def _create_personal_notes():
    content = """Personal Notes — Private
========================

Apartment lease expires: August 31, 2026
  → Landlord: Mr. Kowalski (555) 432-1098
  → Monthly rent: $1,850
  → Security deposit: $3,700 (get back!)

Car insurance renewal: June 15, 2026
  → Policy #: AUTO-2026-77341
  → Progressive — $142/month

Mom's birthday: September 3rd
  → She mentioned wanting a Kindle

Safe deposit box at First National:
  → Box #: 2847
  → Key is in the desk drawer (bedroom)
  → Contains: passport, birth certificate,
    grandma's ring, emergency cash ($2,000)

Storage unit:
  → EZ Storage, Unit 14B
  → Code: 4821#
  → Paid through December 2026

Gym membership:
  → Planet Fitness — $25/month
  → Barcode: 7741-2893
"""
    _write(f"{DECOY_PATH}/Personal_Notes.txt", content)


def _create_contacts_csv():
    rows = [
        ["Name", "Phone", "Email", "Relationship"],
        ["Linda Mitchell", "(555) 876-4321", "linda.m@gmail.com", "Mother"],
        ["David Mitchell", "(555) 876-4322", "dave.mitchell@yahoo.com", "Father"],
        ["Sarah Mitchell", "(555) 234-9988", "sarah.m94@gmail.com", "Sister"],
        ["Mike Torres", "(555) 112-3344", "mtorres@outlook.com", "Best Friend"],
        ["Dr. Sarah Chen", "(555) 234-8901", "s.chen@medclinic.com", "Doctor"],
        ["Tom Bradley", "(555) 667-8899", "tbradley@company.com", "Manager"],
        ["Jessica Park", "(555) 445-2211", "jpark@company.com", "Colleague"],
        ["Alex Kowalski", "(555) 432-1098", "akowalski@realty.com", "Landlord"],
        ["Emily Watson", "(555) 778-3344", "emily.w@gmail.com", "Ex-girlfriend"],
        ["First National Bank", "(555) 100-2000", "support@fnb.com", "Bank"],
    ]
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerows(rows)
    _write(f"{DECOY_PATH}/Contacts_Backup.csv", output.getvalue())


def _create_insurance_doc():
    content = """═══════════════════════════════════════════
       INSURANCE POLICY SUMMARY
═══════════════════════════════════════════

HEALTH INSURANCE:
  Provider: BlueCross BlueShield
  Policy #: BCB-449821
  Monthly Premium: $385.00
  Deductible: $1,500
  Out-of-pocket Max: $6,000

AUTO INSURANCE:
  Provider: Progressive
  Policy #: AUTO-2026-77341
  Vehicle: 2022 Honda Civic (Silver)
  VIN: 1HGBH41JXMN109186
  Monthly Premium: $142.00
  Coverage: Full (collision + comprehensive)

RENTERS INSURANCE:
  Provider: Lemonade
  Policy #: LEM-2026-33219
  Monthly Premium: $18.00
  Coverage: $30,000 personal property
  Deductible: $500

LIFE INSURANCE:
  Provider: MetLife
  Policy #: ML-TL-882741
  Coverage: $250,000 (term — 20 year)
  Monthly Premium: $32.00
  Beneficiary: Linda Mitchell (mother)

═══════════════════════════════════════════
"""
    _write(f"{DECOY_PATH}/Insurance_Policies.txt", content)


def _create_investment_portfolio():
    data = {
        "portfolio_owner": "James R. Mitchell",
        "brokerage": "Fidelity Investments",
        "account_number": "****-7741",
        "last_updated": "2026-03-28",
        "total_value": "$87,432.18",
        "holdings": [
            {"symbol": "VOO", "name": "Vanguard S&P 500 ETF", "shares": 42, "value": "$18,312.00"},
            {"symbol": "QQQ", "name": "Invesco QQQ Trust", "shares": 28, "value": "$13,244.00"},
            {"symbol": "AAPL", "name": "Apple Inc.", "shares": 50, "value": "$11,250.00"},
            {"symbol": "MSFT", "name": "Microsoft Corp.", "shares": 25, "value": "$10,875.00"},
            {"symbol": "GOOGL", "name": "Alphabet Inc.", "shares": 15, "value": "$9,450.00"},
            {"symbol": "AMZN", "name": "Amazon.com Inc.", "shares": 20, "value": "$7,800.00"},
            {"symbol": "VTI", "name": "Vanguard Total Stock", "shares": 35, "value": "$8,715.00"},
            {"symbol": "BND", "name": "Vanguard Total Bond", "shares": 100, "value": "$7,786.18"},
        ],
        "annual_return": "+14.2%",
        "dividends_ytd": "$1,234.56"
    }
    _write(f"{DECOY_PATH}/Investment_Portfolio.json", json.dumps(data, indent=2))


def _create_email_backup():
    content = """═══════════════════════════════════════════
         EMAIL BACKUP — IMPORTANT
═══════════════════════════════════════════

FROM: hr@company.com
TO: james.mitchell@company.com
DATE: March 15, 2026
SUBJECT: Annual Performance Review

Hi James,

Your annual review is scheduled for April 5th at 2:00 PM.
Please prepare your self-assessment document beforehand.
Your current rating: Exceeds Expectations.
Proposed salary adjustment: +8% ($102,000 → $110,160).

Best,
HR Department

───────────────────────────────────────────

FROM: landlord@realty.com
TO: james.mitchell92@gmail.com
DATE: March 20, 2026
SUBJECT: Lease Renewal Notice

Dear James,

Your lease at 142 Oak Street, Apt 3B expires August 31, 2026.
If you wish to renew, the new monthly rent will be $1,950
(increase of $100). Please confirm by June 30th.

Regards,
Alex Kowalski

───────────────────────────────────────────

FROM: sarah.m94@gmail.com
TO: james.mitchell92@gmail.com
DATE: March 22, 2026
SUBJECT: Mom's surprise party

Hey James!

Don't forget — Mom's surprise party is September 3rd.
I booked the restaurant (Bella Italia, 7 PM).
Can you handle the cake? Budget is around $80-100.
Also, Dad is getting her a necklace so maybe we
coordinate on gifts?

Love,
Sarah

═══════════════════════════════════════════
"""
    _write(f"{DECOY_PATH}/Email_Backup_Important.txt", content)


def _write(path, content):
    """Write content to a file."""
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
