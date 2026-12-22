# Markdown -> Word (.docx) with real Word formatting, standard library only.
# Headings (#..###### -> Heading 1-6 styles), bullet and numbered lists (real Word lists via numbering.xml),
# **bold**, *italic* / _italic_, `code` (monospace), [text](url) (text + url), and pipe tables (real Word tables with a
# bold header row and borders). Every other line becomes a normal paragraph. The wording is kept exactly.
# Usage: from mdword import write_docx; write_docx(markdown_text, "out.docx", draft_note=None)
import re, zipfile
from xml.sax.saxutils import escape

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_INLINE = re.compile(r"(\*\*[^*]+\*\*|__[^_]+__|\*[^*\s][^*]*\*|(?<![\w])_[^_\s][^_]*_(?![\w])|`[^`]+`|\[[^\]]+\]\([^)]+\))")

def _run(text, b=False, i=False, mono=False):
    rp = ("<w:b/>" if b else "") + ("<w:i/>" if i else "") + ('<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>' if mono else "")
    return f'<w:r>{"<w:rPr>" + rp + "</w:rPr>" if rp else ""}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'

def runs(text, b=False):
    out = []
    for part in _INLINE.split(text):
        if not part: continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4: out.append(_run(part[2:-2], b=True))
        elif part.startswith("__") and part.endswith("__") and len(part) > 4: out.append(_run(part[2:-2], b=True))
        elif part.startswith("`") and part.endswith("`") and len(part) > 2: out.append(_run(part[1:-1], b=b, mono=True))
        elif part.startswith("[") and "](" in part and part.endswith(")"):
            t, u = part[1:-1].split("](", 1); out.append(_run(f"{t} ({u})", b=b))
        elif len(part) > 2 and part[0] in "*_" and part[-1] == part[0]: out.append(_run(part[1:-1], b=b, i=True))
        else: out.append(_run(part, b=b))
    return "".join(out)

def _p(inner, style=None, num=None, lvl=0):
    ppr = (f'<w:pStyle w:val="{style}"/>' if style else "") + (f'<w:numPr><w:ilvl w:val="{lvl}"/><w:numId w:val="{num}"/></w:numPr>' if num else "")
    return f'<w:p>{"<w:pPr>" + ppr + "</w:pPr>" if ppr else ""}{inner}</w:p>'

