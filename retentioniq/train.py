"""Train once, freeze on validation, evaluate the selected model and prior."""
import json
import sqlite3
from contextlib import closing
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from threadpoolctl import threadpool_limits

from .ml_features import FEATURES, NUMERIC, SCHEDULE, TARGET, features, sample
from .linear_explanation import linear_shap
from .models import SEED, candidates, load_verified, metrics, pipeline, save, score, threshold


def explain(pipe, train, valid, current, scores, folder):
    imp = permutation_importance(pipe, valid[FEATURES], valid[TARGET], scoring="average_precision",
                                 random_state=SEED, n_repeats=5)
    pd.DataFrame(dict(feature=FEATURES,ap_drop=imp.importances_mean,sd=imp.importances_std)
                 ).sort_values("ap_drop",ascending=False).to_csv(folder/"importance.csv",index=False)
    # Contrast each field with a training reference for the same account.
    idx = scores.churn_probability.nlargest(25).index
    focus = current.loc[idx,FEATURES]
    rows = []
    for field in FEATURES:
        ref = train[field].median() if field in NUMERIC else train[field].mode()[0]
        changed = focus.copy()
        changed[field] = ref
        p = pipe.predict_proba(changed)[:,1]
        rows.append(pd.DataFrame(dict(customer_id=current.loc[idx,"customer_id"],
            cutoff=current.loc[idx,"cutoff"], feature=field, observed=focus[field],
            reference=ref, original=scores.loc[idx,"churn_probability"], substituted=p,
            difference=scores.loc[idx,"churn_probability"]-p)))
    pd.concat(rows).to_csv(folder/"local.csv",index=False)


def run(root=Path("data")):
    out = root/"ml"
    out.mkdir(exist_ok=True)
    definitions = Path(__file__).resolve().parents[1]/"docs"/"feature_engineering.md"
    (out/"feature_definitions.md").write_bytes(definitions.read_bytes())

    def record(name, obj):
        (out/name).write_text(json.dumps(obj,indent=2,allow_nan=False), encoding="utf8")

    with closing(sqlite3.connect((root/"synthetic.sqlite").resolve().as_uri()+"?mode=ro",
                                 uri=True)) as db, threadpool_limits(limits=2):
        train, valid = sample(db,"train"), sample(db,"validation")
        results, fitted = {}, {}
        for name, estimator in candidates().items():
            pipe = pipeline(estimator).fit(train[FEATURES],train[TARGET])
            prob = pipe.predict_proba(valid[FEATURES])[:,1]
            cut = threshold(valid[TARGET], prob)
            results[name] = metrics(valid[TARGET],prob,cut)
            fitted[name] = pipe
            print(name, results[name]["ap"], flush=True)
        record("validation.json",results)
        winner = max(results,key=lambda n:(results[n]["ap"],-results[n]["brier"]))
        cut = results[winner]["threshold"]
        logistic = fitted["logistic"]
        pd.DataFrame(dict(term=logistic[0].get_feature_names_out(),
                          coefficient=logistic[-1].coef_[0])).to_csv(out/"logistic.csv",index=False)
        fingerprints = save(fitted[winner],out)
        restored = load_verified(out,fingerprints)
        np.testing.assert_allclose(restored.predict_proba(valid[FEATURES]),
                                   fitted[winner].predict_proba(valid[FEATURES]),atol=1e-8)
        model_id = f"riq-3-{winner}-"+fingerprints.get("xgb.json", fingerprints["pipeline.skops"])[:12]
        meta = dict(model=winner,version=model_id,seed=SEED,features=FEATURES,
                    schedule=SCHEDULE,threshold=cut,medium=.025,high=.05,hashes=fingerprints,
                    packages={n:version(n) for n in ["scikit-learn","skops","numpy","pandas","scipy"]
                              + (["xgboost"] if "xgb" in fitted else [])})
        record("metadata.json",meta)
        print("Frozen",winner,cut,flush=True)
        test = sample(db,"test")
        if any(set(a.customer_id)&set(b.customer_id) for a,b in
               [(train,valid),(valid,test),(train,test)]):
            raise ValueError("Customer overlap")
        snapshots = pd.concat([train,valid,test],ignore_index=True)
        snapshots.to_parquet(out/"snapshots.parquet", index=False)
        snapshots.groupby(["split","cutoff"])[TARGET].agg(["size","sum","mean"]).to_csv(out/"splits.csv")
        original = pd.read_parquet(root/"processed/snapshots.parquet")
        for frame in (valid,test):
            check = original[original.cutoff==frame.cutoff.iloc[0]]
            _,lo,hi = SCHEDULE[frame.split.iloc[0]]
            check = check[(check.customer_id%10).between(lo,hi)]
            pd.testing.assert_series_equal(check.set_index("customer_id")[TARGET].sort_index(),
                frame.set_index("customer_id")[TARGET].sort_index(),check_dtype=False)
        prob = restored.predict_proba(test[FEATURES])[:,1]
        evaluation = dict(selected=metrics(test[TARGET],prob,cut),
            prior=metrics(test[TARGET],fitted["dummy"].predict_proba(test[FEATURES])[:,1],
                          results["dummy"]["threshold"]))
        record("test.json",evaluation)
        print(evaluation,flush=True)
        calibration = pd.DataFrame(dict(probability=prob,actual=test[TARGET]))
        calibration.groupby(pd.qcut(prob,10,duplicates="drop"),observed=True).agg(
            n=("actual","size"),predicted=("probability","mean"),observed=("actual","mean")
            ).to_csv(out/"calibration.csv")
        score(restored,test,model_id).assign(actual=test[TARGET]).to_csv(out/"test_scores.csv",index=False)
        current = features(db,"2025-12-31")
        phase2 = pd.read_csv(root/"analytics/customer_segments.csv")
        if set(phase2.customer_id)!=set(current.customer_id):
            raise ValueError("Refresh unfiltered Phase 2 segments before scoring")
        scores = score(restored,current,model_id)
        scores.to_csv(out/"scores.csv",index=False)
        if winner=="logistic":
            linear_shap(restored,train,current).to_parquet(out/"linear_shap.parquet",index=False)
        explain(restored,train,valid,current,scores,out)
        print(scores.risk_category.value_counts())
        return fingerprints


if __name__=="__main__":
    run()
