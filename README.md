# Hidayat Al-Quran — Verse Guidance in JSON

The Arabic book **Hidayat Al-Quran Al-Karim** (هدايات القرآن الكريم), written by a team of specialists and published by Maalim Al-Tadabbur: 11,989 points of guidance and 2,254 word meanings, in 5,312 records that cover all 6,236 verses. The files are built from the book text by a script, and every verse is checked against the Madinah Mushaf.

> [!NOTE]
> The diacritics have not all been reviewed against the original yet, so small differences may remain.

**Browse it before you download:** <https://kamalyaser31.github.io/hidayat-alquran/>

## Files

| Path | Content |
| --- | --- |
| `json/hidayat-alquran.json` | The whole book, with the isti'adhah and the surah list |
| `json/surahs/001.json` … `114.json` | The same records, one file per surah |
| `json/corrections.json` | Printing errors: corrected, and awaiting approval |
| `book/` | The transcribed book text (Markdown and Word) |
| `sources/` | The mushaf text and the King Fahd Complex package, including its font |
| `data/corrections.json` | Corrections the script applies |
| `data/quote-review.json` | Quran quotes that differ in encoding or do not match the mushaf |
| `schema.json` | JSON Schema, identical in the three book repositories |
| `index.html`, `site/` | The browsing page; `app.js` and `style.css` are identical in the three repositories |
| `scripts/` | `build.py` builds the data, `check.py` checks it, `check_word.py` checks the Word file |

The original PDF (144 MB) is over GitHub's file size limit, so it is not included.

## Record

```json
{
  "id": 5,
  "reference": "1:5",
  "ayahs": [
    {
      "ayah_key": "1:5",
      "surah_number": 1,
      "ayah_number": 5,
      "text": "إِيَّاكَ نَعۡبُدُ وَإِيَّاكَ نَسۡتَعِينُ",
      "is_complete": true
    }
  ],
  "word_meanings": [
    {
      "word": "إِيَّاكَ نَعۡبُدُ",
      "meaning": "نَخصُّك وحدَك بالعبادة."
    },
    {
      "word": "وَإِيَّاكَ نَسۡتَعِينُ",
      "meaning": "لا نَستَعينُ في قَضاءِ حَوائجِنا إلا بكَ."
    }
  ],
  "reflections": [
    "…"
  ],
  "pages": [
    1
  ]
}
```

- `reference`: one verse `"2:255"`, or a range `"78:14-16"`. Guidance shared by several verses is recorded once, under its range.
- `is_complete`: `false` when the record covers part of a verse. This happens only in 2:282, which the book splits into five parts.
- `word`: `null` when the meaning is for the whole verse. This happens in five places.
- `pages`: printed page numbers, the same as the Madinah Mushaf pages. Add 12 for the PDF page.
- `id`: a serial number inside this file only. Use `ayah_key` to link with other data.
- Page numbers in `data/corrections.json` and in the `--- Page N ---` markers of the book text are PDF page numbers; `json/corrections.json` uses printed ones.

## Quran text

