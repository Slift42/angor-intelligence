"""Langue de la mise en page du Radar (v0.211) : anglais, français, espagnol.

La mise en page (render.py, docx.py, print.css) est écrite en anglais. Ce module traduit ses libellés au moment du rendu :
un texte n'est traduit que s'il correspond en entier à une ligne de TABLE (ou à un gabarit avec {}). Les fiches, elles, sont
rédigées directement dans la langue de l'édition (options.brief) et ne passent jamais par une traduction.
Pour une période autre que sept jours, « cette semaine » devient « sur la période ». Aucune source extérieure.
"""
import html as _html
import re
from contextvars import ContextVar

_CURRENT = ContextVar("radar_lang", default=("en", 7))
MONTHS = {"en": "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split(),
          "fr": "JANV. FÉVR. MARS AVR. MAI JUIN JUIL. AOÛT SEPT. OCT. NOV. DÉC.".split(),
          "es": "ENE. FEB. MAR. ABR. MAY. JUN. JUL. AGO. SEPT. OCT. NOV. DIC.".split()}

# anglais (texte exact de la mise en page) : (français, espagnol) ; {} = partie variable reprise telle quelle
TABLE = {
    # régions
    "North America": ("Amérique du Nord", "América del Norte"),
    "Central America and the Caribbean": ("Amérique centrale et Caraïbes", "América Central y el Caribe"),
    "South America": ("Amérique du Sud", "América del Sur"), "Europe": ("Europe", "Europa"),
    "Russia and Eurasia": ("Russie et Eurasie", "Rusia y Eurasia"), "North Africa": ("Afrique du Nord", "África del Norte"),
    "West and Central Africa": ("Afrique de l'Ouest et centrale", "África Occidental y Central"),
    "East Africa": ("Afrique de l'Est", "África Oriental"),
    "Southern Africa and the Indian Ocean": ("Afrique australe et océan Indien", "África Austral y océano Índico"),
    "Middle East": ("Moyen-Orient", "Oriente Medio"), "India and South Asia": ("Inde et Asie du Sud", "India y Asia del Sur"),
    "East and Southeast Asia": ("Asie de l'Est et du Sud-Est", "Asia Oriental y Sudoriental"),
    "Pacific and Oceania": ("Pacifique et Océanie", "Pacífico y Oceanía"), "Antarctica": ("Antarctique", "Antártida"),
    # couverture
    "Know what matters before you land.": ("L'essentiel à savoir avant d'atterrir.", "Lo que importa antes de aterrizar."),
    "WEEKLY GLOBAL HEALTH, HEALTH-SECURITY & TRAVEL SECURITY SNAPSHOT": (
        "SANTÉ, SÛRETÉ ET SÉCURITÉ DES VOYAGES : LE POINT DE LA SEMAINE", "SALUD, SEGURIDAD Y VIAJES: RESUMEN DE LA SEMANA"),
    "WEEKLY GLOBAL HEALTH SNAPSHOT FOR TRAVELERS": ("SANTÉ DES VOYAGEURS : LE POINT DE LA SEMAINE", "SALUD DEL VIAJERO: RESUMEN DE LA SEMANA"),
    "WEEKLY GLOBAL SECURITY & SAFETY SNAPSHOT FOR TRAVELERS": (
        "SÛRETÉ ET SÉCURITÉ DES VOYAGES : LE POINT DE LA SEMAINE", "SEGURIDAD DE LOS VIAJES: RESUMEN DE LA SEMANA"),
    "Weekly health & travel security snapshot": ("Santé et sûreté des voyages, point de la semaine", "Salud y seguridad de los viajes, resumen de la semana"),
    "Weekly health snapshot": ("Santé des voyageurs, point de la semaine", "Salud del viajero, resumen de la semana"),
    "Weekly travel security snapshot": ("Sûreté des voyages, point de la semaine", "Seguridad de los viajes, resumen de la semana"),
    "WEEK {} – {}": ("SEMAINE DU {} AU {}", "SEMANA DEL {} AL {}"), "PERIOD {} – {}": ("PÉRIODE DU {} AU {}", "PERÍODO DEL {} AL {}"),
    "week {} – {}": ("semaine du {} au {}", "semana del {} al {}"), "period {} – {}": ("période du {} au {}", "período del {} al {}"),
    "Critical": ("Critique", "Crítico"), "Heightened": ("Renforcé", "Reforzado"), "On the radar": ("À surveiller", "En el radar"),
    "Closures": ("Clôtures", "Cierres"), "Regions covered": ("Régions couvertes", "Regiones cubiertas"), "Regions": ("Régions", "Regiones"),
    "Dated sources": ("Sources datées", "Fuentes fechadas"), "Event closed": ("Événement clos", "Evento cerrado"),
    "Baseline": ("Situation de fond", "Situación de base"),
    "NUMBERS = 60-SECOND READ · TAP A PIN OR A REGION": ("NUMÉROS = LECTURE EN 60 SECONDES · TOUCHEZ UN POINT OU UNE RÉGION",
                                                         "NÚMEROS = LECTURA EN 60 SEGUNDOS · TOQUE UN PUNTO O UNA REGIÓN"),
    "Numbers on the map = 60-second read": ("Numéros de la carte = lecture en 60 secondes", "Números del mapa = lectura en 60 segundos"),
    "Watchlist and agenda": ("Suivi et agenda", "Seguimiento y agenda"), "Evidence annex": ("Annexe des sources", "Anexo de fuentes"),
    # domaines, preuves
    "Health": ("Santé", "Salud"), "Security": ("Sûreté", "Seguridad"), "Health & security": ("Santé et sûreté", "Salud y seguridad"),
    "Health.": ("Santé.", "Salud."), "Security.": ("Sûreté.", "Seguridad."), "Health & security.": ("Santé et sûreté.", "Salud y seguridad."),
    "Confirmed": ("Confirmé", "Confirmado"), "Corroborated": ("Recoupé", "Corroborado"), "Early signal": ("Premier signal", "Señal temprana"),
    "Disputed": ("Contesté", "Disputado"), "Corrected": ("Corrigé", "Corregido"), "Not assessed": ("Non évalué", "Sin evaluar"),
    "None": ("Aucun", "Ninguno"),
    # cycle de vie
    "New": ("Nouveau", "Nuevo"), "Updated": ("Mis à jour", "Actualizado"), "Ongoing": ("En cours", "En curso"),
    "Carried forward": ("Reporté", "Se mantiene"), "Closed this week": ("Clos cette semaine", "Cerrado esta semana"),
    "Previous closure carried forward": ("Clôture antérieure, rappelée", "Cierre anterior, recordado"),
    "No new information": ("Rien de nouveau", "Sin novedades"),
    "New ({})": ("Nouveau ({})", "Nuevo ({})"), "Updated ({})": ("Mis à jour ({})", "Actualizado ({})"),
    "Ongoing ({})": ("En cours ({})", "En curso ({})"), "Corrected ({})": ("Corrigé ({})", "Corregido ({})"),
    # navigation
    "The 60-second read": ("La lecture en 60 secondes", "Lectura en 60 segundos"), "Map": ("Carte", "Mapa"),
    "Priorities": ("Priorités", "Prioridades"), "Watchlist": ("Suivi", "Seguimiento"), "Sources": ("Sources", "Fuentes"),
    "Sources —": ("Sources —", "Fuentes —"), "Sources:": ("Sources :", "Fuentes:"),
    "OPEN ENTRY {} →": ("OUVRIR LA FICHE {} →", "ABRIR LA FICHA {} →"), "BACK TO MAP": ("RETOUR À LA CARTE", "VOLVER AL MAPA"),
    "NEXT SECTION": ("SECTION SUIVANTE", "SECCIÓN SIGUIENTE"), "↑ Back to map": ("↑ Retour à la carte", "↑ Volver al mapa"),
    "REGION {} · {} ENTRIES": ("RÉGION {} · {} FICHE(S)", "REGIÓN {} · {} FICHA(S)"),
    "WATCHLIST · AGENDA · CLOSURES": ("SUIVI · AGENDA · CLÔTURES", "SEGUIMIENTO · AGENDA · CIERRES"),
    # lecture en 60 secondes
    "Before you land.": ("Avant d'atterrir.", "Antes de aterrizar."),
    "The developments most likely to change a travel approval, an itinerary or an assistance decision this week, with the first "
    "thing to do. Numbers match the cover map. Colors are editorial priorities, not countrywide risk grades; no entry is not an "
    "all-clear. Candidates come from Angor Intelligence; every entry is checked against named, dated sources.": (
        "Les faits les plus susceptibles de changer un accord de voyage, un itinéraire ou une décision d'assistance cette semaine, "
        "avec la première chose à faire. Les numéros sont ceux de la carte de couverture. Les couleurs sont des priorités de "
        "rédaction, pas des niveaux de risque pays ; l'absence de fiche ne veut pas dire absence de risque. Les pistes viennent "
        "d'Angor Intelligence ; chaque fiche est vérifiée sur des sources nommées et datées.",
        "Los hechos con más probabilidad de cambiar una autorización de viaje, un itinerario o una decisión de asistencia esta "
        "semana, con lo primero que hay que hacer. Los números son los del mapa de portada. Los colores son prioridades "
        "editoriales, no niveles de riesgo de país; la ausencia de ficha no significa ausencia de riesgo. Las pistas proceden de "
        "Angor Intelligence; cada ficha se verifica con fuentes identificadas y fechadas."),
    "The developments most likely to change a travel approval, an itinerary or an assistance decision this week, with the first "
    "thing to do. Numbers match the cover map.": (
        "Les faits les plus susceptibles de changer un accord de voyage, un itinéraire ou une décision d'assistance cette semaine, "
        "avec la première chose à faire. Les numéros sont ceux de la carte de couverture.",
        "Los hechos con más probabilidad de cambiar una autorización de viaje, un itinerario o una decisión de asistencia esta "
        "semana, con lo primero que hay que hacer. Los números son los del mapa de portada."),
    "No critical or heightened entry in this edition.": ("Aucune fiche critique ou renforcée dans cette édition.",
                                                         "Ninguna ficha crítica o reforzada en esta edición."),
    "Priority": ("Priorité", "Prioridad"), "Domain": ("Domaine", "Ámbito"), "In each entry": ("Dans chaque fiche", "En cada ficha"),
    "Evidence": ("Preuve", "Prueba"), "Official advice": ("Avis officiels", "Avisos oficiales"),
    "Dedicated medical or security decision, deferral or evacuation readiness.": (
        "Décision médicale ou sûreté dédiée, report du voyage ou évacuation à préparer.",
        "Decisión médica o de seguridad específica, aplazamiento o evacuación por preparar."),
    "Adjust preparations or routing; reconfirm a protection, hospital or transfer.": (
        "Adapter la préparation ou l'itinéraire ; reconfirmer protection, hôpital ou transfert.",
        "Adaptar la preparación o el itinerario; reconfirmar protección, hospital o traslado."),
    "Traceable signal; the entry names the trigger for reassessment.": (
        "Signal traçable ; la fiche dit ce qui ferait réévaluer.", "Señal rastreable; la ficha indica qué haría reevaluar."),
    "A named authority declared this specific event over.": ("Une autorité nommée a déclaré cet événement terminé.",
                                                             "Una autoridad identificada declaró terminado este evento."),
    "Standing condition or coverage gap, stated explicitly.": ("Situation durable ou couverture incomplète, dite clairement.",
                                                               "Situación permanente o cobertura incompleta, indicada claramente."),
    "Disease, environment, care and medicines.": ("Maladies, environnement, soins et médicaments.", "Enfermedades, entorno, atención y medicamentos."),
    "Conflict, attacks, unrest, crime, borders, airspace, outages.": (
        "Conflits, attaques, troubles, criminalité, frontières, espace aérien, pannes.",
        "Conflictos, ataques, disturbios, delincuencia, fronteras, espacio aéreo, cortes."),
    "A security event that degrades medical care or evacuation.": ("Un fait de sûreté qui dégrade les soins ou l'évacuation.",
                                                                   "Un hecho de seguridad que degrada la atención médica o la evacuación."),
    "What the traveler does.": ("Ce que fait le voyageur.", "Lo que hace el viajero."),
    "What the travel manager or assistance desk verifies.": ("Ce que vérifie le responsable voyages ou le plateau d'assistance.",
                                                             "Lo que verifica el gestor de viajes o la central de asistencia."),
    "— the official issuer itself": ("— l'émetteur officiel lui-même", "— el propio emisor oficial"),
    "— two independent sources": ("— deux sources indépendantes", "— dos fuentes independientes"),
    "— one report": ("— une seule source", "— una sola fuente"), "— contested or denied": ("— contesté ou démenti", "— disputado o desmentido"),
    "Official travel advice, 1 (normal precautions) to 4 (do not travel), for the whole country; a second figure is the level of the "
    "most sensitive areas; * = parts of the country.": (
        "Avis officiels aux voyageurs, de 1 (précautions normales) à 4 (ne pas voyager), pour le pays entier ; le second chiffre est "
        "le niveau des zones les plus sensibles ; * = une partie du pays.",
        "Avisos oficiales a los viajeros, de 1 (precauciones normales) a 4 (no viajar), para todo el país; la segunda cifra es el "
        "nivel de las zonas más sensibles; * = parte del país."),
    # régions et fiches
    "Security and mobility": ("Sûreté et déplacements", "Seguridad y movilidad"),
    "{} located entries · numbers match the list and the entries": ("{} fiches localisées · numéros de la liste et des fiches",
                                                                    "{} fichas localizadas · números de la lista y de las fichas"),
    "{} located entry · numbers match the list and the entries": ("{} fiche localisée · numéros de la liste et des fiches",
                                                                  "{} ficha localizada · números de la lista y de las fichas"),
    "No map: stations and voyages south of 60°S": ("Pas de carte : bases et voyages au sud de 60° S", "Sin mapa: bases y viajes al sur de 60° S"),
    "Coverage was incomplete for this region this week: absence of entries is not an all-clear.": (
        "Couverture incomplète pour cette région cette semaine : l'absence de fiche ne veut pas dire absence de risque.",
        "Cobertura incompleta para esta región esta semana: la ausencia de ficha no significa ausencia de riesgo."),
    "No critical or heightened entry this week": ("Aucune fiche critique ou renforcée cette semaine", "Ninguna ficha crítica o reforzada esta semana"),
    "At a glance": ("En un coup d'œil", "De un vistazo"), "Entries · short format": ("Fiches · format court", "Fichas · formato corto"),
    "Also on the radar · short format": ("Également à surveiller · format court", "También en el radar · formato corto"),
    "When": ("Quand", "Cuándo"), "What changed.": ("Ce qui a changé.", "Qué cambió."), "Why it matters.": ("Pourquoi c'est important.", "Por qué importa."),
    "Traveler": ("Voyageur", "Viajero"), "Travel manager & assistance desk": ("Responsable voyages et assistance", "Gestor de viajes y asistencia"),
    "Changed.": ("Changement.", "Cambio."), "Why.": ("Pourquoi.", "Por qué."), "Traveler.": ("Voyageur.", "Viajero."), "Desk.": ("Plateau.", "Central."),
    "Traveler:": ("Voyageur :", "Viajero:"), "Desk:": ("Plateau :", "Central:"),
    # suivi, agenda, clôtures
    "The story does not end on Sunday.": ("L'histoire ne s'arrête pas le dimanche.", "La historia no termina el domingo."),
    "Older events stay visible until the evidence supports a change. Each row names what would make us reassess.": (
        "Les événements anciens restent visibles tant que rien ne prouve un changement. Chaque ligne dit ce qui ferait réévaluer.",
        "Los eventos antiguos siguen visibles mientras nada demuestre un cambio. Cada línea indica qué haría reevaluar."),
    "Events we keep watching": ("Événements toujours suivis", "Eventos en seguimiento"), "Event": ("Événement", "Evento"),
    "Last verified": ("Dernière vérification", "Última verificación"), "Remaining uncertainty": ("Incertitude restante", "Incertidumbre restante"),
    "Reassess if": ("Réévaluer si", "Reevaluar si"), "Next seven days and beyond": ("Les sept prochains jours et après", "Los próximos siete días y después"),
    "Declared by and when": ("Déclaré par, et quand", "Declarado por y cuándo"), "Shown as": ("Affiché comme", "Mostrado como"), "Source": ("Source", "Fuente"),
    "Nothing to report.": ("Rien à signaler.", "Nada que señalar."),
    "A closure applies only to the named event. Falling counts, a quiet week or an expired page are not treated as closures.": (
        "Une clôture ne vaut que pour l'événement nommé. Des chiffres en baisse, une semaine calme ou une page expirée ne sont pas des clôtures.",
        "Un cierre solo vale para el evento indicado. Unas cifras a la baja, una semana tranquila o una página caducada no son cierres."),
    # annexe
    "Evidence you can open.": ("Des preuves à ouvrir vous-même.", "Pruebas que puede abrir."),
    "Evidence you can open": ("Des preuves à ouvrir vous-même", "Pruebas que puede abrir"),
    "Every entry links here. Dates distinguish publication from the period described; where only a headline was reviewed, the note says so.": (
        "Chaque fiche renvoie ici. Les dates distinguent la publication de la période décrite ; si seul le titre a été lu, la note le dit.",
        "Cada ficha remite aquí. Las fechas distinguen la publicación del período descrito; si solo se leyó el titular, la nota lo indica."),
    "Official issuer": ("Émetteur officiel", "Emisor oficial"), "Press or analysis": ("Presse ou analyse", "Prensa o análisis"),
    "Angor collection item": ("Collecte Angor", "Recopilación de Angor"), "Official": ("Officiel", "Oficial"), "Press": ("Presse", "Prensa"),
    "Supports: {}": ("À l'appui de : {}", "Respalda: {}"),
    "Evidence freeze {}, {} UTC | Reporting period {} – {} | Drafted with AI, sources in the evidence annex": (
        "Sources arrêtées le {}, {} UTC | Période du {} au {} | Rédigé avec l’IA, sources en annexe",
        "Fuentes cerradas el {}, {} UTC | Período del {} al {} | Redactado con IA, fuentes en el anexo"),
    "Evidence freeze {}, {} UTC | Reporting week {} – {} | Drafted with AI, sources in the evidence annex": (
        "Sources arrêtées le {}, {} UTC | Semaine du {} au {} | Rédigé avec l’IA, sources en annexe",
        "Fuentes cerradas el {}, {} UTC | Semana del {} al {} | Redactado con IA, fuentes en el anexo"),
    # région non rédigée (writer.gap) et phrase manquante (checks.run)
    "Coverage gap: this region could not be researched for this edition.": (
        "Couverture incomplète : cette région n'a pas pu être étudiée pour cette édition.",
        "Cobertura incompleta: esta región no pudo estudiarse para esta edición."),
    "Coverage gap: no assessment is offered; check official advisories directly.": (
        "Couverture incomplète : aucune évaluation n'est proposée ; consultez directement les avis officiels.",
        "Cobertura incompleta: no se ofrece ninguna evaluación; consulte directamente los avisos oficiales."),
    "Coverage gap this week": ("Couverture incomplète cette semaine", "Cobertura incompleta esta semana"),
    "This edition": ("Cette édition", "Esta edición"),
    "The automated research for this region did not complete, so no development is reported.": (
        "La recherche automatique n'a pas abouti pour cette région : aucun fait n'est rapporté.",
        "La búsqueda automática no se completó para esta región: no se informa de ningún hecho."),
    "Absence of entries here is not an all-clear.": ("L'absence de fiche ne veut pas dire absence de risque.", "La ausencia de ficha no significa ausencia de riesgo."),
    "Check the official travel advice of your government before departure.": (
        "Consultez les conseils aux voyageurs de votre gouvernement avant le départ.", "Consulte los avisos de viaje de su gobierno antes de salir."),
    "Ask the assistance provider for a manual regional update before approving trips.": (
        "Demandez un point régional à votre assisteur avant d'autoriser un voyage.", "Pida a su proveedor de asistencia un informe regional antes de autorizar viajes."),
    "No assessment could be produced for this edition; see the coverage note.": (
        "Aucune évaluation n'a pu être produite pour cette édition ; voir la note de couverture.",
        "No se pudo elaborar ninguna evaluación para esta edición; véase la nota de cobertura."),
}
# période autre que sept jours : remplacements appliqués aux seuls libellés de la mise en page
PERIOD = {"en": [("WEEKLY GLOBAL ", "GLOBAL "), ("Weekly health", "Health"), ("Weekly travel", "Travel"), ("this week", "this period")],
          "fr": [(" : LE POINT DE LA SEMAINE", " : LE POINT"), (", point de la semaine", ""), ("cette semaine", "sur la période")],
          "es": [(": RESUMEN DE LA SEMANA", ": RESUMEN"), (", resumen de la semana", ""), ("esta semana", "en el período")]}
