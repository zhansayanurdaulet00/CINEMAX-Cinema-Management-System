from datetime import datetime, date, timedelta
from decimal import Decimal
from functools import wraps
import secrets
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_user, logout_user, login_required, current_user
from sqlalchemy import func, desc, text
from app import db
from app.models import (Role, User, Movie, Genre, Cinema, Hall, Seat, Showtime,
                        Booking, Ticket, Payment, Review)

main = Blueprint("main", __name__)

def admin_required(fn):
    @wraps(fn)
    @login_required
    def wrapper(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)
        return fn(*args, **kwargs)
    return wrapper

@main.route("/")
def home():
    q = request.args.get("q", "").strip()
    movies_q = Movie.query.filter_by(is_active=True)
    if q:
        movies_q = movies_q.filter(Movie.title.ilike(f"%{q}%"))
    movies = movies_q.order_by(Movie.movie_id.desc()).all()
    showtimes = Showtime.query.filter_by(show_status="Scheduled").order_by(Showtime.start_at).limit(12).all()
    return render_template("index.html", movies=movies, showtimes=showtimes, q=q)

@main.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))
    if request.method == "POST":
        name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip() or None
        password = request.form.get("password", "")
        if not name or not email or len(password) < 8:
            flash("Enter your name, a valid email and a password with at least 8 characters.", "error")
            return render_template("auth.html", mode="register")
        if User.query.filter(func.lower(User.email) == email).first():
            flash("This email is already registered.", "error")
            return render_template("auth.html", mode="register")
        if phone and User.query.filter_by(phone=phone).first():
            flash("This phone number is already registered.", "error")
            return render_template("auth.html", mode="register")
        customer_role = Role.query.filter_by(role_name="Customer").first()
        if not customer_role:
            flash("Database role 'Customer' was not found. Run the SQL setup first.", "error")
            return render_template("auth.html", mode="register")
        user = User(role_id=customer_role.role_id, full_name=name, email=email, phone=phone)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash("Your account has been created.", "success")
        return redirect(url_for("main.home"))
    return render_template("auth.html", mode="register")

@main.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.admin_dashboard" if current_user.is_admin else "main.home"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter(func.lower(User.email) == email, User.is_active.is_(True)).first()
        if user and user.check_password(password):
            login_user(user)
            flash("Welcome back!", "success")
            return redirect(url_for("main.admin_dashboard" if user.is_admin else "main.home"))
        flash("Incorrect email or password.", "error")
    return render_template("auth.html", mode="login")

@main.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for("main.home"))

@main.route("/movie/<int:movie_id>")
def movie_detail(movie_id):
    movie = Movie.query.get_or_404(movie_id)
    shows = Showtime.query.filter_by(movie_id=movie_id, show_status="Scheduled").order_by(Showtime.start_at).all()
    rating = db.session.query(func.avg(Review.rating)).filter_by(movie_id=movie_id).scalar()
    return render_template("movie.html", movie=movie, showtimes=shows, rating=round(float(rating), 1) if rating else None)

@main.route("/book/<int:showtime_id>", methods=["GET", "POST"])
@login_required
def book_showtime(showtime_id):
    show = Showtime.query.get_or_404(showtime_id)
    if show.show_status != "Scheduled":
        flash("This showtime is not available for booking.", "error")
        return redirect(url_for("main.movie_detail", movie_id=show.movie_id))
    taken = {t.seat_id for t in Ticket.query.filter(
        Ticket.showtime_id == showtime_id,
        Ticket.ticket_status.in_(["Reserved", "Paid", "Used"])
    ).all()}
    seats = Seat.query.filter_by(hall_id=show.hall_id, is_active=True).order_by(Seat.row_label, Seat.seat_number).all()
    if request.method == "POST":
        try:
            seat_ids = [int(x) for x in request.form.getlist("seat_ids")]
        except ValueError:
            seat_ids = []
        if not seat_ids or len(seat_ids) > 6:
            flash("Choose between 1 and 6 seats.", "error")
            return render_template("book.html", show=show, seats=seats, taken=taken)
        if len(set(seat_ids)) != len(seat_ids) or any(sid not in {s.seat_id for s in seats} for sid in seat_ids):
            flash("Invalid seat selection.", "error")
            return render_template("book.html", show=show, seats=seats, taken=taken)
        try:
            booking = Booking(
                user_id=current_user.user_id,
                booking_code="CMX-" + secrets.token_hex(4).upper(),
                booking_status="Pending",
                total_amount=Decimal("0.00")
            )
            db.session.add(booking)
            db.session.flush()
            for seat_id in seat_ids:
                if seat_id in taken:
                    raise ValueError("One of the selected seats has just been booked. Please choose again.")
                db.session.add(Ticket(
                    booking_id=booking.booking_id,
                    showtime_id=show.showtime_id,
                    hall_id=show.hall_id,
                    seat_id=seat_id,
                    ticket_price=show.ticket_price,
                    ticket_status="Reserved"
                ))
            db.session.flush()
            total = Decimal(show.ticket_price) * len(seat_ids)
            booking.total_amount = total
            db.session.add(Payment(
                booking_id=booking.booking_id,
                amount=total,
                payment_method="Online",
                payment_status="Pending",
                transaction_ref="DEMO-" + secrets.token_hex(6).upper()
            ))
            db.session.commit()
            flash(f"Reservation created. Code: {booking.booking_code}. Payment is pending (demo).", "success")
            return redirect(url_for("main.my_bookings"))
        except Exception as exc:
            db.session.rollback()
            flash(str(exc) if isinstance(exc, ValueError) else "Booking could not be saved. The seats may have been taken.", "error")
    return render_template("book.html", show=show, seats=seats, taken=taken)

