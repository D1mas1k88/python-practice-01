"""Проверки настоящих запусков программы. Журналы создаются во временной папке."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class PurchaseTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name)
        self.script = self.folder / "main.py"
        shutil.copyfile(Path(__file__).resolve().parents[1] / "main.py", self.script)
        self.log = self.folder / "errors.log"

    def run_program(self, *arguments, input_text=None, cwd=None):
        return subprocess.run(
            [sys.executable, "-X", "utf8", str(self.script), *arguments],
            input=input_text or "",
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=dict(os.environ, PYTHONIOENCODING="utf-8"),
            cwd=cwd or self.folder,
            timeout=10,
        )

    def assert_success(self, result, *expected):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        for text in expected:
            self.assertIn(text, result.stdout)

    def assert_input_error(self, *arguments):
        previous = self.log.read_text(encoding="utf-8") if self.log.exists() else ""
        result = self.run_program(*arguments)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Ошибка:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertNotIn("Final price:", result.stdout)
        current = self.log.read_text(encoding="utf-8")
        self.assertTrue(current.startswith(previous))
        self.assertGreater(len(current), len(previous))
        self.assertIn("ValueError:", current[len(previous):])
        self.assertIn("Message:", current[len(previous):])

    def test_assignment_example(self):
        result = self.run_program("Wireless Mouse", "2000", "--quantity", "2")
        self.assert_success(
            result, "Product: Wireless Mouse", "Price: 2000.00 RUB", "Quantity: 2",
            "Total price: 4000.00 RUB", "Discount: 5%",
            "Discount amount: 200.00 RUB", "Final price: 3800.00 RUB",
        )
        self.assertFalse(self.log.exists())

    def test_verbose_example(self):
        arguments = ("Keyboard", "4500", "--quantity", "2", "--discount", "10", "--currency", "USD")
        normal = self.run_program(*arguments)
        verbose = self.run_program(*arguments, "--verbose")
        self.assert_success(normal, "Final price: 8100.00 USD")
        self.assert_success(verbose, "Подробный расчёт:", "9000.00 × 10%", "9000.00 - 900.00 = 8100.00 USD")
        self.assertTrue(verbose.stdout.startswith(normal.stdout))
        self.assertNotIn("Подробный расчёт:", normal.stdout)

    def test_default_quantity(self):
        self.assert_success(self.run_program("Товар", "100"), "Quantity: 1", "Final price: 95.00 RUB")

    def test_discount_boundaries_and_fraction(self):
        for discount, expected in (("0", "100.00"), ("100", "0.00"), ("2,5", "97.50")):
            with self.subTest(discount=discount):
                self.assert_success(
                    self.run_program("Товар", "100", "--discount", discount),
                    f"Final price: {expected} RUB",
                )

    def test_currencies(self):
        for currency in ("RUB", "USD", "eur"):
            with self.subTest(currency=currency):
                self.assert_success(
                    self.run_program("Товар", "100", "--currency", currency),
                    f"Final price: 95.00 {currency.upper()}",
                )

    def test_money_rounding_and_decimal_comma(self):
        self.assert_success(
            self.run_program("Товар", "0,10", "--quantity", "3", "--discount", "0"),
            "Total price: 0.30 RUB", "Final price: 0.30 RUB",
        )
        self.assert_success(
            self.run_program("Товар", "0.50", "--discount", "3"),
            "Discount amount: 0.02 RUB", "Final price: 0.48 RUB",
        )

    def test_invalid_prices(self):
        for value in ("0", "-1", "abc", "NaN", "inf", "0.001", "1e99"):
            with self.subTest(price=value):
                self.assert_input_error("Товар", value)

    def test_invalid_quantities(self):
        for value in ("0", "-1", "abc", "1.5"):
            with self.subTest(quantity=value):
                self.assert_input_error("Товар", "100", "--quantity", value)

    def test_invalid_discounts(self):
        for value in ("-1", "101", "abc", "NaN", "inf"):
            with self.subTest(discount=value):
                self.assert_input_error("Товар", "100", "--discount", value)

    def test_empty_name_and_unknown_currency(self):
        self.assert_input_error("", "100")
        self.assert_input_error("   ", "100")
        self.assert_input_error("Товар", "100", "--currency", "XYZ")

    def test_argument_syntax_errors_are_logged(self):
        for arguments in (
            ("Товар",), ("--quantity", "2"), ("Товар", "100", "--quantity"),
            ("Товар", "100", "--unknown"), ("Товар", "100", "--quant", "2"),
            ("Товар", "100", "лишнее"),
        ):
            with self.subTest(arguments=arguments):
                self.assert_input_error(*arguments)

    def test_help(self):
        for flag in ("--help", "-h"):
            with self.subTest(flag=flag):
                self.assert_success(self.run_program(flag), "--quantity", "--discount", "--currency", "--verbose")
                self.assertFalse(self.log.exists())

    def test_log_format_append_and_location(self):
        another_folder = self.folder / "another"
        another_folder.mkdir()
        result = self.run_program("Товар", "-1", cwd=another_folder)
        self.assertEqual(result.returncode, 2)
        first_record = self.log.read_text(encoding="utf-8")
        self.assertRegex(first_record, r"\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\] ValueError:")
        self.assertIn("Message: Проверка цены товара", first_record)
        self.assert_input_error("Товар", "100", "--quantity", "0")
        content = self.log.read_text(encoding="utf-8")
        self.assertTrue(content.startswith(first_record))
        self.assertEqual(content.count("Message:"), 2)
        self.assertFalse((another_folder / "errors.log").exists())

    def test_interactive_multiple_products(self):
        self.assert_success(
            self.run_program(input_text="Клавиатура\n4500\n1\nда\nМышь\n2000\n2\nнет\nнет\n"),
            "Клавиатура: 4500.00", "Мышь: 4000.00", "Общая стоимость: 8500.00",
            "Скидка: 5%", "Размер скидки: 425.00", "Итоговая стоимость: 8075.00",
        )

    def test_interactive_discounts_card_and_delivery(self):
        cases = (
            ("4999.99", "нет", 0, "4999.99"), ("5000", "нет", 5, "4750.00"),
            ("9999.99", "нет", 5, "9499.99"), ("10000", "нет", 10, "9000.00"),
            ("14999.99", "нет", 10, "13499.99"), ("15000", "нет", 15, "12750.00"),
            ("5000", " ДА ", 8, "4600.00"), ("3000", "нет", 0, "3000.00"),
            ("2999.99", "нет", 0, "3299.99"), ("3000", "да", 3, "3210.00"),
        )
        for price, card, discount, total in cases:
            with self.subTest(price=price, card=card):
                self.assert_success(
                    self.run_program(input_text=f"Товар\n{price}\n1\nнет\n{card}\n"),
                    f"Скидка: {discount}%", f"Итоговая стоимость: {total}",
                )

    def test_interactive_retry_preserves_products_and_logs_errors(self):
        inputs = ["Первый", "4500", "1", "да", "", "Второй", "-1", "2000", "0", "2", "maybe", "нет", "maybe", "нет"]
        result = self.run_program(input_text="\n".join(inputs) + "\n")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Первый: 4500.00", result.stdout)
        self.assertIn("Второй: 4000.00", result.stdout)
        self.assertIn("Итоговая стоимость: 8075.00", result.stdout)
        self.assertEqual(result.stderr.count("Ошибка:"), 5)
        self.assertEqual(self.log.read_text(encoding="utf-8").count("Message:"), 5)

    def test_unfinished_interactive_input(self):
        result = self.run_program()
        self.assertEqual(result.returncode, 1)
        self.assertIn("Расчёт покупки отменён", result.stdout)
        content = self.log.read_text(encoding="utf-8")
        self.assertIn("EOFError:", content)
        self.assertIn("Message: Интерактивный ввод", content)
        self.assertNotIn("Traceback", result.stderr)

    def test_log_write_failure_has_clear_message(self):
        self.log.mkdir()
        result = self.run_program("Товар", "-1")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Не удалось записать журнал ошибок", result.stderr)
        self.assertIn("Ошибка:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
