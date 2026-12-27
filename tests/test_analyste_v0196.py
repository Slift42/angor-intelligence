"""v0.196 : fonction « angor-analyst » : réservée aux administrateurs, dépense bornée, aucune clé dans le dépôt."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = (ROOT / "supabase/functions/angor-analyst/index.ts").read_text(encoding="utf-8")


def test_droits_avant_tout_appel():
    assert SRC.index('rpc("is_admin")') < SRC.index('return json({ error: "forbidden" }, 403)') < SRC.index("new Anthropic(")
    assert "admin !== true" in SRC


def test_depense_bornee():
    caps = [int(x) for x in re.findall(r"cents: (\d+), *\n", SRC)]
    assert sorted(caps) == [15, 30, 60]
    create = SRC.index("sessions.create(")
    assert SRC.index("count >= PER_DAY") < create and SRC.index("spent + mission.cents > monthly") < create
    assert 'budget: { type: "limit"' in SRC[create:]


def test_aucun_secret_et_seances_de_cet_agent_seulement():
    page = (ROOT / "docs/analyste.js").read_text(encoding="utf-8")
    for t in (SRC, page):
        assert not re.search(r"sk-ant-[A-Za-z0-9]|agent_[A-Za-z0-9]{10,}|env_[A-Za-z0-9]{10,}", t)
    assert "s.agent.id !== agent" in SRC


def test_memes_missions_des_deux_cotes():
    page = (ROOT / "docs/analyste.js").read_text(encoding="utf-8")
    keys = set(re.findall(r"^  (\w+): \{ label:", SRC, re.M))
    assert keys == {"hebdo", "question", "prealerte"} and all(f'data-ask="{k}"' in page for k in keys)


def test_page_et_guide_citent_la_meme_fonction():
    page = (ROOT / "docs/analyste.js").read_text(encoding="utf-8")
    name = re.search(r"const FN = '([a-z0-9-]+)'", page).group(1)
    assert f"/functions/v1/{name}" in (ROOT / "GUIDE_MISE_EN_LIGNE.md").read_text(encoding="utf-8")


def test_question_de_voyage_analysee_et_secret_mal_forme_nomme():   # v0.213
    prompt = (ROOT / "config/angor_analyst_prompt.md").read_text(encoding="utf-8")
    assert "Ne la refuse jamais" in prompt and "Déconseillé à ces dates" in prompt
    assert "always end up with a recommendation" in SRC and "never a go/no-go you should decline" in SRC
    assert SRC.index('error: "malformed"') < SRC.index("new Anthropic(") and "wrong[1]" not in SRC   # la valeur du secret n'est jamais renvoyée
