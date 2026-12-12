"""Den samlede ung-side /ung/ i browseren (U01 "Din fremtid på 2 minutter" med U08 "Spar ekstra op", samlet
2026-12-09). Samme tal som CPython (Pyodide = CPython), første svar under 1 s (SC-104), felterne på linje, axe uden
fejl, ingen vandret rulning ved 360 px, og intet forlader browseren."""
import json
from urllib.parse import urlparse

import pytest

from pensionsoverblik import app
from tests.browser.conftest import indlaes_axe

pytestmark = pytest.mark.browser

KLAR = "() => document.body.dataset.fremtid === 'klar'"


@pytest.fixture
def ung(ny_side):
    s = ny_side
    s.requests = []
    s.on("request", lambda r: s.requests.append(r.url))
    s.goto(s.base_url + "ung/")
    s.evaluate("motorKlar")
    s.wait_for_function("() => fagListe.length > 30")
    s.select_option("#foedt-maaned", "01")
    s.select_option("#foedt-aar", "2001")
    vaelg_fag(s, "syge", "sygeplejerske")
    s.wait_for_function(KLAR, timeout=10000)
    return s


def vaelg_fag(side, soeg, id):
    side.fill("#fag", soeg)
    side.click(f'#fag-liste [data-id="{id}"]')


def idag(side):
    return side.evaluate("idag()")


def test_samme_tal_som_cpython(ung):
    fremtid = {"foedt": "2001-01", "fag": "sygeplejerske", "startloen": "", "loen_40": "", "har_pension": True,
               "pension_pct": "", "arbejder_allerede": False, "scenarie": "gaeldende", "ekstra_maaned": "500"}
    browser = ung.evaluate("s => kald('din_fremtid', s, idag())", json.dumps(fremtid))
    assert browser == json.loads(json.dumps(app.din_fremtid(json.dumps(fremtid), idag(ung))))
    d = browser["data"]
    assert ung.text_content("#fremtid-hovedtal") == \
        f"Du får ca. {d['pension']['forventet']['netto']:,} kr. om måneden efter skat som 75-årig".replace(",", ".")
    assert ung.text_content("#fremtid-en-ting").startswith(f"Så får du ca. {d['en_ting']['mere']:,} kr. mere".replace(",", "."))
    assert ung.input_value("#pension-pct") == "14,1"

    rente = {"foedt": "2001-01", "maaned_beloeb": "500", "horisont": {"type": "pension"}, "scenarie": "gaeldende",
             "bankrente_pct": "1"}
    browser = ung.evaluate("s => kald('ung', s, idag())", json.dumps(rente))
    assert browser == json.loads(json.dumps(app.ung(json.dumps(rente), idag(ung))))
    u = browser["data"]
    assert ung.text_content("#ung-hovedtal") == \
        f"Som 74½-årig har du ca. {u['forloeb']['forventet']['samlet'][-1]:,} kr.".replace(",", ".")
    assert len(ung.query_selector_all("#ung-saetninger li")) == 5
    assert len(ung.query_selector_all("#ung-aktivklasser tbody tr")) == 4
    assert ung.fejl == []


def test_foerste_svar_under_1_s(ung):
    ms = ung.evaluate("""async () => {
      const s = JSON.stringify({foedt: '2001-01', fag: 'laege'});
      const r = JSON.stringify({foedt: '2001-01', maaned_beloeb: '750', horisont: {type: 'pension'}});
      await kald('din_fremtid', s, idag());
      const t = performance.now();
      for (let i = 0; i < 3; i++) await Promise.all([kald('din_fremtid', s, idag()), kald('ung', r, idag())]);
      return (performance.now() - t) / 3;
    }""")
    assert ms < 1000


