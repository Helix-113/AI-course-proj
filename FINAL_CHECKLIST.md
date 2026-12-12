# چک‌لیست نهایی

وضعیت‌ها: **PASS** = با شواهد اجرایی/ریاضی تأیید شد؛ **FAIL** = برآورده نشد؛ **NOT TESTED** = آزموده نشد. شواهد در ستون آخر.

## الف) معیارهای پذیرش پروژه

| # | معیار | وضعیت | شواهد / توضیح |
|---|---|---|---|
| 1 | معماری پروژه کامل شناخته شد | PASS | `Implementation_Details.md`، `Project_Overview.md` (از کد واقعی) |
| 2 | فقط فایل مجاز تغییر کرده | PASS | md5 `pacman.py`, `levels.py`, `requirements.txt` با اصل یکسان؛ فقط `search.py` تغییر کرده |
| 3 | BFS صحیح | PASS | ۹/۹ نقشه پلن معتبر؛ کمترین گام در ۱۳۰۰ نقشهٔ تصادفی |
| 4 | DFS صحیح | PASS | ۹/۹ معتبر؛ قطعی؛ بهینه نیست (مورد انتظار) |
| 5 | UCS بهینه | PASS | هزینه = h* دقیق در همهٔ نقشه‌های گراف کامل/تصادفی |
| 6 | Greedy مطابق تعریف | PASS | فقط `h`؛ ۹/۹ معتبر |
| 7 | A* بهینه | PASS | هزینه = UCS در همه؛ ۱۳۰۰ نقشه |
| 8 | Heuristic مستقل | PASS | `heuristic(problem, state)` در `search.py`؛ هم Greedy هم A* آن را صدا می‌زنند |
| 9 | Admissibility اثبات شده | PASS | `Heuristic_Proof.md` §۵؛ تجربی: ۰ نقض (مشروط به دو ثابت مستند: ۵ و ۱) |
| 10 | Consistency اثبات شده | PASS | `Heuristic_Proof.md` §۵–۶؛ یک خطای اولیه با تست پیدا و اصلاح شد؛ ۰ نقض نهایی |
| 11 | همهٔ مؤلفه‌های SearchState در Duplicate Detection | PASS | کلید = کل حالت؛ آزمایش کلید ناقص: شکست/نابهینگی |
| 12 | Parent Tracking صحیح | PASS | Validator مستقل ۴۵/۴۵ |
| 13 | هزینه از API واقعی | PASS | جمع `step_cost` از `get_successors`؛ هزینهٔ بازپخش = گزارش‌شده |
| 14 | پرتال درست | PASS | یال‌های استاتیک پرتال‌آگاه؛ تصادفی ۱۱۲/۳۰۰ نقشه با پرتال؛ classic |
| 15 | Poison/Antidote درست | PASS | `poison` (UCS/A* ۲۳)؛ تصادفی |
| 16 | Discount درست | PASS | `discount`, classic؛ تصادفی ۱۴۹/۳۰۰ |
| 17 | Fruit و Power Pellet درست | PASS | `fruits`, `warmup`; تصادفی با پیش‌نیاز |
| 18 | Wait و Ghost Timing درست | PASS | `patrol`، classic، نقشهٔ سفارشی شفت (با W: ۷؛ بدون W: None) |
| 19 | نقشهٔ بدون جواب | PASS | `nosol` → `None` برای هر ۵؛ ۵۲/۳۰۰ بدون جواب در تصادفی |
| 20 | تست هر ده نقشهٔ عمومی | PASS | `test_summary.csv` (۵۰ ردیف) |
| 21 | مسیر خروجی مستقل اعتبارسنجی شد | PASS | `harness.validate_plan`؛ ۴۵/۴۵ |
| 22 | نتایج واقعی ثبت شده | PASS | `test_results/execution_logs/` |
| 23 | گزارش فنی و تحلیلی آماده | PASS | `documentation/Final_Report.md` و اسناد دیگر |
| 24 | پاسخ به پرسش‌های صفحات ۱۵–۱۷ صورت‌مسئله | PASS | `Final_Report.md` §۷–۸ (همه با داده؛ تصاویر GUI ندارد) |
| 25 | دانشجو بتواند تصمیم‌ها را توضیح دهد | NOT TESTED | ۳۲ پرسش و پاسخ آماده است ولی توانایی دانشجو قابل آزمون من نیست |

