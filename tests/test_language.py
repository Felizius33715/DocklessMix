import unittest
import dockless as m

class LanguageTests(unittest.TestCase):
    def test_all_strings_translate(self):
        for source, expected in m.EN.items():
            with self.subTest(source=source):
                self.assertEqual(m.translate(source,"en"),expected)
                self.assertEqual(m.translate(source,"ru"),source)
    def test_dynamic_and_nested_status(self):
        self.assertEqual(m.translate("Возвращено окон: 3.","en"),"Recovered windows: 3.")
        self.assertEqual(m.translate("Ошибка: Сначала включите независимый Mix.","en"),"Error: Enable independent Mix first.")
        self.assertEqual(m.translate("Mix отделён. Edit и верхнее меню остаются в Pro Tools.","en"),"Mix is detached. Edit and the main menu remain in Pro Tools.")
    def test_unrecognized_error_preserved(self):
        self.assertEqual(m.translate("Windows error 5","en"),"Windows error 5")
