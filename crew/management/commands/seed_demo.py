import random
from datetime import date, timedelta

from django.core.management.base import BaseCommand

from crew.models import Application, CrewRequest, Department, Rank, Vacancy, VesselKind, VesselType

SURNAMES = ["Ковальчук", "Шевченко", "Бондаренко", "Мельник", "Ткаченко", "Коваленко", "Петренко", "Олийник",
            "Гаврилюк", "Лысенко", "Кравченко", "Зайцев", "Белый", "Морозов", "Ионов", "Левченко", "Савченко",
            "Орлов", "Соколов", "Волков", "Захаров", "Киселев", "Павлюк", "Гончар", "Дьяченко"]
FIRST_NAMES = ["Андрей", "Сергей", "Игорь", "Олег", "Виталий", "Дмитрий", "Николай", "Максим", "Роман", "Павел"]
CERTS = ["STCW Basic, медсправка, виза США (C1/D)", "ДОПОГ, BST, GMDSS", "STCW Advanced Fire Fighting, ENG1",
         "Диплом штурмана, ECDIS", "Сертификат электрика ГМ, STCW Basic", "Курсы поваров, санитарная книжка"]
PREFIXES = ["Black Sea", "Baltic", "Adriatic", "Aegean", "Nordic", "Pacific", "Atlantic", "Danube", "Mediterranean", "Ionian"]
SUFFIXES = ["Shipping", "Maritime", "Lines", "Marine", "Tankers", "Bulk"]
CREW_TEXTS = [
    "Капитан 1, старший помощник 1, матросы 2. Посадка в течение 30 дней.",
    "Старший механик 1, второй механик 1, моторист 1. Срок контракта 6 месяцев.",
    "Повар 1, стюард 1. Посадка в ближайшие 2 недели, порт — Одесса или Констанца.",
    "Третий помощник 2, электромеханик 1. Нужны кандидаты с допуском на химовозы.",
    "Боцман 1, матросы 3. Контракт 8 месяцев, оплата в USD.",
    "Второй механик 1, третий механик 1. Срочно, рейс начинается через 10 дней.",
]


