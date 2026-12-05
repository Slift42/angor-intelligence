"""Séance autonome du 3 décembre 2026 (v0.36, séance du 3 décembre) : vérification multilingue des chaînes mondiales, mots exclus (moins de
fausses confirmations) et bulletins de zone de conflit de l'EASA (espace aérien), avis exclu de la vérification."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from veille import foresight_verif as fv
from veille.connectors import official_rss

ROOT = Path(__file__).resolve().parents[1]
CHAINS = ROOT / "config" / "foresight" / "chains"
NOW = datetime(2026, 12, 3, 12, tzinfo=timezone.utc)


def spec(path):
    return fv._spec(json.loads((CHAINS / path).read_text(encoding="utf-8")))


def hit(path, title, cat="other"):
    return fv._matches({"cat": cat, "txt": fv._norm(title), "source": "Presse"}, spec(path))


# ------------------------------------------------------------------ mécanique des mots
def test_racines_ecritures_sans_espaces_et_mots_exclus():
    t = fv._norm
    assert fv.word_match(t("Сильный шторм обрушился на Сочи"), [t("шторм*")])
    assert fv.word_match(t("Штормовое предупреждение"), [t("шторм*")])         # racine : toutes les terminaisons
    assert not fv.word_match(t("Шторм"), [t("штормовой")])
    assert fv.word_match(t("İstanbul'da FIRTINA"), [t("fırtına*")])            # ı turc et majuscules
    assert fv.word_match(t("台风“桦加沙”登陆广东"), [t("台风")])                # chinois : pas de \b entre idéogrammes
    assert fv.word_match(t("الفيضانات تجتاح درنة"), [t("فيضان")])              # arabe : article collé (« al- »)
    assert fv.word_match(t("असम में बाढ़ से 12 की मौत"), [t("बाढ़")])               # devanagari : voyelles combinantes
    assert fv.word_match(t("Hurricanes hit"), [t("hurricane")])
    assert not fv.word_match(t("Storm Shadow missiles"), [t("storm")], [t("storm shadow")])
    assert not fv._unspaced("tempête") and not fv._unspaced("cơn bão") and fv._unspaced("พายุ")


# ------------------------------------------------------------------ chaînes mondiales : vrais et faux positifs
VRAIS = [
    ("monde/tempete_monde.json", ["Typhoon Ragasa slams Hong Kong", "Huracán Melissa toca tierra en Jamaica",
                                  "Furacão atinge o litoral", "Тайфун обрушился на Приморье", "Kasırga Ege'yi vurdu",
                                  "إعصار شاهين يضرب عمان", "Badai tropis melanda NTT", "Kimbunga Hidaya chapiga Dar",
                                  "चक्रवात मिचौंग से चेन्नई में तबाही", "台風10号が九州に上陸", "태풍 힌남노 상륙",
                                  "Cơn bão số 3 đổ bộ Hải Phòng", "Bagyong Kristine, nanalasa"]),
    ("monde/pluie_crue_monde.json", ["Flash floods kill 40 in Kenya", "Inundaciones en Valencia", "Enchentes no Rio Grande do Sul",
                                     "Наводнение в Оренбурге", "Sel baskını: 5 ölü", "Banjir bandang di Sumatra",
                                     "Mafuriko yaua watu 10", "سیلاب سے پنجاب میں تباہی", "湖南洪水致10人死亡",
                                     "土砂崩れで3人不明", "Sạt lở đất ở Lào Cai", "น้ำท่วมเชียงใหม่", "Tanah longsor di Bogor"]),
    ("monde/chaleur_monde.json", ["Ola de calor en Sevilla", "Onda de calor no Brasil", "Аномальная жара в Москве: жара до 35",
                                  "موجة الحر في القاهرة", "猛暑で熱中症搬送", "폭염 경보", "Gelombang panas melanda Asia"]),
    ("monde/froid_monde.json", ["Ola de frío en Argentina", "寒潮来袭 北京降温", "한파 특보", "शीतलहर से दिल्ली में ठिठुरन"]),
    ("monde/feu_monde.json", ["Incendios forestales en Chile", "Kebakaran hutan di Kalimantan", "Orman yangını Muğla'da",
                              "山火で住宅焼失", "산불 확산", "Лесные пожары в Якутии", "Incêndios florestais no Pantanal"]),
    ("monde/verglas_neige_monde.json", ["Fuerte nevada en Bariloche", "Снегопад парализовал Москву", "暴雪袭击东北",
                                        "Kar yağışı İstanbul'da etkili", "Heavy snowfall in Kashmir"]),
    ("monde/aeroport_monde.json", ["Aeropuerto de Barajas: vuelos cancelados", "Аэропорт Шереметьево закрыт",
                                   "Havalimanında seferler iptal", "成田空港で欠航相次ぐ", "Bandara Ngurah Rai ditutup",
                                   "Sân bay Nội Bài tạm dừng"]),
    ("securite/greve_mobilisation.json", ["Huelga general en Argentina", "Manifestation contre la réforme",
                                          "Protesters block highway", "Забастовка шахтёров", "Mgomo wa madaktari",
                                          "Unjuk rasa di Jakarta", "भारत बंद: हड़ताल का असर", "총파업 시위"]),
]
FAUX = [
    ("monde/tempete_monde.json", ["Protesters storm parliament in Nairobi", "Brainstorm session", "Storm Shadow missiles",
                                  "Typhoon jets scrambled over the Baltic", "Tempête politique à l'Assemblée"]),
    ("monde/pluie_crue_monde.json", ["A flood of migrants", "Market flooded with cheap goods", "Inundated with requests"]),
    ("monde/verglas_neige_monde.json", ["Nevada governor signs bill"]),
    ("monde/feu_monde.json", ["Incendie d'un immeuble à Dakar"]),
    ("securite/greve_mobilisation.json", ["Israeli strikes kill 20 in Gaza", "Drone strike hits Kharkiv",
                                          "Russian missile strike on Odesa", "Protestant church reopens"]),
]


@pytest.mark.parametrize("path,titles", VRAIS)
def test_titres_multilingues_confirment(path, titles):
    assert [t for t in titles if not hit(path, t)] == []


@pytest.mark.parametrize("path,titles", FAUX)
def test_faux_positifs_ecartes(path, titles):
    assert [t for t in titles if hit(path, t)] == []


def test_categorie_confirme_meme_avec_mot_exclu():
    # un mot exclu n'annule que la confirmation par les mots, pas la catégorie de l'incident
    assert hit("monde/tempete_monde.json", "Storm Shadow: the storm hits", cat="storm")


def test_chaines_mondiales_au_moins_dix_langues():
    """Axe D : une chaîne mondiale doit pouvoir se vérifier hors des pays de langue anglaise ou française."""
    for p in sorted((CHAINS / "monde").glob("*.json")) + [CHAINS / "securite" / "greve_mobilisation.json"]:
        d = json.loads(p.read_text(encoding="utf-8"))
        mots = (d.get("verification") or {}).get("mots")
        if not mots:
            continue
        scripts = {("cjk" if any("　" <= c <= "鿿" or "가" <= c <= "힯" for c in w) else
                    "autre" if fv._unspaced(w) else "cyr" if any("Ѐ" <= c <= "ӿ" for c in w) else "latin")
                   for w in mots}
        assert len(mots) >= 20 and {"cjk", "autre", "cyr", "latin"} <= scripts, p.name


# ------------------------------------------------------------------ EASA, bulletins de zone de conflit
EASA = """<?xml version="1.0" encoding="utf-8"?><rss version="2.0"><channel><title>CZIBs</title>{}</channel></rss>"""
ITEM = "<item><title>{t}</title><link>https://www.easa.europa.eu/en/domains/air-operations/czibs/{n}</link>" \
       "<description>{d}</description><pubDate>{p}</pubDate><guid>czib-{n}</guid></item>"


def _cfg():
    src = json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]
    return next(s for s in src if s.get("id") == "easa_czib_rss")


def test_easa_czib_espace_aerien_par_pays(countries):
    cfg = _cfg()
    rows = [("Airspace of Iran", "Operators should not operate within the airspace of Iran at all altitudes.", 2),
            ("Airspace of Saudi Arabia", "Exercise caution due to the risk of missiles and drones.", 3),
            ("Withdrawal of CZIB Airspace of Kenya", "This CZIB is withdrawn.", 1),          # retrait : écarté
            ("Airspace of Venezuela", "Old bulletin.", 40)]                                    # trop ancien
    xml = EASA.format("".join(ITEM.format(t=t, d=d, n=i, p=(NOW - timedelta(days=a)).strftime("%a, %d %b %Y %H:%M:%S GMT"))
                              for i, (t, d, a) in enumerate(rows)))
    ctx = SimpleNamespace(now=NOW, countries=countries, log=print, state={}, purge=[], advisories={},
                          prefetch={cfg["url"]: SimpleNamespace(content=xml.encode())})
    out = {e["country"]: e for e in official_rss.fetch(cfg, ctx)}
    assert set(out) == {"IR", "SA"}
    ir = out["IR"]
    assert ir["source"] == "EASA" and ir["category"] == "infrastructure" and ir["precision"] == "country"
    assert ir["severity"] == 3 and out["SA"]["severity"] == 2
    assert ir["title"].startswith("Conflict zone airspace bulletin (EASA)") and ir["url"].startswith("https://www.easa.europa.eu/")
    # un avis n'est pas un incident constaté : il ne confirme aucune prévision
    ir = {**ir, "sources": [{"name": "EASA"}]}
    assert fv.observed([ir]) == []


def test_easa_czib_configuration():
    cfg = _cfg()
    assert cfg["type"] == "official_rss" and cfg["enabled"] and cfg["reliability"] == "A"
    assert "source" in cfg["license"].lower() and cfg["url"].startswith("https://www.easa.europa.eu/")
