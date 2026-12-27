"""Health & Security Radar hebdomadaire : préparation (lundi matin) et diffusion par e-mail.

    python radar.py preparer [--fin AAAA-MM-JJ] [--sans-envoi]
        Gèle la semaine close (lundi → dimanche 23:59:59 UTC), fait rédiger et contrôler les 14 régions par l'IA, produit
        le PDF, le Word et le journal interne, les archive (data/radar + compartiment « angor-radar »), puis :
        - config/radar.json → validation true : envoie le brouillon au relecteur (RADAR_REVIEWER) ;
        - validation false : envoie directement à la liste (RADAR_RECIPIENTS).
    python radar.py diffuser [--fin AAAA-MM-JJ] [--forcer]
        Envoie l'édition validée (PDF + Word, sans le journal) à la liste RADAR_RECIPIENTS. Refuse un second envoi de la
        même semaine sans --forcer.
    python radar.py file
        v0.211 : traite les rapports demandés dans l'onglet « Analyste IA » (veille/radar/demandes.py) et l'envoi automatique
        s'il est activé. C'est l'étape lancée par le robot après chaque collecte ; « guet » dit seulement s'il y a du travail.
    python radar.py exemple
        Produit PDF et Word à partir de l'édition d'exemple (tests/fixtures/radar_edition.json) : sans IA, sans envoi.

Robot : tools/github-actions-radar.yml (à copier dans .github/workflows/radar.yml). Documentation : doc/EXPLOITATION.md.
"""
import argparse
import json
import os
import re
import shutil
import sys
import unicodedata
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from veille import config
from veille.radar import demandes, docx, journal, lang, mailer, pack, render, storage, writer
from veille.radar import options as opt
from veille.radar import edition as ed
from veille.radar.render import COL, LABEL, nice_date

FIXTURE = config.ROOT / "tests" / "fixtures" / "radar_edition.json"


def names(week_end, title="Health & Security Radar"):
    plain = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    base = "_".join(re.findall(r"[A-Za-z0-9]+", plain)) + f"_{week_end}"
    return {"pdf": f"{base}.pdf", "docx": f"{base}.docx", "journal": f"journal_interne_{week_end}.md",
            "json": "edition.json", "html": "radar.html"}


def produce(edition, settings, log=print, key=None):
    """Écrit tous les fichiers de l'édition dans data/radar/<fin>/ (ou <key>/). Renvoie {clé: chemin}."""
    we = edition["week_end"]
    folder, nm = storage.folder(key or we), names(we, settings.get("brand", "Health & Security Radar"))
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
    return [f"{lang.tr(LABEL[idx[i]['pr']])} – {idx[i]['place']}: {idx[i]['head']}" for i in edition["brief"][:n] if i in idx]


MAIL = {"en": ("week ending {}", "period {} – {}", "The edition is attached as a PDF and as an editable Word document.", "Top developments",
               "Colors are editorial priorities, not countrywide risk grades. Every entry cites dated public sources (evidence annex). "
               "Drafted with AI from public sources: check the sources before any decision."),
        "fr": ("semaine close le {}", "période du {} au {}", "L'édition est jointe en PDF et en Word modifiable.", "À retenir",
               "Les couleurs sont des priorités de rédaction, pas des niveaux de risque pays. Chaque fiche cite des sources publiques "
               "datées (annexe). Rédigé avec l'aide d'une IA à partir de sources publiques : vérifiez les sources avant toute décision."),
        "es": ("semana cerrada el {}", "período del {} al {}", "La edición se adjunta en PDF y en Word editable.", "Lo más importante",
               "Los colores son prioridades editoriales, no niveles de riesgo de país. Cada ficha cita fuentes públicas fechadas (anexo). "
               "Redactado con ayuda de IA a partir de fuentes públicas: verifique las fuentes antes de cualquier decisión.")}


