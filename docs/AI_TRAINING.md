# AI research and training

`features()` computes timestamp-aligned trailing returns, averages, and momentum from bars at or
before that timestamp. `next_return_labels()` labels each bar with the following return and leaves
the final label unavailable. Do not join labels into contemporaneous model features.

`chronological_split` uses an early training segment and later test segment. `train_baseline` fits
Random Forest or histogram gradient boosting only on the training indices and reports held-out
accuracy. This is an experiment utility, not evidence of reliable price prediction. Tune parameters
inside rolling training windows; retain a final untouched period for evaluation. Record seeds,
features, targets, costs, splits, and model versions. PyTorch is optional; this release does not
claim a validated neural forecasting model.
