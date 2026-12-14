# -*- coding: utf-8 -*-
"""按《附件26 毕业设计（论文）撰写格式》生成论文 DOCX。

格式要点：
- A4，上下左右页边距 2.2 cm
- 正文五号宋体、首行缩进 2 字符、两端对齐、1.5 倍行距，英文 Times New Roman
- 一级标题四号宋体加粗居中；二、三级标题小四宋体加粗
- 图表标题五号宋体加粗居中，表内文字小五号宋体居中，表注小五号
- 封面、摘要与目录用罗马数字页码，正文用阿拉伯数字，底部居中
"""
import json
import os
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

import content_front as F
import content_mid as M
import content_end as E

BLOCKS = F.FRONT + M.MID + E.END

CN_FONT = "宋体"
EN_FONT = "Times New Roman"
MONO_FONT = "Consolas"

COVER_DATE = "2026 年 12 月 5 日"
CONTENT_W = 16.4  # 正文可用宽度 cm
OUT = "基于YOLOv8与多模态输入的智能菜谱小程序设计与实现.docx"
TOC_JSON = "toc_pages.json"


# ---------------------------------------------------------------- 基础工具
def set_run_font(run, cn=CN_FONT, en=EN_FONT, size=10.5, bold=False, italic=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = RGBColor(0, 0, 0)
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rFonts.get(qn(attr)) is not None:
            del rFonts.attrib[qn(attr)]
    rFonts.set(qn("w:ascii"), en)
    rFonts.set(qn("w:hAnsi"), en)
    rFonts.set(qn("w:eastAsia"), cn)
    rFonts.set(qn("w:cs"), en)
    return run


def style_fonts(style, cn=CN_FONT, en=EN_FONT, size=10.5, bold=False):
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = RGBColor(0, 0, 0)
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rFonts.get(qn(attr)) is not None:
            del rFonts.attrib[qn(attr)]
    rFonts.set(qn("w:ascii"), en)
    rFonts.set(qn("w:hAnsi"), en)
    rFonts.set(qn("w:eastAsia"), cn)
    rFonts.set(qn("w:cs"), en)


def set_first_line_indent(paragraph, chars=2, size=10.5):
    pPr = paragraph._p.get_or_add_pPr()
    ind = pPr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        pPr.append(ind)
    ind.set(qn("w:firstLineChars"), str(int(chars * 100)))
    ind.set(qn("w:firstLine"), str(int(chars * size * 20)))


def add_page_field(paragraph, size=10.5):
    run = paragraph.add_run()
    set_run_font(run, size=size)
    r = run._r
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE  \\* MERGEFORMAT "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t")
    txt.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    for el in (fld_begin, instr, fld_sep, txt, fld_end):
        r.append(el)


SECTION_ORDER = [
    "w:footnotePr", "w:endnotePr", "w:type", "w:pgSz", "w:pgMar", "w:paperSrc",
    "w:pgBorders", "w:lnNumType", "w:pgNumType", "w:cols", "w:formProt", "w:vAlign",
    "w:noEndnote", "w:titlePg", "w:textDirection", "w:bidi", "w:rtlGutter",
    "w:docGrid", "w:printerSettings", "w:sectPrChange",
]


def set_page_numbering(section, fmt=None, start=None):
    sectPr = section._sectPr
    pgNumType = sectPr.find(qn("w:pgNumType"))
    if pgNumType is None:
        pgNumType = OxmlElement("w:pgNumType")
        # 按 OOXML 顺序插入
        idx = SECTION_ORDER.index("w:pgNumType")
        inserted = False
        for child in list(sectPr):
            tag = child.tag.split("}")[-1]
            try:
                cidx = SECTION_ORDER.index("w:" + tag)
            except ValueError:
                continue
            if cidx > idx:
                child.addprevious(pgNumType)
                inserted = True
                break
        if not inserted:
            sectPr.append(pgNumType)
    if fmt:
        pgNumType.set(qn("w:fmt"), fmt)
    if start is not None:
        pgNumType.set(qn("w:start"), str(start))


def clear_paragraph(paragraph):
    for child in list(paragraph._p):
        if child.tag == qn("w:pPr"):
            continue
        paragraph._p.remove(child)


def page_break_runs(paragraph):
    pPr = paragraph._p.get_or_add_pPr()
    pPr.append(OxmlElement("w:pageBreakBefore"))


