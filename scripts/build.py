"""يبني ملفات JSON من نص الكتاب ونص المصحف. التشغيل: python scripts/build.py"""
import difflib
import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOK = ROOT / "book" / "هدايات القرآن الكريم.md"
QURAN = ROOT / "sources" / "hafs-v3.0.json"
CORRECTIONS = ROOT / "data" / "corrections.json"
OUT = ROOT / "json"

FIRST_PAGE, LAST_PAGE = 13, 616  # متن الهدايات دون المقدمة والفهرس، بترقيم ملف PDF
PDF_OFFSET = 12  # الرقم المطبوع أسفل الصفحة (وهو رقم صفحة المصحف) = رقم صفحة PDF - 12
WAQF = "ۖۗۘۙۚۛۜ۩۞"
DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
NUMBERED = re.compile(r"\(\s*([٠-٩]+)\s*\)")
UNREADABLE = re.compile(r"\s*\[نص غير مقروء[^\]]*\]")


def skeleton(text):
    """حروف الكلمة دون ضبط ولا همزات، للمطابقة بين طرق الترميز."""
    text = unicodedata.normalize("NFC", text)
    text = re.sub("[ٱأإآ]", "ا", text).replace("ى", "ي").replace("ؤ", "و").replace("ئ", "ي")
    return re.sub("[^ابتثجحخدذرزسشصضطظعغفقكلمنهويةa-z]", "", text)


def vowels(text):
    """الحروف والحركات بترميز موحد، للمفاضلة بين المواضع المتشابهة."""
    for a, b in (("\u06e1", "\u0652"), ("\u08f0", "\u064b"), ("\u08f1", "\u064c"), ("\u08f2", "\u064d"),
                 ("\u0657", "\u064b"), ("\u065e", "\u064c"), ("\u0656", "\u064d"), ("\u06df", ""), ("\u0652\u0627", "\u0627")):
        text = text.replace(a, b)
    # التنوين قبل الميم الصغيرة حركة واحدة في ترميز المجمع
    text = re.sub("[\u064b-\u064d](?=[\u0651]?[\u06e2\u06ed])", lambda m: chr(ord(m[0]) + 3), text)
    text = text.replace("أٓ", "ا")
    text = unicodedata.normalize("NFD", text).replace("ى", "ي").replace("ـ", "")
    text = re.sub("[^ء-ي\u064b-\u0651]", "", text)
    return re.sub("[\u064b-\u0651]+", lambda m: "".join(sorted(m[0])), text)


class Quran:
    def __init__(self, path):
        raw = json.loads(path.read_text(encoding="utf-8"))
        self.meta = raw["meta"]
        self.text = {(a["surah"], a["ayah"]): " ".join(a["text"].split()) for a in raw["ayahs"]}
        self.words = {}
        for key, text in self.text.items():
            out = []
            for token in text.split():
                if skeleton(token) or not out or token == "۞":
                    out.append([token, skeleton(token)])
                else:
                    out[-1][0] += " " + token
            self.words[key] = out
        self.keys = list(self.text)
        self.index = {s: self._build([k for k in self.keys if k[0] == s]) for s in range(1, 115)}
        self.whole = self._build(self.keys)

    def _build(self, keys):
        letters, starts, words = [], {}, []
        size = 0
        for key in keys:
            for i, (word, bare) in enumerate(self.words[key]):
                if bare:
                    starts[size] = len(words)
                    words.append((key, i, word))
                    letters.append(bare)
                    size += len(bare)
        starts[size] = len(words)
        return "".join(letters), starts, words

    def count(self, surah):
        return sum(1 for s, _ in self.keys if s == surah)

    @staticmethod
    def _spans(index, bare):
        letters, starts, words = index
        at = letters.find(bare)
        while at >= 0:
            end = starts.get(at + len(bare))
            if end is not None:
                if at in starts:
                    yield words[starts[at]:end], 0
                else:  # اقتباس بلا حرف العطف أو الجر المتصل بأول الكلمة
                    for back in (1, 2):
                        if at - back in starts and set(letters[at - back:at]) <= set("وفبلكاس"):
                            yield words[starts[at - back]:end], back
                            break
            at = letters.find(bare, at + 1)

    @staticmethod
    def _join(words, drop):
        text = " ".join(w for _, _, w in words)
        while drop:
            if skeleton(text[0]):
                drop -= 1
            text = text[1:]
            if not drop:
                text = re.sub("^[\u064b-\u065f\u0670\u06d6-\u06ed\u08f0-\u08f2ـ]+", "", text)
        return re.sub(f"[ {WAQF}]+$", "", text)

    def quote(self, text, surah, ayahs):
        """نظير الاقتباس من نص المصحف، أو None إن لم يطابق حروفه."""
        bare = skeleton(text)
        if not bare:
            return None
        target = vowels(text)
        near = self._build([(surah, a) for a in ayahs]) if surah else None
        best = None
        for index in filter(None, (near, self.index.get(surah), self.whole)):
            for words, drop in self._spans(index, bare):
                found = self._join(words, drop)
                score = difflib.SequenceMatcher(None, target, vowels(found), autojunk=False).ratio()
                if best is None or score > best[0] + 1e-9:
                    best = (score, found)
            if best and best[0] > 0.999:
                break
        return best