def client_mail(edition, settings):
    """Message d'envoi (objet, texte, HTML) dans la langue de l'édition."""
    render.start(edition, settings)
    week, period, attached, top, foot = MAIL[lang.current()]
    brand, date = settings.get("brand", "Health & Security Radar"), nice_date(edition["week_end"])
    when = week.format(date) if render.days(edition) == 7 else period.format(nice_date(edition["week_start"]), date)
    head, colon = f"{brand} – {when}", " :" if lang.current() == "fr" else ":"
    tops = top_lines(edition)
    text = f"{head}\n\n{attached}\n\n" + (f"{top}{colon}\n" + "\n".join(f"- {t}" for t in tops) + "\n\n" if tops else "") + foot + "\n"
    idx = ed.card_index(edition)
    items = "".join(f'<li><b style="color:{COL[idx[i]["pr"]]}">{lang.tr(LABEL[idx[i]["pr"]])}</b> – {render.e(idx[i]["place"])}: '
                    f'{render.e(idx[i]["head"])}</li>' for i in edition["brief"][:6] if i in idx)
    html = (f'<div style="font-family:Arial,sans-serif;font-size:14px;color:#141a2e"><h2 style="color:#0b1c56">{render.e(head)}</h2>'
            f'<p>{render.e(attached)}</p>' + (f'<p><b>{top}</b></p><ul>{items}</ul>' if items else "")
            + f'<p style="color:#525a72;font-size:12px">{render.e(foot)}</p></div>')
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
    who = "RADAR_REVIEWER" if settings.get("validation", True) else "RADAR_RECIPIENTS"
    if not args.sans_envoi and not mailer.recipients(config.secret(who)):     # avant toute dépense d'IA, pas après
        log(f"✘ Radar : secret {who} absent – rien n'est rédigé")
        return 1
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


def guet(args, settings, log=print, now=None):
    """Y a-t-il un rapport à écrire ou à envoyer ? Écrit « travail=oui|non » pour les étapes suivantes du robot."""
    db, now = demandes.connect(), now or datetime.now(timezone.utc)
    todo = []
    if db:
        try:
            demandes.fail_stale(db, now)
            demandes.plan_auto(db, demandes.settings_row(db), now, log)
            todo = demandes.waiting(db)
        except Exception as exc:      # tables absentes (supabase/radar.sql pas encore exécuté), réseau : rien à faire
            log(f"  Radar : file des rapports illisible ({config.redact(str(exc))[:120]})")
    log(f"  Radar : {len(todo)} rapport(s) en attente")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as fh:
            fh.write(f"travail={'oui' if todo else 'non'}\n")
    return 0


def send_edition(db, row, edition, eng, files, log):
    """Envoie une édition prête à ses destinataires. Renvoie les champs à noter dans la base."""
    to = mailer.recipients(row.get("recipients"))
    if not to:
        return {"status": "ready", "note": "no_recipient"}
    subject, text, html = client_mail(edition, eng)
    try:
        ok = mailer.send(to, subject, text, html, [files["pdf"], files["docx"]], log)
    except Exception as exc:
        log(f"✘ Radar : envoi impossible ({type(exc).__name__})")
        ok = 0
    if not ok:
        return {"status": "ready", "note": "mail"}
    return {"status": "sent", "sent_at": demandes.now_iso(), "sent_count": ok, "recipients": None,
            "note": None if ok == len(to) else f"partial:{len(to) - ok}"}


def write_edition(db, row, settings, now, log):
    """Écrit un rapport demandé : IA, PDF, Word, archive, puis envoi si des destinataires sont indiqués."""
    try:
        o = opt.clean(row["options"])
        start, end = opt.bounds(o, now)
    except (ValueError, TypeError):
        return demandes.failure("options")
    conf, eng = demandes.settings_row(db), opt.engine(o, settings)
    cap = float(conf["monthly_usd"]) if conf.get("monthly_usd") is not None else float(eng["ai"].get("usd_per_month", 10))
    left = round(cap - demandes.spent(db, now), 2)
    if opt.estimate(o, settings) > left:
        return demandes.failure("budget", now)
    eng["ai"]["max_usd_per_edition"] = min(left, float(eng["ai"].get("max_usd_per_edition", 25)))
    store = pack.load_store()
    if not store.get("events"):
        return demandes.failure("store", now)
    prev_id = demandes.previous(db, row, opt.series(o))
    p = pack.build(store, eng, now, prev=storage.load_edition(prev_id, log) if prev_id else None, options=o)
    log(f"Radar {p['week_start']} → {p['week_end']} : {len(p['regions'])} région(s), {p['events_in_week']} pistes, {o['lang']}, {o['format']}")
    sections, budget = writer.write_all(p, eng["ai"], now.strftime("%A %d %B %Y"), log)
    db.patch(row["id"], {"cost_usd": round(budget.usd, 2)})      # comptée même si la suite échoue
    edition = ed.assemble(p, sections, budget, eng["ai"].get("model"), now)
    base = {"series": opt.series(o), "period_from": p["week_start"], "period_to": p["week_end"], "cost_usd": edition["cost_usd"],
            "counts": {**ed.counts(edition), "regions": len(edition["regions"]), "sources": len(edition["refs"]),
                       "gaps": sum(1 for r in edition["regions"] if r.get("coverage") == "gap")}, "done_at": demandes.now_iso()}
    hold = demandes.held(edition)
    if hold == "empty":
        return {**base, **demandes.failure(budget.stop or "empty")}
    files, nm = produce(edition, eng, log, key=row["id"]), names(edition["week_end"], eng["brand"])
    if "pdf" not in files:
        return {**base, **demandes.failure("pdf")}
    keep = ("pdf", "docx", "journal", "json")
    if storage.upload(row["id"], {nm[k]: files[k] for k in keep}, log) < len(keep):
        return {**base, **demandes.failure("archive")}
    base["files"] = {k: f"{row['id']}/{nm[k]}" for k in ("pdf", "docx", "journal")}
    summary(edition, files)
    if hold or not (row.get("recipients") or "").strip():      # trop de régions vides, ou aucun destinataire : un administrateur décide
        return {**base, "status": "ready", "note": hold}
    return {**base, **send_edition(db, row, edition, eng, files, log)}


