"""Feature 025 — stopalderen som et punkt i tidslinjen under grafen. Den syntetiske rapport
(tidligste udbetaling 60 for o1, folkepensionsalder 69) med løn og stopalder 64."""
import pytest

from tests.browser.conftest import indlaes_axe, koer_guide, vent_paa_planen
from tests.browser.test_tidslinje import marker_resultat, traek, vent_paa_ny_beregning

pytestmark = pytest.mark.browser

PUNKT = '.tl-raekke[data-id="plan"] .tl-bjaelke'  # 2026-12-01: starten på planens periode'


@pytest.fixture
def med_loen(side, tmp_path):
    from tests.app.pensionsinfo_syntetisk import RAPPORT_PDF

    pdf = tmp_path / "rapport.pdf"
    pdf.write_bytes(RAPPORT_PDF)
    side.set_input_files("#pdf-fil", str(pdf))
    side.wait_for_selector("#pdf-status p")
    side.fill("#loen-maaned", "40000")
    koer_guide(side, stop="64")
    vent_paa_planen(side)
    return side


def stopalder(side):
    return side.evaluate("tilstand.aktuelleSvar.person.loen.stop_alder")


def test_punktet_staar_ved_stopalderen_med_grænser_fra_kernen(med_loen):
    punkt = med_loen.locator(PUNKT)
    assert punkt.get_attribute("role") == "slider"
    assert punkt.get_attribute("aria-valuenow") == "64"
    assert punkt.get_attribute("aria-valuemin") == "60"
    assert punkt.get_attribute("aria-valuemax") == "69"
    assert punkt.get_attribute("aria-label") == "Du stopper med at arbejde"
    assert med_loen.locator(".tl-raekke").first.get_attribute("data-id") == "plan"


def test_traek_punktet_flytter_stopalderen_og_regner_igen(med_loen):
    marker_resultat(med_loen)
    traek(med_loen, med_loen.locator(PUNKT), -2)
    assert stopalder(med_loen) == 62
    assert med_loen.input_value("#stop-alder") == "62"
    vent_paa_ny_beregning(med_loen)
    assert "62 år" in med_loen.inner_text('.tl-raekke[data-id="plan"] .tl-hoved')
    assert med_loen.fejl == []


def test_grænser_og_tastatur(med_loen):
    traek(med_loen, med_loen.locator(PUNKT), -10)
    assert stopalder(med_loen) == 60
    med_loen.locator(PUNKT).focus()
    med_loen.keyboard.press("End")
    assert stopalder(med_loen) == 69
    med_loen.keyboard.press("ArrowLeft")
    assert stopalder(med_loen) == 68


def test_klik_viser_knapper(med_loen):
    med_loen.locator(PUNKT).click()
    raekke = med_loen.locator('.tl-raekke[data-id="plan"]')
    raekke.get_by_role("button", name="Stop 1 år tidligere").click()
    assert stopalder(med_loen) == 63


def test_uden_loen_staar_starten_fast(resultat):
    # 2026-12-01: planen er en periode; uden løn kan starten (stopalderen) ikke flyttes, kun slutningen.
    raekke = resultat.locator('.tl-raekke[data-id="plan"]')
    assert raekke.count() == 1
    assert raekke.locator('.tl-trin__gruppe[data-noegle="start"]').count() == 0
    assert raekke.locator('.tl-trin__gruppe[data-noegle="varighed"]').count() == 1


@pytest.fixture
def uden_stopalder(side, tmp_path):
    from tests.app.pensionsinfo_syntetisk import RAPPORT_PDF

    pdf = tmp_path / "rapport.pdf"
    pdf.write_bytes(RAPPORT_PDF)
    side.set_input_files("#pdf-fil", str(pdf))
    side.wait_for_selector("#pdf-status p")
    side.fill("#loen-maaned", "40000")
    koer_guide(side)
    vent_paa_planen(side)
    return side


def foerste_udbetaling(side):
    return side.evaluate("Math.min(...tilstand.aktuelleSvar.ordninger.map(o => o.udbetaling_start_alder), 69)")


def test_uden_valgt_stopalder_foelger_punktet_foerste_udbetaling(uden_stopalder):
    # Feature 030: punktet viser den udledte stopalder og flytter sig, når den første udbetaling flyttes.
    side = uden_stopalder
    assert stopalder(side) is None
    foer = foerste_udbetaling(side)
    assert side.locator(PUNKT).get_attribute("aria-valuenow") == str(foer)
    oid = side.evaluate("tilstand.aktuelleSvar.ordninger.reduce((a, o) => "
                        "o.udbetaling_start_alder < a.udbetaling_start_alder ? o : a).id")
    marker_resultat(side)
    side.locator(f'.tl-raekke[data-id="{oid}"] .tl-bjaelke').press("ArrowRight")
    vent_paa_ny_beregning(side)
    assert stopalder(side) is None
    assert side.locator(PUNKT).get_attribute("aria-valuenow") == str(foerste_udbetaling(side))


def test_axe(med_loen):
    indlaes_axe(med_loen)
    med_loen.locator(PUNKT).click()
    # Med noderne i fejlen, så en fejl, der kun ses på CI (andre skrifttyper), kan findes.
    fejl = med_loen.evaluate("async () => (await axe.run(document, {runOnly: "
                             "['wcag2a','wcag2aa','wcag21aa','wcag22aa']})).violations"
                             ".map(v => v.id + ': ' + v.nodes.map(n => n.target.join(' ')).join(', '))")
    assert fejl == []
