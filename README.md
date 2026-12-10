# بسته‌ی برنامه‌ها (۳۵ برنامه)
pasokhyar، nameyar، khaneyar، paksaz، ideh، hesab، abzar، tamarkoz، personel، rahkar، emza، safar، madarek، monasebat، enteghal، qrsaz، pdfkar، clipyar، rahnama، sorat، prompter، bazi، jalase، nazar، amoozesh، khaterat، varzesh، ghaza، ketabkhane، kart، dong، itbox، tayp، roydad، taraz

## ساخت (هر بار یک برنامه)
1. یک مخزن Private در GitHub بسازید و محتوای این پوشه را همراه .github آپلود کنید.
2. تب Actions ← Build one app ← Run workflow ← نام برنامه را انتخاب کنید.
3. پس از پایان، از بخش Artifacts فایل APK و نصب‌کننده‌ی ویندوز را بگیرید.
پاک‌ساز و کلیپ‌یار فقط ویندوز و سرعت‌سنج و تراز فقط اندروید است. انتقال فایل، کارگاه PDF و پاک‌ساز همگام‌سازی ندارند؛ کلیپ‌یار هم عمداً ندارد. پیش از نصب APK جدید، پشتیبان بگیرید و نسخه‌ی قبلی را حذف کنید.

## همگام‌سازی (اختیاری، یک Worker برای همه به‌جز پاک‌ساز)
1. در Cloudflare یک دیتابیس D1 بسازید و cloud/schema.sql را در Console آن اجرا کنید.
2. یک Worker جدید با کد cloud/worker.js بسازید.
3. Binding از نوع D1 با نام DB و Secret با نام TOKEN (رمز طولانی و تصادفی) اضافه کنید.
4. در هر برنامه آدرس را با نام همان برنامه وارد کنید، مثلاً https://…workers.dev/safar
عکس و PDF همگام نمی‌شوند؛ آن‌ها فقط در پشتیبان zip هستند.
