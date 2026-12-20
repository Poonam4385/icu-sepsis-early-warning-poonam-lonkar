import lightgbm as lgb
import numpy as np
import optuna
from sklearn.metrics import average_precision_score

from sepsis_ews.models.splitting import patient_level_folds


def run_optuna_study(
    X, y, groups, n_trials: int = 40, timeout_s: int = 3600, seed: int = 42
):
    base_spw = float((y == 0).sum() / (y == 1).sum())
    folds = patient_level_folds(y, groups, n_splits=3, seed=seed)

    def objective(trial: optuna.Trial) -> float:
        params = {
            "objective": "binary",
            "metric": "average_precision",
            "verbosity": -1,
            "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.15, log=True),
            "num_leaves": trial.suggest_int("num_leaves", 15, 255, log=True),
            "min_child_samples": trial.suggest_int(
                "min_child_samples", 50, 1000, log=True
            ),
            "feature_fraction": trial.suggest_float("feature_fraction", 0.4, 1.0),
            "bagging_fraction": trial.suggest_float("bagging_fraction", 0.5, 1.0),
            "bagging_freq": 1,
            "lambda_l1": trial.suggest_float("lambda_l1", 1e-3, 10.0, log=True),
            "lambda_l2": trial.suggest_float("lambda_l2", 1e-3, 10.0, log=True),
            "scale_pos_weight": base_spw * trial.suggest_float("spw_factor", 0.25, 1.0),
            "seed": seed,
        }
        scores = []
        for step, (tr, va) in enumerate(folds):
            booster = lgb.train(
                params,
                lgb.Dataset(X.iloc[tr], y.iloc[tr]),
                num_boost_round=3000,
                valid_sets=[lgb.Dataset(X.iloc[va], y.iloc[va])],
                callbacks=[lgb.early_stopping(100, verbose=False)],
            )
            scores.append(
                average_precision_score(y.iloc[va], booster.predict(X.iloc[va]))
            )
            trial.report(float(np.mean(scores)), step)
            if trial.should_prune():
                raise optuna.TrialPruned()
        trial.set_user_attr("best_iterations", booster.best_iteration)
        return float(np.mean(scores))

    study = optuna.create_study(
        direction="maximize",
        sampler=optuna.samplers.TPESampler(seed=seed),
        pruner=optuna.pruners.MedianPruner(n_warmup_steps=1),
    )
    study.optimize(objective, n_trials=n_trials, timeout=timeout_s)
    return study
