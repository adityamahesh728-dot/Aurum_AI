"""Preregistered CPU estimators. Inner checkpoints never see the outer validation set."""

from importlib import import_module
import warnings
import numpy as np
from scripts import baselines81 as b
from backend.app.ml.research81 import GROUPS, classes
from backend.app.ml.splits import walk

GROUP = dict(
    A=GROUPS["A"],
    B=GROUPS["B"],
    C=["internal", "recent_bos", "choch_age"],
    D=["support_atr", "resistance_atr", "support_score", "resistance_score"],
    E=["pattern_count", "pattern_quality", "pattern_bias"],
    F=["sweep_age", "sweep_side", "displacement"],
)
GROUP["G"] = GROUP["A"] + [
    "rsi",
    "adx",
    "ema_distance_9",
    "internal",
    "recent_bos",
    "support_atr",
    "resistance_atr",
    "pattern_count",
    "sweep_age",
    "displacement",
]
FOREST = dict(
    n_estimators=80,
    max_depth=4,
    min_samples_leaf=25,
    max_features="sqrt",
    random_state=81,
    n_jobs=1,
)
CONFIG = {
    "RF": ("sklearn.ensemble", "RandomForestClassifier", FOREST),
    "Extra": ("sklearn.ensemble", "ExtraTreesClassifier", FOREST),
    "Hist": (
        "sklearn.ensemble",
        "HistGradientBoostingClassifier",
        dict(
            max_depth=3,
            max_leaf_nodes=8,
            min_samples_leaf=25,
            l2_regularization=3,
            learning_rate=0.04,
            early_stopping=False,
            random_state=81,
        ),
    ),
    "XGB": (
        "xgboost",
        "XGBClassifier",
        dict(
            max_depth=3,
            max_leaves=8,
            min_child_weight=10,
            reg_alpha=0.1,
            reg_lambda=3,
            learning_rate=0.04,
            tree_method="hist",
            device="cpu",
            random_state=81,
            n_jobs=1,
        ),
    ),
    "LGB": (
        "lightgbm",
        "LGBMClassifier",
        dict(
            max_depth=3,
            num_leaves=8,
            min_child_samples=25,
            reg_alpha=0.1,
            reg_lambda=3,
            learning_rate=0.04,
            random_state=81,
            n_jobs=1,
            verbosity=-1,
            deterministic=True,
            force_col_wise=True,
        ),
    ),
    "Cat": (
        "catboost",
        "CatBoostClassifier",
        dict(
            depth=3,
            grow_policy="Depthwise",
            min_data_in_leaf=25,
            l2_leaf_reg=3,
            learning_rate=0.04,
            random_seed=81,
            thread_count=1,
            task_type="CPU",
            verbose=False,
            allow_writing_files=False,
            bootstrap_type="No",
            random_strength=0,
        ),
    ),
}


def create(name: str, n: int = 60):
    module, cls, params = CONFIG[name]
    kwargs = dict(params)
    if name not in ("RF", "Extra"):
        kwargs[dict(Hist="max_iter", Cat="iterations").get(name, "n_estimators")] = n
    return getattr(import_module(module), cls)(**kwargs)


def proba(model, z: np.ndarray) -> np.ndarray:
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="X does not have valid feature names")
        p = (
            model.predict_proba(z, thread_count=1)
            if type(model).__name__ == "CatBoostClassifier"
            else model.predict_proba(z)
        )
    if (
        not np.array_equal(model.classes_, range(3))
        or not np.isfinite(p).all()
        or not np.allclose(p.sum(1), 1)
        or (p < 0).any()
    ):
        raise ValueError("Invalid probabilities")
    return np.asarray(p, dtype=float)


def encode(rows: list, key: str) -> np.ndarray:
    labels = classes(key)
    if any(
        f"{r['target']}_{r['horizon']}" != key
        or r["quality"] != "observed"
        or r["mode"] != "strict"
        or r["frame"] != "M15"
        or r["segment"] > 18
        for r in rows
    ):
        raise ValueError("Outside protocol")
    return np.array([labels.index(r["value"]) for r in rows])


def inner(rows: list) -> tuple:
    i = len(rows) * 4 // 5
    return next(walk(rows, i, len(rows) - i, 900))


def pilot(rows: list, key: str, name: str, group: str) -> dict:
    if name in ("RF", "Extra"):
        return dict(rounds=80)
    train, tail, purged = inner(rows)
    y, v = encode(train, key), encode(tail, key)
    if len(train) < 300 or min(np.bincount(y, minlength=3)) < 10:
        raise ValueError("Inner support")
    p = b.prepare(train, GROUP[group])
    z = b.transform(tail, p)
    m = create(name).fit(b.transform(train, p), y)
    history = []
    best = 0
    if name == "Hist":
        steps = (v for i, v in enumerate(m.staged_predict_proba(z), 1) if i % 10 == 0)
    elif name == "Cat":
        steps = m.staged_predict_proba(z, eval_period=10, thread_count=1)
    elif name == "XGB":
        steps = (m.predict_proba(z, iteration_range=(0, i)) for i in range(10, 61, 10))
    else:
        steps = (
            m.booster_.predict(z, num_iteration=i, num_threads=1)
            for i in range(10, 61, 10)
        )
    for i, probs in enumerate(steps):
        history.append(float(b.loss(v, probs).mean()))
        if history[i] < history[best]:
            best = i
        if i - best >= 2:
            break
    return dict(
        rounds=10 * (best + 1),
        losses=history,
        purged=purged,
        train=b.period(train),
        tail=b.period(tail),
    )


def explain(model, z: np.ndarray, y: np.ndarray, p: dict) -> dict:
    """Grouped cyclic rotations, including associated missing indicators."""
    names = p["names"]
    columns = p["columns"]
    groups = {
        k: [i for i, c in enumerate(columns) if c.removesuffix("_missing") in fields]
        for k, fields in GROUP.items()
        if k != "G"
    }
    groups.update(
        {
            k: [j for j, c in enumerate(columns) if c.removesuffix("_missing") == k]
            for k in names
        }
    )
    active = {k: v for k, v in groups.items() if v}
    batches = []
    for cols in active.values():
        for shift in (1, 2, 3):
            a = z.copy()
            a[:, cols] = np.roll(a[:, cols], len(y) * shift // 4, axis=0)
            batches.append(a)
    base = b.loss(y, proba(model, z)).mean()
    probs = proba(model, np.vstack(batches))
    delta = (
        b.loss(np.tile(y, len(batches)), probs).reshape(len(active), -1).mean(1) - base
    )
    imp = getattr(model, "feature_importances_", None)
    return dict(
        permutation=dict(zip(active, delta.tolist())),
        tree=dict(zip(columns, imp.tolist())) if imp is not None else {},
    )