def resend(db, row, settings, log):
    """Envoi d'une édition déjà écrite, demandé dans l'onglet (« Envoyer »)."""
    paths = row.get("files") or {}
    got = storage.download(row["id"], ["edition.json"] + [Path(paths[k]).name for k in ("pdf", "docx") if paths.get(k)], log)
    if len(got) < 3:
        return {"status": "ready", "note": "archive"}
    edition = json.loads(got["edition.json"].read_text(encoding="utf-8"))
    eng = opt.engine(opt.clean(edition.get("options")), settings)
    return send_edition(db, row, edition, eng, {k: got[Path(paths[k]).name] for k in ("pdf", "docx")}, log)


def file(args, settings, log=print, now=None, db=None):
    """Traite la file des rapports demandés (étape du robot)."""
    db, now = db or demandes.connect(), now or datetime.now(timezone.utc)
    if not db:
        log("  Radar : SUPABASE_SERVICE_KEY absent – aucune file à traiter")
        return 0
    bad = 0
    for row in demandes.waiting(db):
        sending = row["status"] == "to_send"
        if not db.patch(row["id"], {"status": "writing", "started_at": demandes.now_iso(), "note": None}, only=row["status"]):
            continue                                 # annulée ou prise entre-temps
        try:
            out = resend(db, row, settings, log) if sending else write_edition(db, row, settings, now, log)
        except Exception as exc:                     # une édition en échec ne bloque pas les suivantes
            log(f"✘ Radar : {type(exc).__name__} {config.redact(str(exc))[:200]}")
            out = {"status": "ready", "note": "mail"} if sending else demandes.failure("crash")
        db.patch(row["id"], out)
        bad += out["status"] == "failed"
        log(f"  Radar : rapport {str(row['id'])[:8]} → {out['status']}{' (' + str(out['note']) + ')' if out.get('note') else ''}")
    return 1 if bad else 0


def exemple(args, settings, log=print):
    edition = json.loads(FIXTURE.read_text(encoding="utf-8"))
    files = produce(edition, settings, log)
    for k, v in files.items():
        log(f"  {k} : {v}")
    return 0


def main(argv=None):
    config.load_dotenv()
    parser = argparse.ArgumentParser(description="Health & Security Radar hebdomadaire")
    parser.add_argument("etape", choices=["guet", "file", "preparer", "diffuser", "exemple"])
    parser.add_argument("--fin", type=lambda s: date.fromisoformat(s.strip()).isoformat(),
                        help="dimanche de fin de la semaine (AAAA-MM-JJ) ; défaut : dernière semaine close")
    parser.add_argument("--sans-envoi", action="store_true", help="préparer sans rien envoyer")
    parser.add_argument("--forcer", action="store_true", help="diffuser même si cette édition est déjà partie")
    args = parser.parse_args(argv)
    settings = config.load_json("radar.json", {}) or {}
    return {"guet": guet, "file": file, "preparer": preparer, "diffuser": diffuser, "exemple": exemple}[args.etape](args, settings)


if __name__ == "__main__":
    sys.exit(main())
