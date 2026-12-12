# پروژه اول هوش مصنوعی — جستجوی آگاهانه و ناآگاهانه (Pac-Man)

دانشگاه صنعتی امیرکبیر · درس مبانی و کاربردهای هوش مصنوعی · پاییز ۱۴۰۵

این بسته شامل پیاده‌سازی پنج الگوریتم جستجو (`bfs`, `dfs`, `ucs`, `greedy`, `astar`) و تابع ابتکاری مستقل `heuristic(problem, state)` در فایل `source/search.py`، به‌همراه تست‌ها، نتایج واقعی اجرا، مستندات و اثبات ریاضی هیوریستیک است.

> **قبل از هر چیز بخوانید:** بخش «محدودیت‌ها و موارد تکمیل‌نشده» در انتهای همین فایل را ببینید (اسکرین‌شات GUI، PDFهای اصلی، آزمون روی نقشه‌های مخفی و autograder در این بسته **وجود ندارند**).

## ۱. پیش‌نیازها

- Python ‏۳.۱۰ یا بالاتر (موتور بازی از `int.bit_count` استفاده می‌کند). همهٔ تست‌ها با **Python 3.12.3** اجرا شده‌اند.
- کتابخانهٔ `pygame>=2.5` (فقط برای رابط گرافیکی و ایمپورت `pacman.py`؛ در `source/requirements.txt` آمده است).

## ۲. نصب

```bash
cd source
python -m pip install -r requirements.txt
```

## ۳. اجرا

```bash
cd source
python pacman.py                          # رابط گرافیکی ( [ و ] تغییر نقشه، R بازنشانی، کلیدهای 1..5 الگوریتم‌ها )
python pacman.py --check                  # اجرای headless همهٔ الگوریتم‌ها روی ده نقشه
python pacman.py --check --map classic    # فقط یک نقشه
```

## ۴. اجرای تست‌ها

تست‌ها در پوشهٔ `tests/` هستند و هیچ‌کدام موتور یا `levels.py` را تغییر نمی‌دهند. اگر `pygame` روی سیستم شما نصب است، مستقیم اجرا کنید:

```bash
cd tests
python run_public.py            # ده نقشه × پنج الگوریتم + Validator مستقل (خروجی: ../test_results/test_summary.csv)
python run_heuristic_full.py    # Admissibility/Consistency روی کل گراف حالت (h* دقیق)
python classic_consistency.py   # Consistency روی تمام یال‌های ناحیهٔ گسترش‌یافتهٔ UCS در classic
python random_maps.py 300 12345 # نقشهٔ تصادفی (جایگزین نقشه‌های مخفی): تعداد، seed [آستانهٔ Held-Karp]
python edge_cases.py            # شروع=هدف، Node limit، قطعی بودن
python analysis.py              # داده‌های پرسش‌های تحلیلی گزارش
```

اگر `pygame` نصب **نیست** (مثل محیطی که تست‌های این بسته در آن اجرا شد)، یک stub صرفاً-آزمایشی در `tests/stubs/pygame` هست که فقط `import pygame` را ممکن می‌کند و برای حالت headless کافی است:

```bash
cd tests
PYTHONPATH=stubs python run_public.py          # Linux/macOS
set PYTHONPATH=stubs && python run_public.py   # Windows cmd
```

(برای رابط گرافیکی، stub کافی نیست؛ pygame واقعی لازم است.)

## ۵. ساختار پوشه‌ها

