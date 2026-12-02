from cnews_tts.theatre.typo import act_title, french_typo


def test_french_typo():
    assert french_typo('Il a dit "non" : pourquoi ? Bon...') == "Il a dit « non » : pourquoi ? Bon…"
    assert french_typo("J'arrive! Attends;non - si.") == "J’arrive ! Attends ;non — si."
    assert french_typo("« Déjà » : ok ?") == "« Déjà » : ok ?"
    assert french_typo("à 12:30") == "à 12:30"
    once = french_typo('"Oui" ? Non !')
    assert french_typo(once) == once


def test_french_typo_leaves_plain_text_alone():
    assert french_typo("Je reste pas longtemps.") == "Je reste pas longtemps."
    assert french_typo("") == ""
    assert french_typo("Quoi ?!") == "Quoi ?!"


def test_act_title():
    assert [act_title(n) for n in (1, 2, 4, 9)] == ["ACTE PREMIER", "ACTE II", "ACTE IV", "ACTE IX"]
    assert act_title(14) == "ACTE XIV"
