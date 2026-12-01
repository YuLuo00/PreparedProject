"""Create a PDF copy with a 10-character birth-date field; requires PyMuPDF."""

import argparse
import hashlib
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import pymupdf


def fields(document):
    return [
        (page.number, widget.field_name, widget.field_type, widget.field_label,
         widget.field_value, widget.text_maxlen, tuple(widget.rect))
        for page in document
        for widget in (page.widgets() or [])
    ]


def render_hashes(document):
    return [hashlib.sha256(page.get_pixmap().samples).digest() for page in document]


def patch_xfa_template(template, labels=("出生日期",)):
    """Change bounded date fields without reserializing XML."""
    changes = []
    for match in re.finditer(rb'<field\b[^>]*>.*?</field\s*>',
                             template, re.DOTALL):
        element = ET.fromstring(match.group())
        captions = ["".join(child.itertext()).strip() for child in element
                    if child.tag.split("}")[-1] == "caption"]
        if not any(label in captions for label in labels):
            continue
        block, count = re.subn(rb'\bmaxChars="8"', b'maxChars="10"', match.group())
        if count == 1:
            changes.append((match.start(), match.end(), block))
        elif count:
            raise ValueError("Ambiguous birth-date limit in XFA template")
    if len(changes) != len(labels):
        raise ValueError("Expected one bounded XFA date field per requested label")
    updated = template
    for start, end, block in reversed(changes):
        updated = updated[:start] + block + updated[end:]
    ET.fromstring(updated)
    return updated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--include-expiry", action="store_true",
                        help="Also repair the passport expiry date limit")
    args = parser.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    if source == output or output.exists():
        raise ValueError("Choose a new output file; existing files are not overwritten")
    source_hash = hashlib.sha256(source.read_bytes()).digest()
    labels = ("出生日期", "有效日期") if args.include_expiry else ("出生日期",)
    with pymupdf.open(source) as document:
        before_fields = fields(document)
        before_renders = render_hashes(document)
        targets = [(page.number, widget.xref, widget.field_name)
                   for page in document for widget in (page.widgets() or [])
                   if (widget.field_label or "").strip() in labels
                   and widget.text_maxlen == 8]
        if len(targets) != len(labels):
            raise ValueError("Expected one 8-character date field per requested label")
        target_names = {(number, name) for number, _, name in targets}
        expected_fields = [
            (*field[:5], 10, field[6])
            if (field[0], field[1]) in target_names else field
            for field in before_fields
        ]
        xfa_kind, xfa = document.xref_get_key(document.pdf_catalog(), "AcroForm/XFA")
        template_xref, template = None, None
        if xfa_kind != "null":
            match = re.search(r"\(template\)\s*(\d+)\s+0\s+R", xfa)
            if not match:
                raise ValueError("Unsupported XFA layout; original file is untouched")
            template_xref = int(match.group(1))
            template = patch_xfa_template(document.xref_stream(template_xref), labels)
        for _, field_xref, _ in targets:
            document.xref_set_key(field_xref, "MaxLen", "10")
        if template_xref is not None:
            document.update_stream(template_xref, template)
        document.save(output)
    with pymupdf.open(output) as repaired:
        if fields(repaired) != expected_fields:
            raise ValueError("Field verification failed")
        if render_hashes(repaired) != before_renders:
            raise ValueError("Page appearance verification failed")
        if template_xref is not None and repaired.xref_stream(template_xref) != template:
            raise ValueError("XFA template verification failed")
    if hashlib.sha256(source.read_bytes()).digest() != source_hash:
        raise ValueError("Source hash verification failed")
    print("PASS: requested date limits 8 -> 10; other fields, page appearance and original preserved.")
    print("Saved:", output)


if __name__ == "__main__":
    main()