## ب) الزامات تحویل ZIP

| # | مورد | وضعیت | توضیح |
|---|---|---|---|
| 26 | ساختار پوشه مطابق مشخصات | PASS | با `find` بررسی شد |
| 27 | تست‌ها پیش از ZIP از ابتدا اجرا شدند | PASS | همهٔ اسکریپت‌ها از داخل بستهٔ نهایی اجرا شدند |
| 28 | کد داخل ZIP = کد تست‌شده | PASS | md5 `search.py` پیش و پس از بسته‌بندی یکسان |
| 29 | ZIP قابل استخراج و تست پس از استخراج | PASS | در مرحلهٔ ساخت ZIP بررسی شد (گزارش در پیام نهایی) |
| 30 | README کافی | PASS | شامل نصب، اجرا، تست، محدودیت‌ها |
| 31 | `python pacman.py --check` | PASS | با stub برای pygame (`pacman_check_all.txt`) |
| 32 | `python pacman.py --check --map classic` | PASS | `pacman_check_classic.txt` |
| 33 | `python -m pip install -r requirements.txt` | NOT TESTED | بدون شبکه |
| 34 | رابط گرافیکی `python pacman.py` | NOT TESTED | pygame واقعی در دسترس نبود |
| 35 | اسکرین‌شات‌های واقعی | FAIL | وجود ندارد؛ فقط رندر متنی (`test_results/screenshots/`) |
| 36 | `original_files/AI_P01_Description.pdf`, `Appendix.pdf`, `AI_P01_Resources.zip` | FAIL | به‌صورت فایل در اختیار نبود؛ فقط متن استخراج‌شده و اسکلت اولیهٔ `search.py` گذاشته شد |
| 37 | تست روی نقشه‌های مخفی | NOT TESTED | در دسترس نبود؛ جایگزین: ۱۳۰۰ نقشهٔ تصادفی |
| 38 | autograder کلاس | NOT TESTED | توزیع نمی‌شود. (فقط شرط مشابهش را سنجیدم: A* خیلی کمتر از UCS روی `heuristic` (۱۸ در برابر ۱۶۷) و classic (۲٬۰۸۹ در برابر ۱۵۲٬۸۹۲)) |
| 39 | نام و شمارهٔ دانشجویی در گزارش | FAIL | جانگهدار؛ باید توسط دانشجو پر شود |
| 40 | ثبت مراحل توسعه | PASS | `Development_Log.md`, `Challenges_and_Solutions.md` |
| 41 | ≥۲۰ پرسش دفاع | PASS | ۳۲ پرسش |
| 42 | فایل‌های موقت/cache/venv در ZIP نیست | PASS | `__pycache__` و `.pyc` حذف شدند (در مرحلهٔ ساخت بررسی می‌شود) |

## ج) خطاهای شناخته‌شده/محدودیت‌ها (پنهان نشده)
- هیوریستیک ارواح/سم/Wait را مدل نمی‌کند (کران محافظه‌کار).
- روی ۱۶ هدف در نقشهٔ ۱۸×۱۴ A* و UCS به سقف گره می‌رسند.
- DFS در classic مسیر ۳۲۷۰ گامی (هزینه ۴۲۹۴٫۵) می‌دهد.
- اثبات به ثابت‌های ۵ و ۱ (غیرقابل خواندن از API) تکیه دارد.
- نام ZIP رسمی تحویل در کورسز طبق صورت‌مسئله `StudentID_P01.zip` است.
