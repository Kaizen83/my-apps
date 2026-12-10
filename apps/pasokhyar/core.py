import json
import uuid

KEYS = ("templates",)
APP = "pasokhyar"


def template(title, category, lang, subject, body):
    return {"id": uuid.uuid4().hex[:10], "title": title.strip(), "category": category.strip() or "عمومی",
            "lang": lang, "subject": subject.strip(), "body": body.strip()}


SAMPLES = [('تغییر رمز عبور', 'حساب کاربری', 'fa', 'رمز عبور شما تغییر کرد', 'سلام {نام} عزیز،\nرمز عبور حساب شما تغییر کرد. رمز موقت را جداگانه دریافت می\u200cکنید. لطفاً در اولین ورود آن را عوض کنید.\nبا احترام\n{امضا}'), ('Password reset', 'حساب کاربری', 'en', 'Your password has been reset', 'Hi {name},\nYour password has been reset. You will receive the temporary password separately. Please change it at your first sign-in.\nRegards,\n{signature}'), ('مشکل Outlook', 'Outlook', 'fa', 'راهنمای رفع مشکل Outlook', 'سلام {نام} عزیز،\nلطفاً Outlook را کامل ببندید و دوباره باز کنید. اگر مشکل ادامه داشت، سیستم را ری\u200cاستارت کنید و نتیجه را اطلاع دهید.\nبا احترام\n{امضا}'), ('Outlook issue', 'Outlook', 'en', 'Steps to fix your Outlook issue', 'Hi {name},\nPlease close Outlook completely and open it again. If the problem continues, restart your computer and let me know the result.\nRegards,\n{signature}'), ('دریافت درخواست', 'تیکت', 'fa', 'درخواست شما ثبت شد: {موضوع درخواست}', 'سلام {نام} عزیز،\nدرخواست شما دریافت شد و در حال بررسی است.\nبا احترام\n{امضا}'), ('Ticket resolved', 'تیکت', 'en', 'Resolved: {issue}', 'Hi {name},\nThe issue ({issue}) has been resolved. Please reply if you still see it.\nRegards,\n{signature}')]


def initial():
    return {"app": APP, "templates": [template(*s) for s in SAMPLES]}


def parse_backup(text):
    data = json.loads(text)
    keys = ("title", "category", "lang", "subject", "body")
    if not (isinstance(data, dict) and data.get("app") == APP and isinstance(data.get("templates"), list)
            and all(isinstance(t, dict) and all(isinstance(t.get(k), str) for k in keys) for t in data["templates"])):
        raise ValueError("invalid backup")
    return data
