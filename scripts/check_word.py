"""يتأكد أن فقرات ملف Word هي فقرات النص المفرغ بترتيبها. التشغيل: python scripts/check_word.py (يحتاج python-docx)"""
import re
import sys
from pathlib import Path

import docx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import BOOK, skeleton  # noqa: E402

FIRST = "أعوذ بالله من الشيطان الرجيم"


def paragraphs(lines):
    keys = (skeleton(re.sub(r"\[\^p[\d-]+\]|\[صورة:[^\]]*\]|\[نص غير مقروء[^\]]*\]|^# .*$|\*\*", "", t)) for t in lines)
    return [k for k in keys if k]


md = BOOK.read_text(encoding="utf-8")
md = md[md.index("--- Page 13 ---"):md.index("--- Page 617 ---")]
bodies = [b.split("--- Footnotes ---")[0] for b in re.split(r"--- Page \d+ ---", md)]
book = paragraphs("\n".join(bodies).split("\n"))

doc = docx.Document(str(BOOK.with_suffix(".docx"))).paragraphs
start = next(i for i, p in enumerate(doc) if FIRST in p.text)
word = paragraphs(p.text for p in doc[start:])

missing, last = [], -1
places = {}
for n, key in enumerate(word):
    places.setdefault(key, []).append(n)
for key in book:
    n = next((n for n in places.get(key, []) if last < n < last + 40), None)
    if n is None:
        missing.append(key[:60])
    else:
        last = n
print("فقرات النص:", len(book), "| غير المطابق في Word:", len(missing))
for m in missing[:20]:
    print(" -", m)
sys.exit(bool(missing))
