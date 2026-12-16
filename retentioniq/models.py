"""Candidate models, validation metrics and trusted local scoring."""
from hashlib import sha256
from math import ceil
from pathlib import Path

import numpy as np
import pandas as pd
import skops.io as sio
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix,
                             precision_recall_curve, precision_recall_fscore_support, roc_auc_score)
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .ml_features import CATEGORIES, FEATURES, NUMERIC

SEED = 42


def candidates():
    models = {
        "dummy": DummyClassifier(strategy="prior"),
        "logistic": LogisticRegression(max_iter=500, random_state=SEED),
        "forest": RandomForestClassifier(n_estimators=80, min_samples_leaf=100,
                                         max_depth=10, n_jobs=2, random_state=SEED),
        "hist": HistGradientBoostingClassifier(max_iter=80, learning_rate=.05,
                max_leaf_nodes=9, min_samples_leaf=100, early_stopping=False, random_state=SEED),
    }
    try:
        from xgboost import XGBClassifier
    except (ImportError, OSError):
        return models
    models["xgb"] = XGBClassifier(n_estimators=80, learning_rate=.05, max_depth=3,
                                  n_jobs=2, random_state=SEED, tree_method="hist")
    return models


def pipeline(model):
    prep = ColumnTransformer([
        ("numbers", make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True),
                                  StandardScaler()), NUMERIC),
        ("categories", make_pipeline(SimpleImputer(strategy="most_frequent"),
                       OneHotEncoder(handle_unknown="ignore", sparse_output=False)), CATEGORIES)])
    return Pipeline([("prep",prep),("model",model)])


def threshold(y, prob):
    precision, recall, cuts = precision_recall_curve(y, prob)
    f1 = 2*precision*recall / np.maximum(precision+recall, 1e-12)
    return float(cuts[np.argmax(f1[:-1])])


def metrics(y, prob, cut):
    pred = prob>=cut
    precision, recall, f1, _ = precision_recall_fscore_support(
        y, pred, average="binary", zero_division=0)
    result = dict(n=len(y), positives=int(np.sum(y)), prevalence=float(np.mean(y)),
                  threshold=cut, ap=float(average_precision_score(y,prob)),
                  roc_auc=float(roc_auc_score(y,prob)), brier=float(brier_score_loss(y,prob)),
                  mean_score=float(np.mean(prob)), precision=float(precision),
                  recall=float(recall), f1=float(f1), confusion=confusion_matrix(y,pred).tolist())
    order = np.argsort(-prob,kind="stable")
    for pct in (5,10):
        k = ceil(len(y)*pct/100)
        rate = float(np.asarray(y)[order[:k]].mean())
        result[f"top_{pct}"] = dict(k=k,precision=rate,lift=rate/result["prevalence"])
    return result


def score(pipe, frame, version, medium=.025, high=.05):
    if not 0<=medium<high<=1:
        raise ValueError("Expected 0 <= medium < high <= 1")
    p = pipe.predict_proba(frame[FEATURES])[:,1]
    if not np.all((p>=0)&(p<=1)):
        raise ValueError("Invalid model output")
    return frame[["customer_id","cutoff"]].assign(churn_probability=p,
        risk_category=np.select([p>=high,p>=medium],["high","medium"],"low"),
        model_version=version)


def save(pipe, folder):
    folder = Path(folder)
    # Native XGBoost JSON avoids serializing foreign estimator internals.
    is_xgb = type(pipe[-1]).__name__=="XGBClassifier"
    payload = sio.dumps(pipe[:-1] if is_xgb else pipe)
    (folder/"pipeline.skops").write_bytes(payload)
    result = {"pipeline.skops":sha256(payload).hexdigest()}
    if is_xgb:
        path = folder/"xgb.json"
        pipe[-1].save_model(path)
        result[path.name] = sha256(path.read_bytes()).hexdigest()
    return result


def load_verified(folder, trusted_hashes):
    """Only for locally generated bundles with independently trusted fingerprints."""
    def checked(name):
        data = (Path(folder)/name).read_bytes()
        if sha256(data).hexdigest()!=trusted_hashes[name]:
            raise ValueError("Artifact fingerprint mismatch")
        return data

    data = checked("pipeline.skops")
    allowed = {"numpy.dtype", "sklearn.ensemble._hist_gradient_boosting.predictor.TreePredictor",
               "sklearn.ensemble._hist_gradient_boosting.binning._BinMapper",
               "sklearn._loss.loss.HalfBinomialLoss", "sklearn._loss.link.LogitLink",
               "sklearn._loss.link.Interval", "sklearn._loss._loss.CyHalfBinomialLoss"}
    unknown = set(sio.get_untrusted_types(data=data))
    if unknown-allowed:
        raise ValueError(f"Unexpected types: {unknown-allowed}")
    pipe = sio.loads(data, trusted=sorted(unknown))
    if "xgb.json" in trusted_hashes:
        from xgboost import XGBClassifier
        model = XGBClassifier()
        model.load_model(bytearray(checked("xgb.json")))
        pipe.steps.append(("model",model))
    return pipe
