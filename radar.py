"""Health & Security Radar hebdomadaire : préparation (lundi matin) et diffusion par e-mail.

    python radar.py preparer [--fin AAAA-MM-JJ] [--sans-envoi]
        Gèle la semaine close (lundi → dimanche 23:59:59 UTC), fait rédiger et contrôler les 14 régions par l'IA, produit
        le PDF, le Word et le journal interne, les archive (data/radar + compartiment « angor-radar »), puis :
        - config/radar.json → validation true : envoie le brouillon au relecteur (RADAR_REVIEWER) ;
        - validation false : envoie directement à la liste (RADAR_RECIPIENTS).
    python radar.py diffuser [--fin AAAA-MM-JJ] [--forcer]
        Envoie l'édition validée (PDF + Word, sans le journal) à la liste RADAR_RECIPIENTS. Refuse un second envoi de la
        même semaine sans --forcer.
    python radar.py exemple
        Produit PDF et Word à partir de l'édition d'exemple (tests/fixtures/radar_edition.json) : sans IA, sans envoi.

Robot : tools/github-actions-radar.yml (à copier dans .github/workflows/radar.yml). Documentation : doc/EXPLOITATION.md.
"""
import argparse
import json
import os
import shutil
import sys
from datetime import date, datetime, timedelta, timezone

from veille import config
from veille.radar import docx, journal, mailer, pack, render, storage, writer
from veille.radar import edition as ed
from veille.radar.render import COL, LABEL, nice_date

FIXTURE = config.ROOT / "tests" / "fixtures" / "radar_edition.json"


def names(week_end):
    base = f"Health_Security_Radar_{week_end}"
    return {"pdf": f"{base}.pdf", "docx": f"{base}.docx", "journal": f"journal_interne_{week_end}.md",
            "json": "edition.json", "html": "radar.html"}


def produce(edition, settings, log=print):
    """Écrit tous les fichiers de l'édition dans data/radar/<fin>/. Renvoie {clé: chemin}."""
    we = edition["week_end"]
    folder, nm = storage.folder(we), names(we)
    folder.mkdir(parents=True, exist_ok=True)
    out = {"json": folder / nm["json"], "journal": folder / nm["journal"]}
    out["json"].write_text(json.dumps(edition, ensure_ascii=False, indent=1), encoding="utf-8")
    out["journal"].write_text(journal.build(edition), encoding="utf-8")
    made = render.write_all(edition, settings, folder, log)
    out["html"] = made["html"]
    if "pdf" in made:
        out["pdf"] = folder / nm["pdf"]
        shutil.move(made["pdf"], out["pdf"])
    out["docx"] = docx.build(edition, settings, folder / nm["docx"], made.get("png"))
    if made.get("png"):
        made["png"].unlink(missing_ok=True)
    return out


def top_lines(edition, n=6):
    idx = ed.card_index(edition)
    return [f"{LABEL[idx[i]['pr']]} – {idx[i]['place']}: {idx[i]['head']}" for i in edition["brief"][:n] if i in idx]


def client_mail(edition, settings):
    brand, date = settings.get("brand", "Health & Security Radar"), nice_date(edition["week_end"])
    tops = top_lines(edition)
    text = (f"{brand} – week ending {date}\n\nThis week's edition is attached as a PDF and as an editable Word document.\n\n"
            "Top developments:\n" + "\n".join(f"- {t}" for t in tops) +
            "\n\nColors are editorial priorities, not countrywide risk grades. Every entry cites dated public sources "
            "(evidence annex).\n")
    idx = ed.card_index(edition)
    items = "".join(f'<li><b style="color:{COL[idx[i]["pr"]]}">{LABEL[idx[i]["pr"]]}</b> – {render.e(idx[i]["place"])}: '
                    f'{render.e(idx[i]["head"])}</li>' for i in edition["brief"][:6] if i in idx)
    html = (f'<div style="font-family:Arial,sans-serif;font-size:14px;color:#141a2e"><h2 style="color:#0b1c56">'
            f'{render.e(brand)} – week ending {date}</h2><p>This week\'s edition is attached as a PDF and as an editable Word '
            f'document.</p><p><b>Top developments</b></p><ul>{items}</ul><p style="color:#525a72;font-size:12px">Colors are '
            'editorial priorities, not countrywide risk grades. Every entry cites dated public sources (evidence annex).</p></div>')
    return f"{brand} – {date}", text, html


def review_mail(edition, settings):
    n, date = ed.counts(edition), nice_date(edition["week_end"])
    issues = edition["log"].get("checks", []) + edition["log"].get("review", [])
    repo = os.environ.get("GITHUB_REPOSITORY", "<compte>/<dépôt>")
    text = (f"Radar de la semaine du {edition['week_start']} au {edition['week_end']} : brouillon à relire.\n\n"
            f"{n['total']} fiches (rouge {n['red']}, orange {n['orange']}, jaune {n['yellow']}, vert {n['green']}, "
            f"gris {n['gray']}) ; coût IA estimé {edition.get('cost_usd', 0)} USD.\n"
            f"Points à relire : {len(issues)} (détail dans le journal interne joint).\n\n"
            "Priorités :\n" + "\n".join(f"- {t}" for t in top_lines(edition, 10)) +
            "\n\nPour diffuser cette édition à la liste :\n"
            f"  https://github.com/{repo}/actions/workflows/radar.yml → Run workflow → etape : diffuser → Run workflow\n"
            "  (ou, sur le PC : gh workflow run radar.yml -f etape=diffuser)\n"
            "Pour corriger avant diffusion : modifiez le Word, puis envoyez-le vous-même, ou relancez « preparer ».\n")
    return f"[À valider] Radar {date} – {n['total']} fiches, {len(issues)} point(s) à relire", text, None