# ---------------------------------------------------------------- 表格
def add_table(doc, caption, headers, rows, note, widths):
    # 标题（表上方，五号宋体加粗居中）
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(12)
    cap.paragraph_format.space_after = Pt(4)
    cap.paragraph_format.line_spacing = 1.5
    cap.paragraph_format.keep_with_next = True
    set_run_font(cap.add_run(caption), size=10.5, bold=True)

    ncol = len(headers)
    if len(widths) != ncol:
        widths = [CONTENT_W / ncol] * ncol
    total = sum(widths)
    if abs(total - CONTENT_W) > 0.05:
        widths = [w * CONTENT_W / total for w in widths]

    table = doc.add_table(rows=1 + len(rows), cols=ncol)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    # 固定列宽
    tblPr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    tblW = tblPr.find(qn("w:tblW"))
    if tblW is None:
        tblW = OxmlElement("w:tblW")
        tblPr.append(tblW)
    tblW.set(qn("w:type"), "dxa")
    tblW.set(qn("w:w"), str(int(sum(widths) * 567)))

    data = [headers] + rows
    for r_idx, row_data in enumerate(data):
        row = table.rows[r_idx]
        trPr = row._tr.get_or_add_trPr()
        # 禁止行跨页断裂
        cantSplit = OxmlElement("w:cantSplit")
        trPr.append(cantSplit)
        if r_idx == 0:
            th = OxmlElement("w:tblHeader")
            trPr.append(th)
        for c_idx, value in enumerate(row_data):
            cell = row.cells[c_idx]
            cell.width = Cm(widths[c_idx])
            tcPr = cell._tc.get_or_add_tcPr()
            vAlign = OxmlElement("w:vAlign")
            vAlign.set(qn("w:val"), "center")
            tcPr.append(vAlign)
            para = cell.paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.paragraph_format.space_before = Pt(1)
            para.paragraph_format.space_after = Pt(1)
            para.paragraph_format.line_spacing = 1.3
            set_run_font(para.add_run(str(value)), size=9, bold=(r_idx == 0))
    # 表格网格列宽同步
    for c_idx, w in enumerate(widths):
        table.columns[c_idx].width = Cm(w)

    if note:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(10)
        p.paragraph_format.line_spacing = 1.3
        set_run_font(p.add_run(note), size=9)


def add_figure(doc, path, caption, width_cm):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.keep_with_next = True
    run = p.add_run()
    run.add_picture(path, width=Cm(width_cm))

    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(0)
    cap.paragraph_format.space_after = Pt(10)
    cap.paragraph_format.line_spacing = 1.5
    set_run_font(cap.add_run(caption), size=10.5, bold=True)


def add_code(doc, code):
    for line in code.split("\n"):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.left_indent = Cm(0.4)
        run = p.add_run(line if line else " ")
        set_run_font(run, cn=MONO_FONT, en=MONO_FONT, size=9)
        t = run._r.find(qn("w:t"))
        if t is not None:
            t.set(qn("xml:space"), "preserve")


# ---------------------------------------------------------------- 文档骨架
def setup_document():
    doc = Document()
    # 默认字体
    normal = doc.styles["Normal"]
    style_fonts(normal, size=10.5)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)

    # 一级标题：四号宋体加粗居中，段前分页
    h1 = doc.styles["Heading 1"]
    style_fonts(h1, size=14, bold=True)
    h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h1.paragraph_format.space_before = Pt(6)
    h1.paragraph_format.space_after = Pt(18)
    h1.paragraph_format.line_spacing = 1.5
    h1.paragraph_format.keep_with_next = True
    h1.paragraph_format.page_break_before = True

    # 二级标题：小四宋体加粗
    h2 = doc.styles["Heading 2"]
    style_fonts(h2, size=12, bold=True)
    h2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    h2.paragraph_format.space_before = Pt(12)
    h2.paragraph_format.space_after = Pt(6)
    h2.paragraph_format.line_spacing = 1.5
    h2.paragraph_format.keep_with_next = True

    # 三级标题：小四宋体加粗
    h3 = doc.styles["Heading 3"]
    style_fonts(h3, size=12, bold=True)
    h3.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    h3.paragraph_format.space_before = Pt(9)
    h3.paragraph_format.space_after = Pt(4)
    h3.paragraph_format.line_spacing = 1.5
    h3.paragraph_format.keep_with_next = True

    # 页面设置：A4，页边距 2.2 cm
    sec = doc.sections[0]
    sec.page_width = Cm(21)
    sec.page_height = Cm(29.7)
    for side in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
        setattr(sec, side, Cm(2.2))
    sec.footer_distance = Cm(1.3)
    sec.header_distance = Cm(1.2)
    return doc


