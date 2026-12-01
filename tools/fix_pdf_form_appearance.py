"""Restore saved PDF text fields and create an optional flattened print copy.

Requires PyMuPDF and a local Chinese font (default: Windows SimSun).
"""

import argparse
import hashlib
from pathlib import Path

import pymupdf


def field_values(document):
    return [(page.number, widget.field_name, widget.field_type, widget.field_value)
            for page in document for widget in (page.widgets() or [])]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--print-output", type=Path)
    parser.add_argument("--font", type=Path, default=Path("C:/Windows/Fonts/simsun.ttc"))
    args = parser.parse_args()
    source = args.source.resolve()
    outputs = [p.resolve() for p in (args.output, args.print_output) if p]
    if len(set(outputs)) != len(outputs) or any(p == source or p.exists() for p in outputs):
        raise ValueError("Output paths must be new and distinct from the source")
    if not args.font.is_file():
        raise ValueError("Chinese font not found; pass --font with a local font file")
    original_hash = hashlib.sha256(source.read_bytes()).digest()
    with pymupdf.open(source) as document:
        before = field_values(document)
        original_page_count = len(document)
        targets = [(page.number, widget.xref, tuple(widget.rect), widget.field_value,
                    widget.text_fontsize or 14)
                   for page in document for widget in (page.widgets() or [])
                   if widget.field_type == pymupdf.PDF_WIDGET_TYPE_TEXT and widget.field_value]
        if not targets:
            raise ValueError("No saved text values found")
        missing_form = document.xref_get_key(document.pdf_catalog(), "AcroForm")[0] == "null"
        field_roots = set()
        text_settings = []
        for page in document:
            for widget in (page.widgets() or []):
                root = widget.xref
                while document.xref_get_key(root, "Parent")[0] == "xref":
                    root = int(document.xref_get_key(root, "Parent")[1].split()[0])
                field_roots.add(root)
                if widget.field_type == pymupdf.PDF_WIDGET_TYPE_TEXT:
                    text_settings.append((widget.xref, widget.text_fontsize or 14))
        for page_number, widget_xref, rectangle, value, fontsize in targets:
            rect = pymupdf.Rect(rectangle)
            scratch = document.new_page(width=rect.width, height=rect.height)
            font_xref = scratch.insert_font(fontname="VisaCJK", fontfile=str(args.font))
            box = pymupdf.Rect(1, 0, rect.width - 1, rect.height)
            while fontsize >= 5:
                spare = scratch.insert_textbox(box, str(value), fontname="VisaCJK",
                                               fontfile=str(args.font), fontsize=fontsize,
                                               color=(0, 0, 0))
                if spare >= 0:
                    break
                fontsize -= 0.5
            else:
                raise ValueError("Text does not fit in a field; source remains untouched")
            resources = document.xref_get_key(scratch.xref, "Resources")[1]
            content = b"\n".join(document.xref_stream(xref) for xref in scratch.get_contents())
            appearance = document.get_new_xref()
            document.update_object(appearance,
                                   f"<< /Type /XObject /Subtype /Form /FormType 1 "
                                   f"/BBox [0 0 {rect.width} {rect.height}] "
                                   f"/Resources {resources} >>")
            document.update_stream(appearance, content)
            document.xref_set_key(widget_xref, "AP", f"<< /N {appearance} 0 R >>")
            document.delete_page(len(document) - 1)
        if missing_form:
            # Some generators leave widgets on pages without registering an AcroForm.
            # Restore their original parent groups and provide an embedded Chinese font.
            form_xref = document.get_new_xref()
            roots = " ".join(f"{xref} 0 R" for xref in sorted(field_roots))
            document.update_object(form_xref,
                                   f"<< /Fields [{roots}] /NeedAppearances false "
                                   f"/DR << /Font << /VisaCJK {font_xref} 0 R >> >> "
                                   f"/DA (/VisaCJK 14 Tf 0 g) >>")
            document.xref_set_key(document.pdf_catalog(), "AcroForm", f"{form_xref} 0 R")
            for widget_xref, fontsize in text_settings:
                document.xref_set_key(widget_xref, "DA", f"(/VisaCJK {fontsize} Tf 0 g)")
        document.save(args.output)
    with pymupdf.open(args.output) as repaired:
        if len(repaired) != original_page_count or field_values(repaired) != before:
            raise ValueError("Saved field values verification failed")
        for page_number, _, rectangle, _, _ in targets:
            page = repaired[page_number]
            if page.get_pixmap(clip=pymupdf.Rect(rectangle), annots=True).samples == \
                    page.get_pixmap(clip=pymupdf.Rect(rectangle), annots=False).samples:
                raise ValueError("A filled field still renders blank")
        print("PASS: saved field values preserved; all filled text fields render visibly.")
        if args.print_output:
            expected = [page.get_pixmap().samples for page in repaired]
            repaired.bake(annots=True, widgets=True)
            repaired.save(args.print_output)
            with pymupdf.open(args.print_output) as printable:
                if field_values(printable):
                    raise ValueError("Print copy still has interactive fields")
                if [page.get_pixmap().samples for page in printable] != expected:
                    raise ValueError("Print copy appearance verification failed")
            print("PASS: print copy matches repaired appearance and has no form fields.")
    if hashlib.sha256(source.read_bytes()).digest() != original_hash:
        raise ValueError("Original file hash changed")
    print("Saved:", args.output)
    if args.print_output:
        print("Print copy:", args.print_output)


if __name__ == "__main__":
    main()
