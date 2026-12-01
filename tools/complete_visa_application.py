"""Apply agreed formatting corrections to the local visa application in place."""

import argparse
from datetime import datetime
import hashlib
from pathlib import Path
import tempfile

import pymupdf


def fields(document):
    return {w.xref: (w.field_name, w.field_value, w.text_maxlen, tuple(w.rect))
            for page in document for w in (page.widgets() or [])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    source = args.source.resolve()
    original = source.read_bytes()
    backup_dir = Path(tempfile.mkdtemp(prefix="visa-application-backup-"))
    backup = backup_dir / source.name
    backup.write_bytes(original)
    output = backup_dir / "corrected.pdf"
    with pymupdf.open(source) as document:
        before = fields(document)
        widgets = list(document[0].widgets())
        by_label = {(w.field_label or "").strip(): w for w in widgets}
        corrections = {}
        for label in ("出生日期", "有效日期"):
            w = by_label[label]
            text = str(w.field_value).strip()
            if len(text) == 8 and text.isdigit():
                text = datetime.strptime(text, "%d%m%Y").strftime("%d/%m/%Y")
            else:
                datetime.strptime(text, "%d/%m/%Y")
            corrections[w.xref] = text
        if str(by_label["国籍(或公民身份)"].field_value).strip() not in ("CHN", "CHINA"):
            raise ValueError("Unexpected nationality; review manually")
        corrections[by_label["国籍(或公民身份)"].xref] = "CHINA"
        if str(by_label["曾有的或另有的国籍(或公民身份)"].field_value).strip() not in ("/", "无"):
            raise ValueError("Other nationality requires manual review")
        corrections[by_label["曾有的或另有的国籍(或公民身份)"].xref] = "无"
        start = datetime.strptime(by_label["预定在日逗留日期"].field_value, "%d/%m/%Y")
        end = datetime.strptime(by_label["～"].field_value, "%d/%m/%Y")
        if end < start:
            raise ValueError("Invalid travel date order")
        corrections[by_label["预定在日逗留期间"].xref] = f"{(end-start).days+1}天"
        untouched_page = document[1].get_pixmap().samples
        font_file = Path("C:/Windows/Fonts/simsun.ttc")
        for w in widgets:
            if w.xref not in corrections:
                continue
            value = corrections[w.xref]
            if w.text_maxlen and len(value) > w.text_maxlen:
                raise ValueError("Field character limit still too small")
            rect = w.rect
            scratch = document.new_page(width=rect.width, height=rect.height)
            size = w.text_fontsize or 11
            while size >= 5:
                spare = scratch.insert_textbox(
                    pymupdf.Rect(0, 0, rect.width, rect.height), value,
                    fontname="VisaCJK", fontfile=str(font_file), fontsize=size)
                if spare >= 0:
                    break
                size -= 0.5
            else:
                raise ValueError("Corrected text does not fit")
            resources = document.xref_get_key(scratch.xref, "Resources")[1]
            stream = b"\n".join(document.xref_stream(x) for x in scratch.get_contents())
            appearance = document.get_new_xref()
            document.update_object(appearance, f"<< /Type /XObject /Subtype /Form "
                                   f"/BBox [0 0 {rect.width} {rect.height}] /Resources {resources} >>")
            document.update_stream(appearance, stream)
            encoded = (b"\xfe\xff" + value.encode("utf-16-be")).hex()
            document.xref_set_key(w.xref, "V", f"<{encoded}>")
            document.xref_set_key(w.xref, "AP", f"<< /N {appearance} 0 R >>")
            document.delete_page(len(document) - 1)
        document.save(output, deflate=True)
    with pymupdf.open(output) as repaired:
        expected = {x: (f[0], corrections.get(x, f[1]), f[2], f[3]) for x, f in before.items()}
        if fields(repaired) != expected or len(repaired) != 2:
            raise ValueError("Unexpected field changes")
        if repaired[1].get_pixmap().samples != untouched_page:
            raise ValueError("Second page changed")
        for w in repaired[0].widgets():
            if w.xref in corrections:
                visible = repaired[0].get_pixmap(clip=w.rect, annots=True).samples
                blank = repaired[0].get_pixmap(clip=w.rect, annots=False).samples
                if visible == blank:
                    raise ValueError("Corrected field renders blank")
    if hashlib.sha256(source.read_bytes()).digest() != hashlib.sha256(original).digest():
        raise ValueError("Source changed during repair; generated copy left in backup directory")
    # The source replacement is explicitly authorized; the backup remains recoverable.
    output.replace(source)
    print("PASS: five agreed fields corrected and visibly rendered; other values and page 2 preserved.")
    print("Backup:", backup)


if __name__ == "__main__":
    main()
