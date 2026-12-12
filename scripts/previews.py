import csv
import io
from html import escape as esc
from zipfile import ZIP_DEFLATED, ZipFile

import markdown
import openpyxl
from model import OUT as out
from model import ROOT

base = "".join(
    (ROOT / "design_system" / name).read_text()
    for name in ("tokens.css", "previews.css")
)
pages = {
    "index": "Files",
    "report": "Report",
    "workbook": "Workbook",
    "methodology": "Methodology",
}


def save(key, content):
    nav = "".join(
        f'<a href="{k}.html"'
        + (' aria-current="page"' if k == key else "")
        + ">"
        + v
        + "</a>"
        for k, v in pages.items()
    )
    (out / f"{key}.html").write_text(
        f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NAS | {pages[key]}</title><style>{base}</style><body><nav><strong>NAS &nbsp; / &nbsp; OSLO BØRS</strong>{nav}<a href="https://github.com/smakosh/airline-money">GitHub ↗</a></nav><main>{content}</main></body></html>'
    )


def value(v):
    if v is None:
        return ""
    s = esc(str(v))
    if s.startswith("https://"):
        return f'<a href="{s}" target="_blank" rel="noopener">Source ↗</a>'
    return s


def grid(rows):
    return (
        '<div class="grid"><table><thead><tr>'
        + "".join("<th>" + value(c) + "</th>" for c in rows[0])
        + "</tr></thead><tbody>"
        + "".join(
            "<tr>" + "".join("<td>" + value(c) + "</td>" for c in row) + "</tr>"
            for row in rows[1:]
        )
        + "</tbody></table></div>"
    )


def display(c, f):
    data = c.value
    if isinstance(data, float):
        fmt = c.number_format.split(";")[0]
        if "%" in fmt:
            data = f"{data:.2%}"
        elif "0.0" in fmt:
            data = f"{data:,.{len(fmt.split('.')[-1])}f}"
        elif fmt == "#,##0":
            data = f"{data:,.0f}"
        else:
            data = f"{data:,.6f}".rstrip("0").rstrip(".")
    if f.data_type == "f":
        return f'<td class="formula" title="{esc(f.value)}">{value(data)}</td>'
    return "<td>" + value(data) + "</td>"


def render_book():
    b = openpyxl.load_workbook(out / "NAS.xlsx", read_only=True, data_only=True)
    fb = openpyxl.load_workbook(out / "NAS.xlsx", read_only=True)
    options = "".join(
        f'<option value="{i}">{esc(s.title)}</option>' for i, s in enumerate(b)
    )
    content = f"""<h1>Quarterly calculations</h1><p>Read-only preview of all {len(b.sheetnames)} sheets. Hover over blue numbers to inspect the Excel formulas.</p><div class="row"><select aria-label="Worksheet" id="sheet">{options}</select><input id="filter" type="search" placeholder="Filter this sheet" aria-label="Filter this sheet"><a class="download" href="NAS.xlsx" download>Excel workbook ↓</a></div>"""
    for i, s in enumerate(b):
        rows = list(s.rows)
        formulas = list(fb[s.title].rows)
        content += (
            f'<section id="tab{i}"'
            + (" hidden" if i else "")
            + "><h2>"
            + esc(s.title)
            + "</h2><p>"
            + value(rows[1][0].value)
            + '</p><div class="grid"><table><thead><tr>'
            + "".join("<th>" + value(c.value) + "</th>" for c in rows[3])
            + "</tr></thead><tbody>"
        )
        content += "".join(
            "<tr>" + "".join(display(c, f) for c, f in zip(r, q)) + "</tr>"
            for r, q in zip(rows[4:], formulas[4:])
        )
        content += "</tbody></table></div></section>"
    b.close()
    fb.close()
    save(
        "workbook",
        content
        + """<script>
    const sheet=document.querySelector('#sheet'), search=document.querySelector('#filter')
    function apply(){const term=search.value.toLowerCase();document.querySelectorAll('#tab'+sheet.value+' tbody tr').forEach(row=>row.hidden=!row.textContent.toLowerCase().includes(term))}
    function show(){sheet.value=String(Math.max(0,Math.min(sheet.length-1,Number(location.hash.slice(1))||0)));document.querySelectorAll('section').forEach((el,i)=>el.hidden=i!==sheet.selectedIndex);search.value='';apply()}
    sheet.onchange=()=>location.hash=sheet.value;onhashchange=show;search.oninput=apply;show()
    </script>""",
    )


