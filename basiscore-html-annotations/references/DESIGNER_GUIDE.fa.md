# راهنمای طراح HTML — نشانه‌گذاری BasisCore v0.2.0

هدف: صفحه باید در مرورگر بدون BasisCore به شکل یک ماکاپ تمیز و قابل ارائه دیده شود. طراح فقط قرارداد داینامیک‌سازی را ثبت می‌کند؛ پیاده‌سازی و اتصال دیتابیس بر عهده توسعه‌دهنده است.

1. ابتدا HTML/CSS واکنش‌گرا بسازید؛ با دادهٔ کاملاً ساختگی و تصاویر امن.
2. مدیر پروژه برای هر بخش تصمیم بگیرد که `server` است یا `client`. تصمیمات را در `assets/bc.manifest.v0.2.0.json` ثبت کنید؛ ابزار AI نباید تصمیم نامعلوم را حدس بزند.
3. پیرامون یک ریشهٔ قابل تبدیل، دو کامنت بگذارید:

```html
<!-- BC:START id="catalog.grid" target="server" command="print" source="catalog.products" -->
<div class="grid" data-bc-region="catalog.grid">
  <article class="card" data-bc-role="face"><h3 data-bc-field="name">محصول نمونهٔ یک</h3></article>
  <article class="card" data-bc-role="mock"><h3>محصول نمونهٔ دو</h3></article>
</div>
<!-- BC:END id="catalog.grid" -->
```

4. اگر ۱۲ کارت برای نمای ۳×۴ دارید، فقط **اولی** `face` و ۱۱ مورد باقی `mock` باشند. از تعداد کارتها اندازه صفحهٔ داده را حدس نزنید؛ pageSize جداگانه است.
5. اگر داده به `src` یا `href` تصویر/لینک می‌رود، `data-bc-attr-src` یا `data-bc-attr-href` را روی همان عنصر بنویسید. فیلدها باید در manifest اعلام شوند.
6. برای فرم/جستجو/فیلتر، ورودی HTML عادی بگذارید و محدوده را `target="client" command="input|select|form"` مشخص کنید. افزودن `bc-triggers` بخشی از **خروجی توسعه‌دهنده** است، نه شرط ماکاپ طراح.
7. برای یک منبع خصوصی یا هویت کاربر، سمت سرور را مشخص کنید. برای دادهٔ عمومی تعاملی، کلاینت ممکن است مناسب باشد؛ انتخاب نهایی با مدیر پروژه است.
8. بگویید بعد از تغییر فیلتر چه می‌شود: «ارسال صفحه جدید به سرور» یا «واکشی API کلاینت». بدون آن، ابزار AI نباید منطق جستجو بسازد.
9. فایل‌های تحویل: HTML مستقل، CSS و تصاویر، manifest با نوع اجرای هر بخش، لیست اتصال‌های نامشخص، نتیجهٔ `scripts/validate_annotations.py` و تأیید مدیر پروژه.

> نکته: `BC:START` و `data-bc-*` در این بسته یک **استاندارد پیشنهادیِ طراحی** هستند؛ خودشان BasisCore اجرا نمی‌کنند.


## توسعه ۰۱ — نشانه‌گذاری تودرتو
در حالت annotation-only، هدر و فوتر کامل را call و فقط محدوده‌های داخلی داینامیک تأییدشده را با parent مستقیم نشانه‌گذاری کنید. فایل `references/NESTED_INCLUDES.md` و نمونه `assets/nested-includes.preview.html` مرجع این مرحله هستند. تولید کد و استخراج INC در این مرحله ممنوع است.

## Command nesting policy (dev.2)
Read `references/command-registry.json` (relative to skill root) as the authoritative editable registry. Only commands with `allowsChildren: true` may own immediate BC child regions; currently call, group and server repeater, per project owner. All others are leaves. Ordinary HTML nesting, view faces and tree child slots remain allowed. Target/source restrictions still apply independently (server group and repeater documented; client repeater nesting unverified). In annotation-only mode do not extract; for explicit conversion use INCLUDE_CONVERSION.md and convert_pages.py.

## سیاست هدر dev.3
لوگو، زبان و آیتم‌های سطح اول منو ثابت‌اند. فقط زیرمنوهای موجود و تأییدشده توسط کاربر نشانه‌گذاری شوند؛ موارد نامشخص pending بمانند. مرجع: `references/HEADER_POLICY.md`.


Mandatory footer policy: read `references/FOOTER_POLICY.md` (or `FOOTER_POLICY.md` within references). Separate contact regions, company introduction (About Us) as an independent PRINT region, social links dynamic, all other content static except confirmed existing category submenus. This overrides earlier broad footer guidance.
