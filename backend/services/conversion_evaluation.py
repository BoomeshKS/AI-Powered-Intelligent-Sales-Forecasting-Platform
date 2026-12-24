"""Train on intake snapshots and measure 90-day wins on strictly later cohorts."""
from datetime import timedelta

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, brier_score_loss, roc_auc_score


def fit_chronologically(pipeline, features, labels, dates):
    order=np.argsort(dates,kind="stable")
    x,y,days=features[order],labels[order],np.asarray(dates)[order]
    cal_start,test_start=days[len(days)*55//100],days[len(days)*80//100]
    # Outcomes must have matured before training the next stage.
    train=days < cal_start-timedelta(days=90)
    calibration=(days>=cal_start)&(days<test_start-timedelta(days=90))
    test=days>=test_start
    for split in (train,calibration,test):
        if split.sum()<20 or len(np.unique(y[split]))<2:
            raise ValueError("Need three chronological cohorts with both outcomes, 20+ records each, and 90 days for labels to mature.")
    pipeline.fit(x[train],y[train])
    calibrator=LogisticRegression().fit(pipeline.decision_function(x[calibration]).reshape(-1,1),y[calibration])
    probabilities=calibrator.predict_proba(pipeline.decision_function(x[test]).reshape(-1,1))[:,1]
    actual=y[test]
    brier=float(brier_score_loss(actual,probabilities))
    reference=float(brier_score_loss(actual,np.full(len(actual),y[train].mean())))
    accuracy=float(accuracy_score(actual,probabilities>=.5))
    metrics={"evaluation":"chronological calibrated holdout","samples":len(y),"accuracy":accuracy,
             "positive_rate":float(actual.mean()),"roc_auc":float(roc_auc_score(actual,probabilities)),
             "brier_score":brier,"baseline_brier":reference,"mean_probability":float(probabilities.mean()),
             "training_count":int(train.sum()),"calibration_count":int(calibration.sum()),"test_count":int(test.sum()),
             "test_start":test_start.isoformat(),"target_accuracy":.85,"meets_target":accuracy>=.85}
    return calibrator,metrics
