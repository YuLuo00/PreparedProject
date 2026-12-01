"""Fill only the consent document's printed-name row; preserve handwritten signature."""
import argparse
import pathlib
import re
import shutil
import tempfile
import zipfile
from xml.sax.saxutils import escape

import pymupdf


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('document', type=pathlib.Path)
    parser.add_argument('application', type=pathlib.Path)
    parser.add_argument('--layout-reference', type=pathlib.Path, required=True,
                        help='Unmodified consent document for restoring the label row')
    args = parser.parse_args()
    with pymupdf.open(args.application) as pdf:
        fields = {w.field_name: w.field_value for w in pdf[0].widgets()}
    surname = [v for k, v in fields.items() if '.tyuubun[0]' in k]
    given = [v for k, v in fields.items() if '.tyuubun[1]' in k]
    if len(surname) != 1 or len(given) != 1 or not surname[0] or not given[0]:
        raise ValueError('Cannot identify applicant Chinese name unambiguously')
    name = surname[0] + given[0]
    with zipfile.ZipFile(args.document) as archive:
        entries = [(info, archive.read(info.filename)) for info in archive.infolist()]
    original = dict((i.filename, b) for i, b in entries)['word/document.xml']
    xml = original.decode('utf-8')
    paragraphs = list(re.finditer(r'<w:p\b[^>]*>.*?</w:p>', xml, re.S))
    matches = [m for m in paragraphs if '\u59d3\u540d\uff08\u6253\u5370' in m.group() and '\u7b7e\u540d' in m.group()]
    if len(matches) != 1:
        raise ValueError('Printed-name row not found uniquely')
    match = matches[0]
    row = match.group()
    with zipfile.ZipFile(args.layout_reference) as reference:
        reference_xml = reference.read('word/document.xml').decode('utf-8')
    reference_rows = list(re.finditer(r'<w:p\b[^>]*>.*?</w:p>', reference_xml, re.S))
    reference_label = [m for m in reference_rows if '\u59d3\u540d\uff08\u6253\u5370' in m.group() and '\u7b7e\u540d' in m.group()]
    if len(reference_label) != 1:
        raise ValueError('Reference label not found uniquely')
    next_row = paragraphs[paragraphs.index(match) + 1]
    line = next_row.group()
    first_text = re.search(r'(<w:t\b[^>]*>)( *)(</w:t>)', line)
    if first_text is None or len(first_text.group(2)) < 2 * len(name):
        raise ValueError('Existing underline is not blank or too short')
    # Chinese glyphs occupy two half-width spaces in the existing SimSun line.
    remaining = len(first_text.group(2)) - 2 * len(name)
    content = ' ' * (remaining // 2) + name + ' ' * (remaining - remaining // 2)
    new_line = line[:first_text.start()] + first_text.group(1) + escape(content) + first_text.group(3) + line[first_text.end():]
    updated = (xml[:match.start()] + reference_label[0].group() +
               xml[match.end():next_row.start()] + new_line + xml[next_row.end():]).encode('utf-8')
    backup_dir = pathlib.Path(tempfile.mkdtemp(prefix='visa-consent-backup-'))
    shutil.copy2(args.document, backup_dir / args.document.name)
    temporary = args.document.with_suffix('.working.docx')
    try:
        with zipfile.ZipFile(temporary, 'w') as out:
            for info, data in entries:
                out.writestr(info, updated if info.filename == 'word/document.xml' else data)
        with zipfile.ZipFile(temporary) as check:
            assert check.testzip() is None
            for info, data in entries:
                assert check.read(info.filename) == (updated if info.filename == 'word/document.xml' else data)
        temporary.replace(args.document)
    finally:
        temporary.unlink(missing_ok=True)
    print('PASS: label restored; name placed on first existing left underline; right signature and remaining lines preserved.')
    print('Backup:', backup_dir)


if __name__ == '__main__':
    main()