class Builder:
    def __init__(self):
        self.quran = Quran(QURAN)
        self.corrections = json.loads(CORRECTIONS.read_text(encoding="utf-8"))
        self.notes = []       # أخطاء الطباعة المصححة
        self.unmatched = []   # اقتباسات لم تطابق المصحف
        self.differs = []     # اقتباسات طابقت حروفها واختلف ضبطها
        self.stats = Counter()
        self.records = []
        self.istiadha = None

    # ---------- قراءة الكتاب ----------
    def blocks(self):
        parts = re.split(r"^--- Page (\d+) ---$", BOOK.read_text(encoding="utf-8"), flags=re.M)
        fixes = {}
        for fix in self.corrections["applied"]:
            fixes.setdefault(fix["page"], []).append(fix)
        for n in range(1, len(parts), 2):
            page, body = int(parts[n]), parts[n + 1]
            if not FIRST_PAGE <= page <= LAST_PAGE:
                continue
            body, _, foot = body.partition("--- Footnotes ---")
            for label, note in re.findall(r"^\[\^(p\d+-\d+)\]: (.+)$", foot, flags=re.M):
                printed = re.search('"([^"]+)"', note)[1]
                word = re.search(r"(\S+)\[\^" + label + r"\]", body)[1].lstrip("﴿")
                if label == "p277-1":  # سقطت «قال» من أول الآية
                    word = "قال أبشرتموني"
                self.notes.append({"page": page, "printed": printed, "corrected": word})
            body = re.sub(r"\[\^p\d+-\d+\]", "", body)
            for fix in fixes.pop(page, []):
                assert body.count(fix["printed"]) == 1, fix
                body = body.replace(fix["printed"], fix["corrected"])
                self.notes.append(fix)
            first = True
            for line in body.split("\n"):
                if not line.strip() or line.startswith("[صورة:"):
                    continue
                yield page, first, line.rstrip()
                first = False
        assert not fixes, fixes

    def parse(self):
        surah, record, last = 0, None, None

        def fresh(page):
            return {"surah": surah, "green": [], "meanings": [], "reflections": [], "pages": [page]}

        for page, first, line in self.blocks():
            if line.startswith("# سورة "):
                surah += 1
                self.titles[surah] = line[7:].strip()
                record = last = None
                continue
            if line.startswith("(أعوذ بالله"):
                record = self.istiadha = fresh(page)
                record["green"].append(line.strip("()"))
                last = "green"
                continue
            verse = re.match(r"﴿(.*?)﴾\s*(.*)$", re.sub(r"﴾\s*﴿", " ", line)) if line[0] == "﴿" else None
            if verse:
                # فقرتا آيات متتاليتان بلا فوائد بينهما مجموعة واحدة
                if record is None or record["meanings"] or record["reflections"]:
                    record = fresh(page)
                    self.raw.append(record)
                record["green"].append(verse[1])
                last = "green"
                line = verse[2]
                if page not in record["pages"]:
                    record["pages"].append(page)
                if not line:
                    continue
                record["meanings"].append([None, line])
                last = "meaning"
                self.stats["معنى للآية كلها"] += 1
                continue
            if page not in record["pages"]:
                record["pages"].append(page)
            gloss = re.match(r"(?:- )?\*\*(.+?)\*\*:?\s*(.*)$", line)
            if gloss:
                record["meanings"].append([gloss[1].rstrip(":").strip(), gloss[2].strip()])
                last = "meaning"
            elif line.startswith("- "):
                record["reflections"].append(line[2:].strip())
                last = "reflection"
            elif re.match(r"\s+\S.* \* ", line):  # بيت شعر داخل الهداية
                record["reflections"][-1] += "\n" + line.strip()
                self.stats["بيت شعر"] += 1
            elif first and last == "reflection" and not re.search(r"[.!؟:»)]$", record["reflections"][-1]):
                record["reflections"][-1] += " " + line.strip()
                self.stats["هداية موصولة بين صفحتين"] += 1
            elif last == "green" and line.strip() in self.WHOLE_VERSE:
                record["meanings"].append([None, line.strip()])
                last = "meaning"
                self.stats["معنى للآية كلها"] += 1
            else:  # هداية مطبوعة بلا نقطة في أولها
                record["reflections"].append(line.strip())
                last = "reflection"
                self.stats["هداية بلا نقطة"] += 1

    # معانٍ مطبوعة بالأزرق للآية كلها، بلا كلمة قبلها
    WHOLE_VERSE = {
        "قسَمٌ بالقرآن المكتوب في صُحُفٍ مَنشورة مَبسُوطة.",
        "قسَمٌ بالبيتِ الذي في السَّماء، يطوفُ به كلَّ يومٍ سبعونَ ألفَ مَلَك.",
        "ملَّكَهُمُ الأموالَ، وأرضاهم بما أعطاهُم.",
        "محمَّدٌ ﷺ مُنذِرٌ بالحقِّ كمَن سبَقَه.",
    }

    # ---------- ربط الآيات ----------
    def link(self, record, cursor):
        """يحدد الآيات وأجزاءها من نص المصحف، ويتأكد أن حروفها هي المطبوعة."""
        surah, start = cursor
        pieces = []
        text = " ".join(record["green"])
        chunks = NUMBERED.split(text)
        ayah, offset = start
        for i in range(0, len(chunks), 2):
            bare = skeleton(chunks[i])
            number = int(chunks[i + 1].translate(DIGITS)) if i + 1 < len(chunks) else None
            if not bare:
                assert number is None, (surah, text)
                continue
            words = self.quran.words[surah, ayah]
            end, got = offset, ""
            while end < len(words) and len(got) < len(bare):
                got += words[end][1]
                end += 1
            assert got == bare, (surah, ayah, chunks[i], got, bare)
            assert number in (None, ayah), (surah, ayah, number)
            while end < len(words) and not words[end][1]:
                end += 1
            whole = offset == 0 and end == len(words)
            pieces.append({"number": ayah, "text": " ".join(w for w, _ in words[offset:end]), "whole": whole})
            ayah, offset = (ayah + 1, 0) if end == len(words) else (ayah, end)
        return pieces, (ayah, offset)

    def requote(self, text, record, where):
        def swap(match):
            inner = match[1]
            out = []
            for part in re.split(r"(\s*(?:\.{2,}|…|[۝*]|\(\s*[٠-٩]+\s*\))\s*)", inner):
                if not skeleton(part):
                    out.append(part)
                    continue
                self.stats["اقتباس"] += 1
                out.append(self.align(part, record, where))
            return "﴿" + "".join(out) + "﴾"
        return re.sub("﴿([^﴾]*)﴾", swap, text)

    # كلمة قرآنية مطبوعة بالإملاء الحديث، ونظيرها في الآية
    MODERN = {"وعلى الثلاثة": "وَعَلَى ٱلثَّلَـٰثَةِ"}

    def align(self, part, record, where):
        part = self.MODERN.get(part, part)
        found = self.quran.quote(part, record["surah"], record["range"])
        info = {"reference": record["reference"], "page": record["pages"][0] - PDF_OFFSET, "field": where, "text": part}
        if not found:
            self.unmatched.append(info)
            return part
        if found[0] < 0.999:
            self.differs.append({**info, "quran": found[1], "score": round(found[0], 3)})
            if found[0] < 0.8:
                return part
        return found[1]

    # ---------- البناء ----------
    def build(self):
        self.titles, self.raw = {}, []
        self.parse()
        assert len(self.titles) == 114
        cursor, current = (1, 0), 0
        for raw in self.raw:
            if raw["surah"] != current:
                if current:
                    assert cursor == (self.quran.count(current) + 1, 0), (current, cursor)
                current, cursor = raw["surah"], (1, 0)
            pieces, cursor = self.link(raw, (current, cursor))
            a, b = pieces[0]["number"], pieces[-1]["number"]
            raw["reference"] = f"{current}:{a}" + (f"-{b}" if b != a else "")
            raw["range"] = range(a, b + 1)
            raw["pieces"] = pieces
            self.records.append(self.record(raw, len(self.records) + 1))
        assert cursor == (self.quran.count(114) + 1, 0)

    def record(self, raw, number):
        return {
            "id": number,
            "reference": raw["reference"],
            "ayahs": [{"ayah_key": f"{raw['surah']}:{p['number']}", "surah_number": raw["surah"], "ayah_number": p["number"],
                       "text": p["text"], "is_complete": p["whole"]} for p in raw["pieces"]],
            "word_meanings": [{"word": w and self.align(w, raw, "word"), "meaning": self.requote(m, raw, "meaning")}
                              for w, m in raw["meanings"]],
            "reflections": [self.requote(UNREADABLE.sub("", r), raw, "reflection") for r in raw["reflections"]],
            "pages": [p - PDF_OFFSET for p in raw["pages"]],
        }

    def write(self):
        source = self.quran.meta["source"]
        text_hash = hashlib.sha256("\n".join(self.quran.text.values()).encode()).hexdigest()
        meta = {
            "schema_version": "1.0.0",
            "book": {
                "title": "هدايات القرآن الكريم",
                "subtitle": "صياغة معاصرة لأكثر من عشرة آلاف هداية",
                "author": "فريق من المتخصصين والباحثين",
                "publisher": "معالم التدبر",
                "edition": None,
                "isbn": None,
                "pdf_page_offset": PDF_OFFSET,
            },
            "quran_text": {
                "name": "مصحف المدينة النبوية، رواية حفص عن عاصم",
                "publisher": "مجمع الملك فهد لطباعة المصحف الشريف",
                "riwayah": "hafs_an_asim",
                "ayah_numbering_system": "kufi",
                "version": "3.0",
                "package": source["package"],
                "package_sha256": source["sha256"],
                "obtained_from": "https://github.com/quran-ws/quran-text",
                "text_sha256": text_hash,
                "text_sha256_of": "UTF-8، آية في كل سطر بترتيب المصحف، بلا تطبيع ولا BOM ولا سطر أخير",
            },
        }
        raw = {**self.istiadha, "surah": 0, "range": [], "reference": "الاستعاذة"}
        istiadha = {
            "text": raw["green"][0],
            "word_meanings": [{"word": w, "meaning": m} for w, m in raw["meanings"]],
            "reflections": [self.requote(r, raw, "reflection") for r in raw["reflections"]],
            "pages": [p - PDF_OFFSET for p in raw["pages"]],
        }
        surahs = []
        (OUT / "surahs").mkdir(parents=True, exist_ok=True)
        for s in range(1, 115):
            records = [r for r in self.records if r["ayahs"][0]["surah_number"] == s]
            head = {"surah_number": s, "name": self.titles[s], "ayah_count": self.quran.count(s)}
            surahs.append(head)
            dump(OUT / "surahs" / f"{s:03}.json", {**meta, "surah": head, "records": records})
        dump(OUT / "hidayat-alquran.json",
             {**meta, "istiadhah": istiadha, "surahs": surahs, "records": self.records})
        self.notes.sort(key=lambda n: n["page"])
        dump(OUT / "corrections.json", {
            kind: [{**n, "page": n["page"] - PDF_OFFSET} for n in notes]
            for kind, notes in (("applied", self.notes), ("pending", self.corrections["pending"]))})
        dump(ROOT / "data" / "quote-review.json", {"unmatched": self.unmatched, "differs": self.differs})


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    b = Builder()
    b.build()
    b.write()
    r = b.records
    print("سجلات", len(r), "| معانٍ", sum(len(x["word_meanings"]) for x in r), "| هدايات", sum(len(x["reflections"]) for x in r))
    print(dict(b.stats))
    print("تصحيحات", len(b.notes), "| اقتباسات بلا مطابقة", len(b.unmatched), "| اختلف ضبطها", len(b.differs))