@main.route("/my-bookings")
@login_required
def my_bookings():
    bookings = Booking.query.filter_by(user_id=current_user.user_id).order_by(Booking.booked_at.desc()).all()
    return render_template("my_bookings.html", bookings=bookings)

@main.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        current_user.full_name = request.form.get("full_name", "").strip() or current_user.full_name
        current_user.phone = request.form.get("phone", "").strip() or None
        db.session.commit()
        flash("Profile updated.", "success")
    return render_template("profile.html")

@main.route("/review/<int:movie_id>", methods=["POST"])
@login_required
def add_review(movie_id):
    Movie.query.get_or_404(movie_id)
    try:
        rating = int(request.form.get("rating", "0"))
    except ValueError:
        rating = 0
    comment = request.form.get("comment", "").strip()
    if rating < 1 or rating > 5:
        flash("Rating must be between 1 and 5.", "error")
    else:
        review = Review.query.filter_by(user_id=current_user.user_id, movie_id=movie_id).first()
        if review:
            review.rating, review.comment = rating, comment
        else:
            db.session.add(Review(user_id=current_user.user_id, movie_id=movie_id, rating=rating, comment=comment))
        db.session.commit()
        flash("Thank you for your review.", "success")
    return redirect(url_for("main.movie_detail", movie_id=movie_id))

# ---------------- ADMIN ----------------
@main.route("/admin")
@admin_required
def admin_dashboard():
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")

    try:
        from_dt = datetime.fromisoformat(date_from) if date_from else None
    except ValueError:
        from_dt, date_from = None, ""
    try:
        to_dt = datetime.fromisoformat(date_to) + timedelta(days=1) if date_to else None
    except ValueError:
        to_dt, date_to = None, ""

    def apply_dates(query):
        if from_dt:
            query = query.filter(Booking.booked_at >= from_dt)
        if to_dt:
            query = query.filter(Booking.booked_at < to_dt)
        return query

    movie_count = Movie.query.count()
    user_count = User.query.count()
    booking_count = apply_dates(Booking.query).count()

    revenue_query = (
        db.session.query(func.coalesce(func.sum(Ticket.ticket_price), 0))
        .join(Booking, Booking.booking_id == Ticket.booking_id)
        .filter(Ticket.ticket_status.in_(["Paid", "Used"]))
    )
    revenue = apply_dates(revenue_query).scalar()

    cinema_query = (
        db.session.query(Cinema.cinema_name, func.coalesce(func.sum(Ticket.ticket_price), 0))
        .join(Hall, Hall.cinema_id == Cinema.cinema_id)
        .join(Showtime, Showtime.hall_id == Hall.hall_id)
        .join(Ticket, Ticket.showtime_id == Showtime.showtime_id)
        .join(Booking, Booking.booking_id == Ticket.booking_id)
        .filter(Ticket.ticket_status.in_(["Paid", "Used"]))
    )
    cinema_data = apply_dates(cinema_query).group_by(Cinema.cinema_name).all()
    cinema_data = [(name, float(value or 0)) for name, value in cinema_data]

    month_expr = func.to_char(Booking.booked_at, "YYYY-MM")
    month_query = db.session.query(month_expr, func.count(Booking.booking_id))
    month_data = apply_dates(month_query).group_by(month_expr).order_by(month_expr).all()

    popular_query = (
        db.session.query(Movie.title, func.count(Ticket.ticket_id))
        .join(Showtime, Showtime.movie_id == Movie.movie_id)
        .join(Ticket, Ticket.showtime_id == Showtime.showtime_id)
        .join(Booking, Booking.booking_id == Ticket.booking_id)
        .filter(Ticket.ticket_status.in_(["Paid", "Used"]))
    )
    popular = (
        apply_dates(popular_query).group_by(Movie.title)
        .order_by(desc(func.count(Ticket.ticket_id))).limit(5).all()
    )

    latest = apply_dates(Booking.query).order_by(Booking.booked_at.desc()).limit(10).all()

    # Read the three analytical SQL views created by the project SQL script.
    # These reports are lifetime summaries; the date filter above applies to
    # the KPI booking/revenue values and the three charts.
    cinema_report = db.session.execute(text("""
        SELECT cinema_name, city, sold_tickets, total_revenue
        FROM vw_cinema_revenue
        ORDER BY total_revenue DESC, cinema_name
    """)).mappings().all()

    movie_report = db.session.execute(text("""
        SELECT title, sold_tickets, ticket_revenue, review_count, average_rating
        FROM vw_movie_performance
        ORDER BY sold_tickets DESC, ticket_revenue DESC, title
        LIMIT 10
    """)).mappings().all()

    customer_report = db.session.execute(text("""
        SELECT full_name, total_bookings, confirmed_bookings,
               cancelled_bookings, booking_value
        FROM vw_customer_booking_summary
        ORDER BY booking_value DESC, total_bookings DESC, full_name
        LIMIT 10
    """)).mappings().all()

    return render_template("admin.html", movie_count=movie_count, user_count=user_count,
        booking_count=booking_count, revenue=revenue, cinema_data=cinema_data,
        month_data=month_data, popular=popular, latest=latest,
        cinema_report=cinema_report, movie_report=movie_report,
        customer_report=customer_report,
        date_from=date_from, date_to=date_to)

