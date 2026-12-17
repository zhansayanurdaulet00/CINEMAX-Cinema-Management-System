from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db, login_manager

class Role(db.Model):
    __tablename__ = "roles"
    role_id = db.Column(db.Integer, primary_key=True)
    role_name = db.Column(db.String(30), nullable=False, unique=True)
    users = db.relationship("User", back_populates="role")

class User(UserMixin, db.Model):
    __tablename__ = "users"
    user_id = db.Column(db.Integer, primary_key=True)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.role_id"), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), nullable=False, unique=True)
    password_hash = db.Column(db.Text, nullable=False)
    phone = db.Column(db.String(20), unique=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    role = db.relationship("Role", back_populates="users")
    bookings = db.relationship("Booking", back_populates="user")
    reviews = db.relationship("Review", back_populates="user")

    def get_id(self):
        return str(self.user_id)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        try:
            return check_password_hash(self.password_hash, password)
        except (ValueError, TypeError):
            return False

    @property
    def is_admin(self):
        return bool(self.role and self.role.role_name == "Admin")

class Cinema(db.Model):
    __tablename__ = "cinemas"
    cinema_id = db.Column(db.Integer, primary_key=True)
    cinema_name = db.Column(db.String(100), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    address = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(20))
    halls = db.relationship("Hall", back_populates="cinema", cascade="all, delete-orphan")

class Hall(db.Model):
    __tablename__ = "halls"
    hall_id = db.Column(db.Integer, primary_key=True)
    cinema_id = db.Column(db.Integer, db.ForeignKey("cinemas.cinema_id"), nullable=False)
    hall_name = db.Column(db.String(50), nullable=False)
    hall_type = db.Column(db.String(30), nullable=False, default="Standard")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    cinema = db.relationship("Cinema", back_populates="halls")
    seats = db.relationship("Seat", back_populates="hall", cascade="all, delete-orphan")
    showtimes = db.relationship("Showtime", back_populates="hall")

class Seat(db.Model):
    __tablename__ = "seats"
    __table_args__ = (
        db.UniqueConstraint("seat_id", "hall_id", name="uq_seats_id_hall"),
    )
    seat_id = db.Column(db.Integer, primary_key=True)
    hall_id = db.Column(db.Integer, db.ForeignKey("halls.hall_id"), nullable=False)
    row_label = db.Column(db.String(5), nullable=False)
    seat_number = db.Column(db.Integer, nullable=False)
    seat_type = db.Column(db.String(20), nullable=False, default="Standard")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    hall = db.relationship("Hall", back_populates="seats")

class Movie(db.Model):
    __tablename__ = "movies"
    movie_id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    duration_minutes = db.Column(db.Integer, nullable=False)
    release_date = db.Column(db.Date)
    language = db.Column(db.String(50))
    age_rating = db.Column(db.String(10))
    poster_url = db.Column(db.String(500))
    trailer_url = db.Column(db.String(500))
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    genres = db.relationship("Genre", secondary="movie_genres", back_populates="movies")
    showtimes = db.relationship("Showtime", back_populates="movie")
    reviews = db.relationship("Review", back_populates="movie")

class Genre(db.Model):
    __tablename__ = "genres"
    genre_id = db.Column(db.Integer, primary_key=True)
    genre_name = db.Column(db.String(50), nullable=False, unique=True)
    movies = db.relationship("Movie", secondary="movie_genres", back_populates="genres")

class MovieGenre(db.Model):
    __tablename__ = "movie_genres"
    movie_id = db.Column(db.Integer, db.ForeignKey("movies.movie_id", ondelete="CASCADE"), primary_key=True)
    genre_id = db.Column(db.Integer, db.ForeignKey("genres.genre_id", ondelete="CASCADE"), primary_key=True)

class Showtime(db.Model):
    __tablename__ = "showtimes"
    __table_args__ = (
        db.UniqueConstraint("showtime_id", "hall_id", name="uq_showtimes_id_hall"),
    )
    showtime_id = db.Column(db.Integer, primary_key=True)
    movie_id = db.Column(db.Integer, db.ForeignKey("movies.movie_id"), nullable=False)
    hall_id = db.Column(db.Integer, db.ForeignKey("halls.hall_id"), nullable=False)
    start_at = db.Column(db.DateTime(timezone=True), nullable=False)
    end_at = db.Column(db.DateTime(timezone=True), nullable=False)
    ticket_price = db.Column(db.Numeric(10, 2), nullable=False)
    show_status = db.Column(db.String(20), nullable=False, default="Scheduled")
    movie = db.relationship("Movie", back_populates="showtimes")
    hall = db.relationship("Hall", back_populates="showtimes")
    tickets = db.relationship("Ticket", back_populates="showtime")

class Booking(db.Model):
    __tablename__ = "bookings"
    booking_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    booking_code = db.Column(db.String(30), nullable=False, unique=True)
    booked_at = db.Column(db.DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    booking_status = db.Column(db.String(20), nullable=False, default="Pending")
    total_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    user = db.relationship("User", back_populates="bookings")
    tickets = db.relationship("Ticket", back_populates="booking", cascade="all, delete-orphan")
    payments = db.relationship("Payment", back_populates="booking")

class Ticket(db.Model):
    __tablename__ = "tickets"
    ticket_id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.booking_id"), nullable=False)
    showtime_id = db.Column(db.Integer, nullable=False)
    hall_id = db.Column(db.Integer, nullable=False)
    seat_id = db.Column(db.Integer, nullable=False)
    ticket_price = db.Column(db.Numeric(10, 2), nullable=False)
    ticket_status = db.Column(db.String(20), nullable=False, default="Reserved")
    issued_at = db.Column(db.DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    __table_args__ = (
        db.ForeignKeyConstraint(["showtime_id", "hall_id"], ["showtimes.showtime_id", "showtimes.hall_id"]),
        db.ForeignKeyConstraint(["seat_id", "hall_id"], ["seats.seat_id", "seats.hall_id"]),
    )
    booking = db.relationship("Booking", back_populates="tickets")
    showtime = db.relationship("Showtime", back_populates="tickets",
        primaryjoin="and_(Ticket.showtime_id==Showtime.showtime_id, Ticket.hall_id==Showtime.hall_id)",
        foreign_keys="[Ticket.showtime_id, Ticket.hall_id]")
    seat = db.relationship("Seat",
        primaryjoin="and_(Ticket.seat_id==Seat.seat_id, Ticket.hall_id==Seat.hall_id)",
        foreign_keys="[Ticket.seat_id, Ticket.hall_id]")

class Payment(db.Model):
    __tablename__ = "payments"
    payment_id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.booking_id"), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    payment_method = db.Column(db.String(30), nullable=False)
    payment_status = db.Column(db.String(20), nullable=False, default="Pending")
    transaction_ref = db.Column(db.String(100), unique=True)
    payment_date = db.Column(db.DateTime(timezone=True))
    booking = db.relationship("Booking", back_populates="payments")

class Review(db.Model):
    __tablename__ = "reviews"
    review_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    movie_id = db.Column(db.Integer, db.ForeignKey("movies.movie_id"), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    user = db.relationship("User", back_populates="reviews")
    movie = db.relationship("Movie", back_populates="reviews")

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
