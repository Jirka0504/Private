#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ASWO PDF -> TAB TXT (klikací GUI)

Výstupní sloupce (TAB oddělené):
- cislo_produktu
- oznaceni_produktu
- celni_kod_zbozi
- hmotnost_g
- dodane_mnozstvi
- cista_cena_za_jednotku   (bez tisícových teček, desetinná čárka)
- celkova_cena_za_mnozstvi_plus_logistika (celková cena z tabulky + logistika k položce)

Pravidla:
- "Plus poměrné logistické náklady ..." patří vždy k produktu NAD tímto řádkem (ne k celému dokladu)
- celkova_cena_za_mnozstvi_plus_logistika = (celková cena z tabulky) + logistika
- hodnota nikdy nesmí být nižší než (cista_cena_za_jednotku * dodane_mnozstvi)
"""
import re
import os
import traceback
import pdfplumber
import tkinter as tk
from tkinter import filedialog, messagebox

def cz_to_float(s: str) -> float:
    s = s.strip()
    s = s.replace("\u00a0", " ").replace("CZK", "").strip()
    s = s.replace(" ", "")
    s = s.replace(".", "")      # tisíce
    s = s.replace(",", ".")     # desetinná
    return float(s)

def float_to_cz_no_thousands(x: float) -> str:
    # bez tisícových oddělovačů, desetinná čárka
    return f"{x:.2f}".replace(".", ",")

# Produktový řádek tabulky:
# <kód> <název...> <objednáno> <dodáno> <hrubá/jedn> <čistá/jedn> <DPH%> <celkem>
PROD_LINE_RE = re.compile(
    r"^(?P<prod>\S+)\s+"
    r"(?P<name>.+?)\s+"
    r"(?P<qty_ord>\d+)\s+"
    r"(?P<qty_del>\d+)\s+"
    r"(?P<unit_gross>\d[\d\.\,]*\d)\s+"
    r"(?P<unit_net>\d[\d\.\,]*\d)\s+"
    r"(?P<vat>\d+)\s+"
    r"(?P<total>\d[\d\.\,]*\d)$"
)

CUSTOMS_WEIGHT_RE = re.compile(
    r"Celní kód zboží:\s*(?P<hs>\d{6,10}).*?Hmotnost v gramech:\s*(?P<w>\d+)",
    re.IGNORECASE
)

LOG_RE = re.compile(
    r"Plus\s+poměrné\s+logistické\s+náklady\s+(?P<amt>\d[\d\.\,]*\d)\s*CZK",
    re.IGNORECASE
)

def parse_pdf(path: str):
    products = []
    last = None

    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            for raw_line in text.splitlines():
                line = raw_line.strip()
                if not line:
                    continue

                m = PROD_LINE_RE.match(line)
                if m:
                    last = {
                        "cislo_produktu": m.group("prod"),
                        "oznaceni_produktu": m.group("name").strip(),
                        "celni_kod_zbozi": "",
                        "hmotnost_g": "",
                        "dodane_mnozstvi": int(m.group("qty_del")),
                        "cista_cena_za_jednotku": cz_to_float(m.group("unit_net")),
                        "celkova_cena": cz_to_float(m.group("total")),
                        "logistika": 0.0
                    }
                    products.append(last)
                    continue

                if last:
                    m2 = CUSTOMS_WEIGHT_RE.search(line)
                    if m2:
                        last["celni_kod_zbozi"] = m2.group("hs")
                        last["hmotnost_g"] = m2.group("w")
                        continue

                    m3 = LOG_RE.search(line)
                    if m3:
                        last["logistika"] = cz_to_float(m3.group("amt"))
                        continue

    return products

def export_tab_txt(products, out_path: str):
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("cislo_produktu\toznaceni_produktu\tcelni_kod_zbozi\thmotnost_g\tdodane_mnozstvi\tcista_cena_za_jednotku\tcelkova_cena_za_mnozstvi_plus_logistika\n")
        for p in products:
            base = p["cista_cena_za_jednotku"] * p["dodane_mnozstvi"]
            total = p["celkova_cena"] + p["logistika"]
            if total < base:
                total = base

            f.write(
                f"{p['cislo_produktu']}\t"
                f"{p['oznaceni_produktu']}\t"
                f"{p['celni_kod_zbozi']}\t"
                f"{p['hmotnost_g']}\t"
                f"{p['dodane_mnozstvi']}\t"
                f"{float_to_cz_no_thousands(p['cista_cena_za_jednotku'])}\t"
                f"{float_to_cz_no_thousands(total)}\n"
            )

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ASWO PDF → TXT (TAB)")
        self.geometry("720x240")
        self.resizable(False, False)

        self.pdf_path = tk.StringVar()
        self.out_path = tk.StringVar()

        frm = tk.Frame(self, padx=14, pady=14)
        frm.pack(fill="both", expand=True)

        tk.Label(frm, text="Vstupní PDF:", anchor="w").grid(row=0, column=0, sticky="w")
        tk.Entry(frm, textvariable=self.pdf_path, width=78).grid(row=1, column=0, sticky="w")
        tk.Button(frm, text="Vybrat PDF…", command=self.pick_pdf).grid(row=1, column=1, padx=(8,0))

        tk.Label(frm, text="Výstupní TXT:", anchor="w").grid(row=2, column=0, sticky="w", pady=(14,0))
        tk.Entry(frm, textvariable=self.out_path, width=78).grid(row=3, column=0, sticky="w")
        tk.Button(frm, text="Uložit jako…", command=self.pick_out).grid(row=3, column=1, padx=(8,0))

        tk.Button(frm, text="Převést", command=self.convert, height=2, width=16).grid(row=4, column=0, sticky="w", pady=(18,0))
        tk.Button(frm, text="Konec", command=self.destroy, height=2, width=16).grid(row=4, column=0, sticky="w", padx=(140,0), pady=(18,0))

        hint = ("Tip: Logistika se bere z řádku 'Plus poměrné logistické náklady …' "
                "a vždy patří k produktu nad tímto řádkem.")
        tk.Label(frm, text=hint, fg="#444", wraplength=680, justify="left").grid(row=5, column=0, columnspan=2, sticky="w", pady=(14,0))

    def pick_pdf(self):
        path = filedialog.askopenfilename(
            title="Vyber vstupní PDF",
            filetypes=[("PDF soubory", "*.pdf"), ("Všechny soubory", "*.*")]
        )
        if path:
            self.pdf_path.set(path)
            # default output next to input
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
            products = parse_pdf(in_pdf)
            if not products:
                messagebox.showerror("Chyba", "V PDF nebyly nalezeny položky v očekávaném formátu.")
                return
            export_tab_txt(products, out_txt)
            messagebox.showinfo("Hotovo", f"Převedeno položek: {len(products)}\n\nVýstup:\n{out_txt}")
        except Exception:
            messagebox.showerror("Chyba", "Nastala chyba při zpracování PDF:\n\n" + traceback.format_exc())

if __name__ == "__main__":
    App().mainloop()
