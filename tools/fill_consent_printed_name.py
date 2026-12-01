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
    opening = row[:row.index('>') + 1]
    props = re.search(r'<w:pPr>.*?</w:pPr>', row, re.S).group()
    base = '<w:rFonts w:ascii="SimSun" w:eastAsia="SimSun" w:hAnsi="SimSun"/><w:sz w:val="30"/><w:szCs w:val="30"/>'
    def run(text, underline=False):
        return '<w:r><w:rPr>' + base + '<w:u w:val="' + ('single' if underline else 'none') + '"/></w:rPr><w:t xml:space="preserve">' + escape(text) + '</w:t></w:r>'
    replacement = opening + props + run('\u59d3\u540d\uff08\u6253\u5370\uff09 ') + run('  ' + name + '  ', True) + run('      \u7b7e\u540d __________') + '</w:p>'
    updated = (xml[:match.start()] + replacement + xml[match.end():]).encode('utf-8')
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
    print('PASS: printed name populated; right signature blank; only target paragraph changed.')
    print('Backup:', backup_dir)


if __name__ == '__main__':
    main()
