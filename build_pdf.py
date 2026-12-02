"""Build the PDF manual from the same Markdown files MkDocs uses (single source)."""
import re, subprocess, yaml, pathlib, sys
root = pathlib.Path(__file__).parent
cfg = yaml.safe_load(open(root / "mkdocs.yml"))
files = []
def walk(items):
    for it in items:
        for _, v in it.items():
            walk(v) if isinstance(v, list) else files.append(v)
walk(cfg["nav"])

def convert(md, path):
    # admonitions -> blockquotes with a bold label
    out, lines, i = [], md.splitlines(), 0
    while i < len(lines):
        m = re.match(r'^!!!\s+(\w+)(?:\s+"(.*)")?', lines[i])
        if m:
            label = m.group(2) or m.group(1).capitalize()
            body = []; i += 1
            while i < len(lines) and (lines[i].startswith("    ") or not lines[i].strip()):
                if lines[i].strip(): body.append(lines[i][4:])
                i += 1
            out.append(f"> **{label}:** " + " ".join(body)); out.append("")
            continue
        out.append(lines[i]); i += 1
    md = "\n".join(out)
    # PDF: use the italic "Figure N." line as the real caption, so it is not printed twice
    md = re.sub(r'!\[[^\]]*\]\(([^)]+)\)(\{[^}]*\})?\s*\n\s*\n\*(Figure \d+\.[^*]+)\*',
                lambda m: f"![{re.sub(r'^Figure \d+\.\s*', '', m.group(3))}]({m.group(1)}){m.group(2) or ''}", md)
    # fix image paths so pandoc finds them from the project root
    base = (root / "docs" / path).parent
    md = re.sub(r'\]\((?!http)([^)]+\.png)\)',
                lambda m: "](" + str((base / m.group(1)).resolve()) + ")", md)
    md = re.sub(r'\{\s*width="(\d+)"\s*\}', lambda m: '{width=%.1fin}' % (int(m.group(1))/110), md)
    # internal .md links -> plain text in print
    md = re.sub(r'\[([^\]]+)\]\((?!http)[^)]+\.md\)', r'\1', md)
    md = re.sub(r'^# ', '\\\\newpage\n\n# ', md, count=1, flags=re.M)
    return md

combined = "\n\n".join(convert((root/"docs"/f).read_text(), f) for f in files)
(root / "build").mkdir(exist_ok=True)
src = root / "build" / "manual-combined.md"
src.write_text(combined)
cmd = ["pandoc", str(src), "-o", str(root/"build"/"SC-Registry-User-Manual.pdf"),
       "--pdf-engine=xelatex", "--toc", "-V", "mainfont=Liberation Sans",
       "-V", "geometry:a4paper,top=0.8in,bottom=0.8in,right=0.8in,left=1.3in",
       "-V", "fontsize=11pt", "-V", "linestretch=1.15", "-V", "colorlinks=true",
       "-M", f"title={cfg['site_name']}", "-M", f"author={cfg['site_author']}",
       "-M", "date=December 2026"]
print("Pages in order:", ", ".join(files))
print(" ".join(cmd))
r = subprocess.run(cmd, capture_output=True, text=True)
print(r.stdout, r.stderr); sys.exit(r.returncode)