def cover(doc):
    def blank(n=1, size=10.5):
        for _ in range(n):
            p = doc.add_paragraph()
            p.paragraph_format.line_spacing = 1.5
            set_run_font(p.add_run(""), size=size)

    blank(2)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)
    set_run_font(p.add_run(F.COVER[0][1]), size=26, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)
    set_run_font(p.add_run(F.COVER[1][1]), size=22, bold=True)

    blank(4)

    # 字段区：无边框表格 + 取值单元格下框线，避免“填空下划线”换行错位
    rows = F.COVER_FIELDS
    table = doc.add_table(rows=len(rows), cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = [3.6, 9.4]
    tblPr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:type"), "dxa")
    tblW.set(qn("w:w"), str(int(sum(widths) * 567)))
    tblPr.append(tblW)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "none")
        borders.append(el)
    tblPr.append(borders)

    for i, (label, value) in enumerate(rows):
        row = table.rows[i]
        c_label, c_value = row.cells[0], row.cells[1]
        c_label.width = Cm(widths[0])
        c_value.width = Cm(widths[1])
        # 单元格边距
        for cell in (c_label, c_value):
            tcPr = cell._tc.get_or_add_tcPr()
            mar = OxmlElement("w:tcMar")
            for side, v in (("top", "0.16"), ("bottom", "0.16"), ("left", "0.10"), ("right", "0.10")):
                el = OxmlElement("w:" + side)
                el.set(qn("w:w"), str(int(float(v) * 567)))
                el.set(qn("w:type"), "dxa")
                mar.append(el)
            tcPr.append(mar)

        # 取值单元格下框线
        tcPr = c_value._tc.get_or_add_tcPr()
        tcBorders = OxmlElement("w:tcBorders")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:space"), "0")
        bottom.set(qn("w:color"), "000000")
        tcBorders.append(bottom)
        tcPr.append(tcBorders)

        pl = c_label.paragraphs[0]
        pl.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        pl.paragraph_format.line_spacing = 1.15
        set_run_font(pl.add_run(label + "："), size=14)

        pv = c_value.paragraphs[0]
        pv.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pv.paragraph_format.line_spacing = 1.15
        if value:
            size = 12.5 if len(value) > 20 else 14
            set_run_font(pv.add_run(value), size=size, bold=False)

    blank(5)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1.5
    set_run_font(p.add_run(COVER_DATE), size=14)


