# Contrôle de diffusion d’un bilan média

Décider avant 9 h si le bilan de la veille peut être diffusé est une question de fiabilité autant que de performance. Ce démonstrateur local suit **14 journées, cinq campagnes et quatre états du même incident**. Le calcul associe chaque commande à sa campagne simulée, sans donnée publicitaire ni identité réelle.

<!-- guide-start -->
[Guide de démonstration de deux pages](docs/guide.pdf) · [Vue détaillée en HD](docs/detail.png) · [Résultats des 5 tests](docs/verification.md)

[![Collecte des campagnes marketing](docs/synthese.png)](docs/synthese.png)
<!-- guide-end -->

### Lancement local

Depuis la racine du dépôt, avec Python 3.13 (64 bits) et un environnement virtuel activé :

```sh
python -m pip install -r requirements.txt
python run.py
python -m streamlit run app.py
```

Ouvrir http://127.0.0.1:8501 dans le navigateur. Les entrées exemples sont fournies et la commande `run.py` les régénère avant les tests. Conserver toute autre donnée dans un répertoire séparé. Pour vérifier le rendu Streamlit sans démarrer le serveur, exécuter `python test_ui.py`.

[Lire le dictionnaire, les hypothèses et les limites](docs/methode.md).

### Le scénario d’astreinte en 90 secondes

Choisir les heures successives en tête du tableau. La période de référence est le 25 octobre 2026 à Paris.

| Arrêté simulé le 26 octobre | Lignes brutes J−1 | Événements distincts | Achats admissibles | Décision |
|---|---:|---:|---:|---|
| 08 h 00 | 93 | 90 / 100 | 5 | Incomplet, attendre les dix manquants |
| 08 h 36 | 103 | 100 / 100 | 8 | Bloqué, une clé campagne est inconnue |
| 08 h 42 | 103 | 100 / 100 | 8 | Clé X02 corrigée en C02, bilan validé |
| 08 h 48 | 113 | 100 / 100 | 8 | Rejeu du complément sans changement du mart |

Ouvrir **Performance validée** pour voir que la journée n'apparaît qu'après correction. **Reprise** affiche le rejet, le journal et l'empreinte comparable avant et après rejeu. Les trois achats supplémentaires proviennent du complément de collecte.

### Architecture et exécution ciblée

`generate.py` produit le jeu synthétique (graine 42). Chaque passage de `pipeline.py` lit les sources sans les modifier. [Le SQL](pipeline.sql) normalise les heures, isole les rejets et construit deux faits distincts. Trois agrégats journaliers précèdent la jointure aux campagnes. Une transaction ne remplace que la journée désignée dans le mart validé. Pour reproduire la reprise de J−1 :

```sh
python run.py --jour 2026-10-25
```

Le scénario repart du lot initial. Une autre date du manifeste cible le recalcul d'une journée déjà complète. La base DuckDB est temporaire. Chaque passage conserve ses exports dans `exports/` avec le [journal](exports/journal.csv), l'[audit de fichiers](exports/audit.csv), les contrôles, le candidat provisoire, la quarantaine et le mart validé.

Cinq tests automatisés contrôlent les cardinalités, les deux niveaux d'unicité, le passage de minuit à Paris, la quarantaine malgré 100 % de collecte, la préservation des coûts et la stabilité de l'historique et de l'empreinte SHA-256. Ces données illustrent un incident de traitement. Elles ne mesurent aucun effet marketing réel.
