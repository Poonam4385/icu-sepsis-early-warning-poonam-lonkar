from __future__ import annotations

import numpy as np
import pandas as pd
import shap

CLINICAL_NAMES = {  # extend for every feature that can appear in the top drivers
    "Lactate": "Lactate level",
    "Lactate_hrs_since": "Hours since last lactate",
    "Lactate_n_meas": "Number of lactate draws so far",
    "MAP_delta_6h": "MAP change over 6 h",
    "ShockIndex_mean_6h": "Shock index (6 h average)",
    "Resp_max_6h": "Peak respiratory rate (6 h)",
    "SF_Ratio_min_6h": "Lowest SpO2/FiO2 (6 h)",
    "NEWS2_proxy": "NEWS2 proxy score",
}


class ShapExplainer:
    def __init__(self, model) -> None:
        self.explainer = shap.TreeExplainer(model)

    def explain(self, X: pd.DataFrame) -> shap.Explanation:
        exp = self.explainer(X)
        if exp.values.ndim == 3:  # some versions return one slice per class
            exp = exp[:, :, 1]
        return exp

    def global_plots(self, exp: shap.Explanation, out_dir: str) -> None:
        import matplotlib.pyplot as plt

        shap.plots.beeswarm(exp, max_display=20, show=False)
        plt.savefig(f"{out_dir}/F11_shap_beeswarm.png", dpi=200, bbox_inches="tight")
        plt.close()
        shap.plots.bar(exp, max_display=20, show=False)
        plt.savefig(f"{out_dir}/F11_shap_bar.png", dpi=200, bbox_inches="tight")
        plt.close()

    @staticmethod
    def top_drivers(exp: shap.Explanation, k: int = 3) -> pd.DataFrame:
        """Top-k features pushing risk UP for each row, with readable clinical names."""
        vals = exp.values
        names = np.array(exp.feature_names)
        order = np.argsort(-vals, axis=1)[:, :k]  # largest positive contributions
        rows = {}
        for i in range(k):
            idx = order[:, i]
            raw = names[idx]
            rows[f"driver_{i + 1}"] = [CLINICAL_NAMES.get(n, n) for n in raw]
            rows[f"driver_{i + 1}_shap"] = vals[np.arange(len(vals)), idx].round(4)
        return pd.DataFrame(rows)
