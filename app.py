import streamlit as st
import pandas as pd
from fpdf import FPDF
import base64
import os
import urllib.request

st.set_page_config(page_title="OCW Expert Pro", layout="wide")

# --- FUNCTIONS ---
def fmt(amount):
    return f"{amount:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def get_elstat_edd(family_size, monthly_rent=0):
    base = {1: 6444, 2: 10872, 3: 13512, 4: 16164, 5: 18816}
    annual = base.get(family_size, 18816 + (family_size-5)*2652)
    return annual + (monthly_rent * 12)

# --- SIDEBAR: ΠΛΗΡΗ ΣΤΟΙΧΕΙΑ ---
with st.sidebar:
    st.title("🏛️ Παράμετροι Ν. 4738/2020")
    client_name = st.text_input("Ονοματεπώνυμο Οφειλέτη", "Ιωάννης Παπαδόπουλος")
    age = st.number_input("Ηλικία", 18, 90, 45)
    
    st.header("1. Οφειλές")
    aade = st.number_input("Σύνολο ΑΑΔΕ (Κεφ + Προσ)", 0.0)
    efka = st.number_input("Σύνολο ΕΦΚΑ (Κεφ + Προσ)", 0.0)
    
    st.header("2. Χρηματοδοτικοί Φορείς")
    banks_total = st.number_input("Συνολικές Οφειλές Τραπεζών/Funds", 0.0)
    
    st.header("3. Οικονομικά Στοιχεία (Νοικοκυριό)")
    debtor_inc = st.number_input("Ετήσιο Εισόδημα Οφειλέτη", 0.0)
    debtor_assets = st.number_input("Αξία Ακινήτων Οφειλέτη", 0.0)
    
    has_spouse = st.checkbox("Ύπαρξη Συζύγου / Συνοφειλέτη")
    sp_inc = 0.0
    sp_ast = 0.0
    if has_spouse:
        sp_inc = st.number_input("Ετήσιο Εισόδημα Συζύγου", 0.0)
        sp_ast = st.number_input("Αξία Ακινήτων Συζύγου", 0.0)
        
    kids = st.number_input("Εξαρτώμενα Τέκνα", 0, 10, 0)
    rent = st.number_input("Μηνιαίο Ενοίκιο (αν υπάρχει)", 0.0)
    cash = st.number_input("Ρευστά Διαθέσιμα (Καταθέσεις)", 0.0)

# --- CALCULATIONS ---
total_inc = debtor_inc + sp_inc
total_assets = debtor_assets + sp_ast
fam_size = (2 if has_spouse else 1) + kids
edd = get_elstat_edd(fam_size, rent)
monthly_disp = max(0.0, (total_inc - edd) / 12)

liq_floor = (total_assets * 0.90) + cash
r = 0.05/12
npv = monthly_disp * ((1 - (1 + r)**-240) / r) if monthly_disp > 0 else 0
mdaxo = max(liq_floor, npv)

grand_total = aade + efka + banks_total
haircut = max(0.0, grand_total - mdaxo)

# Κατανομή & Δόσεις
m_st = min(240, max(12, (85-age)*12))
m_bk = min(420, max(12, (85-age)*12))

st_share = (aade + efka) / grand_total if grand_total > 0 else 0
bk_share = banks_total / grand_total if grand_total > 0 else 0

st_repay = max(0.0, (aade + efka) - (haircut * st_share))
bk_repay = max(0.0, banks_total - (haircut * bk_share))

inst_st = max(50.0, st_repay / m_st) if st_repay > 0 else 0
inst_bk = max(50.0, bk_repay / m_bk) if bk_repay > 0 else 0
total_monthly = inst_st + inst_bk
dti = (total_monthly / (total_inc/12) * 100) if total_inc > 0 else 0

# --- UI ---
st.title("🛡️ OCW Expert Professional Analysis")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Συνολική Διαγραφή", f"{fmt(haircut)} €")
c2.metric("Μηνιαία Δόση", f"{fmt(total_monthly)} €")
c3.metric("DTI Ratio", f"{dti:.1f}%")
c4.metric("Liquidation Floor", f"{fmt(liq_floor)} €")

st.divider()

# TABLE
st.subheader("📊 Αναλυτικός Πίνακας Ρύθμισης")
data = [
    {"Φορέας": "Δημόσιο (ΑΑΔΕ/ΕΦΚΑ)", "Αρχικό": aade+efka, "Ρυθμιζόμενο": st_repay, "Δόσεις": m_st, "Μηνιαία": inst_st},
    {"Φορέας": "Τράπεζες / Funds", "Αρχικό": banks_total, "Ρυθμιζόμενο": bk_repay, "Δόσεις": m_bk, "Μηνιαία": inst_bk}
]
df = pd.DataFrame(data)
st.table(df.style.format({"Αρχικό": "{:,.2f}", "Ρυθμιζόμενο": "{:,.2f}", "Μηνιαία": "{:,.2f}"}))

# PDF EXPORT
if st.button("📄 Δημιουργία Report"):
    try:
        pdf = FPDF()
        pdf.add_page()
        pdf.add_font('DejaVu', '', 'DejaVuSans.ttf', uni=True) if os.path.exists('DejaVuSans.ttf') else pdf.set_font('Arial', '', 12)
        pdf.set_font('Arial', 'B', 16)
        pdf.cell(0, 10, "REPORT OCW EXPERT PRO", ln=True, align='C')
        pdf.set_font('Arial', '', 12)
        pdf.ln(10)
        pdf.cell(0, 10, f"Client: {client_name}", ln=True)
        pdf.cell(0, 10, f"Total Debt: {fmt(grand_total)} EUR", ln=True)
        pdf.cell(0, 10, f"Haircut: {fmt(haircut)} EUR", ln=True)
        pdf.cell(0, 10, f"Monthly Installment: {fmt(total_monthly)} EUR", ln=True)
        
        pdf_bytes = pdf.output(dest='S').encode('latin-1', 'ignore') if isinstance(pdf.output(dest='S'), str) else pdf.output(dest='S')
        b64 = base64.b64encode(pdf_bytes).decode()
        st.markdown(f'<a href="data:application/pdf;base64,{b64}" download="OCW_Report.pdf">Download PDF</a>', unsafe_allow_html=True)
    except Exception as e:
        st.error(f"Error: {e}")