def _cells(line):
    line = line.strip()
    if line.startswith("|"): line = line[1:]
    if line.endswith("|"): line = line[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", line)]

def _table(rows):
    n = max(len(r) for r in rows)
    grid = "".join('<w:gridCol w:w="%d"/>' % (9000 // n) for _ in range(n))
    trs = []
    for k, r in enumerate(rows):
        r = r + [""] * (n - len(r))
        hdr = '<w:trPr><w:tblHeader/></w:trPr>' if k == 0 else ""
        tcs = "".join(f'<w:tc><w:tcPr><w:tcW w:w="{9000 // n}" w:type="dxa"/></w:tcPr>{_p(runs(c.replace(chr(92) + "|", "|"), b=(k == 0)))}</w:tc>' for c in r)
        trs.append(f"<w:tr>{hdr}{tcs}</w:tr>")
    return (f'<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/><w:tblW w:w="0" w:type="auto"/></w:tblPr>'
            f'<w:tblGrid>{grid}</w:tblGrid>{"".join(trs)}</w:tbl>' + _p(""))

def body(md):
    lines = md.splitlines(); out = []; i = 0; nums = []   # nums: numId per numbered list (each list restarts at 1)
    cur_list = None
    while i < len(lines):
        ln = lines[i]
        if re.match(r"^\s*\|.*\|\s*$", ln) and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$", lines[i + 1]):
            rows = [_cells(ln)]; i += 2
            while i < len(lines) and re.match(r"^\s*\|.*\|\s*$", lines[i]): rows.append(_cells(lines[i])); i += 1
            out.append(_table(rows)); cur_list = None; continue
        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", ln)
        if m: out.append(_p(runs(m.group(2)), style=f"Heading{len(m.group(1))}")); cur_list = None; i += 1; continue
        m = re.match(r"^(\s*)[-*+]\s+(.*)$", ln)
        if m:
            out.append(_p(runs(m.group(2)), style="ListParagraph", num=1, lvl=min(len(m.group(1).expandtabs(4)) // 2, 8))); cur_list = "b"; i += 1; continue
        m = re.match(r"^(\s*)\d+[.)]\s+(.*)$", ln)
        if m:
            if cur_list != "n": nums.append(len(nums) + 2); cur_list = "n"
            out.append(_p(runs(m.group(2)), style="ListParagraph", num=nums[-1], lvl=min(len(m.group(1).expandtabs(4)) // 2, 8))); i += 1; continue
        if re.match(r"^\s*(-{3,}|\*{3,}|_{3,})\s*$", ln): out.append(_p("")); cur_list = None; i += 1; continue
        cur_list = None; i += 1
        if ln.strip(): out.append(_p(runs(ln.strip())))
    return "".join(out), nums

STYLES = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="%s">'
  '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="22"/></w:rPr></w:rPrDefault>'
  '<w:pPrDefault><w:pPr><w:spacing w:after="120"/></w:pPr></w:pPrDefault></w:docDefaults>'
  '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
  + "".join(f'<w:style w:type="paragraph" w:styleId="Heading{k}"><w:name w:val="heading {k}"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/>'
            f'<w:pPr><w:keepNext/><w:spacing w:before="240" w:after="80"/><w:outlineLvl w:val="{k-1}"/></w:pPr><w:rPr><w:b/><w:color w:val="0F6CBD"/><w:sz w:val="{max(22, 36 - 4*(k-1))}"/></w:rPr></w:style>' for k in range(1, 7))
  + '<w:style w:type="paragraph" w:styleId="ListParagraph"><w:name w:val="List Paragraph"/><w:basedOn w:val="Normal"/><w:pPr><w:ind w:left="720"/><w:spacing w:after="40"/></w:pPr></w:style>'
  '<w:style w:type="table" w:styleId="TableGrid"><w:name w:val="Table Grid"/><w:tblPr><w:tblBorders>'
  + "".join(f'<w:{e} w:val="single" w:sz="4" w:space="0" w:color="A0A0A0"/>' for e in ("top", "left", "bottom", "right", "insideH", "insideV"))
  + '</w:tblBorders><w:tblCellMar><w:left w:w="100" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style></w:styles>') % W

def _numbering(nums):
    def lvls(fmt):
        return "".join(f'<w:lvl w:ilvl="{k}"><w:start w:val="1"/><w:numFmt w:val="{fmt}"/><w:lvlText w:val="{"•" if fmt == "bullet" else "%" + str(k + 1) + "."}"/>'
                       f'<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="{720 + 360*k}" w:hanging="360"/></w:pPr></w:lvl>' for k in range(9))
    x = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering xmlns:w="{W}">'
         f'<w:abstractNum w:abstractNumId="0">{lvls("bullet")}</w:abstractNum><w:abstractNum w:abstractNumId="1">{lvls("decimal")}</w:abstractNum>'
         '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>')
    for n in nums:
        x += f'<w:num w:numId="{n}"><w:abstractNumId w:val="1"/><w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>'
    return x + "</w:numbering>"

def write_docx(md, out, draft_note=None):
    b, nums = body(md)
    if draft_note: b = _p(_run(draft_note, b=True)) + b
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                   '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
                   '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/_rels/document.xml.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
                   '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/></Relationships>')
        z.writestr("word/styles.xml", STYLES)
        z.writestr("word/numbering.xml", _numbering(nums))
        z.writestr("word/document.xml", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="{W}"><w:body>{b}'
                   '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/></w:sectPr></w:body></w:document>')
