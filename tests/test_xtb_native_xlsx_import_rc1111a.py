from __future__ import annotations
import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from app.core.services.account_type import AccountType
from app.importers.xtb import read_report


def make_fixture(path: Path, account="55103617", product="IKE"):
    strings = [
        "Account number", account, "Cash Operations",
        "Type", "Instrument", "Ticker", "Category", "Time", "Amount", "ID",
        "Comment", "Product", "Position ID",
        "Stock purchase", "PZU", "PZU.PL", "STOCK",
        "test-id-1", "OPEN BUY 5 @ 70.00", product, "position-1",
    ]
    shared = "".join(f"<si><t>{escape(v)}</t></si>" for v in strings)
    def s(ref, i): return f'<c r="{ref}" t="s"><v>{i}</v></c>'
    def n(ref, v): return f'<c r="{ref}" t="n"><v>{v}</v></c>'

    sheet = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<dimension ref="A1"/><sheetData>'
        f'<row r="1">{s("A1",0)}{s("B1",1)}</row>'
        f'<row r="2">{s("A2",2)}</row>'
        f'<row r="5">{s("A5",3)}{s("B5",4)}{s("C5",5)}{s("D5",6)}'
        f'{s("E5",7)}{s("F5",8)}{s("G5",9)}{s("H5",10)}{s("I5",11)}{s("J5",12)}</row>'
        f'<row r="6">{s("A6",13)}{s("B6",14)}{s("C6",15)}{s("D6",16)}'
        f'{n("E6","46245.30013888889")}{n("F6","-350")}{s("G6",17)}'
        f'{s("H6",18)}{s("I6",19)}{s("J6",20)}</row>'
        '</sheetData></worksheet>'
    )

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Cash Operations" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            'Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/sharedStrings.xml",
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            f'count="{len(strings)}" uniqueCount="{len(strings)}">{shared}</sst>')
        z.writestr("xl/worksheets/sheet1.xml", sheet)


class NativeXTBXLSXImportTests(unittest.TestCase):
    def test_reads_xlsx_with_fake_a1_dimension(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "IKE_report.xlsx"
            make_fixture(path)
            account, account_type, rows = read_report(path)
        self.assertEqual(account, "55103617")
        self.assertEqual(account_type, AccountType.IKE)
        self.assertEqual(rows[0]["Ticker"], "PZU.PL")
        self.assertEqual(rows[0]["ID"], "test-id-1")
        self.assertTrue(rows[0]["Time"].startswith("2026-08-11 "))

    def test_detects_ordinary_from_product(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "report.xlsx"
            make_fixture(path, account="54695441", product="My Trades")
            account, account_type, rows = read_report(path)
        self.assertEqual(account, "54695441")
        self.assertEqual(account_type, AccountType.ORDINARY)
        self.assertEqual(len(rows), 1)

    def test_invalid_xlsx_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "broken.xlsx"
            path.write_bytes(b"broken")
            with self.assertRaises(ValueError):
                read_report(path)

if __name__ == "__main__":
    unittest.main()