def test_ekstra_beloeb_flytter_begge_svar(ung):
    foer = ung.text_content("#fremtid-en-ting"), ung.text_content("#ung-hovedtal")
    hovedtal = ung.text_content("#fremtid-hovedtal")
    ung.fill("#beloeb", "1500")
    ung.wait_for_function("f => document.querySelector('#fremtid-en-ting').textContent !== f && "
                          "document.body.dataset.fremtid === 'klar'", arg=foer[0])
    assert ung.text_content("#ung-hovedtal") != foer[1]
    assert ung.text_content("#fremtid-hovedtal") == hovedtal   # hovedtallet er uden den ekstra opsparing
    ung.select_option("#horisont", "aar10")
    ung.wait_for_function("() => document.querySelector('#ung-hovedtal').textContent.includes('Som 35')")
    # Afkastvalget står ved "Spar ekstra op" og flytter kun den del (produktejer 2026-12-09).
    assert ung.evaluate("document.querySelector('#ung-form').contains(document.querySelector('input[name=niveau]'))")
    hovedtal, ekstra = ung.text_content("#fremtid-hovedtal"), ung.text_content("#ung-hovedtal")
    mere = ung.text_content("#fremtid-en-ting")
    ung.check("input[name=niveau][value=hoej]")
    assert "højt afkast" in ung.text_content("#ung-undertekst")
    assert ung.text_content("#fremtid-en-ting") != mere   # "Så får du X mere" følger afkastvalget (2026-12-10)
    assert ung.text_content("#ung-hovedtal") != ekstra and ung.text_content("#fremtid-hovedtal") == hovedtal


def test_opsparet_flytter_mere_om_maaneden(ung):
    # Produktejer 2026-12-12: det, der allerede er sparet op, tæller med i "Så får du X mere", og teksten siger det.
    foer = ung.text_content("#fremtid-en-ting")
    hovedtal = ung.text_content("#fremtid-hovedtal")
    ung.fill("#startsaldo", "50000")
    ung.wait_for_function("f => document.querySelector('#fremtid-en-ting').textContent !== f && "
                          "document.body.dataset.fremtid === 'klar'", arg=foer)
    tekst = ung.text_content("#fremtid-en-ting")
    assert "om måneden og de 50.000 kr., du allerede har sparet op" in tekst
    assert ung.text_content("#fremtid-hovedtal") == hovedtal   # hovedtallet er uden
    ung.fill("#beloeb", "0")
    ung.wait_for_function("f => document.querySelector('#fremtid-en-ting').textContent !== f", arg=tekst)
    assert ung.text_content("#fremtid-en-ting").endswith("med de 50.000 kr., du allerede har sparet op")


def test_rettelse_er_din_egen_og_regner_forfra(ung):
    foer = ung.text_content("#fremtid-hovedtal")
    ung.fill("#pension-pct", "20")
    ung.wait_for_function("f => document.querySelector('#fremtid-hovedtal').textContent !== f && "
                          "document.body.dataset.fremtid === 'klar'", arg=foer)
    assert ung.text_content("#pension-pct-hjaelp") == "Dit eget tal."
    ung.select_option("#har-pension", "nej")
    ung.wait_for_function("() => document.querySelector('#fremtid-opdeling').textContent"
                          ".includes('Pension fra arbejdsgiveren: 0 kr.')")
    assert ung.is_disabled("#pension-pct")


def test_fejl_ved_feltet_og_henvisning(ung):
    ung.fill("#startloen", "500")
    ung.wait_for_function("() => document.body.dataset.fremtid === 'fejl'")
    assert ung.get_attribute("#startloen", "aria-invalid") == "true"
    ung.fill("#startloen", "")
    ung.locator("#startloen").blur()   # tomt felt regnes først, når man forlader det (2026-12-10)
    ung.wait_for_function(KLAR)
    ung.select_option("#horisont", "alder")
    ung.fill("#horisont-alder", "90")
    ung.wait_for_function("() => document.body.dataset.fremtid === 'fejl'")
    assert ung.get_attribute("#horisont-alder", "aria-invalid") == "true"
    ung.select_option("#horisont", "pension")
    ung.wait_for_function(KLAR)
    ung.select_option("#foedt-aar", "1985")
    ung.wait_for_function("() => !document.querySelector('#ung-henvis').hidden")
    assert ung.is_hidden("#fremtid-resultat")


