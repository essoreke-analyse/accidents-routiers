"""Tests des contrôles de qualité et de la reconnaissance des fichiers data.gouv.fr."""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ingestion"))

from charger_bigquery import lire_annees  # noqa: E402
from qualite import bloquant, controler, harmoniser, lire_csv  # noqa: E402
from sources import _identifier  # noqa: E402


def jeu_valide():
    return {
        "caracteristiques": pd.DataFrame({
            "num_acc": ["1", "2"], "jour": ["1", "2"], "mois": ["1", "1"], "an": ["2025", "2025"],
            "hrmn": ["10:00", "11:00"], "lum": ["1", "3"], "dep": ["75", "69"], "agg": ["2", "1"],
            "atm": ["1", "2"], "col": ["3", "6"]}),
        "lieux": pd.DataFrame({"num_acc": ["1", "2", "2"], "catr": ["4", "3", "3"], "vma": ["50", "80", "80"]}),
        "vehicules": pd.DataFrame({"num_acc": ["1", "2"], "id_vehicule": ["10", "20"], "catv": ["7", "2"]}),
        "usagers": pd.DataFrame({"num_acc": ["1", "2"], "id_vehicule": ["10", "20"], "catu": ["1", "1"],
                                 "grav": ["1", "2"], "sexe": ["1", "2"], "an_nais": ["1990", "1985"]}),
    }


def statut(controles, table, nom):
    return next(c.statut for c in controles if c.table == table and c.nom.startswith(nom))


def test_jeu_valide_non_bloquant():
    controles = controler(jeu_valide(), 2025)
    assert not bloquant(controles)
    assert statut(controles, "lieux", "accidents avec plusieurs lieux") == "ATTENTION"


def test_colonne_cle_absente_bloque():
    t = jeu_valide()
    t["usagers"] = t["usagers"].drop(columns=["grav"])
    assert bloquant(controler(t, 2025))


def test_identifiant_accident_en_double_bloque():
    t = jeu_valide()
    t["caracteristiques"].loc[1, "num_acc"] = "1"
    assert bloquant(controler(t, 2025))


def test_usager_orphelin_signale():
    t = jeu_valide()
    t["usagers"].loc[1, "num_acc"] = "999"
    assert statut(controler(t, 2025), "usagers", "chaque ligne renvoie") == "ATTENTION"


def test_espaces_insecables_dans_les_identifiants_ignores():
    t = jeu_valide()
    t["usagers"].loc[1, "id_vehicule"] = "2 0"
    assert statut(controler(t, 2025), "usagers", "chaque usager renvoie") == "OK"


def test_gravite_inattendue_signalee():
    t = jeu_valide()
    t["usagers"].loc[0, "grav"] = "9"
    assert statut(controler(t, 2025), "usagers", "gravité") == "ATTENTION"


def test_annee_incoherente_signalee():
    assert statut(controler(jeu_valide(), 2024), "caracteristiques", "année cohérente") == "ATTENTION"


def test_lecture_separateur_et_encodage(tmp_path):
    f = tmp_path / "x.csv"
    f.write_bytes('"Num_Acc","grav"\n"1","é"\n'.encode("latin-1"))
    df = lire_csv(f)
    assert list(df.columns) == ["num_acc", "grav"] and df.loc[0, "grav"] == "é"


def test_reconnaissance_des_noms_de_fichiers():
    assert _identifier({"title": "Caract_2025.csv"}) == ("caracteristiques", 2025)
    assert _identifier({"title": "carcteristiques-2022.csv"}) == ("caracteristiques", 2022)
    assert _identifier({"title": "Usagers_2024.csv"}) == ("usagers", 2024)
    assert _identifier({"title": "vehicules-immatricule-baac-2025.csv"}) is None


def test_lire_annees():
    assert lire_annees("2025") == [2025]
    assert lire_annees("2021-2023") == [2021, 2022, 2023]
    assert lire_annees("2023,2025") == [2023, 2025]


def test_colonne_renommee_en_2022_harmonisee():
    t = jeu_valide()
    df, changements = harmoniser(t["caracteristiques"].rename(columns={"num_acc": "accident_id"}))
    t["caracteristiques"] = df
    controles = controler(t, 2025, {"caracteristiques": changements})
    assert "num_acc" in df.columns and changements == ["accident_id -> num_acc"]
    assert not bloquant(controles)
    assert statut(controles, "caracteristiques", "noms de colonnes harmonisés") == "ATTENTION"
