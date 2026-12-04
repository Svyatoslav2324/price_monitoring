from io import BytesIO
from unittest import TestCase

from openpyxl import load_workbook

from app.order_sheet import parse_sheet, template


URL = "https://www.ozon.ru/product/telefon-123/"


def sheet(*rows):
    book = load_workbook(BytesIO(template()))
    for row in rows:
        book.active.append(row)
    result = BytesIO()
    book.save(result)
    book.close()
    return result.getvalue()


class ImportRules(TestCase):
    def test_blank_interval_and_explicit_hour_merge_into_one_order(self):
        data = sheet((URL, None), (" " + URL, 60), (None, None))
        self.assertEqual(parse_sheet(data), {URL: 60})

    def test_conflicting_interval_identifies_second_row(self):
        with self.assertRaisesRegex(ValueError, "Строка 3: ссылка повторяется"):
            parse_sheet(sheet((URL, 360), (URL, 1440)))

    def test_invalid_card_rejects_batch_with_valid_first_row(self):
        for url in ("https://ozon.ru.example.org/product/123", "https://ozon.ru/cart"):
            with self.subTest(url=url), self.assertRaisesRegex(ValueError, "Строка 3"):
                parse_sheet(sheet((URL, 360), (url, 360)))
