"""Optional scikit-learn baselines with chronological splits."""
from dataclasses import dataclass
from quantforge.ai.feature_engineering import features, next_return_labels
from quantforge.ai.model_evaluation import classification_metrics


@dataclass(frozen=True, slots=True)
class ChronologicalSplit:
    train: tuple[int,...]
    test: tuple[int,...]


def chronological_split(length: int, train_fraction: float = 0.8) -> ChronologicalSplit:
    if length<3 or not 0<train_fraction<1: raise ValueError("length >= 3 and fraction in (0,1) required")
    boundary=max(1,min(length-1,int(length*train_fraction)))
    return ChronologicalSplit(tuple(range(boundary)),tuple(range(boundary,length)))


def train_baseline(features: list[list[float]], labels: list[int], *, model: str="random_forest", seed: int=7):
    if len(features)!=len(labels) or len(features)<4: raise ValueError("aligned training data needs at least four rows")
    split=chronological_split(len(labels))
    try:
        if model=="random_forest":
            from sklearn.ensemble import RandomForestClassifier
            estimator=RandomForestClassifier(n_estimators=100,max_depth=5,random_state=seed,class_weight="balanced")
        elif model=="gradient_boosting":
            from sklearn.ensemble import HistGradientBoostingClassifier
            estimator=HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=15,random_state=seed)
        else: raise ValueError("model must be random_forest or gradient_boosting")
    except ImportError as exc: raise RuntimeError("install quantforge-ai[ml] to train scikit-learn models") from exc
    estimator.fit([features[i] for i in split.train],[labels[i] for i in split.train])
    predictions=estimator.predict([features[i] for i in split.test]).tolist()
    return estimator,{"train_rows":len(split.train),"test_rows":len(split.test),"test_indices":list(split.test),
                      "accuracy":sum(a==b for a,b in zip(predictions,[labels[i] for i in split.test]))/len(split.test)}


def compare_baselines(bars, *, train_fraction: float=0.8, seed: int=7) -> dict:
    """Fit Random Forest and boosted-tree classifiers on past-only features, compare out of sample.

    Each feature row uses information available at time t and the label is the sign of return
    from t to t+1. The final observation has no label and is excluded.
    """
    if len(bars)<60: raise ValueError("at least 60 chronological bars are required")
    if any(right.timestamp<=left.timestamp for left,right in zip(bars,bars[1:])):
        raise ValueError("bars must be strictly chronological")
    rows=features(bars,windows=(5,20)); future=next_return_labels(bars)
    indices=[i for i in range(20,len(bars)-1) if future[i] is not None]
    x=[[float(rows[i][key]) for key in ("return_1","momentum_5","momentum_20")] for i in indices]
    y=[int(float(future[i])>0) for i in indices]
    split=chronological_split(len(y),train_fraction)
    train_x=[x[i] for i in split.train]; train_y=[y[i] for i in split.train]
    test_x=[x[i] for i in split.test]; test_y=[y[i] for i in split.test]
    if len(set(train_y))<2: raise ValueError("training segment needs both up and down labels")
    try:
        from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
    except ImportError as exc:
        raise RuntimeError("install scikit-learn to train model baselines") from exc
    models={
        "Random Forest":RandomForestClassifier(n_estimators=120,max_depth=5,min_samples_leaf=3,
                                                random_state=seed,class_weight="balanced_subsample",n_jobs=1),
        "Gradient Boosting":HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=15,
                                                            l2_regularization=1.0,random_state=seed),
    }
    majority=max(set(train_y),key=train_y.count)
    results=[]
    for name,estimator in models.items():
        estimator.fit(train_x,train_y)
        predicted=[int(v) for v in estimator.predict(test_x)]
        results.append({"name":name,"metrics":classification_metrics(test_y,predicted),
                        "predictions":predicted})
    benchmark=classification_metrics(test_y,[majority]*len(test_y))
    return {"training_rows":len(train_y),"test_rows":len(test_y),
            "train_start":bars[indices[split.train[0]]].timestamp.isoformat(),
            "train_end":bars[indices[split.train[-1]]].timestamp.isoformat(),
            "test_start":bars[indices[split.test[0]]].timestamp.isoformat(),
            "test_end":bars[indices[split.test[-1]]].timestamp.isoformat(),
            "features":["return_1","momentum_5","momentum_20"],
            "target":"next-bar return direction","baseline":{"name":"Train-majority baseline","metrics":benchmark},
            "models":results,"caveat":"Out-of-sample historical scores on the supplied sample are not evidence of future predictive reliability."}
