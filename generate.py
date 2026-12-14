from pathlib import Path
from datetime import datetime, date, time, timedelta, timezone
from zoneinfo import ZoneInfo
from random import Random
import json

import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT/"data"
LAST = date(2026, 10, 25)
TZ = ZoneInfo("Europe/Paris")
CAMPAIGNS = {"C01":"Recherche", "C02":"Social", "C03":"Display",
             "C04":"Vidéo", "C05":"Recherche"}


def utc(t):
    return t.astimezone(timezone.utc).isoformat()


def generate():
    rng = Random(42)
    DATA.mkdir(exist_ok=True)
    spend, manifest, events, late = [], [], [], []
    for offset in range(14):
        day = LAST - timedelta(days=13-offset)
        count = 100 if day==LAST else rng.randint(310,510)
        manifest.append(("events",day,count))
        manifest.append(("spend",day,10))
        for camp in CAMPAIGNS:
            for n in range(2):
                cost = 0 if offset == 3 and camp == "C04" else rng.randrange(800,2700)/100
                spend.append((f"{day}-{camp}-{n}", day, camp, cost))
        for n in range(1,count+1):
            campaign = list(CAMPAIGNS)[(n-1)%5]
            channel = CAMPAIGNS[campaign]
            event_id = f"{day}-{n:03}"
            timestamp = datetime.combine(day, time(), tzinfo=TZ)+timedelta(
                seconds=int((n-1)*86400/count))
            arrival = timestamp.astimezone(timezone.utc)+timedelta(minutes=rng.randint(1,32))
            kind = rng.choices(["impression","click","purchase"],[79,16,5])[0]
            order_id = "O-"+event_id
            if offset==8 and n in (71,72):
                kind, order_id, campaign, channel = "purchase","O-REPRISE","C01",CAMPAIGNS["C01"]
            if offset==13 and n>90:
                arrival = datetime(2026,10,26,8,35,n-90,tzinfo=TZ)
                kind = "purchase" if n in (91,93,99) else "click" if n%2 else "impression"
                if n==97:
                    campaign = "X02"
            value = (42 if order_id == "O-REPRISE" else rng.randint(12,82)) if kind=="purchase" else 0
            row = {"event_id":event_id, "event_ts":utc(timestamp), "ingested_at":utc(arrival),
                   "campaign_id":campaign,"channel":channel, "event_type":kind,
                   "order_id":order_id if kind=="purchase" else None,"amount_eur":value}
            (late if day==LAST and n>90 else events).append(row)
    events.extend(events[-3:])
    for name, rows in (("events",events), ("retard",late)):
        (DATA/f"{name}.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf-8")
    for name, rows, fields in [
        ("campaigns",CAMPAIGNS.items(),"campaign_id channel"),
        ("manifest",manifest,"source date expected_rows"),
        ("spend",spend,"spend_id business_date campaign_id spend_eur"),
        ("corrections",[(f"{LAST}-097","X02","C02","Validation du référentiel fictif")],
         "event_id initial replacement motif")]:
        pd.DataFrame(list(rows),columns=fields.split()).to_csv(DATA/f"{name}.csv",index=False)

if __name__=="__main__":
    generate()
