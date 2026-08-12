import csv
import io
from typing import List, Dict
from openpyxl import Workbook


def parse_csv_bytes(b: bytes) -> List[Dict[str, str]]:
    s = b.decode('utf-8')
    reader = csv.DictReader(io.StringIO(s))
    rows = [dict(r) for r in reader]
    return rows


def generate_csv_bytes(rows: List[Dict[str, str]]) -> bytes:
    if not rows:
        return b''
    output = io.StringIO()
    fieldnames = list(rows[0].keys())
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for r in rows:
        writer.writerow(r)
    return output.getvalue().encode('utf-8')


def generate_excel_bytes(rows: List[Dict[str, str]]) -> bytes:
    wb = Workbook()
    ws = wb.active
    if not rows:
        bio = io.BytesIO()
        wb.save(bio)
        return bio.getvalue()
    headers = list(rows[0].keys())
    ws.append(headers)
    for r in rows:
        ws.append([r.get(h, '') for h in headers])
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()