_UPPER = {k.upper(): v for k, v in TABLE.items() if "{}" not in k}
_PATTERNS = [(re.compile("^" + re.escape(k).replace(r"\{\}", "(.+?)") + "$", re.S), v, k) for k, v in TABLE.items() if "{}" in k]
_EDGE = re.compile(r"^([\s✚◆ⓘ✓▸⚑↑·]*)(.*?)(\s*)$", re.S)


def use(lang, days=7):
    """Langue et durée (jours) de l'édition en cours de rendu."""
    _CURRENT.set((lang if lang in ("en", "fr", "es") else "en", days))


def current():
    return _CURRENT.get()[0]


def _pick(pair, key, lang):
    return key if lang == "en" else pair[0 if lang == "fr" else 1]


def _find(text, lang):
    if text in TABLE:
        return _pick(TABLE[text], text, lang)
    if text in _UPPER:
        return _pick(_UPPER[text], text, lang).upper()
    for rx, pair, key in _PATTERNS:
        m = rx.match(text)
        if m:
            return _pick(pair, key, lang).format(*m.groups())
    m = re.match(r"^(\d+) (.+)$", text)          # « 3 CRITICAL »
    if m and m[2] in _UPPER:
        return f"{m[1]} {_pick(_UPPER[m[2]], m[2], lang).upper()}"
    if " · " in text:                            # « Security · Middle East » : chaque morceau, ou rien
        parts = [_find(p, lang) for p in text.split(" · ")]
        if all(p is not None for p in parts):
            return " · ".join(parts)
    return None


def tr(text, lang=None):
    """Libellé de la mise en page dans la langue de l'édition ; tout autre texte est rendu tel quel."""
    cur, days = _CURRENT.get()
    lang = lang or cur
    if lang == "en" and days == 7:
        return text
    before, core, after = _EDGE.match(text or "").groups()
    out = _find(" ".join(core.split()), lang)
    if out is None:                              # marque collée au libellé : « ↑ Back to map »
        out = _find(" ".join((text or "").split()), lang)
        before = after = "" if out is not None else before
    if out is None:
        return text
    if days != 7:
        for a, b in PERIOD[lang]:
            out = out.replace(a, b)
    return before + out + after


def page(markup):
    """Traduit les textes d'une page HTML (jamais les balises ni les attributs)."""
    if _CURRENT.get() == ("en", 7):
        return markup

    def one(m):
        raw = _html.unescape(m[1])
        new = tr(raw)
        return m[0] if new == raw else ">" + _html.escape(new, quote=False) + "<"
    return re.sub(r">([^<>]+)<", one, markup)


def day(d):
    """« 29 NOV 2026 » dans la langue de l'édition."""
    return f"{d.day} {MONTHS[current()][d.month - 1]} {d.year}"
