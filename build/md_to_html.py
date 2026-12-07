#!/usr/bin/env python3
"""Minimal Markdown -> HTML converter for the IPU guide (headings, tables, code, lists, bold, links)."""
import html, re, sys

src, dst = sys.argv[1], sys.argv[2]
lines = open(src, encoding="utf-8").read().splitlines()

def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*([^*\s][^*]*)\*(?!\w)", r"<em>\1</em>", t)
    t = re.sub(r"(https?://[^\s<)]+)", r'<a href="\1">\1</a>', t)
    return t

out, i, list_stack = [], 0, []

def close_lists(level=-1):
    while list_stack and list_stack[-1][0] > level:
        out.append(f"</{list_stack.pop()[1]}>")

while i < len(lines):
    line = lines[i]
    s = line.strip()
    if s.startswith("```"):
        lang = s[3:].strip()
        i += 1
        code = []
        while i < len(lines) and not lines[i].strip().startswith("```"):
            code.append(lines[i])
            i += 1
        indent = min((len(c) - len(c.lstrip()) for c in code if c.strip()), default=0)
        body = html.escape("\n".join(c[indent:] for c in code))
        out.append(f'<pre data-language="{lang or "text"}"><code>{body}</code></pre>')
        i += 1
        continue
    if not s:
        if not (i + 1 < len(lines) and re.match(r"^\s*([-*]|\d+\.)\s", lines[i + 1])):
            close_lists()
        i += 1
        continue
    if s == "---":
        close_lists(); out.append("<hr/>"); i += 1; continue
    m = re.match(r"^(#{1,6})\s+(.*)", s)
    if m:
        close_lists()
        n = len(m.group(1))
        out.append(f"<h{n}>{inline(m.group(2))}</h{n}>"); i += 1; continue
    if s.startswith("|"):
        close_lists()
        rows = []
        while i < len(lines) and lines[i].strip().startswith("|"):
            rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
            i += 1
        out.append("<table><tbody>")
        for r_i, r in enumerate(rows):
            if r_i == 1 and all(re.fullmatch(r":?-+:?", c) for c in r):
                continue
            tag = "th" if r_i == 0 else "td"
            out.append("<tr>" + "".join(f"<{tag}>{inline(c)}</{tag}>" for c in r) + "</tr>")
        out.append("</tbody></table>")
        continue
    m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)", line)
    if m:
        level = len(m.group(1)) // 2
        kind = "ol" if m.group(2)[0].isdigit() else "ul"
        if list_stack and list_stack[-1][0] == level and list_stack[-1][1] != kind:
            close_lists(level - 1)
        close_lists(level)
        if not list_stack or list_stack[-1][0] < level:
            start = int(m.group(2)[:-1]) if kind == "ol" else 1
            list_stack.append((level, kind)); out.append(f'<{kind} start="{start}">' if start > 1 else f"<{kind}>")
        out.append(f"<li>{inline(m.group(3))}</li>"); i += 1; continue
    if list_stack and line.startswith("   ") and out and out[-1].endswith("</li>"):
        out[-1] = out[-1][:-5] + "<br/>" + inline(s) + "</li>"; i += 1; continue
    close_lists()
    para = [s]
    i += 1
    while i < len(lines) and lines[i].strip() and not re.match(r"^\s*(#|\||```|[-*]\s|\d+\.\s|---)", lines[i]):
        para.append(lines[i].strip()); i += 1
    out.append("<p>" + "<br/>".join(inline(p) for p in para) + "</p>")
close_lists()

css = """body{font-family:-apple-system,Segoe UI,Arial,sans-serif;max-width:900px;margin:2em auto;line-height:1.5}
table{border-collapse:collapse;margin:1em 0}th,td{border:1px solid #bbb;padding:6px 10px;text-align:left;vertical-align:top}
th{background:#f0f0f0}pre{background:#f5f5f5;border:1px solid #ddd;padding:10px;overflow:auto}
code{font-family:Menlo,Consolas,monospace;font-size:90%}
@media print{body{margin:0;max-width:none;font-size:11pt}pre{white-space:pre-wrap;word-break:break-all;font-size:8.5pt}h2{page-break-after:avoid}h3,table,tr{page-break-inside:avoid}h3{page-break-after:avoid}}"""
open(dst, "w", encoding="utf-8").write(
    f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>IPU Usage Export - User Guide</title><style>{css}</style></head><body>\n"
    + "\n".join(out) + "\n</body></html>\n")
print("wrote", dst)
