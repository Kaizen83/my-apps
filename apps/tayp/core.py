import records
from records import new_id

APP = "tayp"
KEYS = ("results", "texts")

SEED = (("fa", "پشتیبانی خوب یعنی گوش دادن دقیق، پرسیدن سؤال درست و پیگیری تا حل کامل مشکل."),
        ("fa", "هر روز ده دقیقه تمرین کنید و به صفحه‌کلید نگاه نکنید تا دست‌ها جای حروف را یاد بگیرند."),
        ("fa", "پیش از تغییر تنظیمات مهم، یک نسخه‌ی پشتیبان بگیرید و مراحل کار را یادداشت کنید."),
        ("en", "Please restart your computer and let me know if the problem still happens."),
        ("en", "The quick brown fox jumps over the lazy dog."),
        ("en", "A good backup is one that you have already tested by restoring it."))


def initial():
    return {"app": APP, "results": [], "texts": [{"id": new_id(), "lang": lang, "text": text} for lang, text in SEED]}


def parse_backup(text):
    return records.check(text, APP, KEYS)


def normalize(text):
    """Arabic and Persian forms of the same letter count as equal."""
    return text.replace("ي", "ی").replace("ك", "ک").replace("‌", " ")


def score(target, typed, seconds):
    """(words per minute, accuracy percent). A word is five correct characters."""
    a, b = normalize(target), normalize(typed)
    correct = sum(x == y for x, y in zip(a, b))
    accuracy = round(100 * correct / max(len(a), len(b), 1))
    return round(correct / 5 / (max(seconds, 1) / 60)), accuracy
