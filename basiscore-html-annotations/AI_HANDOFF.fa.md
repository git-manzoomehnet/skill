# دستور جاری dev.31 — اولویت مطلق
برای پروژه جدید فقط دستورهای SKILL.md و references/PROJECT_WORKFLOW_dev31.md و قواعد بدون تغییر در references/PROJECT_WORKFLOW_dev30.md معتبرند. اسکیل خودش تحلیل معنایی و طرح داخلی را تهیه می‌کند؛ کاربر فقط فرانت، شناسه‌های اختصاصی و تصمیم‌های مبهم را می‌دهد. قواعد تاریخی پایین نباید باعث پرسش درباره Schema/Debug یا تولید Client پیش‌فرض شوند. تغییرات dev.31 در موتور و آزمون‌ها وجود دارند؛ طراحی کامل و قرارداد CSS/JS همچنان بررسی می‌خواهند.

# اولویت نسخه dev.27

دستورهای جاری در `SKILL.md` و `references/PROJECT_WORKFLOW_dev31.md` هستند. متن قدیمی زیر صرفاً مرجع تاریخی است. کاربر فقط فرانت و شناسه‌های اختصاصی پروژه را می‌دهد. هدر، منو، کرسر و جستجو یک CALL با header.inc دارند، بدون CALL تودرتو و STATIC نشانه‌گذاری نمی‌شود.

# راهنمای تحویل این اسکیل به هوش مصنوعی

## فایل‌های لازم
این بسته را به‌صورت ZIP در اختیار هوش مصنوعی قرار دهید و از آن بخواهید ابتدا `SKILL.md`، سپس فایل‌های `references/` و `assets/bc.manifest.v0.2.0.json` را مطالعه کند. فایل‌های `assets/` نمونهٔ نمایشی هستند، نه اطلاعات پروژهٔ واقعی شما.

## متن پیشنهادی درخواست
«از اسکیل basiscore-html-annotations نسخهٔ 0.2.0 داخل ZIP استفاده کن. ابتدا SKILL.md و تمام مراجع مرتبط را بخوان. HTML/CSS پروژهٔ من را بررسی کن و محدوده‌های داینامیک را مشخص کن. برای هر محدوده‌ای که محل اجرای Client یا Server آن را اعلام نکرده‌ام، از من سؤال کن و بدون تصمیم صریح کد آن محدوده را تولید نکن. هیچ API، آدرس، اعتبارنامه، schema، member یا قرارداد backend را حدس نزن. HTML قابل‌پیش‌نمایش، Manifest، نقشهٔ پیاده‌سازی Client و Server، گزارش اعتبارسنجی و وابستگی‌های حل‌نشده را تحویل بده. کدهای Blueprint را به‌عنوان اجرای واقعی تأییدشده معرفی نکن.»

## مواردی که باید همراه درخواست پروژه ارائه شوند
- HTML، CSS و JavaScript پروژه یا طراحی موردنظر
- تصمیم صریح `target=client` یا `target=server` برای هر محدوده (در صورت نامشخص بودن، از AI بخواهید سؤال کند)
- مشخصات واقعی منابع داده، API، Schema و سطح دسترسی، در صورت وجود؛ بدون رمز یا اطلاعات محرمانه
- رفتارهای مورد انتظار، طراحی واکنش‌گرا و محدودیت‌های پروژه

## اجرا و بررسی محلی
از ریشهٔ پوشهٔ اسکیل:

```bash
python -m pip install -r requirements.txt
python scripts/validate_annotations.py assets/showcase.preview.html --manifest assets/bc.manifest.v0.2.0.json
python -m unittest discover -s tests -v
```

تعداد صحیح نمونه: **۱۶ محدوده و ۸ منبع**. هشدارهای مربوط به منابع حل‌نشده طبیعی‌اند و به معنی اتصال موفق نیستند.

## محدودیت‌ها
`BC:*` نشانهٔ طراحی است، نه دستور رسمی BasisCore. تبدیل‌کنندهٔ آزمایشی فقط بعضی الگوهای `print/list` را پوشش می‌دهد. قالب‌های پوشهٔ `generated/` نقشهٔ اتصال هستند و باید با Runtime واقعی Client/Server آزمایش شوند.


## توسعه ۰۱ — نشانه‌گذاری تودرتو
در حالت annotation-only، هدر و فوتر کامل را call و فقط محدوده‌های داخلی داینامیک تأییدشده را با parent مستقیم نشانه‌گذاری کنید. فایل `references/NESTED_INCLUDES.md` و نمونه `assets/nested-includes.preview.html` مرجع این مرحله هستند. تولید کد و استخراج INC در این مرحله ممنوع است.

## Command nesting policy (dev.2)
Read `references/command-registry.json` (relative to skill root) as the authoritative editable registry. Only commands with `allowsChildren: true` may own immediate BC child regions; currently call, group and server repeater, per project owner. All others are leaves. Ordinary HTML nesting, view faces and tree child slots remain allowed. Target/source restrictions still apply independently (server group and repeater documented; client repeater nesting unverified). In annotation-only mode do not extract; for explicit conversion use INCLUDE_CONVERSION.md and convert_pages.py.

## سیاست هدر dev.3
لوگو، زبان و آیتم‌های سطح اول منو ثابت‌اند. فقط زیرمنوهای موجود و تأییدشده توسط کاربر نشانه‌گذاری شوند؛ موارد نامشخص pending بمانند. مرجع: `references/HEADER_POLICY.md`.


Mandatory footer policy: read `references/FOOTER_POLICY.md` (or `FOOTER_POLICY.md` within references). Separate contact regions, company introduction (About Us) as an independent PRINT region, social links dynamic, all other content static except confirmed existing category submenus. This overrides earlier broad footer guidance.
