"""The CSV files in data/ as pandas tables."""
import pandas as pd

from files import DATA


def read(name):
    """Reads everything as text. So codes keep the zero in front (0201), and empty cells stay empty."""
    return pd.read_csv(DATA / name, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def save(table, name, index=False):
    # The same line ends on every computer, otherwise Git would show every line as changed
    table.to_csv(DATA / name, index=index, encoding="utf-8-sig", lineterminator="\r\n")
