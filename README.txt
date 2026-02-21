OMNIA faktura PDF → TXT (TAB) – úplně klikací GUI verze (bez Pythonu pro uživatele)

Co to dělá:
- Dvojklik na EXE
- Vybereš PDF fakturu
- Vybereš, kam uložit TXT
- Klikneš Převést
- Vznikne TXT oddělený tabulátory se sloupci:
  cislo_produktu | oznaceni_produktu | celni_kod_zbozi | hmotnost_g | dodane_mnozstvi | cista_cena_za_jednotku | celkova_cena_za_mnozstvi_produktu

Formát čísel:
- jednotková cena i celková cena s tečkou jako desetinným oddělovačem (např. 6.30)

Celní kód a hmotnost:
- v této faktuře nejsou uvedené -> zůstávají prázdné.

Jak získat EXE bez instalace Pythonu (GitHub Actions):
1) Vytvoř nový GitHub repozitář (Private je OK).
2) Nahraj do něj obsah tohoto ZIPu (včetně .github složky).
3) V repo otevři Actions → "Build Windows GUI EXE (OMNIA)" → Run workflow.
4) Po doběhnutí stáhni v Artifacts: OMNIA_PDF2TXT_GUI_EXE
5) Uvnitř je hotový OMNIA_PDF2TXT_GUI.exe
