"""CDC de Taïwan : veille épidémique internationale et avis sanitaires aux voyageurs (v0.51), et fusion des fiches
« santé » limitée à une même maladie (`dedupe.diseases`)."""
import json
from datetime import datetime, timezone

from veille import chains_securite, dedupe, foresight_verif, quality
from veille.connectors import REGISTRY, Context, tw_cdc
from veille.geo import Countries
from veille.model import make_event

NOW = datetime(2026, 12, 8, 2, tzinfo=timezone.utc)
COUNTRIES = Countries()
WEB = "https://www.cdc.gov.tw/TravelEpidemic/Detail/abc"

EPID_HEAD = ("sent,source,effective,expires,senderName,headline,description,instruction,web,alert_title,severity_level,"
             "alert_disease,areaDesc,areaDesc_EN,circle,ISO3166,areaDetail,ISO3166_2\n")
EPID = EPID_HEAD + "\n".join([
    # Kangxi « ⾏ » (U+2F8F), plusieurs pays, ISO à 2 lettres
    f'2026-12-05T08:37:00+08:00,CDC,2026-12-05T08:37:00+08:00,,疾病管制署,西非霍亂疫情持續流⾏,"衣索比亞、尼日、塞內加爾累計逾萬例",'
    f',{WEB},國際重要疫情資訊,,霍亂,"衣索比亞,尼日,塞內加爾","Ethiopia,Niger,Senegal",,"ET,NE,SN",,',
    # ISO à 3 lettres seulement (ordre des colonnes de l'autre fichier)
    f'2026-12-06T10:00:00+08:00,CDC,2026-12-06T10:00:00+08:00,,疾病管制署,巴西登革熱病例上升,巴西今年逾百萬例,,{WEB},'
    f'國際重要疫情資訊,,登革熱,巴西,Brazil,"-51.9,-14.2",BRA,,',
    # maladie saisonnière courante : gravité 1
    f'2026-12-07T09:00:00+08:00,CDC,2026-12-07T09:00:00+08:00,,疾病管制署,日本流感疫情升溫,,,{WEB},國際重要疫情資訊,,流感,日本,Japan,,JP,,JP',
    # pas de pays (message mondial) : Fil
    f'2026-12-07T11:00:00+08:00,CDC,2026-12-07T11:00:00+08:00,,疾病管制署,全球M痘疫情概況,,,{WEB},國際重要疫情資訊,,M痘,全球,Global,,,,',
    # trop ancien
    f'2026-10-01T09:00:00+08:00,CDC,2026-10-01T09:00:00+08:00,,疾病管制署,烏干達伊波拉疫情,,,{WEB},國際重要疫情資訊,,伊波拉,烏干達,Uganda,,UG,,UG',
    # ancien nom de la COVID-19 : ignoré
    f'2026-12-06T09:00:00+08:00,CDC,2026-12-06T09:00:00+08:00,,疾病管制署,舊資料,,,{WEB},國際重要疫情資訊,,嚴重特殊傳染性肺炎,日本,Japan,,JP,,JP',
    # maladie grave, ISO de subdivision seulement dans ISO3166_2
    f'2026-12-04T09:00:00+08:00,CDC,2026-12-04T09:00:00+08:00,,疾病管制署,剛果民主共和國伊波拉新疫情,,,{WEB},國際重要疫情資訊,,伊波拉,剛果民主共和國,'
    'Democratic Republic of the Congo,,,開賽省,CD-KS',
]) + "\n"

TRAVEL_HEAD = ("source,effective,senderName,instruction,web,alert_title,severity_level,alert_disease,areaDesc,areaDesc_EN,"
               "circle,ISO3166_2,areaDetail,ISO3166\n")
TRAVEL = TRAVEL_HEAD + "\n".join([
    f'CDC,2026-12-03T00:00:00+08:00,疾病管制署,對當地採取加強防護,{WEB},國際間旅遊疫情建議,第二級:警示(Alert),M痘,幾內亞,Guinea,"-10.87,10.42",GN,,GIN',
    f'CDC,2026-12-05T00:00:00+08:00,疾病管制署,避免至當地所有非必要旅遊,{WEB},國際間旅遊疫情建議,第三級:警告(Warning),伊波拉,烏干達,Uganda,,UG,,UGA',
    # niveau 1 puis levée : seule la levée compte
    f'CDC,2026-11-01T00:00:00+08:00,疾病管制署,提醒遵守當地的一般預防措施,{WEB},國際間旅遊疫情建議,第一級:注意(Watch),屈公病,斯里蘭卡,Sri Lanka,,LK,,LKA',
    f'CDC,2026-12-06T00:00:00+08:00,疾病管制署,,{WEB},國際間旅遊疫情建議,解除,屈公病,斯里蘭卡,Sri Lanka,,LK,,LKA',
    # avis ancien : écarté
    f'CDC,2025-11-04T00:00:00+08:00,疾病管制署,提醒遵守當地的一般預防措施,{WEB},國際間旅遊疫情建議,第一級:注意(Watch),M痘,智利,Chile,,CL,,CHL',
]) + "\n"


