# Contrôles de qualité à l'ingestion : année 2025

Généré le 2026-12-09 18:18 UTC.

| Table | Contrôle | Statut | Détail |
|---|---|---|---|
| caracteristiques | colonnes clés présentes | OK | 15 colonnes |
| caracteristiques | fichier non vide | OK | 55093 lignes |
| caracteristiques | lignes entièrement en double | OK | 0 lignes |
| lieux | colonnes clés présentes | OK | 18 colonnes |
| lieux | fichier non vide | OK | 71116 lignes |
| lieux | lignes entièrement en double | OK | 0 lignes |
| vehicules | colonnes clés présentes | OK | 11 colonnes |
| vehicules | fichier non vide | OK | 93865 lignes |
| vehicules | lignes entièrement en double | OK | 0 lignes |
| usagers | colonnes clés présentes | OK | 16 colonnes |
| usagers | fichier non vide | OK | 126376 lignes |
| usagers | lignes entièrement en double | OK | 0 lignes |
| caracteristiques | un accident = une ligne (num_acc unique) | OK | 0 identifiants en double |
| lieux | chaque ligne renvoie à un accident connu | OK | 0 num_acc inconnus |
| vehicules | chaque ligne renvoie à un accident connu | OK | 0 num_acc inconnus |
| usagers | chaque ligne renvoie à un accident connu | OK | 0 num_acc inconnus |
| caracteristiques | année cohérente avec le fichier | OK | valeurs trouvées : ['2025'] |
| lieux | accidents avec plusieurs lieux (à dédoublonner dans dbt) | ATTENTION | 15831 accidents concernés |
| usagers | chaque usager renvoie à un véhicule connu | OK | 0 id_vehicule inconnus |
| usagers | gravité dans les valeurs autorisées | OK | 1, 2, 3, 4 ou -1 |
| usagers | nombre de personnes tuées | OK | 3515 tués |
