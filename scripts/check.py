"""يفحص ملفات JSON مقابل نص الكتاب ونص المصحف مباشرة. التشغيل: python scripts/check.py (يحتاج jsonschema)"""
import json
import re
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import Builder, skeleton  # noqa: E402

book = json.loads((ROOT / "json" / "hidayat-alquran.json").read_text(encoding="utf-8"))
# تصحيحات الحواشي مكتوبة في نص الكتاب أصلاً، فلا يُطبَّق هنا إلا ما في هذا الملف
notes = json.loads((ROOT / "data" / "corrections.json").read_text(encoding="utf-8"))
quran = {(a["surah"], a["ayah"]): " ".join(a["text"].split())
         for a in json.loads((ROOT / "sources" / "hafs-v3.0.json").read_text(encoding="utf-8"))["ayahs"]}
records = book["records"]
errors = []


def check(ok, message):
    if not ok:
        errors.append(message)


# ٠. مطابقة السكيمة المشتركة
validator = Draft202012Validator(json.loads((ROOT / "schema.json").read_text(encoding="utf-8")))


def validate(data, name):
    for e in validator.iter_errors(data):
        check(False, f"السكيمة: {name}: {e.json_path}: {e.message[:80]}")


validate(book, "الملف المجمع")

# ١. كل آية موجودة مرة واحدة بترتيبها، ونصها هو نص المصحف حرفاً بحرف
shown = {}
order = []
for r in records:
    first, last = r["ayahs"][0], r["ayahs"][-1]
    span = first["ayah_key"] + (f"-{last['ayah_number']}" if last is not first else "")
    check(span == r["reference"], r["reference"])
    for a in r["ayahs"]:
        key = (a["surah_number"], a["ayah_number"])
        check(a["ayah_key"] == "%d:%d" % key and a["is_complete"] == (a["text"] == quran[key]), f"بيانات الآية {key}")
        if key not in shown:
            order.append(key)
        shown[key] = (shown[key] + " " if key in shown else "") + a["text"]
check(order == list(quran), "ترتيب الآيات أو عددها")
for key, text in quran.items():
    check(shown.get(key) == text, f"نص الآية {key}")

# ٢. كل حرف من متن الكتاب موجود في JSON، ولا حرف زائد
md = (ROOT / "book" / "هدايات القرآن الكريم.md").read_text(encoding="utf-8")
md = md[md.index("--- Page 13 ---"):md.index("--- Page 617 ---")]
bodies = {}
for page, body in re.findall(r"--- Page (\d+) ---\n(.*?)(?=--- Page |\Z)", md, flags=re.S):
    body = body.split("--- Footnotes ---")[0]
    body = re.sub(r"^\[صورة:.*$|^# .*$|\[\^p[\d-]+\]|\[نص غير مقروء[^\]]*\]", "", body, flags=re.M)
    for n in notes["applied"]:
        if n["page"] == int(page) and n["printed"] in body:
            body = body.replace(n["printed"], n["corrected"])
    for modern, quranic in Builder.MODERN.items():  # عنوان مطبوع بالإملاء الحديث
        body = body.replace(f"**{modern}**", quranic)
    bodies[int(page)] = body
printed = skeleton("".join(bodies.values()))

parts = [book["istiadhah"]["text"]]
for r in [{**book["istiadhah"], "ayahs": []}] + records:
    parts += [a["text"] for a in r["ayahs"]]
    for m in r["word_meanings"]:
        parts += [m["word"] or "", m["meaning"]]
    parts += r["reflections"]
stored = skeleton("".join(parts))
if printed != stored:
    at = next((i for i, (a, b) in enumerate(zip(printed, stored)) if a != b), min(len(printed), len(stored)))
    check(False, f"اختلاف الحروف عند {at}: {printed[at-30:at+40]} | {stored[at-30:at+40]}")

# ٣. سلامة البنية
PAIRS = {")": "(", "»": "«", "﴾": "﴿", "]": "["}
# بيت شعر
OPEN_ENDED = {"84:16-18"}


def balanced(text):
    stack = []
    for c in text:
        if c in PAIRS.values():
            stack.append(c)
        elif c in PAIRS and (not stack or stack.pop() != PAIRS[c]):
            return False
    return not stack


check([r["id"] for r in records] == list(range(1, len(records) + 1)), "تسلسل المعرّفات")
for r in records:
    check(r["reflections"] or r["word_meanings"], f"سجل بلا محتوى {r['reference']}")
    for text in r["reflections"] + [m["meaning"] for m in r["word_meanings"]]:
        check(text and text == text.strip() and not re.search(r"\*\*|\[\^|^- |--- Page|\[صورة|\[نص", text), f"بقايا تنسيق {r['reference']}: {text[:60]}")
        check(balanced(text), f"قوس غير مغلق أو مغلق بغير نظيره {r['reference']}: {text[-60:]}")
    for text in r["reflections"]:
        check(re.search(r"[.!؟)»﴾]$", text) or r["reference"] in OPEN_ENDED, f"هداية بلا علامة ختام {r['reference']}: {text[-60:]}")

# ٤. الرقم المطبوع للصفحة هو رقم صفحة المصحف المذكور في النص المفرغ
tags = [(int(p), int(t)) for p, t in re.findall(r"--- Page (\d+) ---\s*\[صورة: صفحة المصحف ([٠-٩]+)", md)]
check(tags == [(p + 12, p) for p in range(1, 605)], "أرقام الصفحات المطبوعة")
pages = [p for r in records for p in r["pages"]]
check(pages == sorted(pages) and set(pages) == set(range(1, 605)), "تسلسل أرقام الصفحات")

# ٥. ملفات السور هي الملف المجمع نفسه
split = []
for s in book["surahs"]:
    data = json.loads((ROOT / "json" / "surahs" / f"{s['surah_number']:03}.json").read_text(encoding="utf-8"))
    check(data["surah"] == s and all(data[k] == book[k] for k in ("schema_version", "book", "quran_text")), f"رأس ملف السورة {s['surah_number']}")
    validate(data, f"سورة {s['surah_number']}")
    split += data["records"]
check(split == records, "ملفات السور تخالف الملف المجمع")

print("حروف المتن:", len(printed), "| الآيات:", len(shown), "| السجلات:", len(records))
print("الأخطاء:", len(errors))
for e in errors[:20]:
    print(" -", e)
sys.exit(bool(errors))
