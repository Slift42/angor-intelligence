"""Modèle tools/workflows/collecte.yml (v0.65) : même robot que .github/workflows/collecte.yml, avec un second essai
du déploiement GitHub Pages quand l'archive « github-pages » n'est pas encore visible."""
from pathlib import Path

import yaml


def steps(path):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))["jobs"]["collecte"]["steps"]


def test_jeton_cloudflare_radar_transmis():
    env = next(s for s in steps("tools/workflows/collecte.yml") if "CLOUDFLARE_API_TOKEN" in (s.get("env") or {}))["env"]
    assert env["CLOUDFLARE_API_TOKEN"] == "${{ secrets.CLOUDFLARE_API_TOKEN }}"


def test_second_essai_du_deploiement():
    st = steps("tools/workflows/collecte.yml")
    first = next(s for s in st if s.get("id") == "deploy_try")
    assert first["uses"] == "actions/deploy-pages@v5" and first["continue-on-error"] is True
    retry = next(s for s in st if s.get("id") == "deploy_retry")
    assert retry["if"] == "steps.deploy_try.outcome == 'failure'" and retry["uses"] == first["uses"]
    wait = next(s for s in st if "sleep" in str(s.get("run", "")))
    assert wait["if"] == retry["if"]


def test_identique_au_robot_en_place_avant_le_deploiement():
    def hors_deploiement(path):
        return [s for s in steps(path) if "deploy-pages" not in str(s.get("uses")) and "sleep" not in str(s.get("run", ""))]
    live, model = hors_deploiement(".github/workflows/collecte.yml"), hors_deploiement("tools/workflows/collecte.yml")
    for s in live + model:   # lignes facultatives, déjà recopiées ou non
        [(s.get("env") or {}).pop(k, None) for k in ("CLOUDFLARE_API_TOKEN", "SMTP_FROM")]
    assert live == model, "recopier le robot en place dans le modèle avant de le modifier"
