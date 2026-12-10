"""
Fonctions de l'analyse « qu'est-ce qui rend un accident mortel ? ».

Le notebook regression_mortalite.ipynb les appelle et commente les résultats.
Les données viennent de la table marts.mart_usagers construite par dbt.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

RACINE = Path(__file__).resolve().parents[1]
CACHE = RACINE / "data" / "mart_usagers.parquet"

# Couleurs (une seule série par graphique)
BLEU = "#257de0"
TEXTE = "#191919"
TEXTE_SECONDAIRE = "#666666"
GRILLE = "#e6e6e6"


# ---------------------------------------------------------------- données

def lire_donnees(projet="accidents-routiers", cle=RACINE / "cle-bigquery.json", forcer=False):
    """Lit marts.mart_usagers dans BigQuery.

    Une copie locale est gardée dans data/ (ignoré par git) pour ne pas
    interroger BigQuery à chaque exécution. forcer=True relit BigQuery.
    """
    # Les dates et heures venues de BigQuery ont des types propres (dbdate, dbtime),
    # définis par le paquet db-dtypes : il doit être importé pour relire la copie locale.
    import db_dtypes  # noqa: F401

    if CACHE.exists() and not forcer:
        return pd.read_parquet(CACHE)

    from google.cloud import bigquery
    from google.oauth2 import service_account

    identifiants = service_account.Credentials.from_service_account_file(str(cle))
    client = bigquery.Client(project=projet, credentials=identifiants)
    df = client.query(f"select * from `{projet}.marts.mart_usagers`").to_dataframe()
    CACHE.parent.mkdir(exist_ok=True)
    df.to_parquet(CACHE, index=False)
    return df


REGROUPEMENTS = {
    "luminosite": {
        "Nuit sans éclairage public": "Nuit sans éclairage",
        "Nuit avec éclairage public non allumé": "Nuit sans éclairage",
        "Nuit avec éclairage public allumé": "Nuit avec éclairage",
    },
    "meteo": {
        "Pluie légère": "Pluie",
        "Pluie forte": "Pluie",
        "Neige ou grêle": "Autre",
        "Vent fort ou tempête": "Autre",
        "Temps éblouissant": "Autre",
    },
    "categorie_route": {
        "Parc de stationnement ouvert au public": "Autre",
        "Hors réseau public": "Autre",
    },
    "obstacle_fixe": {
        "Sans objet": "Aucun",
        "Arbre": "Arbre",
        "Poteau": "Poteau, mur, bâtiment, parapet",
        "Bâtiment, mur, pile de pont": "Poteau, mur, bâtiment, parapet",
        "Parapet": "Poteau, mur, bâtiment, parapet",
        "Support de signalisation ou poste d'appel d'urgence": "Poteau, mur, bâtiment, parapet",
        "Glissière métallique": "Glissière",
        "Glissière béton": "Glissière",
        "Autre glissière": "Glissière",
        "Fossé, talus, paroi rocheuse": "Fossé, talus, sortie de chaussée",
        "Sortie de chaussée sans obstacle": "Fossé, talus, sortie de chaussée",
        "Buse, tête d'aqueduc": "Fossé, talus, sortie de chaussée",
    },
}


def preparer(df):
    """Prépare la table d'analyse et renvoie (données, journal des exclusions).

    - garde les usagers dont la gravité est connue ;
    - regroupe les modalités rares (REGROUPEMENTS) ;
    - écarte les usagers dont le sexe ou l'âge n'est pas renseigné : aucun d'eux
      n'est tué (ce sont surtout des usagers en fuite), ce qui empêcherait le
      modèle d'estimer ces modalités ;
    - écarte les quelques lignes « Non renseigné » restantes (moins de 0,3 %).
    """
    journal = []
    d = df[df["est_tue"].notna()].copy()
    d["est_tue"] = d["est_tue"].astype(bool).astype(int)
    journal.append(("Gravité inconnue", len(df) - len(d)))

    for colonne, table in REGROUPEMENTS.items():
        d[colonne] = d[colonne].replace(table)
    d.loc[~d["obstacle_fixe"].isin(set(REGROUPEMENTS["obstacle_fixe"].values()) | {"Non renseigné"}),
          "obstacle_fixe"] = "Autre obstacle"
    d["week_end"] = np.where(d["est_weekend"], "Week-end", "Semaine")

    for colonne, motif in [("sexe", "Sexe non renseigné"), ("tranche_age", "Âge non renseigné")]:
        avant = len(d)
        d = d[d[colonne] != "Non renseigné"]
        journal.append((motif, avant - len(d)))

    autres = ["mode_deplacement", "luminosite", "meteo", "categorie_route",
              "type_collision", "obstacle_fixe"]
    avant = len(d)
    d = d[~d[autres].eq("Non renseigné").any(axis=1)]
    journal.append(("Autre variable non renseignée", avant - len(d)))

    journal = pd.DataFrame(journal, columns=["motif", "usagers_exclus"])
    return d, journal


# ---------------------------------------------------------------- description

def taux_par_modalite(d, colonne):
    """Nombre d'usagers, de tués et part de tués pour chaque modalité."""
    t = (d.groupby(colonne)["est_tue"]
           .agg(usagers="size", tues="sum")
           .assign(pct_tues=lambda x: (100 * x["tues"] / x["usagers"]).round(2))
           .sort_values("pct_tues", ascending=False))
    return t