| مسیر | محتوا |
|---|---|
| `source/` | `search.py` (تنها فایل تغییرداده‌شده)، و `pacman.py`، `levels.py`، `requirements.txt` **عیناً مطابق نسخهٔ اولیه** (با md5 بررسی شد) |
| `documentation/` | معرفی، جزئیات پیاده‌سازی، تحلیل الگوریتم‌ها، اثبات هیوریستیک، نتایج تست، مشکلات و راه‌حل‌ها، لاگ توسعه، گزارش نهایی |
| `test_results/` | `test_summary.csv/.md`، لاگ‌های اجرا (`execution_logs/`)، رندر متنی مسیرها (`screenshots/`) |
| `presentation/` | ≥۲۰ پرسش و پاسخ دفاع، بخش‌های مهم کد |
| `tests/` | اسکریپت‌های تست و تحلیل |
| `original_files/` | اسکلت اولیهٔ `search.py` و متن استخراج‌شدهٔ فایل‌های پروژه |
| `FINAL_CHECKLIST.md` | وضعیت `PASS/FAIL/NOT TESTED` هر معیار پذیرش |

## ۶. خلاصهٔ نتایج واقعی (جزئیات: `test_results/test_summary.md`)

- هر ۵ الگوریتم روی ۹ نقشهٔ دارای جواب، پلن معتبر برمی‌گردانند؛ روی `nosol` همه `None` می‌دهند. همهٔ پلن‌ها با Validator مستقل (بازپخش با `get_successors`) تأیید شدند. گسترش تکراری: ۰ در همه اجراها.
- هزینهٔ UCS و A* در همهٔ نقشه‌ها برابر است. در `classic`: UCS ‏۱۵۲٬۸۹۲ گره، A* ‏۲٬۰۸۹ گره (هر دو هزینه ۸۰٫۵).
- هیوریستیک: ۰ نقض Admissibility/Consistency روی ۹ گراف کامل، ۴۹۴٬۶۶۸ یال در classic و ۱۳۰۰ نقشهٔ تصادفی؛ اثبات ریاضی در `documentation/Heuristic_Proof.md` (در حین کار یک خطای اثبات/پیاده‌سازی پیدا و اصلاح شد: `documentation/Challenges_and_Solutions.md`).

## ۷. محدودیت‌ها و موارد تکمیل‌نشده

1. **رابط گرافیکی اجرا نشد و اسکرین‌شات ندارم.** `pygame` در محیط اجرای من نصب‌شدنی نبود (بدون اینترنت). فقط حالت `--check` (با stub) اجرا شد. گزارش PDF نیازمند تصاویر خروجی بازی است: آن‌ها را باید خودتان با اجرای `python pacman.py` بگیرید. در `test_results/screenshots/` فقط **رندر متنی** پلن‌های واقعی هست که اسکرین‌شات نیست.
2. **`python -m pip install -r requirements.txt` اجرا نشد** (بدون شبکه).
3. **فایل‌های `AI_P01_Description.pdf`، `Appendix.pdf` و `AI_P01_Resources.zip` به‌صورت فایل در اختیار من نبود**؛ فقط متن استخراج‌شدهٔ آن‌ها بود (در `original_files/project_files_text_extract.md`). آن سه فایل را خودتان به `original_files/` اضافه کنید.
4. **نقشه‌های مخفی و autograder کلاس در دسترس نبودند**؛ تعمیم‌پذیری فقط با ۱۳۰۰ نقشهٔ تصادفی تولیدشده توسط خودم سنجیده شده است، نه با نقشه‌های واقعی ارزیابی.
5. هیوریستیک به دو ثابت مستند در صورت‌مسئله تکیه دارد که از API قابل خواندن نیستند: طول تخفیف = ۵ اقدام و هزینهٔ Wait = ۱. اگر موتور ارزیابی این‌ها را عوض کند، اثبات باید بازبینی شود.
6. روی نقشه‌های بزرگ با ۱۶ هدف (۱۸×۱۴، آزمون مقیاس‌پذیری) هم UCS و هم A* به محدودیت ۴۰۰٬۰۰۰ گره می‌رسند.
7. نام، شمارهٔ دانشجویی و سایر مشخصات در صفحهٔ اول `documentation/Final_Report.md` به‌عنوان جانگهدار خالی است و باید توسط شما پر شود.
8. تحویل رسمی در کورسز طبق صورت‌مسئله باید با نام `StudentID_P01.zip` باشد؛ نام `AI_Search_Project_Final.zip` مطابق دستور شما برای این بسته است.
