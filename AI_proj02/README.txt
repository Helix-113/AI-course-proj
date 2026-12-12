StudentID_P02  (پروژه دوم هوش مصنوعی: سودوکو به‌عنوان CSP)

Report.html   گزارش کامل (با مرورگر باز شود؛ نام و شماره دانشجویی روی جلد باید پر شود)
Project/      پروژه؛ فقط سه فایل زیر تکمیل شده‌اند و بقیه دست‌نخورده‌اند:
                sudoku.py          (mycsp_solve)
                myCSP/mycsp.py     (الگوریتم‌های CSP)
                local_search.py    (Min-Conflicts)
Experiments/  تست‌ها، اسکریپت آزمایش‌ها و نتایج خام (results/)

اجرای برنامه (داخل Project):
    python -m pip install -r requirements.txt
    python main.py

اجرای تست‌ها (بدون pygame؛ داخل Experiments):
    python test_basic.py
    python test_units.py
    sh run_all.sh        # همه آزمایش‌های گزارش (حدود ۴۰ دقیقه)
