"""Fetch the fixed 20 pilot rows and verify their action/observation structure."""
import argparse
import hashlib
import json
import shutil
import tempfile
import urllib.request
from pathlib import Path

import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
DATASETS = {"D": "AweAI-Team/DeNovoSWE-Trajectory-Filtered", "S": "SWE-bench/SWE-smith-trajectories"}
PARQUET_SHA = "ac76e9efe75978f83d4daec98a55604587dd58b0f1509364893b8778cbf5b487"


def fetch(url, path, ranged=False):
    headers = {"Range": "bytes=0-11999999"} if ranged else {}
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as src:
        if ranged and not src.headers.get("Content-Range", "").startswith("bytes 0-11999999/"):
            raise ValueError("Unexpected byte range")
        with path.open("wb") as dst:
            shutil.copyfileobj(src, dst)


def digest(value):
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def check_messages(messages, source):
    paired = multi = terminal = 0
    pending = []
    for pos, msg in enumerate(messages):
        role = msg["role"]
        if role == "tool":
            assert pending
            call = pending.pop(0)
            if source == "S":
                assert msg["tool_call_ids"] == [call["id"]]
                assert all(t["type"] == "text" for t in msg["content"])
            else:
                assert isinstance(msg["content"], str) and msg["loss_mask"] == 0
            paired += 1
        else:
            assert not pending
        if role == "assistant":
            calls = msg.get("tool_calls", [])
            for call in calls:
                fn = call["function"]
                assert fn["name"] and isinstance(json.loads(fn["arguments"]), dict)
            multi += len(calls) > 1
            pending = list(calls)
            if pos == len(messages) - 1 and source == "S":
                assert len(pending) == 1 and pending[0]["function"]["name"] == "submit"
                terminal = 1
                pending.clear()
    assert not pending
    return paired, multi, terminal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, help="reuse d.raw (first 12 MB) and s.parquet")
    parser.add_argument("--export-raw", type=Path, help="new local JSONL of 19 candidate source rows")
    args = parser.parse_args()
    pilot = json.loads((HERE / "pilot.json").read_text())
    reference = json.loads((HERE / "manifest.json").read_text())
    manifest = []
    candidates = []
    with tempfile.TemporaryDirectory() as tmp:
        cache = args.cache or Path(tmp)
        if not args.cache:
            for key, name in [("D", "d.raw"), ("S", "s.parquet")]:
                v = pilot["versions"][key]
                url = f"https://huggingface.co/datasets/{DATASETS[key]}/resolve/{v['rev']}/{v['file']}"
                fetch(url, cache / name, key == "D")
        with (cache / "s.parquet").open("rb") as f:
            assert hashlib.file_digest(f, "sha256").hexdigest() == PARQUET_SHA
        d = (cache / "d.raw").read_bytes().split(b"\n")[:-1]
        s = pq.ParquetFile(cache / "s.parquet").read_row_group(0).to_pylist()
        for key in ("D", "S"):
            for row in pilot[key]:
                ix, repo, task, turns = row[:4]
                raw = json.loads(d[ix-1]) if key == "D" else s[ix]
                if key == "D":
                    ms = raw["messages"]
                    assert raw["id"] == pilot["versions"][key]["trajectory_prefix"] + task
                    assert raw["extra_info"]["instance_id"] == task and raw["extra_info"]["success"] is True and raw["extra_info"]["score"] == 1
                else:
                    ms = json.loads(raw["messages"])
                    assert raw["traj_id"] == task + pilot["versions"][key]["trajectory_suffix"]
                    assert raw["resolved"] is True and raw["instance_id"] == task
                assert sum(m["role"] == "assistant" for m in ms) == turns
                assert sum(m["role"] == "user" for m in ms) == 1
                pairs, multi, terminal = check_messages(ms, key)
                eligible = repo.lower() != "suor/funcy"
                entry = dict(source=key, index=ix, task_id=task, messages_sha256=digest(ms),
                             source_row_sha256=digest(raw), paired=pairs, multi_call_turns=multi,
                             terminal_without_tool=terminal, training_status="candidate" if eligible else "review_only")
                manifest.append(entry)
                if eligible and args.export_raw:
                    candidates.append({"source": key, "task_id": task, "raw": raw})
    assert len(manifest) == len({r["task_id"] for r in manifest}) == 20
    assert sum(r["training_status"] == "candidate" for r in manifest) == 19
    assert manifest == reference
    if args.export_raw:
        with args.export_raw.open("x", encoding="utf-8") as f:
            for row in candidates:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print("verified: 10 D + 10 S, 19 candidates, funcy review_only")


if __name__ == "__main__":
    main()