def ctx():
    c = Context(COUNTRIES, {}, lambda *_: None, NOW)
    c.news = []
    return c


def sources():
    return {s["id"]: s for s in json.load(open("config/sources.json", encoding="utf-8"))["sources"]}


def test_sources_declarees():
    src = sources()
    assert REGISTRY["tw_cdc"] is tw_cdc
    for k, mode in (("tw_cdc_epidemic", "epidemic"), ("tw_cdc_travel", "travel")):
        s = src[k]
        assert s["type"] == "tw_cdc" and (s["enabled"] or s.get("_disabled")) and s["mode"] == mode
        assert "Open Government Data License" in s["license"] and s["url"].startswith("https://od.cdc.gov.tw/cdc/")


def test_veille_epidemique_un_incident_par_pays():
    events, news = tw_cdc.parse_epidemic(tw_cdc.read_csv(EPID.encode("utf-8-sig")), ctx(), 14)
    by = {(e["country"], e["title"].split(" – ")[0]): e for e in events}
    assert set(by) == {("ET", "Cholera"), ("NE", "Cholera"), ("SN", "Cholera"), ("BR", "Dengue"), ("JP", "Influenza"),
                       ("CD", "Ebola")}
    chol = by[("ET", "Cholera")]
    assert chol["category"] == "health" and chol["severity"] == 3 and chol["precision"] == "country"
    assert chol["source"] == "Taiwan CDC" and chol["id"].startswith("tw_cdc_epidemic-") and chol["url"] == WEB
    assert "流行" in chol["summary"] and "⾏" not in chol["summary"]   # NFKC
    assert chol["date"].startswith("2026-12-05T00:37")                  # heure de Taipei → UTC
    assert by[("BR", "Dengue")]["severity"] == 2 and by[("JP", "Influenza")]["severity"] == 1
    assert by[("CD", "Ebola")]["severity"] == 3
    assert len(news) == 1 and news[0]["title"].startswith("Mpox") and news[0]["country"] is None
    # identifiants stables d'une collecte à l'autre
    again, _ = tw_cdc.parse_epidemic(tw_cdc.read_csv(EPID), ctx(), 14)
    assert sorted(e["id"] for e in again) == sorted(e["id"] for e in events)


def test_pays_iso_prioritaire_sur_les_subdivisions():
    row = {"ISO3166": "JP", "ISO3166_2": "US-WA,US-NY", "areaDesc_EN": "Japan"}
    assert [c["iso2"] for c in tw_cdc.countries_of(row, COUNTRIES)] == ["JP"]
    assert [c["iso2"] for c in tw_cdc.countries_of({"ISO3166": "", "areaDesc_EN": "Uganda"}, COUNTRIES)] == ["UG"]
    assert tw_cdc.disease_en("M痘") == "Mpox" and tw_cdc.disease_en("H5N1流感") == "Avian influenza H5N1"
    assert tw_cdc.disease_en("新冠併發重症") == "COVID-19 (severe)" and tw_cdc.disease_en("某病") == "某病"
    assert tw_cdc.parse_date("2020/1/7").isoformat() == "2020-01-06T16:00:00+00:00"
    assert tw_cdc.parse_date("") is None and tw_cdc.parse_date("n/a") is None


def test_avis_aux_voyageurs_dans_le_fil():
    news = tw_cdc.parse_travel(tw_cdc.read_csv(TRAVEL), ctx(), 14)
    by = {n["country"]: n for n in news}
    assert set(by) == {"GN", "UG", "LK"}
    assert by["UG"]["severity"] == 3 and "Level 3 Warning" in by["UG"]["title"] and "Ebola" in by["UG"]["title"]
    assert by["GN"]["severity"] == 2 and "Mpox" in by["GN"]["title"]
    assert "lifted" in by["LK"]["title"] and by["LK"]["severity"] == 1
    assert all(n["category"] == "health" and n["id"].startswith("tw_cdc_travel-") for n in news)
    assert news[0]["country"] == "LK"   # le plus récent d'abord


def test_fetch_par_mode(monkeypatch):
    class R:
        def __init__(self, text):
            self.content = text.encode("utf-8-sig")
    calls = []

    def fake_get(url, **kw):
        calls.append((url, kw.get("robots")))
        return R(TRAVEL if "Travel" in url else EPID)
    monkeypatch.setattr(tw_cdc.http, "get", fake_get)
    c = ctx()
    src = sources()
    assert tw_cdc.fetch(src["tw_cdc_travel"], c) == [] and len(c.news) == 3
    events = tw_cdc.fetch(src["tw_cdc_epidemic"], c)
    assert len(events) == 6 and len(c.news) == 4
    assert [u for u, _ in calls] == [src["tw_cdc_travel"]["url"], src["tw_cdc_epidemic"]["url"]]


