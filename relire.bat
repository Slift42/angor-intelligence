@echo off
REM Relecture de 100 fiches, pour mesurer si Angor trie bien (environ 1 h, en une ou plusieurs fois).
REM 1. Double-cliquez ici : la collecte se lance, puis un classeur Excel s'ouvre (dossier revue).
REM 2. Corrigez les cellules jaunes, mettez "oui" dans la colonne "Relu", enregistrez, fermez Excel.
REM 3. Glissez le classeur sur ce fichier : les fiches relues sont importees. Puis lancez publier.bat.
cd /d "%~dp0"
if not "%~1"=="" goto importer
python -m pip install -q openpyxl
python collecte.py
python tools\jeu_test.py tirer
if errorlevel 1 goto fin
for /f "delims=" %%f in ('dir /b /o-d "revue\Jeu_de_test_*.xlsx"') do (
  start "" "revue\%%f"
  goto fin
)
:importer
python tools\jeu_test.py importer "%~1"
python tools\jeu_test.py mesurer
:fin
pause