@main.route("/admin/movies", methods=["GET", "POST"])
@admin_required
def admin_movies():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        try:
            duration = int(request.form.get("duration_minutes", "0"))
            if not title or duration <= 0:
                raise ValueError()
            movie = Movie(title=title, description=request.form.get("description","").strip(),
                duration_minutes=duration, language=request.form.get("language","English"),
                age_rating=request.form.get("age_rating") or None,
                poster_url=request.form.get("poster_url") or None, is_active=True)
            genre_ids = [int(x) for x in request.form.getlist("genre_ids")]
            movie.genres = Genre.query.filter(Genre.genre_id.in_(genre_ids)).all() if genre_ids else []
            db.session.add(movie)
            db.session.commit()
            flash("Movie added.", "success")
        except Exception:
            db.session.rollback()
            flash("Please check the movie details.", "error")
        return redirect(url_for("main.admin_movies"))
    return render_template("admin_movies.html", movies=Movie.query.order_by(Movie.movie_id.desc()).all(), genres=Genre.query.order_by(Genre.genre_name).all())

@main.route("/admin/movies/<int:movie_id>/delete", methods=["POST"])
@admin_required
def delete_movie(movie_id):
    movie = Movie.query.get_or_404(movie_id)
    movie.is_active = False
    db.session.commit()
    flash("Movie hidden from the public catalogue.", "success")
    return redirect(url_for("main.admin_movies"))

@main.route("/admin/showtimes", methods=["GET", "POST"])
@admin_required
def admin_showtimes():
    if request.method == "POST":
        try:
            movie = Movie.query.get_or_404(int(request.form["movie_id"]))
            hall = Hall.query.get_or_404(int(request.form["hall_id"]))
            start = datetime.fromisoformat(request.form["start_at"])
            end = datetime.fromisoformat(request.form["end_at"])
            price = Decimal(request.form["ticket_price"])
            if end <= start or price <= 0:
                raise ValueError()
            db.session.add(Showtime(movie_id=movie.movie_id, hall_id=hall.hall_id,
                start_at=start, end_at=end, ticket_price=price, show_status="Scheduled"))
            db.session.commit()
            flash("Showtime added.", "success")
        except Exception:
            db.session.rollback()
            flash("Check movie, hall, date and price.", "error")
        return redirect(url_for("main.admin_showtimes"))
    shows = Showtime.query.order_by(Showtime.start_at.desc()).all()
    return render_template("admin_showtimes.html", shows=shows, movies=Movie.query.filter_by(is_active=True).all(), halls=Hall.query.filter_by(is_active=True).all())

@main.route("/admin/showtimes/<int:showtime_id>/cancel", methods=["POST"])
@admin_required
def cancel_showtime(showtime_id):
    show = Showtime.query.get_or_404(showtime_id)
    show.show_status = "Cancelled"
    db.session.commit()
    flash("Showtime cancelled.", "success")
    return redirect(url_for("main.admin_showtimes"))

@main.route("/admin/users")
@admin_required
def admin_users():
    users = User.query.join(Role).order_by(User.user_id).all()
    return render_template("admin_users.html", users=users)

@main.route("/admin/bookings")
@admin_required
def admin_bookings():
    bookings = Booking.query.order_by(Booking.booked_at.desc()).all()
    return render_template("admin_bookings.html", bookings=bookings)

@main.route("/403")
def forbidden():
    return render_template("403.html"), 403
