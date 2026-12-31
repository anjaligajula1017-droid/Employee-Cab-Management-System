import os
from datetime import date, datetime
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-this-secret")
database_url = os.environ.get("DATABASE_URL", "sqlite:///employee_cabs.db")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Please log in to access the dashboard."


class Admin(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Employee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    employee_code = db.Column(db.String(40), unique=True, nullable=False)
    phone = db.Column(db.String(25), nullable=False)
    email = db.Column(db.String(120), nullable=True)
    shift = db.Column(db.String(30), nullable=False)
    pickup_location = db.Column(db.String(200), nullable=False)
    drop_location = db.Column(db.String(200), nullable=False)


class Cab(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    vehicle_number = db.Column(db.String(30), unique=True, nullable=False)
    driver_name = db.Column(db.String(120), nullable=False)
    driver_phone = db.Column(db.String(25), nullable=False)
    capacity = db.Column(db.Integer, nullable=False, default=4)
    availability = db.Column(db.String(20), nullable=False, default="Available")


class Trip(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employee.id"), nullable=False)
    cab_id = db.Column(db.Integer, db.ForeignKey("cab.id"), nullable=False)
    trip_date = db.Column(db.Date, nullable=False)
    pickup_time = db.Column(db.String(10), nullable=False)
    trip_type = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Scheduled")
    notes = db.Column(db.String(300), nullable=True)
    employee = db.relationship("Employee", backref="trips")
    cab = db.relationship("Cab", backref="trips")


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(Admin, int(user_id))


@app.cli.command("init-db")
def init_db():
    """Create database tables."""
    db.create_all()
    print("Database tables created.")


@app.cli.command("create-admin")
def create_admin():
    """Create or update the admin using ADMIN_USERNAME and ADMIN_PASSWORD env vars."""
    username = os.environ.get("ADMIN_USERNAME")
    password = os.environ.get("ADMIN_PASSWORD")
    if not username or not password:
        raise SystemExit("Set ADMIN_USERNAME and ADMIN_PASSWORD environment variables first.")
    if len(password) < 10:
        raise SystemExit("Use an admin password with at least 10 characters.")
    db.create_all()
    admin = Admin.query.filter_by(username=username).first()
    if admin is None:
        admin = Admin(username=username)
        db.session.add(admin)
    admin.set_password(password)
    db.session.commit()
    print(f"Admin account '{username}' is ready.")


@app.route("/")
def home():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        admin = Admin.query.filter_by(username=username).first()
        if admin and admin.check_password(password):
            login_user(admin)
            flash("Welcome back.", "success")
            return redirect(url_for("dashboard"))
        flash("Incorrect username or password.", "danger")
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    today = date.today()
    return render_template(
        "dashboard.html",
        employee_count=Employee.query.count(),
        cab_count=Cab.query.count(),
        trip_count=Trip.query.filter_by(trip_date=today).count(),
        scheduled_count=Trip.query.filter_by(status="Scheduled").count(),
        recent_trips=Trip.query.order_by(Trip.trip_date.desc(), Trip.id.desc()).limit(6).all(),
        today=today,
    )


@app.route("/employees")
@login_required
def employees():
    q = request.args.get("q", "").strip()
    query = Employee.query
    if q:
        query = query.filter(
            db.or_(Employee.name.ilike(f"%{q}%"),
                   Employee.employee_code.ilike(f"%{q}%"),
                   Employee.phone.ilike(f"%{q}%"))
        )
    return render_template("employees.html", employees=query.order_by(Employee.name).all(), q=q)


@app.route("/employees/add", methods=["GET", "POST"])
@login_required
def add_employee():
    if request.method == "POST":
        employee = Employee(
            name=request.form["name"].strip(),
            employee_code=request.form["employee_code"].strip().upper(),
            phone=request.form["phone"].strip(),
            email=request.form.get("email", "").strip(),
            shift=request.form["shift"],
            pickup_location=request.form["pickup_location"].strip(),
            drop_location=request.form["drop_location"].strip(),
        )
        db.session.add(employee)
        try:
            db.session.commit()
            flash("Employee added successfully.", "success")
            return redirect(url_for("employees"))
        except Exception:
            db.session.rollback()
            flash("Could not add employee. Check that the employee code is unique.", "danger")
    return render_template("employee_form.html", employee=None)


@app.route("/employees/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def edit_employee(item_id):
    employee = db.get_or_404(Employee, item_id)
    if request.method == "POST":
        employee.name = request.form["name"].strip()
        employee.employee_code = request.form["employee_code"].strip().upper()
        employee.phone = request.form["phone"].strip()
        employee.email = request.form.get("email", "").strip()
        employee.shift = request.form["shift"]
        employee.pickup_location = request.form["pickup_location"].strip()
        employee.drop_location = request.form["drop_location"].strip()
        try:
            db.session.commit()
            flash("Employee details updated.", "success")
            return redirect(url_for("employees"))
        except Exception:
            db.session.rollback()
            flash("Could not update. Employee code may already be in use.", "danger")
    return render_template("employee_form.html", employee=employee)


@app.route("/employees/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_employee(item_id):
    employee = db.get_or_404(Employee, item_id)
    if employee.trips:
        flash("This employee has trip records. Delete or reassign those trips first.", "warning")
    else:
        db.session.delete(employee)
        db.session.commit()
        flash("Employee deleted.", "success")
    return redirect(url_for("employees"))


@app.route("/cabs")
@login_required
def cabs():
    return render_template("cabs.html", cabs=Cab.query.order_by(Cab.vehicle_number).all())


@app.route("/cabs/add", methods=["GET", "POST"])
@login_required
def add_cab():
    if request.method == "POST":
        cab = Cab(
            vehicle_number=request.form["vehicle_number"].strip().upper(),
            driver_name=request.form["driver_name"].strip(),
            driver_phone=request.form["driver_phone"].strip(),
            capacity=int(request.form["capacity"]),
            availability=request.form["availability"],
        )
        db.session.add(cab)
        try:
            db.session.commit()
            flash("Cab added successfully.", "success")
            return redirect(url_for("cabs"))
        except Exception:
            db.session.rollback()
            flash("Could not add cab. Vehicle number must be unique.", "danger")
    return render_template("cab_form.html", cab=None)


@app.route("/cabs/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def edit_cab(item_id):
    cab = db.get_or_404(Cab, item_id)
    if request.method == "POST":
        cab.vehicle_number = request.form["vehicle_number"].strip().upper()
        cab.driver_name = request.form["driver_name"].strip()
        cab.driver_phone = request.form["driver_phone"].strip()
        cab.capacity = int(request.form["capacity"])
        cab.availability = request.form["availability"]
        try:
            db.session.commit()
            flash("Cab details updated.", "success")
            return redirect(url_for("cabs"))
        except Exception:
            db.session.rollback()
            flash("Could not update. Vehicle number may already be in use.", "danger")
    return render_template("cab_form.html", cab=cab)


@app.route("/cabs/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_cab(item_id):
    cab = db.get_or_404(Cab, item_id)
    if cab.trips:
        flash("This cab has trip records. Delete or reassign those trips first.", "warning")
    else:
        db.session.delete(cab)
        db.session.commit()
        flash("Cab deleted.", "success")
    return redirect(url_for("cabs"))


@app.route("/trips")
@login_required
def trips():
    selected_date = request.args.get("date", "")
    query = Trip.query
    if selected_date:
        try:
            query = query.filter_by(trip_date=datetime.strptime(selected_date, "%Y-%m-%d").date())
        except ValueError:
            flash("Invalid date filter.", "warning")
    return render_template("trips.html", trips=query.order_by(Trip.trip_date.desc(), Trip.pickup_time).all(), selected_date=selected_date)


@app.route("/trips/add", methods=["GET", "POST"])
@login_required
def add_trip():
    if request.method == "POST":
        trip = Trip(
            employee_id=int(request.form["employee_id"]),
            cab_id=int(request.form["cab_id"]),
            trip_date=datetime.strptime(request.form["trip_date"], "%Y-%m-%d").date(),
            pickup_time=request.form["pickup_time"],
            trip_type=request.form["trip_type"],
            status="Scheduled",
            notes=request.form.get("notes", "").strip(),
        )
        db.session.add(trip)
        db.session.commit()
        flash("Cab trip scheduled.", "success")
        return redirect(url_for("trips"))
    return render_template(
        "trip_form.html",
        employees=Employee.query.order_by(Employee.name).all(),
        cabs=Cab.query.filter_by(availability="Available").order_by(Cab.vehicle_number).all(),
        today=date.today().isoformat(),
    )


@app.route("/trips/<int:item_id>/status", methods=["POST"])
@login_required
def update_trip_status(item_id):
    trip = db.get_or_404(Trip, item_id)
    new_status = request.form.get("status")
    if new_status not in {"Scheduled", "In Progress", "Completed", "Cancelled"}:
        abort(400)
    trip.status = new_status
    db.session.commit()
    flash("Trip status updated.", "success")
    return redirect(request.referrer or url_for("trips"))


@app.route("/reports")
@login_required
def reports():
    month = request.args.get("month", date.today().strftime("%Y-%m"))
    try:
        start = datetime.strptime(month + "-01", "%Y-%m-%d").date()
        if start.month == 12:
            end = start.replace(year=start.year + 1, month=1)
        else:
            end = start.replace(month=start.month + 1)
        month_trips = Trip.query.filter(Trip.trip_date >= start, Trip.trip_date < end).order_by(Trip.trip_date.desc()).all()
    except ValueError:
        month = date.today().strftime("%Y-%m")
        month_trips = []
        flash("Invalid month selected.", "warning")
    return render_template("reports.html", trips=month_trips, month=month,
                           total=len(month_trips),
                           completed=sum(t.status == "Completed" for t in month_trips),
                           cancelled=sum(t.status == "Cancelled" for t in month_trips))


@app.errorhandler(404)
def not_found(_error):
    return render_template("error.html", code=404, message="The page or record was not found."), 404


@app.errorhandler(500)
def server_error(_error):
    db.session.rollback()
    return render_template("error.html", code=500, message="Something went wrong. Please try again."), 500


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