class Command(BaseCommand):
    help = "Заполняет все таблицы крюинга демо-данными (по 20–30 записей в каждой)"

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true",
                            help="Удалить существующие данные и создать заново")

    def handle(self, *args, **options):
        if Vacancy.objects.exists() and not options["force"]:
            self.stdout.write("Данные уже есть — пропускаю (запустите с --force, чтобы пересоздать).")
            return
        if options["force"]:
            Application.objects.all().delete()
            CrewRequest.objects.all().delete()
            Vacancy.objects.all().delete()

        random.seed(7)
        types = self._seed_vessel_types()
        ranks = self._seed_ranks()
        vacancies = self._seed_vacancies(types, ranks)
        apps = self._seed_applications(ranks, vacancies)
        reqs = self._seed_crew_requests(types)
        self.stdout.write(self.style.SUCCESS(
            f"Готово: типов судов {len(types)}, должностей {len(ranks)}, вакансий {len(vacancies)}, "
            f"заявок моряков {apps}, запросов судовладельцев {reqs}"))

    def _seed_vessel_types(self):
        K = VesselKind
        base = [
            ("Контейнеровоз", K.CONTAINER), ("Балкер", K.BULK),
            ("Танкер-нефтевоз", K.TANKER_OIL), ("Танкер-химовоз", K.TANKER_CHEM),
            ("Газовоз (LPG)", K.LPG), ("Генгруз", K.GENERAL), ("Ро-ро / паромы", K.RORO),
            ("Контейнеровоз фидерный", K.CONTAINER), ("Контейнеровоз Panamax", K.CONTAINER),
            ("Балкер Handysize", K.BULK), ("Балкер Supramax", K.BULK),
            ("Нефтевоз Aframax", K.TANKER_OIL), ("Нефтевоз Suezmax", K.TANKER_OIL),
            ("Танкер-продуктовоз", K.TANKER_OIL), ("Химовоз, нерж. сталь", K.TANKER_CHEM),
            ("Газовоз (VLGC)", K.LPG), ("Генгруз многоцелевой", K.GENERAL),
            ("Ро-ро грузовой", K.RORO), ("Пассажирский паром", K.RORO),
            ("Рефрижератор", K.GENERAL), ("Буксир-снабженец", K.GENERAL),
        ]
        types = {}
        for name, kind in base:
            obj, _ = VesselType.objects.update_or_create(name=name, defaults={"kind": kind})
            types[name] = obj
        return types

    def _seed_ranks(self):
        D = Department
        base = [
            ("Капитан", D.DECK), ("Старший помощник", D.DECK), ("Второй помощник", D.DECK),
            ("Третий помощник", D.DECK), ("Боцман", D.DECK), ("Матрос 1 класса", D.DECK),
            ("Старший механик", D.ENGINE), ("Второй механик", D.ENGINE), ("Третий механик", D.ENGINE),
            ("Моторист", D.ENGINE), ("Электромеханик", D.ELECTRO),
            ("Повар", D.GALLEY), ("Стюард", D.GALLEY),
            ("Матрос 2 класса", D.DECK), ("Кадет", D.DECK), ("Оператор грузовых операций", D.DECK),
            ("Четвёртый механик", D.ENGINE), ("Сварщик", D.ENGINE), ("Оператор ЭВМ", D.ELECTRO),
            ("Помощник повара", D.GALLEY), ("Ординарец", D.GALLEY),
        ]
        ranks = {}
        for name, dep in base:
            ranks[name] = Rank.objects.get_or_create(name=name, defaults={"department": dep})[0]
        return ranks

    def _seed_vacancies(self, types, ranks):
        ships = {
            "Контейнеровоз": ["MSC Aurora", "Maersk Elba", "CMA CGM Rhône", "Hapag Nordland", ""],
            "Балкер": ["Cape Horizon", "Pacific Grain", "Iron Voyager", ""],
            "Танкер-нефтевоз": ["Atlas Spirit", "Black Sea Crown", "Aegean Dawn", ""],
            "Танкер-химовоз": ["Nordic Pearl", "Chem Orion", "Baltic Amber", ""],
            "Газовоз (LPG)": ["Gas Polaris", "LPG Adriatic", ""],
            "Генгруз": ["Baltic Star", "Danube Trader", "Lisa B", ""],
            "Ро-ро / паромы": ["Aegean Link", "Adria Express", ""],
        }
        flags = ["Либерия", "Мальта", "Панама", "Маршалловы о-ва", "Багамы", "Кипр", "Антигуа и Барбуда"]
        ports = ["Одесса", "Роттердам", "Гамбург", "Констанца", "Пирей", "Сингапур", "Антверпен",
                 "Валенсия", "Стамбул", "Дубай", "Генуя", "Гданьск"]
        # (должность, типы судов, оклад от, оклад до, опыт, контракт мес. от/до)
        spec = [
            ("Капитан", ["Контейнеровоз", "Балкер", "Танкер-нефтевоз", "Ро-ро / паромы"], 8500, 12500, 5, (3, 4)),
            ("Старший помощник", ["Контейнеровоз", "Танкер-химовоз", "Газовоз (LPG)", "Генгруз"], 5800, 7600, 3, (4, 4)),
            ("Второй помощник", ["Балкер", "Танкер-нефтевоз", "Контейнеровоз"], 3900, 5200, 2, (4, 6)),
            ("Третий помощник", ["Контейнеровоз", "Генгруз", "Ро-ро / паромы"], 2900, 3600, 0, (6, 6)),
            ("Боцман", ["Генгруз", "Балкер", "Контейнеровоз"], 2700, 3300, 4, (6, 8)),
            ("Матрос 1 класса", ["Танкер-химовоз", "Балкер", "Ро-ро / паромы"], 1800, 2400, 1, (6, 8)),
            ("Старший механик", ["Танкер-нефтевоз", "Контейнеровоз", "Газовоз (LPG)"], 9000, 12000, 5, (3, 4)),
            ("Второй механик", ["Балкер", "Танкер-химовоз", "Контейнеровоз"], 5600, 7400, 3, (4, 6)),
            ("Третий механик", ["Генгруз", "Балкер", "Ро-ро / паромы"], 3600, 4600, 1, (6, 6)),
            ("Моторист", ["Контейнеровоз", "Танкер-нефтевоз", "Генгруз"], 1900, 2600, 1, (6, 8)),
            ("Электромеханик", ["Газовоз (LPG)", "Контейнеровоз", "Танкер-химовоз"], 4300, 5600, 2, (5, 6)),
            ("Повар", ["Ро-ро / паромы", "Балкер", "Танкер-нефтевоз"], 2100, 2900, 2, (6, 8)),
            ("Стюард", ["Контейнеровоз", "Газовоз (LPG)"], 1700, 2200, 0, (6, 8)),
        ]
        extra = {
            "Танкер-нефтевоз": " Обязателен допуск на нефтяные танкеры (Oil Tanker Familiarization).",
            "Танкер-химовоз": " Обязателен допуск на химовозы (Chemical Tanker Familiarization).",
            "Газовоз (LPG)": " Обязателен допуск на газовозы (Liquefied Gas Tanker Familiarization).",
        }
        today = date.today()
        created = []
        for rank, tnames, lo, hi, exp, (m1, m2) in spec:
            for tn in tnames:
                for _ in range(1 if rank in ("Капитан", "Старший механик") else 2):
                    if len(created) >= 30:
                        return created
                    created.append(Vacancy.objects.create(
                        rank=ranks[rank], vessel_type=types[tn],
                        vessel_name=random.choice(ships[tn]), flag=random.choice(flags),
                        salary_usd=round(random.randint(lo, hi), -2),
                        contract_months=random.randint(m1, m2),
                        joining_port=random.choice(ports),
                        joining_date=today + timedelta(days=random.randint(5, 60)),
                        min_experience=exp,
                        requirements="Действующие дипломы и сертификаты по STCW, медицинское заключение, "
                                     "виза по требованию порта. Рабочий английский язык." + extra.get(tn, ""),
                    ))
        return created

    def _seed_applications(self, ranks, vacancies):
        rank_list = list(ranks.values())
        for i in range(25):
            surname = SURNAMES[i]
            Application.objects.create(
                vacancy=vacancies[i] if i % 2 == 0 and vacancies else None,
                rank=random.choice(rank_list),
                full_name=f"{surname} {random.choice(FIRST_NAMES)}",
                email=f"seafarer{i + 1}@mail.example",
                phone=f"+380 {random.choice([50, 63, 66, 67, 68, 73, 93, 95, 96, 97])} "
                      f"{random.randint(100, 999)} {random.randint(10, 99)} {random.randint(10, 99)}",
                experience_years=random.randint(0, 25),
                certificates=random.choice(CERTS),
                message=random.choice(["", "Готов к посадке в ближайшие 2 недели.", "Ищу контракт на танкер.",
                                       "Можно связаться в Telegram."]),
                processed=random.random() < 0.4,
            )
        return 25

    def _seed_crew_requests(self, types):
        type_list = list(types.values())
        for i in range(25):
            CrewRequest.objects.create(
                company=f"{PREFIXES[i % 10]} {SUFFIXES[i % 6]} Ltd",
                contact_person=f"{random.choice(FIRST_NAMES)} {random.choice(SURNAMES)}",
                email=f"ops{i + 1}@shipping.example",
                phone=f"+380 {random.randint(44, 48)} {random.randint(100, 999)} {random.randint(10, 99)} "
                      f"{random.randint(10, 99)}" if i % 3 else "",
                vessel_type=random.choice(type_list),
                crew_needed=random.choice(CREW_TEXTS),
                processed=random.random() < 0.3,
            )
        return 25