def render_readme():
    html = markdown.markdown(
        (ROOT / "README.md").read_text(), extensions=["tables", "fenced_code"]
    )
    html = (
        html.replace(
            'href="https://smakosh.github.io/airline-money/"', 'href="report.html"'
        )
        .replace('href="https://smakosh.github.io/airline-money/output/', 'href="')
        .replace('href="output/', 'href="')
        .replace('href="data/', 'href="../data/')
        .replace("<table>", '<div class="grid"><table>')
        .replace("</table>", "</table></div>")
        .replace(
            'href="NAS-study.zip"',
            'href="https://smakosh.github.io/airline-money/output/NAS-study.zip"',
        )
    )
    save("methodology", "<article>" + html + "</article>")


def contents():
    entries = ["README.md", "PLAN.md", "requirements.txt", "index.html"]
    for folder, patterns in {
        "data": ["*.csv"],
        "scripts": ["*.py", "*.cjs"],
        "design_system": ["*.css", "*.html", "README.md", "tools/*.py"],
        "output": ["*.csv", "results.json", "*.html", "NAS.xlsx", "audit.txt"],
    }.items():
        for pattern in patterns:
            for path in sorted((ROOT / folder).glob(pattern)):
                if path.name != "nas.csv":
                    entries.append(path.relative_to(ROOT).as_posix())
    return entries


def render_files(entries):
    content = f"""<h1>Norwegian Air Shuttle</h1><div class="row"><span class="eyebrow">Q1 2025 to Q3 2026 &nbsp; / &nbsp; {len(entries)} files</span><a class="download" href="NAS-study.zip" download>Research package ↓</a></div><div class="index">"""
    for dest, name, caption in [
        (
            "report.html",
            "Interactive report",
            "Compare the model with analysts and reported earnings.",
        ),
        (
            "workbook.html",
            "Calculation workbook",
            "Explore all 22 sheets, including 498 Excel formulas.",
        ),
        (
            "methodology.html",
            "Methodology",
            "Review the data, assumptions and limits of the backtest.",
        ),
        (
            "audit.txt",
            "Verification log",
            "Check the source records and the accounting totals.",
        ),
    ]:
        content += (
            f'<div class="entry"><a href="{dest}">{name}</a><p>{caption}</p></div>'
        )
    content += "</div><h2>Inside the research package</h2><p>Expand a file to read its contents. All previews run locally.</p>"
    for folder, label in [
        ("output", "Results"),
        ("data", "Source data"),
        ("scripts", "Analysis code"),
        ("design_system", "Report design"),
        ("", "Project notes"),
    ]:
        content += f"<h3>{label}</h3>"
        for path in entries:
            if (path.split("/")[0] if "/" in path else "") != folder:
                continue
            local = "../" + path
            if (
                path == "output/NAS.xlsx"
                or path.endswith(".html")
                and not path.startswith("design_system/")
            ):
                link = "workbook.html" if path.endswith("xlsx") else local
                block = f'<p><a href="{link}">Open browser preview</a></p>'
            else:
                raw = (ROOT / path).read_text()
                block = (
                    grid(list(csv.reader(io.StringIO(raw))))
                    if path.endswith(".csv")
                    else f"<pre>{esc(raw)}</pre>"
                )
            content += f'<details><summary>{esc(path)}</summary><a href="{local}" download>Save original file ↓</a>{block}</details>'
    save("index", content)


if __name__ == "__main__":
    entries = contents()
    render_book()
    render_readme()
    render_files(entries)
    with ZipFile(
        out / "NAS-study.zip", "w", compression=ZIP_DEFLATED, compresslevel=9
    ) as archive:
        for path in entries:
            archive.write(ROOT / path, "NAS-study/" + path)
    print(f"Generated browser previews and packaged {len(entries)} study files.")
