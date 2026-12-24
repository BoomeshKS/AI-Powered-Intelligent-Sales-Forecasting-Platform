"""Local rules/template performance sample, isolated from the user's records and providers."""
import os
from pathlib import Path
import tempfile
from time import perf_counter
from statistics import mean


def main():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(DATABASE_URL="sqlite:///"+(Path(folder)/"bench.db").as_posix(),MODEL_DIR=str(Path(folder)/"models"),LLM_PROVIDER="none")
        for key in ("GEMINI_API_KEY","OPENAI_API_KEY","SMTP_HOST"):
            os.environ[key]=""
        from fastapi.testclient import TestClient
        from backend.main import app,SEED
        from backend.database import engine
        times_a,times_o=[],[]
        with TestClient(app,headers={"X-SalesGenie-Request":"1"}) as c:
            identity=dict(email="bench@example.test",password="temporary-benchmark-password")
            c.post("/api/auth/register",json=dict(identity,name="Benchmark")).raise_for_status()
            login=c.post("/api/auth/login",json=identity)
            c.headers["Authorization"]="Bearer "+login.json()["access_token"]
            model=c.get("/api/scoring/model").json()
            print("Synthetic holdout accuracy",model["metrics"]["accuracy"],"Brier",model["metrics"]["brier_score"])
            for i in range(20):
                row=dict(SEED[i%len(SEED)],company_name=f"Fixture {i+1}")
                lead=c.post("/api/leads",json=row);lead.raise_for_status()
                path="/api/leads/"+str(lead.json()["lead_id"])
                started=perf_counter()
                result=c.post(path+"/analyze");result.raise_for_status()
                times_a.append(perf_counter()-started)
                started=perf_counter()
                result=c.post(path+"/outreach/generate");result.raise_for_status()
                times_o.append(perf_counter()-started)
            print(f"{len(times_a)}/20 analyzed. Mean analysis {mean(times_a):.4f}s. Mean outreach {mean(times_o):.4f}s.")
        engine.dispose()

if __name__=="__main__":
    main()
