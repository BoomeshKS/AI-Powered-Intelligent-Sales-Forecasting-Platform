"""Weekly point forecasts with expanding-window, horizon-matched evaluation."""
from collections import defaultdict
from datetime import timedelta
from hashlib import sha256
import json
from math import sqrt
from statistics import mean

VERSION = "weekly-level-v1"


def forecast(records, horizon, metric="revenue"):
    dated = sorted(records, key=lambda row: (row[0],str(row[1])))
    if not dated or (dated[-1][0] - dated[0][0]).days < 89:
        return {"status":"insufficient", "reason":"At least 90 calendar days of recorded history are required."}
    first, last = dated[0][0], dated[-1][0]
    start = first + timedelta(days=(-first.weekday()) % 7)
    stop = last - timedelta(days=(last.weekday()+1) % 7)
    totals = defaultdict(float)
    active = set()
    for day, value in dated:
        if start <= day <= stop:
            monday = day - timedelta(days=day.weekday())
            if value is None:
                return {"status":"insufficient","reason":"Historical costs are incomplete for the selected period."}
            totals[monday] += float(value)
            active.add(monday)
    dates, values = [], []
    day = start
    while day <= stop:
        dates.append(day)
        values.append(totals[day])
        day += timedelta(days=7)
    if len(active)<8 or len(values)<horizon+7:
        return {"status":"insufficient","reason":"Need eight active weeks and enough complete weeks for three validation origins at this horizon."}
    candidates = {"Last observed week":1, "Four-week mean":4}
    metrics = {}
    for name, window in candidates.items():
        residuals = []
        for split in range(max(4,len(values)-horizon-11), len(values)-horizon+1):
            level = mean(values[split-window:split])
            residuals.extend(actual-level for actual in values[split:split+horizon])
        metrics[name] = {"mae":round(mean(map(abs,residuals)),4), "rmse":round(sqrt(mean(x*x for x in residuals)),4),
                         "observations":len(residuals)}
    selected = min(metrics, key=lambda name:metrics[name]["mae"])
    level = round(mean(values[-candidates[selected]:]),2)
    dataset = sha256(json.dumps(dated, default=str).encode()).hexdigest()
    return {"status":"ready","metric":metric,"cutoff":stop.isoformat(),"dataset":dataset,"model":selected,"version":VERSION,
            "horizon":horizon,"level":level,"metrics":metrics,
            "history":[{"week":d.isoformat(),"value":round(v,2)} for d,v in zip(dates,values)],
            "points":[{"week":(dates[-1]+timedelta(weeks=i)).isoformat(),"value":level} for i in range(1,horizon+1)],
            "interval":None}
