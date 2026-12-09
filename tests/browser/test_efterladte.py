"""022 T017: "Hvis en af jer dør" i browseren. Samme tal som CPython (Pyodide = CPython), alderen kan ændres, axe
uden fejl og ingen vandret rulning ved 360 px. Syntetisk rapport for begge (test_partner.py)."""
import json

import pytest

from pensionsoverblik import app
from tests.browser.conftest import indlaes_axe, vent_paa_planen
from tests.browser.test_partner import til_resultat_som_par

pytestmark = pytest.mark.browser

KLAR = "() => tilstand.efterladt?.partner?.ok && tilstand.efterladt?.dig?.ok"


@pytest.fixture
def par(side, tmp_path):
    til_resultat_som_par(side, tmp_path)
    vent_paa_planen(side, timeout=120000)
    side.wait_for_function(KLAR, timeout=60000)
    return side


def test_samme_tal_som_cpython(par):
    svar = par.evaluate("JSON.stringify(tilstand.aktuelleSvar)")
    idag = par.evaluate("idag()")
    for hvem in ("partner", "dig"):
        browser = par.evaluate("hvem => tilstand.efterladt[hvem]", hvem)
        assert browser == json.loads(json.dumps(app.efterladt(svar, idag, hvem, None))), hvem
        raekke = par.locator(f'#efterladt tr[data-hvem="{hvem}"]')
        assert raekke.locator('[data-felt="efter"]').text_content() == \
            f"{browser['data']['efter']:,.0f} kr.".replace(",", ".")
        assert par.input_value(f"#efterladt-alder-{hvem}") == str(browser["data"]["standard_alder"])
    assert par.locator("#efterladt-aendringer li").count() >= 2
    assert par.fejl == []


def test_alderen_kan_aendres_og_fejl_vises_ved_feltet(par):
    par.fill("#efterladt-alder-partner", "40")
    par.dispatch_event("#efterladt-alder-partner", "change")
    par.wait_for_function("() => tilstand.efterladt?.partner && !tilstand.efterladt.partner.ok")
    assert par.get_attribute("#efterladt-alder-partner", "aria-invalid") == "true"
    assert par.is_visible("#efterladt-fejl-partner")
    par.fill("#efterladt-alder-partner", "80")
    par.dispatch_event("#efterladt-alder-partner", "change")
    par.wait_for_function("() => tilstand.efterladt?.partner?.ok && tilstand.efterladt.partner.data.alder === 80")
    assert "80-årig" in par.text_content("#efterladt-aendringer")


def test_axe_og_360(par):
    par.click("#efterladt details summary")
    indlaes_axe(par)
    fejl = par.evaluate("async () => (await axe.run('#efterladt', {runOnly: "
                        "['wcag2a','wcag2aa','wcag21aa','wcag22aa']})).violations.map(v => v.id)")
    assert fejl == []
    par.set_viewport_size({"width": 360, "height": 800})
    par.wait_for_function("() => document.documentElement.scrollWidth <= 360", timeout=5000)


def test_livrentens_daekning_i_guiden(par):
    o = "{id: 'x', type: 'livsvarig', saldo: '1', oprettet: 'ved_ikke', efterlevende_pct: '60', efterlevende_aar: ''}"
    assert par.evaluate(f"ordningSvar({o}).efterlevende") == {"procent": 60, "aar": None}
    assert par.evaluate("ordningSvar({id: 'y', type: 'livsvarig', saldo: '1', oprettet: 'ved_ikke'}).efterlevende") is None
    assert par.evaluate("efterlevendeFelt({id: 'z'}).querySelectorAll('input').length") == 2
