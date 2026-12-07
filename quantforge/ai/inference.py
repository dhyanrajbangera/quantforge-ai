"""Small inference wrapper for fitted estimators."""


def predict(model, rows: list[list[float]]) -> list[float|int]:
    if not rows: return []
    return model.predict(rows).tolist()