def test_felterne_staar_paa_linje(ung):
    # Etiketterne må knække forskelligt; felterne i samme række skal starte i samme højde (produktejer 2026-12-09).
    toppe = """s => s.map(x => Math.round(document.querySelector(x).getBoundingClientRect().top))"""
    for bredde in (1000, 700):
        ung.set_viewport_size({"width": bredde, "height": 900})
        foer = ung.evaluate(toppe, ["#foedt-maaned", "#fag", "#startloen", "#har-pension"])
        if bredde == 1000:   # 2 × 2
            assert foer[0] == foer[1] and foer[2] == foer[3] and foer[2] > foer[0], (bredde, foer)
        else:                # én kolonne
            assert foer == sorted(set(foer)), (bredde, foer)
        ret = ung.evaluate(toppe, ["#loen-40", "#pension-pct", "#scenarie"])
        assert len(set(ret)) == 1, (bredde, ret)


def test_forklaringer_og_forenklinger(ung):
    ung.wait_for_selector("#fremtid-forklaringer details")
    assert len(ung.query_selector_all("#fremtid-forklaringer > details")) == 5
    assert len(ung.query_selector_all("#fremtid-forenklinger li")) >= 6


def test_intet_forlader_browseren(ung):
    vaert = urlparse(ung.base_url).netloc
    assert {urlparse(u).netloc for u in ung.requests} == {vaert}


def test_axe_og_360(ung):
    ung.click("#fremtid-resultat details summary")
    indlaes_axe(ung)
    fejl = ung.evaluate("async () => (await axe.run(document, {runOnly: "
                        "['wcag2a','wcag2aa','wcag21aa','wcag22aa']})).violations.map(v => v.id)")
    assert fejl == []
    ung.set_viewport_size({"width": 360, "height": 800})
    ung.wait_for_function("() => document.documentElement.scrollWidth <= 360", timeout=5000)


def test_gammel_adresse_viderestiller(ny_side):
    ny_side.goto(ny_side.base_url + "ung/fremtid/")
    ny_side.wait_for_url("**/ung/")
    assert ny_side.title().startswith("Din fremtid på 2 minutter")


def test_indgang_fra_forsiden(ny_side):
    ny_side.goto(ny_side.base_url)
    boks = ny_side.locator(".ung-indgang")
    assert boks.is_visible()
    assert ny_side.get_attribute("#ung-link", "href") == "ung/"
    # Boksen står lige over rapporten fra PensionsInfo.
    assert ny_side.evaluate("() => document.querySelector('.ung-indgang').nextElementSibling.id") == "upload"


def test_fag_kan_soeges_og_vaelges_paa_listen(ung):
    # Pilen viser hele listen alfabetisk med "Andet" nederst.
    ung.click("#fag-knap")
    assert ung.get_attribute("#fag", "aria-expanded") == "true"
    navne = ung.evaluate("[...document.querySelectorAll('#fag-liste [role=option]')].map(o => o.textContent)")
    ider = ung.evaluate("[...document.querySelectorAll('#fag-liste [role=option]')].map(o => o.dataset.id)")
    fag = [n for n, i in zip(navne, ider) if not i.startswith("andet_")]
    assert len(fag) > 30 and fag == ung.evaluate("n => [...n].sort((a, b) => a.localeCompare(b, 'da'))", fag)
    assert all(i.startswith("andet_") for i in ider[len(fag):])
    ung.keyboard.press("Escape")
    assert ung.is_hidden("#fag-liste")
    # Søgning på et søgeord: "børnehave" finder pædagog. Pil og Enter vælger.
    ung.fill("#fag", "børnehave")
    assert "pædagog" in ung.text_content("#fag-liste").lower()
    ung.keyboard.press("ArrowDown")
    ung.keyboard.press("Enter")
    assert ung.input_value("#fag").lower().startswith("pædagog")
    assert ung.evaluate("fagId()").startswith("paedagog")
    ung.fill("#fag", "xyzzy")
    assert "Intet fag passer" in ung.text_content("#fag-liste")


