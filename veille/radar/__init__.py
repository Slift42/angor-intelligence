"""Health & Security Radar : bulletin hebdomadaire santé et sûreté pour les voyageurs d'affaires (v0.30).

Chaîne lancée le lundi matin par radar.py (robot tools/github-actions-radar.yml) :

  pack.py     gel de la semaine écoulée dans la mémoire d'Angor → paquet d'édition par région (sans IA)
  writer.py   rédaction de chaque région par l'IA (recherche et lecture web), puis contrôle par un second modèle
  edition.py  assemblage, numérotation, liens entre fiches, suivi et clôtures
  checks.py   contrôles automatiques (14 régions, dates ≤ clôture, vert justifié, anglais américain…)
  render.py   HTML imprimable, PDF A4 navigable (Chrome sans fenêtre) et image de la carte
  docx.py     version Word éditable (.docx), bibliothèque standard uniquement
  journal.py  journal interne de couverture et de relecture (jamais envoyé aux clients)
  storage.py  archive locale (data/radar) et compartiment privé Supabase « angor-radar »
  mailer.py   envoi SMTP (brouillon au relecteur, puis diffusion à la liste)
  regions.py  les 14 régions éditoriales et le rattachement des pays

Consignes éditoriales : config/radar_prompt.md (rédaction) et config/radar_verify.md (contrôle). Réglages : config/radar.json.
"""
