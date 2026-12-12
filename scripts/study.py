import argparse

from audit import audit
from evaluate import evaluate
from report import render

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--excel", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError(
            "Run without -O so the accounting and date checks are active."
        )
    data = evaluate()
    print("\n".join(audit(data)))
    render(data)
    if args.excel:
        from workbook import build

        print(build(data))
