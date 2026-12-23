"""Pack a snapshot directory into a reproducible .tar.gz.

    python3 scripts/pack_snapshot.py <snapshot dir> <out.tar.gz> [--mtime YYYY-MM-DD]

The archive holds one top-level directory named like the snapshot dir. Entries are sorted by
path; every entry has the same mtime (default: the manifest's `snapshot_date`, 00:00 UTC),
owner root/root (uid/gid 0), mode 0755 for directories and 0644 for files; the gzip header has
mtime 0 and no file name. The same directory therefore always packs to the same bytes.
"""

from __future__ import annotations

import argparse
import datetime as dt
import gzip
import io
import json
import tarfile
from pathlib import Path


def pack(src: Path, out: Path, mtime: int) -> None:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.GNU_FORMAT) as tar:
        paths = [src] + sorted(src.rglob("*"), key=lambda p: p.relative_to(src).as_posix())
        for path in paths:
            name = (Path(src.name) / path.relative_to(src)).as_posix()
            info = tarfile.TarInfo(name)
            info.mtime, info.uid, info.gid, info.uname, info.gname = mtime, 0, 0, "root", "root"
            if path.is_dir():
                info.type, info.mode = tarfile.DIRTYPE, 0o755
                tar.addfile(info)
            else:
                data = path.read_bytes()
                info.mode, info.size = 0o644, len(data)
                tar.addfile(info, io.BytesIO(data))
    with open(out, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=9) as gz:
        gz.write(buf.getvalue())


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("src", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--mtime", type=dt.date.fromisoformat)
    args = parser.parse_args()
    day = args.mtime or dt.date.fromisoformat(json.loads((args.src / "manifest.json").read_text())["snapshot_date"])
    pack(args.src, args.out, int(dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc).timestamp()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
