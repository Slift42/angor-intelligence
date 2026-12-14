"""Modèle du robot « Sauvegarde » (v0.47) : copie hebdomadaire chiffrée de la mémoire du robot de collecte."""
from pathlib import Path

import yaml

MODELE = Path("tools/github-actions-sauvegarde.yml")


def charger():
    return yaml.safe_load(MODELE.read_text(encoding="utf-8"))


def test_planifie_chaque_semaine_et_a_la_demande():
    wf = charger()
    on = wf.get("on", wf.get(True))   # PyYAML lit la clé « on » comme le booléen True
    assert on["schedule"][0]["cron"] == "17 4 * * 0" and "workflow_dispatch" in on
    assert wf["permissions"] == {"contents": "read"}


def test_lecture_seule_du_cache_et_chiffrement_obligatoire():
    steps = charger()["jobs"]["sauvegarde"]["steps"]
    uses = [s.get("uses", "") for s in steps]
    assert not any("cache/save" in u or u == "actions/cache@v5" for u in uses), "la sauvegarde ne doit jamais écrire le cache"
    restore = next(s for s in steps if "cache/restore" in s.get("uses", ""))
    assert restore["with"]["restore-keys"] == "robot-" and restore["with"]["fail-on-cache-miss"] is True
    assert "data" in restore["with"]["path"] and "profiles.js" in restore["with"]["path"]
    # la phrase de passe est vérifiée avant tout, et l'archive chiffre aussi les noms de fichiers
    assert "SAUVEGARDE_MOT_DE_PASSE" in steps[0]["env"]["MOT_DE_PASSE"] and "exit 1" in steps[0]["run"]
    archive = next(s for s in steps if "7z a" in s.get("run", ""))
    assert "-mhe=on" in archive["run"] and '-p"$MOT_DE_PASSE"' in archive["run"]
    upload = steps[-1]
    assert upload["uses"].startswith("actions/upload-artifact@") and upload["with"]["path"].endswith(".7z")
    assert upload["with"]["retention-days"] == 90


def test_documente_dans_exploitation():
    doc = Path("doc/EXPLOITATION.md").read_text(encoding="utf-8")
    assert "github-actions-sauvegarde.yml" in doc and "SAUVEGARDE_MOT_DE_PASSE" in doc


def test_fichier_facultatif_absent_ne_bloque_pas():
    archive = next(s for s in charger()["jobs"]["sauvegarde"]["steps"] if "7z a" in s.get("run", ""))["run"]
    assert "if [ -f docs/data/profiles.js ]" in archive and "$FICHIERS" in archive
