# CINEMAX — Cinema Management System

## Installation and Setup Guide

### 1. PostgreSQL Setup
1. Open **pgAdmin** and create an empty database named `cinema_management_system`.
2. Execute the previously prepared `Cinema_Management_System_FULL_CORRECTED.sql` file in this database.
3. Make sure that the `roles` table contains the `Admin` and `Customer` roles.

### 2. Python Environment
Open the terminal in the project directory and create a virtual environment:

```bash
python -m venv venv
```

On Windows, activate the environment:

```bash
venv\Scripts\activate
```

Install the required packages:

```bash
pip install -r requirements.txt
```

### 3. Database Password Configuration
Copy the `.env.example` file and rename the copy to `.env`. Replace `YOUR_PASSWORD` in the `DATABASE_URL` value with your PostgreSQL password.

If necessary, install `python-dotenv`:

```bash
pip install python-dotenv
```

Add the following lines at the beginning of `run.py`:

```python
from dotenv import load_dotenv
load_dotenv()
```

### 4. Creating the First Admin Account
Register a regular Customer account using the **Register** page on the website.

Then open the **Query Tool** in pgAdmin, replace the email address in the following query with your registered email address, and execute it:

```sql
UPDATE users
SET role_id = (
    SELECT role_id
    FROM roles
    WHERE role_name = 'Admin'
)
WHERE email = 'YOUR_EMAIL@example.com';
```

After that, log out of the website and log in again. The Admin Dashboard will be available at `/admin`.

### 5. Running the Application
Start the application using:

```bash
python run.py
```

Open the following address in your browser:

```text
[http://127.0.0.1:5000](http://127.0.0.1:5000)
```

---

## Important Notes
- This project connects to tables created using the SQL script. The `db.create_all()` method is not used.
- When a customer places a ticket order, a demo payment with the `Pending` status is recorded. Real bank payment integration is not implemented.
- SQL triggers automatically calculate the booking total based on the tickets.
- Registered users' passwords are stored as Werkzeug password hashes.
- For security reasons, do not upload the `.env` file to GitHub.
- The application's `Admin` role is defined in the `roles` table and is different from PostgreSQL `GRANT` roles.

## Admin Dashboard Analytics
- The dashboard includes **4 KPIs**, **3 charts** (`Revenue by Cinema`, `Bookings by Month`, `Popular Movies`), date filters, and a **Refresh** button.
- Date filters apply to the booking and revenue KPI values and to the charts.
- Three analytical tables are generated from SQL views: `vw_cinema_revenue`, `vw_movie_performance`, and `vw_customer_booking_summary`.
- The SQL views provide aggregated reports for the entire period and are independent of the date filters.
- The **Latest Bookings** section displays the most recent bookings separately.
