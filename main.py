print("Расчет стоимости покупки")

try:
    product_name = input("Товар: ")
    price = float(input("Цена: "))
    quantity = int(input("Количество: "))

    if price < 0 or quantity < 0:
        print("Ошибка: цена и количество не могут быть отрицательными.")
    else:
        total_price = price * quantity

        if total_price >= 15000:
            discount_percent = 15
        elif total_price >= 10000:
            discount_percent = 10
        elif total_price >= 5000:
            discount_percent = 5
        else:
            discount_percent = 0

        loyalty_card = input("Есть карта постоянного покупателя? (да/нет): ").lower()

        if loyalty_card == "да":
            # Дополнительный функционал: карта покупателя добавляет еще 3% скидки.
            discount_percent += 3

        discount_money = total_price * discount_percent / 100
        price_after_discount = total_price - discount_money

        if price_after_discount >= 3000:
            delivery_price = 0
        else:
            # Дополнительный функционал: доставка бесплатна от 3000 рублей.
            delivery_price = 300

        final_price = price_after_discount + delivery_price

        print("Товар:", product_name)
        print("Исходная стоимость:", total_price)
        print("Скидка в процентах:", str(discount_percent) + "%")
        print("Скидка в рублях:", discount_money)
        print("Стоимость доставки:", delivery_price)
        print("Итоговая цена:", final_price)
except ValueError:
    print("Ошибка: цена должна быть числом, а количество целым числом.")

