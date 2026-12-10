from html import escape

import records
from records import new_id, number, parse_shamsi, shamsi

APP = "amoozesh"
KEYS = ('lessons', 'results')

# the first option is the correct one
SEED = [('میانبرهای پرکاربرد', 'Ctrl+R پاسخ به فرستنده\nCtrl+Shift+R پاسخ به همه\nCtrl+Enter ارسال\nپیش از Reply All فکر کنید همه واقعاً باید پاسخ را ببینند.', [('میانبر پاسخ به همه چیست؟', ['Ctrl+Shift+R', 'Ctrl+R', 'Ctrl+A', 'Ctrl+Enter']), ('Ctrl+Enter چه می\u200cکند؟', ['ارسال ایمیل', 'ذخیره\u200cی پیوست', 'ایمیل جدید', 'جستجو'])]), ('Rules و مرتب\u200cسازی', 'با Rules ایمیل\u200cها خودکار به پوشه منتقل یا دسته\u200cبندی می\u200cشوند.\nQuick Steps چند کار تکراری را با یک کلیک انجام می\u200cدهد.', [('برای انتقال خودکار ایمیل\u200cهای یک فرستنده به پوشه از چه استفاده می\u200cکنید؟', ['Rules', 'Signature', 'Automatic replies', 'BCC']), ('Quick Steps برای چیست؟', ['انجام چند کار با یک کلیک', 'فشرده\u200cسازی پیوست', 'تغییر رمز', 'ساخت امضا'])]), ('ارسال درست', 'برای گروه بزرگی که نباید آدرس هم را ببینند از BCC استفاده کنید.\nبا Schedule send (در Outlook کلاسیک: Delay Delivery) زمان ارسال را تعیین کنید.', [('گیرنده\u200cهای کدام قسمت از دید دیگران پنهان\u200cاند؟', ['BCC', 'CC', 'To', 'Subject']), ('برای ارسال ایمیل در ساعت مشخص؟', ['Schedule send یا Delay Delivery', 'Recall', 'Archive', 'Flag'])]), ('تقویم و جلسه', 'Scheduling Assistant زمان آزاد افراد را نشان می\u200cدهد.\nAutomatic replies هنگام مرخصی به فرستنده\u200cها خبر می\u200cدهد.', [('برای پیدا کردن زمان مناسب همه؟', ['Scheduling Assistant', 'Focused Inbox', 'Rules', 'Signature']), ('پیش از مرخصی چه چیزی را فعال می\u200cکنید؟', ['Automatic replies', 'BCC', 'Delay Delivery', 'Categories'])])]


def initial():
    return {"app": APP, "results": [], "lessons": [{"id": new_id(), "title": t, "body": b, "questions": [{"q": q, "options": list(o)} for q, o in qs]}
                                              for t, b, qs in SEED]}


def parse_backup(text):
    return records.check(text, APP, KEYS)


def handout(lessons):
    parts = ['<!doctype html><html dir="rtl" lang="fa"><meta charset="utf-8"><body style="font-family:Tahoma;max-width:700px;margin:auto">']
    for lesson in lessons:
        parts.append(f'<h2>{escape(lesson["title"])}</h2><p style="white-space:pre-wrap;line-height:2">{escape(lesson["body"])}</p>')
    return "".join(parts + ["</body></html>"]).encode("utf-8")
