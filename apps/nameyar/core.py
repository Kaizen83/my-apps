import json
import uuid

KEYS = ("templates",)
APP = "nameyar"


def template(title, category, lang, subject, body):
    return {"id": uuid.uuid4().hex[:10], "title": title.strip(), "category": category.strip() or "عمومی",
            "lang": lang, "subject": subject.strip(), "body": body.strip()}


SAMPLES = [('نمونه: پیگیری', 'نمونه', 'fa', 'پیگیری: {موضوع}', 'با سلام\n{نام} گرامی،\nپیرو مکاتبه\u200cی قبلی درباره\u200cی {موضوع}، خواهشمند است نتیجه را اعلام فرمایید.\nبا تشکر\n{امضا}'), ('نمونه: درخواست', 'نمونه', 'fa', 'درخواست {موضوع}', 'با سلام\n{نام} گرامی،\nخواهشمند است نسبت به {موضوع} دستور اقدام صادر فرمایید.\nبا احترام\n{امضا}'), ('Sample: meeting request', 'Sample', 'en', 'Meeting request: {topic}', 'Dear {name},\nCould we arrange a short meeting about {topic} on {date}? Please let me know a time that suits you.\nKind regards,\n{signature}')]


def initial():
    return {"app": APP, "templates": [template(*s) for s in SAMPLES]}


def parse_backup(text):
    data = json.loads(text)
    keys = ("title", "category", "lang", "subject", "body")
    if not (isinstance(data, dict) and data.get("app") == APP and isinstance(data.get("templates"), list)
            and all(isinstance(t, dict) and all(isinstance(t.get(k), str) for k in keys) for t in data["templates"])):
        raise ValueError("invalid backup")
    return data
