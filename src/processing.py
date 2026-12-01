import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import phik


class DataProcessor:

    def __init__(self):
        self.df = None
        self.currency_df = None
        self.profile = None

    # Метод для загрузки данных
    def get_file(self, path):
        self.df = pd.read_csv(path, encoding='utf-8-sig')
        self.df['order_dt'] = pd.to_datetime(self.df['order_dt'])
        return self.df

    # Метод для загрузки курсов валют
    def get_currency(self, path):
        self.currency_df = pd.read_csv(path, encoding='utf-8-sig')
        self.currency_df['data'] = pd.to_datetime(
            self.currency_df['data']
        )
        return self.currency_df

    # Метод для обработки данных
    def initial_proceed(self, df, currency_df):

        def exchange(row):
            cash = row['revenue_rub']
            day = row['order_dt'].date()
            currency_df['data'] = pd.to_datetime(currency_df['data'])
            curs = currency_df[currency_df['data'].dt.date == day]['curs'].iloc[0]  # Взяли курс в нужный день
            cash = cash * curs / 100
            return cash

        df['revenue_rub'] = df['revenue']  # Сначала сохнаним новый столбец, чтобы не испортить текущий
        df.loc[df['currency_code'] == 'kzt', 'revenue_rub'] = df.loc[df['currency_code'] == 'kzt', ['revenue_rub', 'order_dt']].apply(exchange, axis=1)

        lim_99 = df['revenue_rub'].quantile(0.99)
        df = df[df['revenue_rub'] < lim_99]
        df = df[df['revenue_rub'] >= 0]

        duplicate_columns = [col for col in df.columns if col != 'order_id']  # Cформируем список столбцов, кроме order_id
        df = df.drop_duplicates(subset=duplicate_columns, keep='first')

        df = df.sort_values('order_ts')

        return df

    # Метод для создания профиля пользователя
    def create_user_profile(self, df):

        def check_orders_amount(x):
            if x > 1:
                return 1
            return 0

        self.profile = df.groupby('user_id').agg(  # Для каждого пользователя
            first_order=('order_dt', 'min'),  # Дата первого заказа
            last_order=('order_dt', 'max'),   # Дата последнего заказа
            device=('device_type_canonical', 'first'),    # Устройство, с которого был сделан первый заказ
            first_order_region=('region_name', 'first'),  # Регион, в котором был сделан первый заказ
            first_visit=('event_type_main', 'first'),     # жанр первого посещённого мероприятия
            orders_amount=('order_id', 'count'),          # общее количество заказов
            avg_rev=('revenue_rub', 'mean'),     # средняя выручка с одного заказа в рублях
            avg_gap=('days_since_prev', 'mean')  # среднее время между заказами
        ).reset_index()

        self.profile['is_two'] = (
            self.profile['orders_amount'].apply(check_orders_amount)
        )

        return self.profile

    # Метод для расчета Retention по сегментам
    def retention(self, df):

        # 21848 - общее число пользователей
        users_amount = df['user_id'].count()

        rev_per_order = (
            (df['avg_rev'] * df['orders_amount']).sum()
            / df['orders_amount'].sum()
        )  # средняя выручка с одного заказа - 516.6937370904393

        # доля пользователей, совершивших 2 и более заказа - 0.6171274258513365
        users_share = len(df[df['is_two'] == 1])/len(df)

        # фильтрация по 99-му процентилю
        l_99 = df['orders_amount'].quantile(0.99)  # 152.0
        df_retention = df[df['orders_amount'] < l_99]

        # Группировка пользователей по типу первого мероприятия
        amusement = df_retention.groupby(
            'first_visit'
        )['user_id'].count()

        # Группировка пользователей по типу устройства
        device_type = df_retention.groupby(
            'device'
        )['user_id'].count()

        # Группировка пользователей по региону
        area = df_retention.groupby(
            'first_order_region'
        )['user_id'].count()

        amusement_share = amusement/len(df_retention)
        device_type_share = device_type/len(df_retention)
        area_share = area/len(df_retention)

        # Вынесем отдельно повторных покупателей в каждом сегменте
        repeat_users = df_retention[df_retention['is_two'] == 1]

        amusement_2_orders = repeat_users.groupby(
            'first_visit'
        )['user_id'].count()

        device_type_2_orders = repeat_users.groupby(
            'device'
        )['user_id'].count()

        area_2_orders = repeat_users.groupby(
            'first_order_region'
        )['user_id'].count()

        # Доли повторных покупателей
        amusement_share_2_orders = amusement_2_orders/amusement
        device_type_share_2_orders = device_type_2_orders/device_type
        area_share_2_orders = area_2_orders/area

        const = area.sort_values(ascending=False)[:10]
        res_area = area_share_2_orders[const.index]

        # Сравнение сегментов со среднем по выборке
        SHARE = df_retention['is_two'].mean()
        amusement_dev = amusement_share_2_orders - SHARE
        device_type_dev = device_type_share_2_orders - SHARE
        area_share_dev = area_share_2_orders - SHARE

        # Графики

        # Доля повторных покупателей по регионам
        plt.figure(figsize=(10, 5))
        res_area.plot(kind='barh')
        plt.xlabel('Доля пользователей, совершивших повторный заказ')
        plt.ylabel('Регион')
        plt.title('Доля для топ-10 регионов')
        plt.savefig('Повтор_регион', dpi=300)
        plt.close()

        # Распределение по типу мероприятия
        plt.figure(figsize=(10, 5))
        amusement_share_2_orders.plot(kind='barh')
        plt.xlabel('Доля пользователей, совершивших повторный заказ')
        plt.ylabel('Тип мероприятия')
        plt.title('Распределение по типу мероприятия')
        plt.savefig('Повтор_мероприятие', dpi=300)
        plt.close()

        # Распределение по типу устройства
        plt.figure(figsize=(10, 5))
        device_type_share_2_orders.plot(kind='barh')
        plt.xlabel('Доля пользователей, совершивших повторный заказ')
        plt.ylabel('Тип устройства')
        plt.title('Распределение по типу устройства')
        plt.savefig('Повтор_устройство', dpi=300)
        plt.close()

        size_amount_comparison = const.reset_index().merge(
            area_share_2_orders.loc[const.index].reset_index(),
            on='first_order_region',
            suffixes=('_count', '_share')
        )

        one_orger_group = df_retention[df_retention['is_two'] == 0]
        reordered_group = df_retention[df_retention['is_two'] == 1]

        plt.figure(figsize=(10, 5))
        bins = 30  # зададим одинаковое кол-во столбцов для обоих графиков
        binrange = (
            df_retention['avg_rev'].min(),
            df_retention['avg_rev'].max()
        )  # границы

        sns.histplot(
            data=one_orger_group,
            x='avg_rev',
            bins=bins,
            binrange=binrange,
            stat='density',
            label='Один заказ',
            alpha=0.4
        )

        sns.histplot(
            data=reordered_group,
            x='avg_rev',
            bins=bins,
            binrange=binrange,
            stat='density',
            label='Повторные покупатели',
            alpha=0.4
        )

        plt.title('Распределение средней выручки с одного заказа')
        plt.xlabel('Средняя выручка на заказ')
        plt.ylabel('Доля')
        plt.legend()
        plt.savefig('Выручка с заказа', dpi=300)
        plt.close()

        df_retention['weekday'] = df_retention['first_order'].dt.dayofweek
        df_retention = df_retention.reset_index()
        df_4_week = df_retention.groupby('weekday')['user_id'].count()
        df_4_week = df_4_week.reset_index()

        plt.figure(figsize=(10, 5))
        plt.bar(df_4_week['weekday'], df_4_week['user_id'])
        plt.title(
            'Распределение пользователей по дню недели совершения первой покупки'
        )
        plt.xlabel(
            'День недели первой покупки (от понедельника до воскресенья)'
        )
        plt.ylabel('Количество пользователей')
        plt.savefig('Распределение пользователей по дням недели', dpi=300)
        plt.close()

        # Теперь расчитаем долю пользователей, совершивших повторные заказы
        df_4_week_1 = (
            df_retention[df_retention['is_two'] == 1]
            .groupby('weekday')['user_id']
            .count()
        )
        df_4_week_1 = df_4_week_1.reset_index()
        df_4_week_1 = df_4_week.merge(
            df_4_week_1, on='weekday', suffixes=('_total', '_is_two')
        )
        df_4_week_1['share'] = (
            df_4_week_1['user_id_is_two']/df_4_week_1['user_id_total']
        )

        plt.figure(figsize=(10, 5))
        plt.bar(df_4_week['weekday'], df_4_week_1['share'])
        plt.title(
            'Доля повторных покупателей в зависимости от дня недели совершения первой покупки'
        )
        plt.xlabel(
            'День недели первой покупки (от понедельника до воскресенья)'
        )
        plt.ylabel('Доля повторных покупателей')
        plt.savefig('Зависимость от дня недели', dpi=300)
        plt.close()

        # Добавим возврат полученных параметров
        return {
            'users_amount': users_amount,
            'rev_per_order': rev_per_order,
            'users_share': users_share,
            'df_retention': df_retention,
            'amusement_share': amusement_share,
            'device_type_share': device_type_share,
            'area_share': area_share,
            'amusement_share_2_orders': amusement_share_2_orders,
            'device_type_share_2_orders': device_type_share_2_orders,
            'area_share_2_orders': area_share_2_orders,
            'amusement_dev': amusement_dev,
            'device_type_dev': device_type_dev,
            'area_share_dev': area_share_dev,
            'res_area': res_area,
            'size_amount_comparison': size_amount_comparison,
            'df_4_week': df_4_week,
            'df_4_week_1': df_4_week_1
        }

    # Метод для корелляционного анализа
    def corr(self, df):

        df = df.rename(columns={'orders_amount': 'total_orders'})

        # Оставим нужные колонки
        to_phik = df[[
            'total_orders',
            'avg_rev',
            'avg_gap',
            'device',
            'first_order_region',
            'first_visit',
            'weekday'
        ]]

        phik_matrix = to_phik.phik_matrix(
            interval_cols=['total_orders', 'avg_rev', 'avg_gap', 'weekday']
        )

        s1 = to_phik[to_phik['total_orders'] == 1]
        s2 = to_phik[to_phik['total_orders'] == 2]
        s3 = to_phik[
            (to_phik['total_orders'] == 3) | (to_phik['total_orders'] == 4)
        ]
        s4 = to_phik[to_phik['total_orders'] > 4]

        interval_columns = ['total_orders', 'avg_rev', 'avg_gap']

        phik_s1 = s1.phik_matrix(interval_cols=interval_columns)
        phik_s2 = s2.phik_matrix(interval_cols=interval_columns)
        phik_s3 = s3.phik_matrix(interval_cols=interval_columns)
        phik_s4 = s4.phik_matrix(interval_cols=interval_columns)

        plt.figure(figsize=(10, 7))
        sns.heatmap(
            phik_s1,
            annot=True
        )
        plt.title('Пользователи с 1 заказом')
        plt.savefig('Пользователи с 1 заказом.png', dpi=300)

        plt.figure(figsize=(10, 7))
        sns.heatmap(
            phik_s2,
            annot=True
        )
        plt.title('Пользователи с Двумя заказами')
        plt.savefig('Пользователи с Двумя заказами.png', dpi=300)

        plt.figure(figsize=(10, 7))
        sns.heatmap(
            phik_s3,
            annot=True
        )
        plt.title('Пользователи с 3-4 заказами')
        plt.savefig('Пользователи с 3-4 заказами.png', dpi=300)

        plt.figure(figsize=(10, 7))
        sns.heatmap(
            phik_s4,
            annot=True
        )
        plt.title('Пользователи с 5 заказами')
        plt.savefig('Пользователи с 5 заказами.png', dpi=300)

        return phik_matrix