# ---------------------------------------------------------------- modèle

# Modalité de référence de chaque variable : les odds ratios se lisent par rapport à elle.
REFERENCES = {
    "mode_deplacement": "Voiture",
    "tranche_age": "25-34 ans",
    "sexe": "Homme",
    "tranche_vitesse": "40-50 km/h",
    "agglomeration": "En agglomération",
    "categorie_route": "Voie communale",
    "luminosite": "Plein jour",
    "meteo": "Normale",
    "type_collision": "Deux véhicules, par le côté",
    "obstacle_fixe": "Aucun",
    "week_end": "Semaine",
}


def formule(variables=None):
    variables = variables or list(REFERENCES)
    termes = [f"C({v}, Treatment(reference='{REFERENCES[v]}'))" for v in variables]
    return "est_tue ~ " + " + ".join(termes)


def ajuster(d, variables=None):
    """Régression logistique sur est_tue.

    Les usagers d'un même accident partagent les mêmes conditions : leurs
    observations ne sont pas indépendantes. Les erreurs standard sont donc
    calculées par grappe (une grappe = un accident).
    """
    modele = smf.logit(formule(variables), data=d)
    groupes = pd.factorize(d["num_acc"])[0]
    return modele.fit(disp=False, maxiter=200, cov_type="cluster", cov_kwds={"groups": groupes})


def odds_ratios(resultat):
    """Tableau lisible : variable, modalité, odds ratio, intervalle de confiance à 95 %."""
    ic = resultat.conf_int()
    t = pd.DataFrame({
        "terme": resultat.params.index,
        "odds_ratio": np.exp(resultat.params.values),
        "ic_bas": np.exp(ic[0].values),
        "ic_haut": np.exp(ic[1].values),
        "p_valeur": resultat.pvalues.values,
    })
    t = t[t["terme"] != "Intercept"].copy()
    extrait = t["terme"].str.extract(r"C\((\w+), Treatment\(reference='(.*)'\)\)\[T\.(.*)\]")
    t["variable"], t["reference"], t["modalite"] = extrait[0], extrait[1], extrait[2]
    return t[["variable", "modalite", "reference", "odds_ratio", "ic_bas", "ic_haut", "p_valeur"]] \
        .reset_index(drop=True)


def probabilites_profils(resultat, changements):
    """Probabilité d'être tué pour un profil de référence, puis en changeant un seul facteur.

    Le profil de référence prend la modalité de référence de chaque variable
    (conducteur de voiture, 25-34 ans, homme, 40-50 km/h, en agglomération...).
    changements : liste de (variable, modalité).
    """
    base = {v: r for v, r in REFERENCES.items()}
    lignes = [("Profil de référence", "", base)]
    for variable, modalite in changements:
        profil = dict(base, **{variable: modalite})
        lignes.append((variable.replace("_", " "), modalite, profil))
    profils = pd.DataFrame([l[2] for l in lignes])
    p = resultat.predict(profils)
    return pd.DataFrame({
        "facteur modifié": [l[0] for l in lignes],
        "nouvelle valeur": [l[1] for l in lignes],
        "pct_tue_predit": (100 * np.asarray(p)).round(2),
    })


def indice_departements(d, resultat):
    """Tués observés et tués attendus par département, sur toute la période.

    Tués attendus : somme, sur les usagers du département, des probabilités
    d'être tué prédites par le modèle (effets moyens de la France entière).
    Indice = observés / attendus. L'intervalle de confiance à 95 % traite le
    nombre de tués observés comme une loi de Poisson (méthode exacte), les
    tués attendus étant considérés comme connus.
    """
    from scipy.stats import chi2

    t = (d.assign(p_tue=resultat.predict(d))
           .groupby("departement")
           .agg(usagers=("est_tue", "size"), tues=("est_tue", "sum"), tues_attendus=("p_tue", "sum"))
           .reset_index()
           .rename(columns={"departement": "code_departement"}))
    o = t["tues"]
    bas = np.where(o > 0, chi2.ppf(0.025, 2 * o) / 2, 0.0)
    haut = chi2.ppf(0.975, 2 * (o + 1)) / 2
    t["indice"] = o / t["tues_attendus"]
    t["indice_ic_bas"] = bas / t["tues_attendus"]
    t["indice_ic_haut"] = haut / t["tues_attendus"]
    t["ecart_tues"] = o - t["tues_attendus"]
    t["signal"] = np.select(
        [t["indice_ic_bas"] > 1, t["indice_ic_haut"] < 1],
        ["Plus de tués qu'attendu", "Moins de tués qu'attendu"],
        default="Pas d'écart net",
    )
    return t


