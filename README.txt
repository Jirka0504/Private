ASWO PDF → TXT (TAB) – klikací GUI verze (bez Pythonu pro uživatele)

Cíl:
- Vyrobit Windows .EXE přes GitHub Actions (bez instalace Pythonu na vašem PC)
- Po stažení EXE: dvojklik → vyber PDF → vyber kam uložit TXT → Převést

Postup (GitHub):
1) Vytvoř nový GitHub repository (Public nebo Private).
2) Nahraj do něj obsah tohoto ZIPu (včetně složky .github).
3) V repo klikni: Actions → "Build Windows GUI EXE" → Run workflow.
4) Po doběhnutí otevři běh workflow a v části Artifacts stáhni:
   ASWO_PDF2TXT_GUI_EXE
5) Uvnitř je: ASWO_PDF2TXT_GUI.exe

Poznámka:
- Windows SmartScreen může varovat, protože EXE není digitálně podepsané.
