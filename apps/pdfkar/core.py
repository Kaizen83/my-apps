"""Merge, extract, rotate, watermark and stamp PDF files."""
import io
import zlib

from PIL import Image
from pypdf import PdfReader, PdfWriter, Transformation
from pypdf.generic import DecodedStreamObject, DictionaryObject, FloatObject, NameObject, NumberObject, StreamObject


def read(raw):
    try:
        reader = PdfReader(io.BytesIO(raw))
        if reader.is_encrypted and not reader.decrypt(""):
            raise ValueError("این PDF رمز دارد")
        len(reader.pages)
    except ValueError:
        raise
    except Exception:
        raise ValueError("فایل PDF خوانده نشد")
    return reader


def output(writer):
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def merge(files):
    if len(files) < 2:
        raise ValueError("حداقل دو فایل لازم است")
    writer = PdfWriter()
    for raw in files:
        writer.append(read(raw))
    return output(writer)


def page_numbers(text, count):
    """'1-3,5' -> [0, 1, 2, 4]. Empty means every page."""
    text = text.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹،", "0123456789,")).replace(" ", "")
    if not text:
        return list(range(count))
    pages = []
    try:
        for part in text.split(","):
            first, _, last = part.partition("-")
            a, b = int(first), int(last or first)
            if not 1 <= a <= b <= count:
                raise ValueError
            pages.extend(range(a - 1, b))
    except ValueError:
        raise ValueError(f"صفحه‌ها را مثل 1-3,5 بنویسید (فایل {count} صفحه دارد)")
    return pages


def extract(raw, text, rotate=0):
    reader = read(raw)
    writer = PdfWriter()
    for i in page_numbers(text, len(reader.pages)):
        page = writer.add_page(reader.pages[i])
        if rotate:
            page.rotate(rotate)
    return output(writer)


def _upright(page):
    if page.rotation:
        page.transfer_rotation_to_content()
    return float(page.mediabox.left), float(page.mediabox.bottom), float(page.mediabox.width), float(page.mediabox.height)


def _overlay(width, height, resources, content):
    writer = PdfWriter()
    page = writer.add_blank_page(width, height)
    stream = DecodedStreamObject()
    stream.set_data(content.encode("latin-1"))
    page[NameObject("/Resources")] = resources(writer)
    page[NameObject("/Contents")] = writer._add_object(stream)
    return PdfReader(io.BytesIO(output(writer))).pages[0]


def watermark(raw, text):
    """Diagonal grey text. Built-in PDF font, so Latin letters only."""
    if not text.strip() or not text.isascii():
        raise ValueError("متن واترمارک باید انگلیسی باشد؛ برای فارسی از مهر تصویری استفاده کنید")
    safe = text.strip().replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    writer = PdfWriter()
    writer.append(read(raw))
    for page in writer.pages:
        x, y, w, h = _upright(page)
        # keep the whole diagonal text inside the page
        size = min(90, 0.8 * min(w, h) / (len(text.strip()) * 0.7 * 0.707))
        half = len(text.strip()) * size * 0.33

        def resources(target):
            font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                                     NameObject("/BaseFont"): NameObject("/Helvetica-Bold")})
            state = DictionaryObject({NameObject("/ca"): FloatObject(0.25)})
            return DictionaryObject({
                NameObject("/Font"): DictionaryObject({NameObject("/F1"): target._add_object(font)}),
                NameObject("/ExtGState"): DictionaryObject({NameObject("/G1"): target._add_object(state)})})

        c = 0.7071
        content = (f"q /G1 gs 0.4 g BT /F1 {size:.1f} Tf {c} {c} {-c} {c} {w / 2 - half * c:.1f} {h / 2 - half * c:.1f} Tm "
                   f"({safe}) Tj ET Q")
        page.merge_transformed_page(_overlay(w, h, resources, content), Transformation().translate(x, y), over=True)
    return output(writer)


def stamp(raw, image_raw, pages_text, corner="br", percent=25):
    """Place a picture (signature or stamp, transparent PNG works) in a corner of the chosen pages."""
    try:
        image = Image.open(io.BytesIO(image_raw)).convert("RGBA")
    except Exception:
        raise ValueError("تصویر خوانده نشد")
    image.thumbnail((1200, 1200))

    def stream(target, data, space, extra=None):
        obj = StreamObject()
        obj._data = zlib.compress(data)
        obj.update({NameObject("/Type"): NameObject("/XObject"), NameObject("/Subtype"): NameObject("/Image"),
                    NameObject("/Width"): NumberObject(image.width), NameObject("/Height"): NumberObject(image.height),
                    NameObject("/ColorSpace"): NameObject(space), NameObject("/BitsPerComponent"): NumberObject(8),
                    NameObject("/Filter"): NameObject("/FlateDecode")})
        if extra:
            obj[NameObject("/SMask")] = extra
        return target._add_object(obj)

    def resources(target):
        mask = stream(target, image.getchannel("A").tobytes(), "/DeviceGray")
        picture = stream(target, image.convert("RGB").tobytes(), "/DeviceRGB", mask)
        return DictionaryObject({NameObject("/XObject"): DictionaryObject({NameObject("/Im1"): picture})})

    writer = PdfWriter()
    writer.append(read(raw))
    for i in page_numbers(pages_text, len(writer.pages)):
        page = writer.pages[i]
        x, y, w, h = _upright(page)
        iw = w * percent / 100
        ih = iw * image.height / image.width
        margin = w * 0.05
        left = margin if corner[1] == "l" else w - iw - margin
        bottom = margin if corner[0] == "b" else h - ih - margin
        content = f"q {iw:.2f} 0 0 {ih:.2f} {left:.2f} {bottom:.2f} cm /Im1 Do Q"
        page.merge_transformed_page(_overlay(w, h, resources, content), Transformation().translate(x, y), over=True)
    return output(writer)
