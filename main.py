import argparse
import sys
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path


ERROR_LOG = Path(__file__).with_name("errors.log")


def report_error(error, operation):
    """Сообщаем об ошибке и дописываем её в журнал рядом с программой."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    description = str(error) or "Ввод данных прерван до завершения покупки."
    try:
        with ERROR_LOG.open("a", encoding="utf-8") as log_file:
            log_file.write(
                f"[{timestamp}] {type(error).__name__}:\n"
                f"{description}\nMessage: {operation}\n\n"
            )
    except OSError as log_error:
        print(f"Не удалось записать журнал ошибок: {log_error}", file=sys.stderr)
    print(f"Ошибка: {description}", file=sys.stderr)


def validate_product_name(value):
    product_name = value.strip()
    if not product_name:
        raise ValueError("Название товара не должно быть пустым.")
    return product_name


def parse_price(value):
    try:
        price = Decimal(value.strip().replace(",", "."))
    except InvalidOperation as error:
        raise ValueError("Цена должна быть числом, например 199.90 или 199,90.") from error
    if not price.is_finite() or price <= 0:
        raise ValueError("Цена должна быть конечным положительным числом.")
    try:
        rounded_price = price.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except InvalidOperation as error:
        raise ValueError("Цена слишком велика для расчёта.") from error
    if price != rounded_price:
        raise ValueError("Укажите цену с точностью до копеек (до 2 знаков после запятой).")
    return rounded_price


def parse_quantity(value):
    try:
        quantity = int(value)
    except ValueError as error:
        raise ValueError("Количество должно быть целым положительным числом.") from error
    if quantity <= 0:
        raise ValueError("Количество должно быть больше нуля.")
    return quantity


def parse_discount(value):
    try:
        discount = Decimal(value.strip().replace(",", "."))
    except InvalidOperation as error:
        raise ValueError("Скидка должна быть числом от 0 до 100.") from error
    if not discount.is_finite() or not 0 <= discount <= 100:
        raise ValueError("Скидка должна быть конечным числом от 0 до 100.")
    return discount


def parse_currency(value):
    currency = value.strip().upper()
    if currency not in ("RUB", "USD", "EUR"):
        raise ValueError("Неизвестная валюта. Используйте RUB, USD или EUR.")
    return currency


def parse_yes_no(value):
    answer = value.strip().lower()
    if answer == "да":
        return True
    if answer == "нет":
        return False
    raise ValueError("Введите «да» или «нет».")


def read_value(prompt, converter, operation):
    """После ошибки повторяем только текущее поле, сохраняя введённые товары."""
    while True:
        try:
            return converter(input(prompt))
        except (ValueError, ArithmeticError) as error:
            report_error(error, operation)


def read_product_name():
    return read_value("Товар: ", validate_product_name, "Ввод названия товара")


def read_price():
    return read_value("Цена: ", parse_price, "Ввод цены товара")


def read_quantity():
    return read_value("Количество: ", parse_quantity, "Ввод количества товара")


def read_yes_no(prompt):
    return read_value(prompt, parse_yes_no, prompt)


def get_discount_percent(total_price):
    if total_price >= 15000:
        return 15
    if total_price >= 10000:
        return 10
    if total_price >= 5000:
        return 5
    return 0


def calculate_purchase(products, discount_percent):
    """Общий расчёт для интерактивного режима и аргументов командной строки."""
    total_price = sum(
        (price * quantity for _, price, quantity in products), Decimal("0.00")
    )
    discount_money = (total_price * discount_percent / 100).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    return total_price, discount_money, total_price - discount_money


def run_interactive():
    print("Расчёт стоимости покупки")
    products = []

    # Собираем все товары в одну покупку.
    while True:
        product_name = read_product_name()
        price = read_price()
        quantity = read_quantity()
        products.append((product_name, price, quantity))

        if not read_yes_no("Добавить ещё один товар? (да/нет): "):
            break
        print()

    total_price = sum(
        (price * quantity for _, price, quantity in products), Decimal("0.00")
    )
    discount_percent = get_discount_percent(total_price)
    loyalty_card = read_yes_no("Есть карта постоянного покупателя? (да/нет): ")
    if loyalty_card:
        discount_percent += 3

    total_price, discount_money, price_after_discount = calculate_purchase(
        products, discount_percent
    )
    delivery_price = Decimal("0.00") if price_after_discount >= 3000 else Decimal("300.00")
    final_price = price_after_discount + delivery_price

    print("\nЧек покупки")
    for product_name, price, quantity in products:
        product_total = price * quantity
        print(f"{product_name}: {product_total:.2f} руб. ({price:.2f} руб. × {quantity})")

    print(f"Общая стоимость: {total_price:.2f} руб.")
    print(f"Скидка: {discount_percent}%")
    print(f"Размер скидки: {discount_money:.2f} руб.")
    print(f"Стоимость после скидки: {price_after_discount:.2f} руб.")
    print(f"Стоимость доставки: {delivery_price:.2f} руб.")
    print(f"Итоговая стоимость: {final_price:.2f} руб.")


class PurchaseArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        # По умолчанию argparse завершает программу. Исключение позволяет
        # сначала записать ошибку аргументов в errors.log.
        raise ValueError(message)


def create_parser():
    parser = PurchaseArgumentParser(
        description="Расчёт стоимости товара со скидкой. Без аргументов: ввод нескольких товаров.",
        epilog='Пример: py main.py "Keyboard" 4500 --quantity 2 --discount 10 --currency USD --verbose',
        allow_abbrev=False,
    )
    parser.add_argument("product", metavar="ТОВАР", help="название товара; названия с пробелами заключайте в кавычки")
    parser.add_argument("price", metavar="ЦЕНА", help="положительная цена за единицу, до 2 знаков после запятой")
    parser.add_argument("--quantity", metavar="КОЛИЧЕСТВО", default="1", help="целое количество больше нуля (по умолчанию: 1)")
    parser.add_argument("--discount", metavar="ПРОЦЕНТ", default="5", help="скидка от 0 до 100 процентов (по умолчанию: 5)")
    parser.add_argument("--currency", metavar="ВАЛЮТА", default="RUB", help="валюта RUB, USD или EUR (по умолчанию: RUB)")
    parser.add_argument("--verbose", action="store_true", help="показать формулы и промежуточные расчёты")
    return parser


def run_cli(arguments):
    parser = create_parser()
    operation = "Разбор аргументов командной строки"
    try:
        args = parser.parse_args(arguments)
        operation = "Проверка названия товара"
        product_name = validate_product_name(args.product)
        operation = "Проверка цены товара"
        price = parse_price(args.price)
        operation = "Проверка количества товара"
        quantity = parse_quantity(args.quantity)
        operation = "Проверка размера скидки"
        discount_percent = parse_discount(args.discount)
        operation = "Проверка валюты покупки"
        currency = parse_currency(args.currency)
        operation = "Расчёт стоимости покупки и размера скидки"
        total_price, discount_money, final_price = calculate_purchase(
            [(product_name, price, quantity)], discount_percent
        )
    except (ValueError, ArithmeticError) as error:
        report_error(error, operation)
        print("Используйте --help для справки по аргументам.", file=sys.stderr)
        return 2

    print(f"Product: {product_name}")
    print(f"Price: {price:.2f} {currency}")
    print(f"Quantity: {quantity}")
    print(f"Total price: {total_price:.2f} {currency}")
    print(f"Discount: {discount_percent}%")
    print(f"Discount amount: {discount_money:.2f} {currency}")
    print(f"Final price: {final_price:.2f} {currency}")
    if args.verbose:
        print("\nПодробный расчёт:")
        print(f"Стоимость: {price:.2f} × {quantity} = {total_price:.2f} {currency}")
        print(f"Скидка: {total_price:.2f} × {discount_percent}% / 100% = {discount_money:.2f} {currency}")
        print(f"Итог: {total_price:.2f} - {discount_money:.2f} = {final_price:.2f} {currency}")
    return 0


def main(arguments=None):
    if arguments is None:
        arguments = sys.argv[1:]
    if arguments:
        return run_cli(arguments)
    try:
        run_interactive()
    except (EOFError, KeyboardInterrupt) as error:
        report_error(error, "Интерактивный ввод покупки прерван пользователем")
        print("\nВвод прерван. Расчёт покупки отменён.")
        return 1
    except (ValueError, ArithmeticError) as error:
        report_error(error, "Расчёт стоимости покупки в интерактивном режиме")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

