import pandas as pd
from pathlib import Path
from typing import List


def load_csv(file_path: str) -> pd.DataFrame:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {file_path}")

    df = pd.read_csv(path)
    return df


def list_csv_files(directory: str) -> List[Path]:
    dir_path = Path(directory)
    if not dir_path.exists():
        raise FileNotFoundError(f"Directory not found: {directory}")

    return list(dir_path.glob("*.csv"))
