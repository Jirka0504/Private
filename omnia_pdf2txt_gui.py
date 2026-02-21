#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OMNIA COMPONENTS (FATTURA) PDF -> TAB TXT (klikací GUI)

Výstupní sloupce (TAB oddělené):
- cislo_produktu
- oznaceni_produktu
- celni_kod_zbozi (v těchto fakturách typicky není -> prázdné)
- hmotnost_g (v těchto fakturách typicky není -> prázdné)
- dodane_mnozstvi
- cista_cena_za_jednotku
- celkova_cena_za_mnozstvi_produktu

Parsuje řádky tabulky ve tvaru:
<PRODUCT CODE> <DESCRIPTION...> <QTY> PZ <UNIT PRICE> € <TOTAL> €

Poznámka: Některé popisy se mohou zalomit do více řádků – parser proto umí "slepit"
řádky, dokud nevznikne celý záznam.
"""
import os
import re
import traceback
import pdfplumber
import tkinter as tk
from tkinter import filedialog, messagebox

HEADER_RE = re.compile(r"^PRODUCT\s+CODE\s+DESCRIPTION\s+QUANTITY", re.IGNORECASE)
TOTALS_RE = re.compile(r"^(TOTALE|SCONTO|SPESE|IMPONIBILE|ALIQUOTA|OMAGGI|TOTALE\s+DA\s+PAGARE)", re.IGNORECASE)

PRODUCT_RE = re.compile(
    r"^(?P<code>[A-Z0-9][A-Z0-9\-\uFFFD￾]*)\s+"
    r"(?P<desc>.+?)\s+"
    r"(?P<qty>\d+)\s+PZ\s+"
    r"(?P<unit>\d+(?:\.\d+)?)\s+€\s+"
    r"(?P<total>\d+(?:\.\d+)?)\s+€\s*$",
    re.IGNORECASE
)

def extract_lines(pdf_path: str):
    lines = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            for raw in text.splitlines():
                line = raw.strip()
                if line:
                    lines.append(line)
    return lines

def parse_products(lines):
    products = []
    buffer = ""

    for line in lines:
        if HEADER_RE.search(line) or TOTALS_RE.search(line):
            buffer = ""
            continue
        if "PRODUCT CODE" in line and "DESCRIPTION" in line:
            buffer = ""
            continue
        if line.lower().startswith("spese di trasporto"):
            buffer = ""
            continue

        candidate = (buffer + " " + line).strip() if buffer else line
        m = PRODUCT_RE.match(candidate)
        if m:
            code = m.group("code").strip()
            desc = re.sub(r"\s+", " ", m.group("desc").strip())
            qty = int(m.group("qty"))
            unit = float(m.group("unit"))
            total = float(m.group("total"))

            products.append({
                "cislo_produktu": code,
                "oznaceni_produktu": desc,
                "celni_kod_zbozi": "",
                "hmotnost_g": "",
                "dodane_mnozstvi": qty,
                "cista_cena_za_jednotku": f"{unit:.2f}",
                "celkova_cena_za_mnozstvi_produktu": f"{total:.2f}",
            })
            buffer = ""
        else:
            buffer = candidate if len(candidate) <= 300 else ""

    return products

def export_tab_txt(products, out_path: str):
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(
            "cislo_produktu\t"
            "oznaceni_produktu\t"
            "celni_kod_zbozi\t"
            "hmotnost_g\t"
            "dodane_mnozstvi\t"
            "cista_cena_za_jednotku\t"
            "celkova_cena_za_mnozstvi_produktu\n"
        )
        for p in products:
            f.write(
                f"{p['cislo_produktu']}\t"
                f"{p['oznaceni_produktu']}\t"
                f"{p['celni_kod_zbozi']}\t"
                f"{p['hmotnost_g']}\t"
                f"{p['dodane_mnozstvi']}\t"
                f"{p['cista_cena_za_jednotku']}\t"
                f"{p['celkova_cena_za_mnozstvi_produktu']}\n"
            )

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("OMNIA faktura PDF → TXT (TAB)")
        self.geometry("780x250")
        self.resizable(False, False)

        self.pdf_path = tk.StringVar()
        self.out_path = tk.StringVar()

        frm = tk.Frame(self, padx=14, pady=14)
        frm.pack(fill="both", expand=True)

        tk.Label(frm, text="Vstupní PDF:", anchor="w").grid(row=0, column=0, sticky="w")
        tk.Entry(frm, textvariable=self.pdf_path, width=84).grid(row=1, column=0, sticky="w")
        tk.Button(frm, text="Vybrat PDF…", command=self.pick_pdf).grid(row=1, column=1, padx=(8,0))

        tk.Label(frm, text="Výstupní TXT:", anchor="w").grid(row=2, column=0, sticky="w", pady=(14,0))
        tk.Entry(frm, textvariable=self.out_path, width=84).grid(row=3, column=0, sticky="w")
        tk.Button(frm, text="Uložit jako…", command=self.pick_out).grid(row=3, column=1, padx=(8,0))

        tk.Button(frm, text="Převést", command=self.convert, height=2, width=16).grid(row=4, column=0, sticky="w", pady=(18,0))
        tk.Button(frm, text="Konec", command=self.destroy, height=2, width=16).grid(row=4, column=0, sticky="w", padx=(140,0), pady=(18,0))

        hint = ("Výstup je TXT s tabulátory (TAB). Celní kód a hmotnost nejsou v této faktuře uvedené, "
                "proto zůstávají prázdné.")
        tk.Label(frm, text=hint, fg="#444", wraplength=740, justify="left").grid(row=5, column=0, columnspan=2, sticky="w", pady=(14,0))

    def pick_pdf(self):
        path = filedialog.askopenfilename(
            title="Vyber vstupní PDF",
            filetypes=[("PDF soubory", "*.pdf"), ("Všechny soubory", "*.*")]
        )
        if path:
            self.pdf_path.set(path)
            base, _ = os.path.splitext(path)
            self.out_path.set(base + "_export.txt")

    def pick_out(self):
        path = filedialog.asksaveasfilename(
            title="Ulož výstupní TXT",
            defaultextension=".txt",
            filetypes=[("TXT soubory", "*.txt"), ("Všechny soubory", "*.*")]
        )
        if path:
            self.out_path.set(path)

    def convert(self):
        in_pdf = self.pdf_path.get().strip()
        out_txt = self.out_path.get().strip()

        if not in_pdf or not os.path.isfile(in_pdf):
            messagebox.showerror("Chyba", "Vyber platný vstupní PDF soubor.")
            return
        if not out_txt:
            messagebox.showerror("Chyba", "Zadej cestu pro výstupní TXT.")
            return

        try:
            lines = extract_lines(in_pdf)
            products = parse_products(lines)
            if not products:
                messagebox.showerror("Chyba", "V PDF nebyly nalezeny položky v očekávaném formátu.")
                return
            export_tab_txt(products, out_txt)
            messagebox.showinfo("Hotovo", f"Převedeno položek: {len(products)}\n\nVýstup:\n{out_txt}")
        except Exception:
            messagebox.showerror("Chyba", "Nastala chyba při zpracování PDF:\n\n" + traceback.format_exc())

if __name__ == "__main__":
    App().mainloop()