def test_ekstra_opsparing_kommer_efter_den_almindelige_pension(ung):
    # Produktejer 2026-12-09: først din pension (ret tallene og opsparingen), så "Spar ekstra op".
    overskrifter = ung.evaluate("[...document.querySelectorAll('#fremtid-resultat h2')].map(h => h.textContent)")
    assert overskrifter.index("Din opsparing og din løn") < overskrifter.index("Spar ekstra op")
    assert overskrifter.index("Ret tallene") < overskrifter.index("Spar ekstra op")


def test_en_arbejdsfunktion_fra_lonstatistikken_kan_vaelges(ung):
    vaelg_fag(ung, "stenhugger", "disco_7113")
    ung.wait_for_function("() => document.body.dataset.fremtid === 'klar' && fagId() === 'disco_7113'")
    assert "Uddannelsen efter arbejdsfunktionen" in ung.text_content("#fremtid-forenklinger")


def test_tabellen_over_opsparinger_passer_i_boksen(ung):
    # Produktejer 2026-12-09: uden "Et dårligt år" i cellerne, så tabellen ikke er bredere end boksen.
    assert "dårligt år" not in ung.text_content("#ung-aktivklasser")
    for bredde in (1000, 700):  # ved 360 px ruller tabellen vandret i sin ramme som appens øvrige tabeller
        ung.set_viewport_size({"width": bredde, "height": 900})
        assert ung.evaluate("(() => { const r = document.querySelector('#ung-aktivklasser'); "
                            "return r.scrollWidth <= r.clientWidth + 1; })()"), bredde


def test_det_du_allerede_har_sparet_op(ung):
    # Produktejer 2026-12-09: en saldo uden produkt; den vokser med som en del af den ekstra opsparing.
    assert ung.evaluate("document.querySelector('#ung-form').contains(document.querySelector('#startsaldo'))")
    foer, hovedtal = ung.text_content("#ung-hovedtal"), ung.text_content("#fremtid-hovedtal")
    ung.fill("#startsaldo", "20.000")
    ung.wait_for_function("f => document.querySelector('#ung-hovedtal').textContent !== f "
                          "&& document.body.dataset.fremtid === 'klar'", arg=foer)
    assert ung.text_content("#fremtid-hovedtal") == hovedtal
    assert "Det, du allerede har sparet op" in ung.text_content("#fremtid-forenklinger")
    ung.fill("#startsaldo", "-5")
    ung.wait_for_selector('[data-felt="startsaldo"].felt--fejl')


def test_tomt_felt_fyldes_ikke_ud_mens_man_skriver(ung):
    # Produktejer 2026-12-10: når man sletter "Løn som 40-årig", må fagets tal ikke dukke op igen med det samme.
    statistik = ung.input_value("#loen-40")
    ung.fill("#loen-40", "55000")
    ung.wait_for_function("() => document.querySelector('#loen-40-hjaelp').textContent === 'Dit eget tal.'")
    ung.fill("#loen-40", "")
    ung.wait_for_timeout(800)   # længere end ventetiden før genberegning
    assert ung.input_value("#loen-40") == ""
    ung.type("#loen-40", "60000")
    ung.wait_for_timeout(800)
    assert ung.input_value("#loen-40") == "60000"
    # Forlader man feltet tomt, står fagets tal der igen.
    ung.fill("#loen-40", "")
    ung.locator("#loen-40").blur()
    ung.wait_for_function("s => document.querySelector('#loen-40').value === s", arg=statistik)
    assert ung.text_content("#loen-40-hjaelp") == "Fra statistikken for faget."
