# چک‌لیست تحویل پروژه به توسعه‌دهنده

| بررسی | وضعیت نسخهٔ نمونه | اقدام لازم |
|---|---|---|
| صفحهٔ HTML مستقل و ۱۲ کارت | آماده | بررسی مرورگر و موبایل |
| نشانه‌های Client/Server | آماده، ۱۶ محدوده | تأیید توسط مدیر پروژه |
| Binding نمونه‌ها | آماده | تطبیق نام ستون‌ها با دیتابیس واقعی |
| Server dbsource/print/list/tree/call | الگوی کد | مشخص کردن source, member, MID, LID, اتصال و Compiler |
| Client api/chart/view/repeater/callback/group | الگوی کد | بررسی URL واقعی، سیاست CORS/Auth، ساختار پاسخ |
| Client input/select/form/schema | الگوی کد | تعیین رخدادها، قرارداد Submit، Schema و احراز هویت |
| اتصال جستجو/مرتب‌سازی به فهرست سرور | حل‌نشده | ناوبری URL سمت سرور یا Data Bridge صریح |
| API نوشتن خبرنامه | حل‌نشده | endpoint دارای مجوز، rate-limit، CSRF و اعتبارسنجی |
| تست ۰/۱/۱۲/۳۰ رکورد | موردنیاز | تست با Compiler واقعی و Client runtime |
| تست امنیت/RTL/Responsive | موردنیاز | اجرای تست مرورگر و بررسی دسترسی‌پذیری |

**علامت PASS ابزار نشانه‌گذاری** فقط نشان‌دهندهٔ سازگاری ساختار HTML و manifest است و دربارهٔ اتصال واقعی اطلاعاتی نمی‌دهد.


## توسعه ۰۱ — نشانه‌گذاری تودرتو
در حالت annotation-only، هدر و فوتر کامل را call و تمام محدوده‌های داخلی را با parent مستقیم نشانه‌گذاری کنید. فایل `references/NESTED_INCLUDES.md` و نمونه `assets/nested-includes.preview.html` مرجع این مرحله هستند. تولید کد و استخراج INC در این مرحله ممنوع است.

## Command nesting policy (dev.2)
Read `references/command-registry.json` (relative to skill root) as the authoritative editable registry. Only commands with `allowsChildren: true` may own immediate BC child regions; currently call, group and server repeater, per project owner. All others are leaves. Ordinary HTML nesting, view faces and tree child slots remain allowed. Target/source restrictions still apply independently (server group and repeater documented; client repeater nesting unverified). In annotation-only mode do not extract; for explicit conversion use INCLUDE_CONVERSION.md and convert_pages.py.


Mandatory footer policy: read `references/FOOTER_POLICY.md` (or `FOOTER_POLICY.md` within references). Separate contact regions, company introduction (About Us) as an independent PRINT region, social links dynamic, all other content static except confirmed existing category submenus. This overrides earlier broad footer guidance.
