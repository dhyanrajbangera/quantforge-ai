# AI research and training

`features()` computes timestamp-aligned trailing returns, averages, and momentum from bars at or
before that timestamp. `next_return_labels()` labels each bar with the following return and leaves
the final label unavailable. Do not join labels into contemporaneous model features.

`chronological_split` uses an early training segment and later test segment. The interactive
comparison fits Random Forest and histogram gradient boosting only on earlier observations and
reports held-out accuracy and macro F1 beside a train-only majority-class baseline. It accepts
validated OHLCV CSV rows. This is an experiment utility, not evidence of reliable price prediction.
Tune parameters inside rolling training windows; retain a final untouched period for evaluation. Record seeds,
features, targets, costs, splits, and model versions. PyTorch is optional; this release does not
claim a validated neural forecasting model.
