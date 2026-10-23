from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def read_product_name():
    while True:
        product_name = input("Товар: ").strip()
        if product_name:
            return product_name
        print("Ошибка: название товара не должно быть пустым.")


def read_price():
    while True:
        try:
            price = Decimal(input("Цена: ").strip().replace(",", "."))
            if not price.is_finite() or price <= 0:
                print("Ошибка: цена должна быть положительным числом.")
                continue
            rounded_price = price.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if price != rounded_price:
                print("Ошибка: укажите цену с точностью до копеек (до 2 знаков после запятой).")
                continue
            return rounded_price
        except InvalidOperation:
            print("Ошибка: введите корректную цену, например 199.90 или 199,90.")


def read_quantity():
    while True:
        try:
            quantity = int(input("Количество: "))
            if quantity > 0:
                return quantity
            print("Ошибка: количество должно быть больше нуля.")
        except ValueError:
            print("Ошибка: количество должно быть целым положительным числом.")


def read_yes_no(prompt):
    while True:
        answer = input(prompt).strip().lower()
        if answer == "да":
            return True
        if answer == "нет":
            return False
        print("Ошибка: введите «да» или «нет».")


def get_discount_percent(total_price):
    if total_price >= 15000:
        return 15
    if total_price >= 10000:
        return 10
    if total_price >= 5000:
        return 5
    return 0


def main():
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

    # Денежные суммы округляем до копеек, избегая погрешностей float.
    discount_money = (total_price * discount_percent / 100).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    price_after_discount = total_price - discount_money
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


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\nВвод прерван. Расчёт покупки отменён.")

