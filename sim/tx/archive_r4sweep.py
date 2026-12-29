"""Publish a validated klt batch envelope and make its archived paths portable."""

import argparse
import json
from pathlib import Path


def batch_document(source, record):
    data = json.loads(source.read_text())
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ValueError("expected a klt batch schema version 1 object")
    error = data.get("error")
    if source.name == "envelope.stdout.txt" and isinstance(error, dict) and isinstance(error.get("message"), str):
        return data
    requests = data.get("requests")
    if not isinstance(requests, list) or data.get("request_count", len(requests)) != len(requests):
        raise ValueError("invalid batch request list")
    batch = f"sim/tx/records/{record.name}/batch"
    for item in requests:
        if not isinstance(item, dict) or not isinstance(item.get("request"), str):
            raise ValueError("invalid batch request entry")
        item["request"] = Path(item["request"]).name
        for field in ("dir", "report", "expected_report"):
            value = item.get(field)
            if value is not None:
                if not isinstance(value, str):
                    raise ValueError(f"{item['request']}: invalid {field} path")
                # Older klt versions prefix these paths with the checkout location.
                _, separator, relative = f"/{value}".rpartition(f"/{batch}/")
                if not separator or not relative or ".." in Path(relative).parts:
                    raise ValueError(f"{item['request']}: {field} is outside the archived batch")
                item[field] = f"{batch}/{relative}"
    return data


def publish(path, data):
    pending = path.with_suffix(".json.tmp")
    pending.write_text(json.dumps(data, indent=2) + "\n")
    pending.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    record = parser.parse_args().record
    stdout = record / "envelope.stdout.txt"
    manifest = record / "batch" / "set-manifest.json"

    errors = []
    if manifest.exists():
        try:
            data = batch_document(manifest, record)
        except (ValueError, TypeError) as error:
            manifest.rename(manifest.with_suffix(".invalid.txt"))
            errors.append(f"batch manifest retained as set-manifest.invalid.txt: {error}")
        else:
            publish(manifest, data)
    try:
        data = batch_document(stdout, record)
    except (ValueError, TypeError) as error:
        errors.append(f"no envelope published; see envelope.stdout.txt: {error}")
    else:
        publish(record / "envelope.json", data)
        stdout.unlink()

    for error in errors:
        print(error)
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(main())
