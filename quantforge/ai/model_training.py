"""Optional scikit-learn baselines with chronological splits."""
from dataclasses import dataclass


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
