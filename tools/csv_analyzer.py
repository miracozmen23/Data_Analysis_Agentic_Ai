import os
import math
from dataclasses import dataclass
from typing import Optional, Dict, Any, List, Tuple
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from tools.utils import ensure_dir, detect_datetime_columns

@dataclass
class CSVAnalyzer:
    df: Optional[pd.DataFrame] = None
    plots_dir: str = "plots"

    def load(self, file) -> None:
        self.df = pd.read_csv(file)
        date_cols = detect_datetime_columns(self.df)
        for c in date_cols:
            try:
                self.df[c] = pd.to_datetime(self.df[c], errors="coerce")
            except Exception:
                pass

    def profile(self) -> Dict[str, Any]:
        assert self.df is not None, "Önce veri yükleyin."
        df = self.df

        basic: Dict[str, Any] = {
            "satir_sayisi": len(df),
            "kolon_sayisi": df.shape[1],
            "kolonlar": df.columns.tolist(),
            "eksik_deger_sayimi": df.isna().sum().to_dict(),
            "ornek_kayitlar": df.head(5).to_dict(orient="records"),
        }

        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if numeric_cols:
            desc = df[numeric_cols].describe().T
            basic["sayisal_ozet"] = desc.to_dict()
        else:
            basic["sayisal_ozet"] = {}

        anomalies = {}
        for col in numeric_cols:
            s = df[col]
            mu, sigma = s.mean(), s.std()
            if sigma and not math.isclose(sigma, 0):
                z = (s - mu).abs() / sigma
                anomalies[col] = int((z > 3).sum())
            else:
                anomalies[col] = 0
        basic["anomali_sayilari"] = anomalies

        if len(numeric_cols) >= 2:
            corr = df[numeric_cols].corr().abs().unstack().reset_index()
            corr.columns = ["col1", "col2", "corr"]
            corr = corr[corr["col1"] != corr["col2"]].sort_values("corr", ascending=False)
            basic["top_correlations"] = corr.head(10).to_dict(orient="records")
        else:
            basic["top_correlations"] = []

        date_cols = [c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c])]
        peaks_summary: List[Dict[str, Any]] = []
        if date_cols and numeric_cols:
            tcol = date_cols[0]
            # hedef: en çok varyanslı sayısal kolon
            target = df[numeric_cols].var().sort_values(ascending=False).index[0]
            tmp = df[[tcol, target]].dropna().sort_values(tcol)
            vals = tmp[target].values
            # lokal maksimum basit tespiti
            for i in range(1, len(vals)-1):
                if vals[i] > vals[i-1] and vals[i] > vals[i+1]:
                    peaks_summary.append({
                        "index": int(tmp.index[i]),
                        "tarih": str(tmp.iloc[i][tcol]),
                        "kolon": target,
                        "deger": float(vals[i])
                    })
            # en büyük 5 pik
            peaks_summary = sorted(peaks_summary, key=lambda x: x["deger"], reverse=True)[:5]
        basic["peaks"] = peaks_summary

        return basic

    def make_plots(self, max_cols: int = 4) -> List[str]:
        assert self.df is not None, "Önce veri yükleyin."
        ensure_dir(self.plots_dir)
        df = self.df
        saved: List[str] = []

        # Histogramlar 
        num_cols = df.select_dtypes(include=[np.number]).columns.tolist()[:max_cols]
        for col in num_cols:
            fig = plt.figure(figsize=(6, 4))
            df[col].dropna().plot(kind="hist", bins=30)
            plt.title(f"Histogram – {col}")
            plt.xlabel(col)
            plt.ylabel("Frekans")
            path = os.path.join(self.plots_dir, f"hist_{col}.png")
            fig.savefig(path, bbox_inches="tight")
            plt.close(fig)
            saved.append(path)

        # Zaman serisi 
        date_cols = [c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c])]
        if date_cols and num_cols:
            tcol = date_cols[0]
            ncol = num_cols[0]
            try:
                fig = plt.figure(figsize=(8, 4))
                df_sorted = df.sort_values(tcol)
                plt.plot(df_sorted[tcol], df_sorted[ncol], marker=".", linewidth=0.8)
                plt.title(f"Zaman Serisi – {ncol} / {tcol}")
                plt.xlabel(tcol)
                plt.ylabel(ncol)
                path = os.path.join(self.plots_dir, f"time_{ncol}_by_{tcol}.png")
                fig.savefig(path, bbox_inches="tight")
                plt.close(fig)
                saved.append(path)
            except Exception:
                pass

        # Korelasyon ısı haritası 
        all_num = df.select_dtypes(include=[np.number]).columns.tolist()
        if len(all_num) >= 2:
            try:
                import seaborn as sns 
                fig, ax = plt.subplots(figsize=(8, 6))
                corr = df[all_num].corr()
                sns.heatmap(corr, annot=False, ax=ax, cmap="coolwarm", vmin=-1, vmax=1)
                plt.title("Korelasyon Isı Haritası")
                cpath = os.path.join(self.plots_dir, "corr_heatmap.png")
                fig.savefig(cpath, bbox_inches="tight")
                plt.close(fig)
                saved.append(cpath)
            except Exception:
                try:
                    corr = df[all_num].corr()
                    fig = plt.figure(figsize=(8, 6))
                    plt.imshow(corr, cmap="RdBu", vmin=-1, vmax=1)
                    plt.colorbar()
                    plt.title("Korelasyon Isı Haritası (simple)")
                    ticks = range(len(all_num))
                    plt.xticks(ticks, all_num, rotation=90)
                    plt.yticks(ticks, all_num)
                    cpath = os.path.join(self.plots_dir, "corr_heatmap_simple.png")
                    fig.savefig(cpath, bbox_inches="tight")
                    plt.close(fig)
                    saved.append(cpath)
                except Exception:
                    pass

        # Trend & peak detection görselleştirme 
        if date_cols and all_num:
            tcol = date_cols[0]
            target = all_num[0]
            tmp = df[[tcol, target]].dropna().sort_values(tcol)
            if len(tmp) >= 3:
                window = max(3, int(len(tmp) * 0.05))
                tmp["ma"] = tmp[target].rolling(window=window, min_periods=1, center=True).mean()
                vals = tmp[target].values
                peaks_idx = []
                for i in range(1, len(vals)-1):
                    if vals[i] > vals[i-1] and vals[i] > vals[i+1]:
                        peaks_idx.append(i)
                fig = plt.figure(figsize=(10, 4))
                plt.plot(tmp[tcol], tmp[target], label=target)
                plt.plot(tmp[tcol], tmp["ma"], label="MA", linestyle="--")
                if peaks_idx:
                    plt.scatter(tmp[tcol].iloc[peaks_idx], tmp[target].iloc[peaks_idx], color="red", label="peaks")
                plt.legend()
                plt.title(f"Trend & Pikler – {target} by {tcol}")
                tpath = os.path.join(self.plots_dir, f"trend_{target}_by_{tcol}.png")
                fig.savefig(tpath, bbox_inches="tight")
                plt.close(fig)
                saved.append(tpath)

        return saved

    def mark_anomalies(self, z_thresh: float = 3.0) -> None:
        assert self.df is not None, "Önce veri yükleyin."
        num_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        if not num_cols:
            self.df["is_anomaly"] = False
            return
        df = self.df.copy()
        anomaly_mask = pd.Series(False, index=df.index)
        for col in num_cols:
            s = df[col]
            mu, sigma = s.mean(), s.std()
            if sigma and not math.isclose(sigma, 0):
                z = (s - mu).abs() / sigma
                anomaly_mask = anomaly_mask | (z > z_thresh)
        self.df["is_anomaly"] = anomaly_mask

    def get_anomaly_examples(self, n:int=5) -> pd.DataFrame:
        assert self.df is not None, "Önce veri yükleyin."
        if "is_anomaly" not in self.df.columns:
            return pd.DataFrame()
        return self.df[self.df["is_anomaly"]].head(n)
