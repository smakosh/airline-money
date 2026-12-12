import argparse
import csv
import hashlib
import subprocess
from concurrent.futures import ThreadPoolExecutor

from model import DATA, ROOT, load

RAW = ROOT / "raw"


def entries():
    for r in load("sources"):
        yield r["file"], r["source"]
    for r in load("filings"):
        yield f"nas/{r['period']}.pdf", r["pdf"]
        yield f"nas/{r['period']}.html", r["release"]
    for r in load("jet"):
        yield "oil/" + r["issue_date"].replace("-", "") + ".pdf", r["source"]
    for r in load("consensus"):
        yield "analysts/" + r["quarter"] + ".pdf", r["source"]


def cache(item):
    filename, url = item
    p = RAW / filename
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        if filename == "prices.json":
            raise FileNotFoundError(
                "The frozen Euronext table is missing. Use data/reactions.csv for the offline study."
            )
        temporary = p.with_suffix(p.suffix + ".part")
        subprocess.run(
            ["curl", "-fsSL", "--max-time", "60", "--retry", "2", url, "-o", temporary],
            check=True,
        )
        if filename.endswith(".pdf") and temporary.read_bytes()[:4] != b"%PDF":
            raise ValueError(url)
        temporary.replace(p)
    if p.suffix == ".pdf":
        subprocess.run(["pdftotext", "-layout", p, p.with_suffix(".txt")], check=True)
    return {
        "local_file": filename,
        "source": url,
        "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
    }


def check(files):
    with (DATA / "archive.csv").open() as f:
        manifest = list(csv.DictReader(f))
    if files != manifest:
        bad = [r["local_file"] for r in files if r not in manifest]
        raise ValueError(
            f"Raw data differ from the frozen source manifest. Check {bad}"
        )
    print(f"{len(files)} archived inputs match SHA-256.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    with ThreadPoolExecutor(3) as pool:
        files = list(pool.map(cache, entries()))
    if args.verify:
        check(files)
    else:
        with (DATA / "archive.csv").open("x", newline="") as f:
            w = csv.DictWriter(f, lineterminator="\n", fieldnames=files[0])
            w.writeheader()
            w.writerows(files)