def auc(y, p):
    """Aire sous la courbe ROC (probabilité qu'un tué ait un score plus élevé qu'un non-tué)."""
    y = np.asarray(y)
    rangs = pd.Series(np.asarray(p)).rank().values
    n1 = y.sum()
    n0 = len(y) - n1
    return (rangs[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def calibration(y, p, groupes=10):
    """Compare la part de tués prédite et observée, par dixième de probabilité prédite."""
    t = pd.DataFrame({"y": np.asarray(y), "p": np.asarray(p)})
    t["groupe"] = pd.qcut(t["p"], groupes, labels=False, duplicates="drop") + 1
    return (t.groupby("groupe")
              .agg(usagers=("y", "size"), pct_predit=("p", "mean"), pct_observe=("y", "mean"))
              .assign(pct_predit=lambda x: (100 * x["pct_predit"]).round(2),
                      pct_observe=lambda x: (100 * x["pct_observe"]).round(2)))


# ---------------------------------------------------------------- graphiques

def _style(ax):
    for cote in ["top", "right", "left"]:
        ax.spines[cote].set_visible(False)
    ax.spines["bottom"].set_color(GRILLE)
    ax.tick_params(colors=TEXTE_SECONDAIRE, length=0)
    ax.xaxis.grid(True, color=GRILLE, linewidth=0.8)
    ax.set_axisbelow(True)


def graphique_taux(t, titre, source="Source : ONISR, fichiers BAAC 2021-2025"):
    """Barres horizontales de la part de tués par modalité."""
    t = t.sort_values("pct_tues")
    fig, ax = plt.subplots(figsize=(7, 0.42 * len(t) + 1.2))
    ax.barh(t.index, t["pct_tues"], color=BLEU, height=0.6)
    for i, v in enumerate(t["pct_tues"]):
        ax.text(v + t["pct_tues"].max() * 0.01, i, f"{v:.1f} %".replace(".", ","),
                va="center", color=TEXTE, fontsize=9)
    _style(ax)
    ax.set_xlabel("Part des usagers impliqués qui sont tués (%)", color=TEXTE_SECONDAIRE)
    ax.set_title(titre, loc="left", color=TEXTE, fontsize=12)
    fig.text(0.01, 0.005, source, color=TEXTE_SECONDAIRE, fontsize=8)
    fig.tight_layout()
    return fig


NOMS_VARIABLES = {
    "mode_deplacement": "Mode de déplacement (réf. : voiture)",
    "tranche_age": "Âge (réf. : 25-34 ans)",
    "sexe": "Sexe (réf. : homme)",
    "tranche_vitesse": "Vitesse maximale autorisée (réf. : 40-50 km/h)",
    "agglomeration": "Localisation (réf. : en agglomération)",
    "categorie_route": "Type de route (réf. : voie communale)",
    "luminosite": "Luminosité (réf. : plein jour)",
    "meteo": "Météo (réf. : normale)",
    "type_collision": "Type de collision (réf. : deux véhicules, par le côté)",
    "obstacle_fixe": "Obstacle fixe heurté (réf. : aucun)",
    "week_end": "Jour (réf. : semaine)",
}


def graphique_odds_ratios(t, titre):
    """Odds ratios et intervalles de confiance à 95 %, regroupés par variable, échelle log."""
    positions, etiquettes, titres = [], [], []
    y = 0
    for variable, groupe in t.groupby("variable", sort=False):
        titres.append((y, NOMS_VARIABLES.get(variable, variable)))
        y += 1
        for _, ligne in groupe.sort_values("odds_ratio").iterrows():
            positions.append(y)
            etiquettes.append(ligne["modalite"])
            y += 1
        y += 0.6
    lignes = pd.concat([g.sort_values("odds_ratio") for _, g in t.groupby("variable", sort=False)])

    fig, ax = plt.subplots(figsize=(8, 0.27 * y + 1.2))
    ax.axvline(1, color=TEXTE_SECONDAIRE, linewidth=1)
    ax.hlines(positions, lignes["ic_bas"], lignes["ic_haut"], color=BLEU, linewidth=2)
    ax.plot(lignes["odds_ratio"], positions, "o", color=BLEU, markersize=5)
    ax.set_yticks(positions)
    ax.set_yticklabels(etiquettes, fontsize=8, color=TEXTE)
    for y_titre, texte in titres:
        ax.text(-0.01, y_titre, texte, transform=ax.get_yaxis_transform(), ha="right",
                va="center", fontsize=8.5, fontweight="bold", color=TEXTE)
    ax.set_ylim(y, -1)
    ax.set_xscale("log")
    graduations = [0.25, 0.5, 1, 2, 4, 8]
    ax.set_xticks(graduations)
    ax.xaxis.set_minor_locator(plt.NullLocator())
    ax.set_xticklabels([f"{g:g}".replace(".", ",") for g in graduations])
    ax.set_xlim(0.12, 9)
    _style(ax)
    ax.set_xlabel("Odds ratio (1 = pas de différence avec la référence ; échelle logarithmique)",
                  color=TEXTE_SECONDAIRE)
    ax.set_title(titre, loc="left", color=TEXTE, fontsize=12)
    fig.tight_layout()
    return fig
