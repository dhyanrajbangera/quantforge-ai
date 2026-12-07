"""Chronological classification and experiment records."""
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path


def classification_metrics(actual: list[int], predicted: list[int]) -> dict[str,float]:
    if len(actual)!=len(predicted) or not actual: raise ValueError("non-empty aligned labels required")
    labels=set(actual)|set(predicted); correct=sum(a==p for a,p in zip(actual,predicted))
    macro_f1=[]
    for label in labels:
        tp=sum(a==label and p==label for a,p in zip(actual,predicted))
        fp=sum(a!=label and p==label for a,p in zip(actual,predicted))
        fn=sum(a==label and p!=label for a,p in zip(actual,predicted))
        precision=tp/(tp+fp) if tp+fp else 0; recall=tp/(tp+fn) if tp+fn else 0
        macro_f1.append(2*precision*recall/(precision+recall) if precision+recall else 0)
    return {"accuracy":correct/len(actual),"macro_f1":sum(macro_f1)/len(macro_f1)}


@dataclass(frozen=True,slots=True)
class Experiment:
    name: str
    seed: int
    metrics: dict[str,float]
    created_at: str


def record(name: str, seed: int, metrics: dict[str,float], directory: str="experiments") -> Experiment:
    if not name.strip(): raise ValueError("experiment name required")
    item=Experiment(name,seed,metrics,datetime.now(timezone.utc).isoformat())
    path=Path(directory); path.mkdir(parents=True,exist_ok=True)
    with (path/"runs.jsonl").open("a",encoding="utf-8") as f: f.write(json.dumps(asdict(item))+"\n")
    return item


def read_experiments(directory: str="experiments") -> list[dict]:
    path=Path(directory)/"runs.jsonl"
    if not path.exists(): return []
    results=[]
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip(): results.append(json.loads(line))
    return list(reversed(results))
