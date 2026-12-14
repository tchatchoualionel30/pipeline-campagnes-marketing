from datetime import date
import unittest
import argparse

import duckdb
import pandas as pd

from generate import generate, DATA, LAST
from pipeline import audit_files, scenario, process, export, STEPS


class TestBatches(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshots, cls.history = scenario()
        cls.mart = cls.snapshots["rejeu"]["mart"]

    def test_arrivees(self):
        self.assertEqual(self.history["distincts"].tolist(), [90,100,100,100])
        self.assertEqual(self.history["brut"].tolist(), [93,103,103,113])
        self.assertEqual(self.history["achats admissibles"].tolist(), [5,8,8,8])
        self.assertEqual(self.history["état"].tolist(), ["Incomplet","Bloqué","Validé","Validé"])
        self.assertEqual(self.history.sha256[2],self.history.sha256[3])

    def test_inconnu_pas_de_diffusion(self):
        self.assertEqual(self.snapshots["retard"]["quarantine"].raw_campaign.tolist(),["X02"])
        for stage in STEPS[:2]:
            self.assertEqual(len(self.snapshots[stage]["mart"]),65)
            self.assertFalse((self.snapshots[stage]["mart"].business_date.dt.date==LAST).any())

    def test_uniques_et_heure_locale(self):
        with duckdb.connect() as db:
            for stage in STEPS:
                process(db,stage)
            for table, key in [("f_purchase","order_id"),("f_event","event_id")]:
                self.assertEqual(db.sql(f"select count(*)-count(distinct {key}) from {table}").fetchall()[0][0],0)
            self.assertEqual(db.sql("select count(*) from f_purchase where order_id='O-REPRISE'").fetchall()[0][0],1)
            first = db.sql("select business_date from f_event where event_id='2026-10-25-001'").fetchall()[0][0]
            self.assertEqual(first,LAST)

    def test_couts_et_grain(self):
        self.assertEqual(len(self.mart),70)
        self.assertFalse(self.mart.duplicated(["business_date","campaign_id"]).any())
        costs = pd.read_csv(DATA/"spend.csv",parse_dates=["business_date"])
        chk = costs.groupby(["business_date","campaign_id"],as_index=False).spend_eur.sum().merge(
            self.mart,on=["business_date","campaign_id"],validate="1:1")
        self.assertEqual(len(chk),70)
        self.assertTrue(((chk.spend_eur-chk.depenses).abs()<.0001).all())
        self.assertTrue(chk.loc[chk.depenses==0,"roas"].isna().all())

    def test_reprise_ciblee(self):
        prior = self.snapshots["initial"]["mart"]
        self.assertTrue(prior.equals(self.mart.iloc[:-5].reset_index(drop=True)))
        with self.assertRaises(ValueError):
            scenario(date(2026,1,1))


if __name__=="__main__":
    p = argparse.ArgumentParser(description="Recalculer le mart local d'une journée")
    p.add_argument("--jour",type=date.fromisoformat,default=LAST)
    args = p.parse_args()
    generate()
    old = audit_files()
    snapshots,journal = scenario(args.jour)
    if not old.equals(audit_files()):
        raise RuntimeError("Les fichiers bruts ont changé pendant le traitement")
    export(snapshots,journal)
    print(journal.to_string(index=False))
    unittest.main(argv=["run.py"],verbosity=2)
