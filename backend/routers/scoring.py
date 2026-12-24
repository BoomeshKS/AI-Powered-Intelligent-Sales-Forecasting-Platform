
"""Lead scoring and qualification engine for SalesGenie AI.

Hybrid approach:
1. Rule-based scoring provides explainable lead factors.
2. Logistic Regression predicts conversion probability.
3. Both scores are combined to generate the final lead score.

Synthetic training data is used initially. Real CRM outcomes
should be used when enough Closed Won and Closed Lost records exist.
"""

import math
import os
import re
import threading

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from backend.services.conversion_evaluation import fit_chronologically
import joblib
import numpy as np

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score
)
from sklearn.model_selection import (
    StratifiedKFold,
    cross_val_score,
    train_test_split
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from backend import intelligence
from backend import models


# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

TARGET_ACCURACY = 0.85

MIN_CRM_SAMPLES = 50

MIN_CRM_PER_CLASS = 10

RULE_WEIGHT = 0.5


FEATURE_NAMES = [
    "funding_level",
    "log_employees",
    "seniority",
    "tech_overlap",
    "log_revenue_musd",
    "opens",
    "clicks",
    "replies",
    "touches"
]


FEATURE_LABELS = {
    "funding_level": "Funding stage",
    "log_employees": "Company size",
    "seniority": "Contact seniority",
    "tech_overlap": "Tech alignment",
    "log_revenue_musd": "Revenue",
    "opens": "Email opens",
    "clicks": "Link clicks",
    "replies": "Replies",
    "touches": "Outreach touches"
}


FUNDING_LEVEL = {
    "bootstrapped": 1,
    "seed": 2,
    "series a": 3,
    "series b": 4,
    "series c": 5,
    "series d": 6,
    "public": 5
}


_lock = threading.Lock()

_bundles = {}


# ---------------------------------------------------------
# FEATURE EXTRACTION
# ---------------------------------------------------------

def revenue_musd(text: Optional[str]) -> float:
    """Convert revenue text into millions of USD."""

    values = []

    for num, unit in re.findall(
        r"(\d+(?:\.\d+)?)\s*([kmb])?",
        (text or "").lower().replace(",", "")
    ):

        value = float(num)

        if unit == "k":
            value /= 1000

        elif unit == "b":
            value *= 1000

        elif not unit and value >= 10000:
            value /= 1_000_000

        values.append(value)

    return sum(values) / len(values) if values else 0.0


def employees(text: Optional[str]) -> float:
    """Extract employee count from company size."""

    nums = intelligence._numbers(text)

    return sum(nums) / len(nums) if nums else 0.0


def funding_level(stage: Optional[str]) -> int:
    """Convert funding stage into a numerical value."""

    stage = (stage or "").lower()

    for key, level in FUNDING_LEVEL.items():

        if key in stage:
            return level

    return 0


def engagement_counts(lead) -> Dict[str, int]:
    """Count engagement events for a lead."""

    counts = {
        "sent": 0,
        "opened": 0,
        "clicked": 0,
        "replied": 0,
        "bounced": 0
    }

    for event in lead.events:

        if event.event_type in counts:
            counts[event.event_type] += 1

    return counts


def extract_features(lead, eng: Optional[dict] = None) -> List[float]:
    """Extract numerical ML features from a lead."""

    if eng is None:
        eng = engagement_counts(lead)

    stack = {
        tech.strip().lower()
        for tech in (lead.tech_stack or [])
    }

    return [
        float(funding_level(lead.funding_stage)),

        math.log1p(employees(lead.company_size)),

        float(
            intelligence.seniority_level(
                lead.contact_title
            )
        ),

        float(
            min(
                len(stack & intelligence.MODERN_TECH),
                8
            )
        ),

        math.log1p(
            revenue_musd(lead.annual_revenue)
        ),

        float(min(eng.get("opened", 0), 6)),

        float(min(eng.get("clicked", 0), 4)),

        float(min(eng.get("replied", 0), 2)),

        float(min(eng.get("sent", 0), 6))
    ]


# ---------------------------------------------------------
# SYNTHETIC TRAINING DATA
# ---------------------------------------------------------

def synthetic_dataset(
    n: int = 3000,
    seed: int = 42
) -> Tuple[np.ndarray, np.ndarray]:

    """Generate synthetic data for initial model training.

    This validates the training pipeline but does not establish
    real-world conversion accuracy.
    """

    rng = np.random.default_rng(seed)

    funding = rng.choice(
        7,
        size=n,
        p=[.12, .08, .20, .20, .18, .12, .10]
    )

    log_size = np.log1p(
        np.clip(
            np.exp(rng.normal(4.8, 1.4, n)),
            5,
            20000
        )
    )

    seniority = rng.choice(
        4,
        size=n,
        p=[.30, .30, .25, .15]
    )

    tech = np.clip(
        rng.poisson(3, n),
        0,
        8
    )

    log_rev = np.log1p(
        np.exp(rng.normal(2.8, 1.5, n))
    )

    touches = np.clip(
        rng.poisson(1.2, n),
        0,
        6
    )

    opens = np.minimum(
        rng.poisson(touches * 0.8),
        6
    )

    clicks = np.minimum(
        rng.binomial(opens, 0.35),
        4
    )

    replies = np.minimum(
        rng.binomial(opens, 0.15),
        2
    )

    X = np.column_stack([
        funding,
        log_size,
        seniority,
        tech,
        log_rev,
        opens,
        clicks,
        replies,
        touches
    ]).astype(float)

    z = (
        0.30 * funding
        + 0.28 * log_size
        + 0.55 * seniority
        + 0.15 * tech
        + 0.10 * log_rev
        + 0.18 * opens
        + 0.45 * clicks
        + 1.10 * replies
        + 0.12 * touches
    )

    noisy = z + rng.normal(
        0,
        0.5 * z.std(),
        n
    )

    y = (
        noisy > np.quantile(z, 0.60)
    ).astype(int)

    return X, y


# ---------------------------------------------------------
# REAL CRM TRAINING DATA
# ---------------------------------------------------------

def crm_dataset(db) -> Tuple[np.ndarray, np.ndarray]:

    """Load closed lead outcomes from the database."""

    from datetime import date, datetime, timezone, timedelta
    cutoff = datetime.now(timezone.utc).date() - timedelta(days=90)
    leads = [lead for lead in db.query(models.Lead).all()
             if lead.entry_features and lead.created_at.date() <= cutoff]
    X = np.asarray([lead.entry_features for lead in leads], dtype=float).reshape(-1,len(FEATURE_NAMES))
    y = np.asarray([int(lead.first_won_on is not None
                        and lead.first_won_on <= lead.created_at.date()+timedelta(days=90)) for lead in leads])
    return X, y, [lead.created_at.date() for lead in leads]


# ---------------------------------------------------------
# MODEL PIPELINE
# ---------------------------------------------------------

def _pipeline():

    """Create the machine learning pipeline."""

    return make_pipeline(
        StandardScaler(),
        LogisticRegression(
            max_iter=1000,
            C=1.0
        )
    )


# ---------------------------------------------------------
# MODEL EVALUATION
# ---------------------------------------------------------

def evaluate(
    X: np.ndarray,
    y: np.ndarray,
    seed: int = 42
) -> dict:

    """Evaluate model using cross-validation and holdout data."""

    n = len(y)

    k = int(
        min(5, np.bincount(y).min())
    )

    cv = cross_val_score(
        _pipeline(),
        X,
        y,
        cv=StratifiedKFold(
            k,
            shuffle=True,
            random_state=seed
        ),
        scoring="accuracy"
    )

    out = {
        "samples": int(n),

        "positive_rate": round(
            float(y.mean()),
            3
        ),

        "cv_accuracy": round(
            float(cv.mean()),
            4
        ),

        "cv_std": round(
            float(cv.std()),
            4
        )
    }

    if n >= 100:

        Xtr, Xte, ytr, yte = train_test_split(
            X,
            y,
            test_size=0.25,
            stratify=y,
            random_state=seed
        )

        model = _pipeline().fit(
            Xtr,
            ytr
        )

        pred = model.predict(Xte)

        prob = model.predict_proba(Xte)[:, 1]

        tn, fp, fn, tp = confusion_matrix(
            yte,
            pred,
            labels=[0, 1]
        ).ravel()

        out.update(
            evaluation="holdout",
            brier_score=round(float(np.mean((prob-yte)**2)),4),

            accuracy=round(
                float(accuracy_score(yte, pred)),
                4
            ),

            precision=round(
                float(
                    precision_score(
                        yte,
                        pred,
                        zero_division=0
                    )
                ),
                4
            ),

            recall=round(
                float(
                    recall_score(
                        yte,
                        pred,
                        zero_division=0
                    )
                ),
                4
            ),

            f1=round(
                float(
                    f1_score(
                        yte,
                        pred,
                        zero_division=0
                    )
                ),
                4
            ),

            roc_auc=round(
                float(
                    roc_auc_score(
                        yte,
                        prob
                    )
                ),
                4
            ),

            confusion_matrix=[
                [int(tn), int(fp)],
                [int(fn), int(tp)]
            ]
        )

    else:

        out.update(
            evaluation="cross_validation",
            accuracy=out["cv_accuracy"]
        )

    out["target_accuracy"] = TARGET_ACCURACY

    out["meets_target"] = bool(
        out["accuracy"] >= TARGET_ACCURACY
    )

    return out


# ---------------------------------------------------------
# MODEL STORAGE
# ---------------------------------------------------------

def _model_path(db=None) -> Path:

    """Return the model storage path."""

    return (
        Path(
            os.getenv(
                "MODEL_DIR",
                "./.local/models"
            )
        )
        / (db.info["user"].workspace if db is not None and db.info.get("user") else "offline")
        / "lead_model.joblib"
    )


# ---------------------------------------------------------
# MODEL TRAINING
# ---------------------------------------------------------

def train(
    db=None,
    source: str = "auto",
    seed: int = 42
) -> dict:

    """Train the lead scoring model.

    source:
        auto      -> CRM data if sufficient, otherwise synthetic
        crm       -> CRM data only
        synthetic -> synthetic bootstrap data
    """

    path = _model_path(db)

    if source not in (
        "auto",
        "crm",
        "synthetic"
    ):

        raise ValueError(
            "source must be one of: auto, crm, synthetic"
        )

    X = y = None

    used = "synthetic"

    crm_counts = None

    if source in ("auto", "crm") and db is not None:

        Xc, yc, intake_dates = crm_dataset(db)

        won = int(yc.sum())

        crm_counts = {
            "closed_leads": int(len(yc)),
            "won": won,
            "lost": int(len(yc) - won)
        }

        if (
            len(yc) >= MIN_CRM_SAMPLES
            and min(
                won,
                len(yc) - won
            ) >= MIN_CRM_PER_CLASS
        ):

            X, y, used = Xc, yc, "crm"

        elif source == "crm":

            raise ValueError(
                f"Need at least {MIN_CRM_SAMPLES} mature intake snapshots "
                f"with {MIN_CRM_PER_CLASS}+ in each class "
                f"(win within 90 days / other outcome); "
                f"found {crm_counts}."
            )

    if X is None:

        X, y = synthetic_dataset(
            seed=seed
        )

    calibrator = None
    pipe = _pipeline()
    if used=="crm":
        try:
            calibrator,metrics=fit_chronologically(pipe,X,y,intake_dates)
        except ValueError:
            if source=="crm":
                raise
            used="synthetic"
            X,y=synthetic_dataset(seed=seed)
    if used=="synthetic":
        metrics=evaluate(X,y,seed)
        pipe.fit(X,y)

    trained_at = datetime.utcnow()

    bundle = {
        "pipeline": pipe,
        "calibrator":calibrator,
        "metrics": metrics,
        "source": used,
        "trained_at": trained_at.isoformat(),
        "version": f"{used}-{trained_at:%Y%m%d%H%M%S}",
        "feature_names": FEATURE_NAMES,
        "crm_counts": crm_counts
    }

    path = _model_path(db)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    from uuid import uuid4
    temporary = path.with_suffix("."+uuid4().hex)
    joblib.dump(bundle, temporary)
    os.replace(temporary, path)

    with _lock:
        _bundles[path] = bundle

    return model_info(db)


# ---------------------------------------------------------
# LOAD TRAINED MODEL
# ---------------------------------------------------------

def get_bundle(db=None) -> dict:

    """Load saved model or train a new model."""

    path = _model_path(db)

    with _lock:

        if path in _bundles:
            return _bundles[path]

    if path.exists():

        try:

            loaded = joblib.load(path)

            if loaded.get("feature_names") == FEATURE_NAMES:

                with _lock:
                    _bundles[path] = loaded

                return loaded

        except Exception:
            pass

    train(
        db,
        source="synthetic"
    )

    return _bundles[path]


# ---------------------------------------------------------
# MODEL INFORMATION
# ---------------------------------------------------------

def model_info(db=None) -> dict:

    """Return model details and feature importance."""

    b = get_bundle(db)

    clf = b["pipeline"].named_steps[
        "logisticregression"
    ]

    weights = sorted(
        (
            {
                "feature": f,
                "label": FEATURE_LABELS[f],
                "weight": round(float(w), 3)
            }

            for f, w in zip(
                FEATURE_NAMES,
                clf.coef_[0]
            )
        ),
        key=lambda d: -abs(d["weight"])
    )

    if b["source"] == "synthetic":

        note = (
            "Trained on synthetic bootstrap data: "
            "validates the pipeline, not real-world accuracy. "
            "Retrain with POST /api/scoring/train once you have "
            "enough intake snapshots with a mature 90-day outcome."
        )

    else:

        note = (
            "Trained on your CRM's closed outcomes."
        )

    return {
        "version": b["version"],
        "trained_on": b["source"],
        "trained_at": b["trained_at"],
        "algorithm": "StandardScaler + LogisticRegression",
        "metrics": b["metrics"],
        "feature_weights": weights,
        "crm_counts": b.get("crm_counts"),
        "min_crm_samples": MIN_CRM_SAMPLES,
        "note": note
    }


# ---------------------------------------------------------
# MODEL EXPLANATION
# ---------------------------------------------------------

def _sigmoid(x: float) -> float:

    return 1 / (
        1 + math.exp(-x)
    )


def explain(
    features: List[float],
    top: int = 4, db=None
) -> List[dict]:

    """Explain the strongest model feature contributions."""

    pipe = get_bundle(db)["pipeline"]

    scaled = pipe.named_steps[
        "standardscaler"
    ].transform([features])[0]

    coefs = pipe.named_steps[
        "logisticregression"
    ].coef_[0]

    calibrator=get_bundle(db).get("calibrator")
    if calibrator is not None:
        coefs=coefs*float(calibrator.coef_[0,0])
    contribs = [
        (f, float(c * x))

        for f, c, x in zip(
            FEATURE_NAMES,
            coefs,
            scaled
        )
    ]

    contribs.sort(
        key=lambda t: -abs(t[1])
    )

    return [
        {
            "feature": f,
            "label": FEATURE_LABELS[f],
            "direction": "up" if c >= 0 else "down",
            "impact": round(c, 2)
        }

        for f, c in contribs[:top]

        if abs(c) >= 0.05
    ]


# ---------------------------------------------------------
# LEAD PRIORITY
# ---------------------------------------------------------

def priority_for(score: int) -> str:

    if score >= 75:
        return "Hot"

    elif score >= 50:
        return "Warm"

    return "Cold"


def qualification_for(priority: str) -> str:

    return {
        "Hot": "Sales Qualified",
        "Warm": "Marketing Qualified"
    }.get(
        priority,
        "Unqualified"
    )


 
# COMPLETE LEAD SCORING
# ---------------------------------------------------------

def score_lead_full(lead, db=None) -> dict:

    """Calculate final lead score and conversion probability."""

    eng = engagement_counts(lead)

    rule = intelligence.score_lead(lead)

    try:

        feats = extract_features(
            lead,
            eng
        )

        p = float(
            get_bundle(db)
            .get("pipeline")
            .predict_proba([feats])[0][1]
        )

        if get_bundle(db)["source"] == "crm":
            if not lead.entry_features:
                raise ValueError("No intake snapshot")
            feats = lead.entry_features
            bundle=get_bundle(db)
            if bundle.get("calibrator") is None:
                raise ValueError("No calibrated model available")
            logit=bundle["pipeline"].decision_function([feats]).reshape(-1,1)
            p=float(bundle["calibrator"].predict_proba(logit)[0][1])
        drivers = explain(feats, db=db)

        method = "hybrid-ml"

        version = get_bundle(db)["version"]

    except Exception:

        p = None

        drivers = None

        method = "rules"

        version = None

    if p is None:

        score = rule["lead_score"]

        conv = rule["conversion_probability"] / 100

    else:

        score = int(
            round(
                RULE_WEIGHT * rule["lead_score"]
                + (1 - RULE_WEIGHT) * 100 * p
            )
        )

        score = max(
            1,
            min(score, 99)
        )

        conv = round(p, 4)

    priority = priority_for(score)

    return {
        "lead_score": score,
        "conversion_probability": conv,
        "priority_level": priority,
        "factors": rule["factors"],
        "qualification_status": qualification_for(priority),
        "scoring_method": method,
        "ml_probability": None if p is None else round(p, 4),
        "model_version": version,
        "model_drivers": drivers
    }


 
# SAVE LEAD SCORE TO DATABASE
 
def rescore(db, lead) -> "models.LeadScore":

    """Calculate and store a fresh lead score."""

    db.refresh(lead)

    row = models.LeadScore(
        lead_id=lead.lead_id,
        **score_lead_full(lead, db)
    )

    db.add(row)

    db.commit()

    db.refresh(row)

    return row
