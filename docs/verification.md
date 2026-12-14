# Contrôles de la démonstration

Vérification locale du jeu de démonstration sous Python 3.13. La commande `python run.py` reproduit le calcul et les contrôles. Le scénario Streamlit a également été exécuté avec `python test_ui.py`.

```text
$ python run.py
test_arrivees (__main__.TestBatches.test_arrivees) ... ok
test_couts_et_grain (__main__.TestBatches.test_couts_et_grain) ... ok
test_inconnu_pas_de_diffusion (__main__.TestBatches.test_inconnu_pas_de_diffusion) ... ok
test_reprise_ciblee (__main__.TestBatches.test_reprise_ciblee) ... ok
test_uniques_et_heure_locale (__main__.TestBatches.test_uniques_et_heure_locale) ... ok
Ran 5 tests in 3.368s
OK
$ python test_ui.py
```

[Retour à la présentation](../README.md)