Hafs from Asim, Kufi verse numbering: King Fahd Complex text, version 3.0, obtained from [quran-text](https://github.com/quran-ws/quran-text). The source, version and SHA-256 fingerprints are at the head of each JSON data file. Display it with the font in `sources/UthmanicHafs-v-3.0.zip`; some marks may look wrong in other fonts.

### Comparing with another text

A letter-by-letter comparison with a Tanzil text reports differences that are only encoding. This text writes the tanween as `U+08F0`–`U+08F2` where Tanzil often has `U+064B`–`U+064D`, and the sukun as `U+06E1` where Tanzil has `U+0652`. Other marks, and some letters and spaces, differ too. Before comparing, remove the marks, the tatweel, the separate hamza and the spaces, and unify the forms of alef, yeh and waw. Tested on the 6,235 verses recorded whole (all but 2:282, which is split) against the Tanzil text from alquran.cloud, this leaves 114: 112 where that text puts the basmala inside the first verse, and 12:39 and 12:41, where it writes one more letter.

## Build and check

```bash
pip install jsonschema
python scripts/build.py
python scripts/check.py
python scripts/check_word.py   # Word file against the book text; needs python-docx
```

Do not edit the JSON by hand: correct the book text or `data/corrections.json`, then rebuild.

## Other books in the same format

- [Afyaa Al-Wahy](https://github.com/kamalyaser31/afyaa-al-wahy-json)
- [Messages from the Quran](https://github.com/kamalyaser31/quran-messages-book-json)

## Reporting an error

Open an issue with the printed page number or the verse number.

## Rights

All rights in the book belong to its owners. The work here is limited to transcription and technical preparation.

## Developer

**Kamal Yaser**

- Email: [kamalyaser31@gmail.com](mailto:kamalyaser31@gmail.com)
- Telegram: [kamalyaser31](https://t.me/kamalyaser31)

---

# هدايات القرآن الكريم — بيانات الكتاب بصيغة JSON

كتاب **هدايات القرآن الكريم**، صياغة فريق من المتخصصين والباحثين ونشر «معالم التدبر»: 11,989 هداية و2,254 معنى كلمة، في 5,312 سجلًا تغطي آيات المصحف كلها (6,236 آية). يبني السكربت الملفات من نص الكتاب، وتُفحص كل آية على نص مصحف المدينة.

> [!NOTE]
> لم يُراجع التشكيل كله على الأصل بعد، فقد تبقى فيه فروق يسيرة.

**تصفح البيانات قبل تنزيلها:** <https://kamalyaser31.github.io/hidayat-alquran/>

## الملفات

| المسار | المحتوى |
| --- | --- |
| `json/hidayat-alquran.json` | الكتاب كاملاً، ومعه الاستعاذة وقائمة السور |
| `json/surahs/001.json` … `114.json` | السجلات نفسها، ملف لكل سورة |
| `json/corrections.json` | أخطاء الطباعة: ما صُحح، وما ينتظر الاعتماد |
| `book/` | نص الكتاب المفرغ (Markdown وWord) |
| `sources/` | نص مصحف المدينة برواية حفص، ومعه حزمة المجمع وفيها الخط |
| `data/corrections.json` | التصحيحات التي يطبقها السكربت |
| `data/quote-review.json` | اقتباسات قرآنية اختلف ترميزها أو لم تطابق المصحف |
| `schema.json` | مخطط JSON Schema، وهو واحد في مستودعات الكتب الثلاثة |
| `index.html` و`site/` | صفحة التصفح، وملفا `app.js` و`style.css` واحد في المستودعات الثلاثة |
| `scripts/` | `build.py` للبناء، و`check.py` للفحص، و`check_word.py` لفحص ملف Word |

ملف PDF الأصلي (144 ميجابايت) أكبر من حد GitHub للملف الواحد، فليس في المستودع.

## شكل السجل

```json
{
  "id": 5,
  "reference": "1:5",
  "ayahs": [
    {
      "ayah_key": "1:5",
      "surah_number": 1,
      "ayah_number": 5,
      "text": "إِيَّاكَ نَعۡبُدُ وَإِيَّاكَ نَسۡتَعِينُ",
      "is_complete": true
    }
  ],
  "word_meanings": [
    {
      "word": "إِيَّاكَ نَعۡبُدُ",
      "meaning": "نَخصُّك وحدَك بالعبادة."
    },
    {
      "word": "وَإِيَّاكَ نَسۡتَعِينُ",
      "meaning": "لا نَستَعينُ في قَضاءِ حَوائجِنا إلا بكَ."
    }
  ],
  "reflections": [
    "…"
  ],
  "pages": [
    1
  ]
}
```

- **`reference`**: آية `"2:255"`، أو مدى آيات `"78:14-16"`.
- **الهداية المشتركة بين آيات** تُسجَّل مرة واحدة بمداها، مثل `"78:14-16"`.
- **`is_complete`**: تكون `false` إذا كان السجل لجزء من آية. وهذا في آية الدَّين (2:282) وحدها، فقد قسمها الكتاب خمسة أجزاء.
- **`id`**: رقم تسلسلي داخل هذا الملف فقط. استخدم `ayah_key` للربط ببيانات أخرى.
- **`word`**: تكون `null` إذا كان المعنى للآية كلها، لا لكلمة منها. وهذا في خمسة مواضع.
- **`pages`**: رقم الصفحة المطبوع في الكتاب، وهو نفسه رقم صفحة مصحف المدينة. ورقمها في ملف PDF يزيد عليه 12. وما انقسم بين صفحتين موصول، ومعه رقماهما.
- أرقام الصفحات في `data/corrections.json` وفي فواصل نص الكتاب (`--- Page N ---`) هي أرقام ملف PDF؛ أما `json/corrections.json` فبالرقم المطبوع.
- في هداية واحدة (84:16-18) بيت شعر في سطر مستقل، وبين شطريه ` * `.

## نص القرآن

الآيات والاقتباسات القرآنية من مصحف المدينة برواية حفص عن عاصم بالعدّ الكوفي، إصدار مجمع الملك فهد 3.0، عن طريق [quran-text](https://github.com/quran-ws/quran-text). واسم المصدر وإصداره وبصمته في رأس كل ملف.

يحتاج هذا النص إلى خط المجمع المرفق في `sources/UthmanicHafs-v-3.0.zip`، فقد لا تظهر بعض علاماته صحيحة في الخطوط الأخرى.

### المقارنة بنص آخر

من قارن هذا النص بنص تنزيل حرفًا بحرف وجد فروقًا سببها الترميز وحده. فالتنوين هنا `U+08F0` إلى `U+08F2`، وكثيرًا ما يكون في تنزيل `U+064B` إلى `U+064D`، والسكون هنا `U+06E1` وهناك `U+0652`. وتختلف كذلك علامات أخرى وبعض الحروف والمسافات. فقبل المقارنة احذف العلامات والتطويل والهمزة المفردة والمسافات، ووحّد صور الألف والياء والواو. وقد جُرّب ذلك على نص تنزيل من alquran.cloud في 6,235 آية، وهي الآيات كلها إلا 2:282 لأنها مقسومة، فبقيت 114 آية: 112 أُدرجت فيها البسملة أول السورة، والآيتان 12:39 و12:41 وفيهما هناك حرف زائد.

## البناء والفحص

```bash
pip install jsonschema
python scripts/build.py
python scripts/check.py
python scripts/check_word.py   # ملف Word مقابل نص الكتاب، ويحتاج python-docx
```

لا يُعدَّل JSON باليد: يُصحَّح نص الكتاب أو `data/corrections.json`، ثم يُعاد البناء. ويتأكد الفحص من أن كل آية موجودة بنص المصحف، ومن أن حروف المتن في JSON هي حروف الكتاب بلا زيادة ولا نقص.

## كتب أخرى بالبنية نفسها

- [أفياء الوحي](https://github.com/kamalyaser31/afyaa-al-wahy-json)
- [رسائل من القرآن](https://github.com/kamalyaser31/quran-messages-book-json)

## الإبلاغ عن خطأ

افتح بلاغًا (Issue) واذكر رقم الصفحة المطبوع أو رقم الآية.

## الحقوق

حقوق الكتاب محفوظة لأصحابه، والعمل هنا مقصور على التفريغ والتهيئة التقنية.

## المطور

**كمال ياسر**

- البريد الإلكتروني: [kamalyaser31@gmail.com](mailto:kamalyaser31@gmail.com)
- Telegram: [kamalyaser31](https://t.me/kamalyaser31)