def test_cotation_a_et_preuve_pour_la_chaine_sante():
    events, _ = tw_cdc.parse_epidemic(tw_cdc.read_csv(EPID), ctx(), 14)
    assert all(quality.reliability(e) == "A" for e in events)
    assert quality.reliability({"source": "PAHO", "sources": [{"name": "PAHO"}]}) == "A"
    assert quality.reliability({"source": "Africa CDC", "sources": [{"name": "Africa CDC"}]}) == "A"
    # incidents constatés (pas des avis) : ils comptent pour la chaîne santé et peuvent la vérifier
    obs = foresight_verif.observed(events)
    assert len(obs) == len(events) and {o["cat"] for o in obs} == {"health"}
    counts = chains_securite._health_by_country(events, int(NOW.timestamp()))
    assert counts["ET"] == (1, 0) and counts["BR"] == (1, 0)


def _ev(id, source, title, country="SD", lat=15.5, lon=32.5):
    return make_event(id=id, source=source, category="health", severity=2, title=title, date="2026-12-06T10:00:00+00:00",
                      lat=lat, lon=lon, url=f"https://example.org/{id}", precision="country", country=country)


def test_sante_fusion_seulement_pour_la_meme_maladie():
    who = _ev("who-1", "WHO", "Cholera – Sudan")
    tw = _ev("tw-1", "Taiwan CDC", "Cholera – Sudan (Taiwan CDC epidemic information)")
    press = _ev("p-1", "Press", "Dengue cases surge in Khartoum hospitals")
    out = dedupe.dedupe([who, tw, press])
    assert len(out) == 2   # choléra (OMS + Taïwan) fusionné, dengue à part
    chol = next(e for e in out if "Cholera" in e["title"])
    assert {s["name"] for s in chol["sources"]} == {"WHO", "Taiwan CDC"}
    # maladie inconnue d'un côté : comportement d'avant (fusion possible)
    assert dedupe._same_disease(press, _ev("x", "Press", "Outbreak of unknown illness in Sudan"))
    assert not dedupe._same_disease(who, press)


def test_maladies_reconnues_multilingues():
    def d(t):
        return dedupe.diseases({"title": t})
    assert d("Épidémie de rougeole au Mali") == {"measles"}
    assert d("Brote de sarampión en México") == {"measles"}
    assert d("Avian influenza A(H5N1) in Cambodia") == {"avian_flu"}
    assert d("Seasonal flu season peaks in Japan") == {"influenza"}
    assert d("MERS case in Saudi Arabia") == {"mers"} and d("Tempête sur les mers du Nord") == set()
    assert d("西非霍亂疫情") == {"cholera"} and d("Variole du singe : nouveaux cas") == {"mpox"}


def test_maladies_autres_langues_v0140():
    """v0.140 : arabe, russe, chinois simplifié, japonais, hindi, allemand, portugais, indonésien, turc ;
    pas de faux sens sur des mots courants (classe, musique, pont de Crimée, colère, parasites)."""
    def d(t):
        return dedupe.diseases({"title": t})
    assert d("تفشي الكوليرا في السودان") == {"cholera"} and d("Вспышка холеры в Йемене") == {"cholera"}
    assert d("刚果（金）霍乱疫情") == {"cholera"} and d("コレラの流行") == {"cholera"} and d("बिहार में हैजा") == {"cholera"}
    assert d("Masern-Ausbruch in Berlin") == {"measles"} and d("Wabah campak di Jawa") == {"measles"}
    assert d("Вспышка кори в Казахстане") == {"measles"} and d("الحصبة في اليمن") == {"measles"}
    assert d("Surto de varíola dos macacos") == {"mpox"} and d("Случаи оспы обезьян") == {"mpox"}
    assert d("Vogelgrippe in Niedersachsen") == {"avian_flu"} and d("Вспышка птичьего гриппа") == {"avian_flu"}
    assert d("鳥インフルエンザ 養鶏場で確認") == {"avian_flu"} and d("Kuş gribi alarmı") == {"avian_flu"}
    assert d("Demam berdarah meningkat di Bali") == {"dengue"} and d("Лихорадка денге во Вьетнаме") == {"dengue"}
    assert d("埃博拉疫情") == {"ebola"} and d("Крымская геморрагическая лихорадка") == {"cchf"}
    assert d("Kırım-Kongo kanamalı ateşi vakası") == {"cchf"}
    # mots courants : aucune maladie
    for t in ("Новые правила для первого класса", "Українська музика на фестивалі", "Движение по Крымскому мосту закрыто",
              "Pest control in Kenya", "Raiva e protestos em Lisboa", "Сыпной тиф в лагере"):
        assert d(t) == set(), t
    assert d("Méningite à méningocoque au Niger") == {"meningitis"} and d("Kasus meningitis naik") == {"meningitis"}
