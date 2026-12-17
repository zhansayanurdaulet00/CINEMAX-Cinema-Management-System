# CINEMAX — іске қосу нұсқаулығы

## 1. PostgreSQL
1. pgAdmin ішінде `cinema_management_system` атты бос база жасаңыз.
2. Бұрын дайындалған `Cinema_Management_System_FULL_CORRECTED.sql` файлын осы базаға орындаңыз.
3. SQL ішінде `roles` кестесінде `Admin` және `Customer` рөлдері болуы керек.

## 2. Python ортасы
Терминалды жоба папкасында ашыңыз:

```bash
python -m venv venv
```

Windows:
```bash
venv\Scripts\activate
```

Пакеттер:
```bash
pip install -r requirements.txt
```

## 3. Құпиясөзді орнату
`.env.example` файлын `.env` деп көшіріп, DATABASE_URL ішіндегі `YOUR_PASSWORD` орнына PostgreSQL пароліңізді жазыңыз.

Қажет болса:
```bash
pip install python-dotenv
```
`run.py` файлының басына `from dotenv import load_dotenv; load_dotenv()` қосыңыз.

## 4. Алғашқы Admin аккаунтын жасау
Сайтта Register арқылы қарапайым Customer аккаунтын тіркеңіз. Содан кейін pgAdmin Query Tool ішінде оның email адресін өз email-іңізге ауыстырып, орындаңыз:

```sql
UPDATE users
SET role_id = (SELECT role_id FROM roles WHERE role_name = 'Admin')
WHERE email = 'YOUR_EMAIL@example.com';
```

Осыдан кейін сайттан шығып, қайта кіріңіз. Admin Dashboard `/admin` адресінде ашылады.

## 5. Сайтты іске қосу
```bash
python run.py
```
Браузерде: http://127.0.0.1:5000

## Маңызды
- Бұл жоба SQL скриптімен құрылған кестелерге қосылады. `db.create_all()` қолданылмайды.
- Билетке тапсырыс бергенде demo payment `Pending` болып жазылады. Нақты банк төлемі интеграцияланбаған.
- Ticket-тер SQL триггері арқылы booking total сомасын есептейді.
- Тіркелген пайдаланушының парольдері Werkzeug hash түрінде сақталады.
- Қауіпсіздік үшін `.env` файлын GitHub-қа жүктемеңіз.
- Қолданбадағы admin рөлі — `roles` кестесіндегі рөл; PostgreSQL `GRANT` рөлдерімен бірдей емес.


## 6. Admin Dashboard аналитикасы
- Dashboard-та 4 KPI, 3 график, күн бойынша фильтр және Refresh бар.
- Фильтр KPI-дегі брондау/табыс мәндеріне және графиктерге қолданылады.
- Үш аналитикалық кесте SQL VIEW-лерінен алынады: `vw_cinema_revenue`, `vw_movie_performance`, `vw_customer_booking_summary`.
- VIEW кестелері барлық уақыт бойынша жинақталған есеп береді; олар күн фильтріне тәуелсіз.
- `Latest Bookings` бөлімі соңғы брондауларды бөлек көрсетеді.
