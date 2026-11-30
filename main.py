from src.processing import DataProcessor


def main():

    processor = DataProcessor()

    print('Пока работает 1')
    # Загружаем исходные данные и курсы валют
    df = processor.get_file('data/afisha_raw.csv')

    currency_df = processor.get_currency('data/final_tickets_tenge_df.csv')

    print(f'Исходные данные загружены: {df.shape[0]} строк.')
    print('Пока работает 2')

    # Обрабатываем данные, создаем профили пользователей
    profile = processor.create_user_profile(
        processor.initial_proceed(df, currency_df)
    )

    print(f'Создано профилей: {profile.shape[0]}.')
    print('Пока работает 3')

    # Рассчитываем Retention
    retention_results = processor.retention(profile)
    print('Пока работает 4')

    # Корреляционный анализ
    processor.corr(retention_results['df_retention'])
    print('finish')

    # Выводим результаты
    print('РЕЗУЛЬТАТЫ')
    print('В ходе исследования был проанализирован датасет с заказами пользователей.')
    print('Данные были очищены от выбросов по 99-му перцентилю выручки.')
    print('Суммы заказов из тенге были переведены в рубли РФ для удобства расчетов и анализа.')
    print('Анализ показал, что чаще возвращались пользователи, совершившие\n первый заказ в категории "выставки" или "театр" с рабочего компьютера.')
    print('Был провден корреляционный анализ , который показал наиболее заметную связь\nколичества заказов со средним интервалом между покупками и средней выручкой с заказа')


main()
