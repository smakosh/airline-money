import json

from model import OUT, ROOT


def render(data):
    design = ROOT / "design_system"
    template = (design / "report.html").read_text()
    css = (design / "tokens.css").read_text()
    values = json.dumps(
        data, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).replace("<", r"\u003c")
    doc = template.replace("@tokens", css).replace("@data", values)
    (OUT / "report.html").write_text(doc.replace("@files", ""))
    (ROOT / "index.html").write_text(doc.replace("@files", "output/"))


if __name__ == "__main__":
    render(json.loads((OUT / "results.json").read_text()))
