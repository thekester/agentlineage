from contextlib import contextmanager
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory


def write_csv(path: Path, rows: list[dict]) -> None:
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_jsonl(path: Path, rows) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, separators=(",", ":")) + "\n")


def write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8", newline="\n")


@contextmanager
def publish_directory(output: Path):
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".lineage-", dir=output.parent) as temporary:
        stage = Path(temporary) / "run"
        stage.mkdir()
        yield stage
        stage.rename(output.resolve())
