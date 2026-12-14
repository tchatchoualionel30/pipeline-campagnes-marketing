import json
from hashlib import sha256
from pathlib import Path

import duckdb
import pandas as pd
from generate import DATA, ROOT, LAST

STEPS = ("initial", "retard", "corrige", "rejeu")
TIMES = ("08:00", "08:36", "08:42", "08:48")
OUT = ROOT/"exports"


def digest(df):
    return sha256(df.to_csv(index=False,lineterminator="\n").encode()).hexdigest()


def audit_files():
    items = []
    for path in sorted(DATA.iterdir()):
        if path.suffix not in (".csv",".jsonl"):
            continue
        b = path.read_bytes()
        items.append({"source":path.name, "lignes":len(b.splitlines())-int(path.suffix==".csv"),
                      "sha256":sha256(b).hexdigest()})
    return pd.DataFrame(items)


def process(db, step, day=LAST):
    if step not in STEPS:
        raise ValueError(step)
    for name in ("spend","manifest","campaigns","corrections"):
        db.read_csv(str(DATA/f"{name}.csv")).create_view(name,replace=True)
    db.execute("create or replace temp view fixes as select * from corrections"+
               (" where false" if step in STEPS[:2] else ""))
    def load(name):
        return [json.loads(x) for x in (DATA/f"{name}.jsonl").read_text(encoding="utf-8").splitlines()]
    rows = load("events")
    if step != "initial":
        rows += load("retard")
    if step == "rejeu":
        rows += load("retard")
    db.register("raw_events",pd.DataFrame(rows))
    db.execute((ROOT/"pipeline.sql").read_text(encoding="utf-8"))
    if db.sql("select count(*) from quarantine where business_date is null").fetchall()[0][0]:
        raise ValueError("Événement non datable. La publication entière est suspendue.")
    if not db.sql(f"select * from lots where business_date=date '{day.isoformat()}'").fetchall():
        raise ValueError("Date hors manifeste")
    db.execute("begin")
    if step=="initial":
        db.execute("create or replace table mart as select * from candidate where etat='Validé'")
    else:
        db.execute("delete from mart where business_date=?", [day])
        db.execute("insert into mart select * from candidate where etat='Validé' and business_date=?", [day])
    db.execute("commit")
    db.unregister("raw_events")
    out = {name:db.sql(f"select * from {name} order by 1,2").df()
           for name in ("lots","quarantine","candidate","mart")}
    out["lots"]["consolidation"] = TIMES[STEPS.index(step)]
    return out


def scenario(day=LAST):
    history, snapshots = [], {}
    with duckdb.connect() as db:
        for i, stage in enumerate(STEPS):
            result = process(db,stage,day)
            snapshots[stage] = result
            lot = result["lots"].loc[lambda d:d.business_date.dt.date==day].iloc[0]
            preview = result["candidate"].loc[lambda d:d.business_date.dt.date==day]
            history.append({"heure":TIMES[i],"étape":stage,"état":lot.etat,"brut":lot.brut,
                "distincts":lot.recus,"rejets":lot.erreurs,"achats admissibles":preview.achats.sum(),
                "sha256":digest(result["mart"])})
    return snapshots,pd.DataFrame(history)


def export(snapshots, history):
    OUT.mkdir(exist_ok=True)
    for stage, snap in snapshots.items():
        dest = OUT/stage
        dest.mkdir(exist_ok=True)
        for key, df in snap.items():
            df.to_csv(dest/f"{key}.csv",index=False)
    history.to_csv(OUT/"journal.csv",index=False)
    audit_files().to_csv(OUT/"audit.csv",index=False)