def summary(edition, files):
    """Résumé dans la page de l'exécution GitHub Actions (sans donnée personnelle)."""
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    n = ed.counts(edition)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(f"### Radar {edition['week_start']} → {edition['week_end']}\n\n{n['total']} fiches · rouge {n['red']} · "
                 f"orange {n['orange']} · coût IA ≈ {edition.get('cost_usd', 0)} USD · fichiers : "
                 f"{', '.join(sorted(k for k in files))}\n\nContrôles : {len(edition['log'].get('checks', []))} remarque(s)\n")


def preparer(args, settings, log=print, now=None):
    now = now or datetime.now(timezone.utc)
    store = pack.load_store()
    if not store.get("events"):
        log("✘ Radar : mémoire du robot vide (data/store.json) – rien à préparer")
        return 1
    start, end = pack.week_bounds(now, args.fin)
    prev = storage.load_edition((end - timedelta(days=7)).date().isoformat(), log)
    p = pack.build(store, settings, now, prev=prev, end=args.fin)
    log(f"Radar {p['week_start']} → {p['week_end']} : {p['events_in_week']} candidats, édition précédente "
        f"{'trouvée' if prev else 'absente'}")
    cfg = settings.get("ai") or {}
    sections, budget = writer.write_all(p, cfg, now.strftime("%A %d %B %Y"), log)
    edition = ed.assemble(p, sections, budget, cfg.get("model"), now)
    files = produce(edition, settings, log)
    nm = names(edition["week_end"])
    storage.upload(edition["week_end"], {nm[k]: v for k, v in files.items() if k in nm}, log)
    summary(edition, files)
    log(f"  Radar : {ed.counts(edition)['total']} fiches, coût ≈ {edition['cost_usd']} USD, "
        f"{len(edition['log'].get('checks', []))} remarque(s) de contrôle")
    if args.sans_envoi or "pdf" not in files:
        return 0 if "pdf" in files else 1
    attach = [files["pdf"], files["docx"]]
    if settings.get("validation", True):
        reviewer = mailer.recipients(config.secret("RADAR_REVIEWER"))
        if not reviewer:
            log("✘ Radar : secret RADAR_REVIEWER absent – brouillon non envoyé")
            return 1
        subject, text, html = review_mail(edition, settings)
        return 0 if mailer.send(reviewer, subject, text, html, attach + [files["journal"]], log) else 1
    return send_to_list(edition, settings, attach, False, log)


def send_to_list(edition, settings, attach, force, log=print):
    we = edition["week_end"]
    if storage.already_sent(we, log) and not force:
        log(f"✘ Radar : l'édition {we} a déjà été diffusée (relancer avec --forcer pour renvoyer)")
        return 1
    to = mailer.recipients(config.secret("RADAR_RECIPIENTS"))
    if not to:
        log("✘ Radar : secret RADAR_RECIPIENTS absent ou vide – rien envoyé")
        return 1
    subject, text, html = client_mail(edition, settings)
    ok = mailer.send(to, subject, text, html, attach, log)
    if ok:
        storage.mark_sent(we, ok, datetime.now(timezone.utc).isoformat(), log)
    return 0 if ok == len(to) else 1


def diffuser(args, settings, log=print):
    we = args.fin or pack.week_bounds(datetime.now(timezone.utc))[1].date().isoformat()
    nm = names(we)
    got = storage.download(we, [nm["json"], nm["pdf"], nm["docx"]], log)
    if len(got) < 3:
        log(f"✘ Radar : édition {we} introuvable (data/radar ou compartiment angor-radar) – lancer d'abord « preparer »")
        return 1
    edition = json.loads(got[nm["json"]].read_text(encoding="utf-8"))
    return send_to_list(edition, settings, [got[nm["pdf"]], got[nm["docx"]]], args.forcer, log)


def exemple(args, settings, log=print):
    edition = json.loads(FIXTURE.read_text(encoding="utf-8"))
    files = produce(edition, settings, log)
    for k, v in files.items():
        log(f"  {k} : {v}")
    return 0


def main(argv=None):
    config.load_dotenv()
    parser = argparse.ArgumentParser(description="Health & Security Radar hebdomadaire")
    parser.add_argument("etape", choices=["preparer", "diffuser", "exemple"])
    parser.add_argument("--fin", type=lambda s: date.fromisoformat(s.strip()).isoformat(),
                        help="dimanche de fin de la semaine (AAAA-MM-JJ) ; défaut : dernière semaine close")
    parser.add_argument("--sans-envoi", action="store_true", help="préparer sans rien envoyer")
    parser.add_argument("--forcer", action="store_true", help="diffuser même si cette édition est déjà partie")
    args = parser.parse_args(argv)
    settings = config.load_json("radar.json", {}) or {}
    return {"preparer": preparer, "diffuser": diffuser, "exemple": exemple}[args.etape](args, settings)


if __name__ == "__main__":
    sys.exit(main())
