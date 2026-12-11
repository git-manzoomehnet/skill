# بخش کلاینت BasisCore

این پوشه کاملاً از بخش سرور جداست و فقط `SKILL.md` ریشه بین دو بخش مشترک است. ورودی agent برای کار کلاینت فایل `CLIENT.md` است.

## اجرای تست‌ها

```sh
# تست‌های ایستا (بدون مرورگر)
python -m unittest discover -s client/tests -v

# تست همه دستورات در Chrome با کتابخانه‌های واقعی سایت (نیاز به اینترنت، Node و Chrome)
python client/scripts/run_client.py test --profile production

# همان تست‌ها با نسخه npm (بدون اینترنت)
python client/scripts/run_client.py test --profile local
```

گزارش در `client/generated/runtime-report.<profile>.json` ذخیره می‌شود.

## قرار دادن تنظیمات و کتابخانه‌ها در صفحه

```sh
python client/scripts/run_client.py setup page.html host.json out.html
python client/scripts/run_client.py check out.html
```

## تبدیل سایت استاتیک به صفحه‌های کلاینت

قواعد کامل در `references/CONVERSION.md` و قراردادهای داده basispanel در `references/BASISPANEL_DATA.md` است. خلاصه:

- قبل از هر کاری **dmnid**، **آدرس سایت** و آیدی‌های مخصوص پروژه پرسیده شود و جواب واقعی API گرفته شود (اسم فیلدها به حروف حساس است).
- کتابخانه‌ها آخر body: اول alasql، بعد `basiscore.2.39.7.js`، بعد `var host`. توکن‌ها `{##…##}`.
- همه صفحه‌ها و فایل‌های Call در یک پوشه؛ فقط `css/`، `js/`، `images/`، `fonts/` جدا.
- محتوای همه face/layout/else-layoutها داخل `<script type="text/template">`.
