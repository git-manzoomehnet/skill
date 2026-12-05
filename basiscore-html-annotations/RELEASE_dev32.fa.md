# راهنمای تحویل و استفاده از اسکیل dev.32

نسخه پایه: فایل Public نسخه dev.31؛ هش پنج فایل اصلی (SKILL، project_workflow، project_contract، project_policy و dev31_policy) با شاخه main مخزن GitHub تطبیق داده شد. این بسته نسخه توسعه‌یافته محلی است و به GitHub ارسال نشده است.

## تغییرات قطعی
- قرارداد اجرایی مشترک ایجنت‌ها: AGENTS.md، CLAUDE.md، GEMINI.md، SKILL.md و CLI واحد. خروجی واقعی، نه صرفاً توضیح یا تگ CALL. فایل جداگانه INC و مسیر ارجاع باید وجود داشته باشد. خروجی هش‌دار و قابل بررسی است.
- قواعد SEO صفحه Single/List/Show، Canonical واحد، Query ID صفحه Show، JSON-LD، PageIndex هدر/فوتر و LID همه CALLها در زبان غیر فارسی.
- استخراج CSS/JS مشترک در style.inc و script.inc در صورت سازگاری و حفظ ترتیب. موارد غیرهمسان یا میان‌گذاری‌شده بدون بررسی جابه‌جا نمی‌شوند.
- فرم‌های Schema، شماره یکتا، API، کپچا، XML معتبر، اسکریپت‌های مشترک و عدم انتخاب اجباری تک‌گزینه‌ای برای Checkbox. قالب‌های CSS و JS مشترک صرفاً نمونه قابل تطبیق هستند؛ جایگزینی خودکار فایل‌های اصلی پروژه انجام نمی‌شود.
- perpage و pageno با Query تأییدشده؛ کنترل‌های Pagination، Open Graph، Twitter Cards و Requestهای تأییدنشده Show هنوز بازند.

## اجرای پروژه جدید
1. `python -m pip install -r requirements.txt`
2. `python scripts/project_scan.py FRONT inventory.json`
3. ایجنت بر اساس تحلیل طراحی همه صفحات، فایل plan.json را مطابق قرارداد فعلی می‌سازد. کاربر مسئول ساختن selector نیست.
4. `python scripts/run_project.py analyze FRONT plan.json REVIEW`
5. بررسی نشانه‌گذاری و تکمیل شناسه‌ها و اطلاعات اختصاصی در project-requirements.json.
6. `python scripts/run_project.py convert REVIEW answers.json OUTPUT`
7. `python scripts/run_project.py verify OUTPUT`
8. `python -m unittest discover -s tests -v`

فایل‌های OUTPUT خروجی Code-only هستند. برای تحویل کامل، Assets اصلی بدون تغییر نیز باید در بسته پروژه قرار بگیرند. نمونه اجرایی `tests/fixtures/dev32/` شامل سه صفحه مصنوعی، پلان، پاسخ‌ها و خروجی مرجع است. ایدی‌ها و مسیرهای نمونه قابل استفاده در پروژه واقعی نیستند.

## متن پیشنهادی برای ایجنت دیگر
«این اسکیل را کامل بخوان و مطابق AGENTS.md و SKILL.md عمل کن. ابتدا کل پروژه را تحلیل کن. نشانه‌گذاری و تبدیل را فقط با scripts/run_project.py انجام بده؛ از ساختن دستی خروجی یا حذف مرحله verify خودداری کن. برای هر CALL، فایل INC واقعی بساز و همه فایل‌ها را در خروجی ZIP تحویل بده. شناسه‌های مجهول را حدس نزن. طراحی، کلاس‌ها و فایل‌های CSS/JS را بدون تأیید من تغییر نده. اگر امکان اجرای پایتون یا ساخت فایل نداری، صریحاً اعلام کن.»

## نتیجه بررسی
164 آزمون Python موفق؛ آزمون Golden با دو PYTHONHASHSEED متفاوت تمام فایل‌های Review و Output را یکسان یافت؛ Syntax دو اسکریپت عمومی با Node بررسی شد. حذف عمدی footer.inc توسط verify شناسایی شد. تست‌ها ایستای ساختار و نمونه مصنوعی هستند، نه آزمایش واقعی سرور BasisCore یا بررسی مستقل Claude/Gemini. تضمین خروجی یکسان برای یک طراحی خام و دو تحلیل معنایی متفاوت وجود ندارد؛ برای بازتولید دقیق، نسخه اسکیل، Plan و Answers یکسان لازم‌اند.