def abstract(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(14)
    set_run_font(p.add_run("摘　要"), size=14, bold=True)

    body = doc.add_paragraph()
    body.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    body.paragraph_format.line_spacing = 1.5
    set_first_line_indent(body, 2, 10.5)
    set_run_font(body.add_run(F.ABSTRACT), size=10.5)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(10)
    set_first_line_indent(p, 2, 10.5)
    set_run_font(p.add_run("关键词："), size=10.5, bold=True)
    set_run_font(p.add_run(F.KEYWORDS.replace("关键词：", "")), size=10.5)


def toc(doc, numbers):
    # 分页后输出目录
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(14)
    page_break_runs(p)
    set_run_font(p.add_run("目　录"), size=14, bold=True)

    entries = toc_entries()
    for level, title in entries:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        if level == 2:
            p.paragraph_format.left_indent = Cm(0.74)
        p.paragraph_format.tab_stops.add_tab_stop(
            Cm(CONTENT_W), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        set_run_font(p.add_run(title), size=10.5)
        set_run_font(p.add_run("\t" + numbers.get(title, "")), size=10.5)


def toc_entries():
    entries = [(1, "摘要")]
    for blk in BLOCKS:
        kind = blk[0]
        if kind in ("h1", "h1_first"):
            entries.append((1, blk[1]))
        elif kind == "h2":
            entries.append((2, blk[1]))
    for tail in ("参考文献", "附　录", "AI工具使用说明", "致　谢"):
        entries.append((1, tail))
    return entries


def body(doc):
    for blk in BLOCKS:
        kind = blk[0]
        if kind in ("h1", "h1_first"):
            p = doc.add_paragraph(style="Heading 1")
            if kind == "h1_first":
                p.paragraph_format.page_break_before = False
            set_run_font(p.add_run(blk[1]), size=14, bold=True)
        elif kind == "h2":
            p = doc.add_paragraph(style="Heading 2")
            set_run_font(p.add_run(blk[1]), size=12, bold=True)
        elif kind == "h3":
            p = doc.add_paragraph(style="Heading 3")
            set_run_font(p.add_run(blk[1]), size=12, bold=True)
        elif kind == "p":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing = 1.5
            set_first_line_indent(p, 2, 10.5)
            set_run_font(p.add_run(blk[1]), size=10.5)
        elif kind == "fig":
            add_figure(doc, blk[1], blk[2], blk[3])
        elif kind == "tab":
            add_table(doc, blk[1], blk[2], blk[3], blk[4], blk[5])
        elif kind == "code":
            add_code(doc, blk[1])
        else:
            raise ValueError("未知块类型: %r" % (kind,))


def references(doc):
    p = doc.add_paragraph(style="Heading 1")
    set_run_font(p.add_run("参考文献"), size=14, bold=True)
    for i, ref in enumerate(E.REFERENCES, 1):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.left_indent = Cm(0.9)
        p.paragraph_format.first_line_indent = Cm(-0.9)
        set_run_font(p.add_run("[%d] " % i), size=10.5)
        set_run_font(p.add_run(ref), size=10.5)


def appendix(doc):
    p = doc.add_paragraph(style="Heading 1")
    set_run_font(p.add_run("附　录"), size=14, bold=True)
    for blk in E.CODE_APPENDIX:
        kind = blk[0]
        if kind == "h3":
            p = doc.add_paragraph(style="Heading 3")
            set_run_font(p.add_run(blk[1]), size=12, bold=True)
        elif kind == "p":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing = 1.5
            set_first_line_indent(p, 2, 10.5)
            set_run_font(p.add_run(blk[1]), size=10.5)
        elif kind == "code":
            add_code(doc, blk[1])


def closing(doc):
    p = doc.add_paragraph(style="Heading 1")
    set_run_font(p.add_run("AI工具使用说明"), size=14, bold=True)
    for text in E.AI_STATEMENT:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        set_first_line_indent(p, 2, 10.5)
        set_run_font(p.add_run(text), size=10.5)

    p = doc.add_paragraph(style="Heading 1")
    set_run_font(p.add_run("致　谢"), size=14, bold=True)
    for text in E.THANKS:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        set_first_line_indent(p, 2, 10.5)
        set_run_font(p.add_run(text), size=10.5)


def build(numbers, out_path):
    doc = setup_document()

    # 第一节：封面（无页码）
    cover(doc)
    sec1 = doc.sections[0]

    # 第二节：摘要与目录（小写罗马数字）
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    sec2.footer.is_linked_to_previous = False
    set_page_numbering(sec1)
    set_page_numbering(sec2, fmt="lowerRoman", start=1)
    fp = sec2.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_field(fp)

    abstract(doc)
    toc(doc, numbers)

    # 第三节：正文（阿拉伯数字从 1 开始）
    sec3 = doc.add_section(WD_SECTION.NEW_PAGE)
    sec3.footer.is_linked_to_previous = False
    set_page_numbering(sec3, fmt="decimal", start=1)
    fp = sec3.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_field(fp)

    body(doc)
    references(doc)
    appendix(doc)
    closing(doc)

    doc.save(out_path)
    print("saved", out_path)


if __name__ == "__main__":
    numbers = {}
    if os.path.exists(TOC_JSON):
        with open(TOC_JSON, "r", encoding="utf-8") as f:
            numbers = json.load(f)
    out = sys.argv[1] if len(sys.argv) > 1 else OUT
    build(numbers, out)

    # 统计正文字数（粗略）
    total = 0
    for blk in BLOCKS:
        if blk[0] in ("p", "h1", "h1_first", "h2", "h3"):
            total += len(blk[1])
    total += len(F.ABSTRACT) + len(F.KEYWORDS)
    total += sum(len(r) for r in E.REFERENCES) + sum(len(b[1]) for b in E.AI_STATEMENT + [("p", t) for t in E.THANKS])
    print("正文字符数（含标点）约:", total)
    print("目录条目数:", len(toc_entries()))
