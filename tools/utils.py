import os
import re
import pandas as pd
from typing import List

def ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)

def clean_text(s: str) -> str:
    s = re.sub(r"\s+", " ", s or "").strip()
    return s

def detect_datetime_columns(df: pd.DataFrame) -> List[str]:
    date_cols = []
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            date_cols.append(col)
            continue
        try:
            sample = df[col].dropna().astype(str).head(20)
            parsed = pd.to_datetime(sample, errors="coerce", utc=False)
            if parsed.notna().mean() > 0.6:
                date_cols.append(col)
        except Exception:
            pass
    return date_cols
