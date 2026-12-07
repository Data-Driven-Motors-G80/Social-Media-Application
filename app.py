from flask import Flask, render_template, url_for, redirect, request, flash, abort
from werkzeug.utils import secure_filename
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import (
    UserMixin,
    login_user,
    LoginManager,
    login_required,
    logout_user,
    current_user,
)
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, FileField
from wtforms.validators import InputRequired, Length, ValidationError
from flask_bcrypt import Bcrypt
from datetime import datetime
import os
import secrets
import uuid
from flask_admin import Admin, AdminIndexView
from flask_admin.contrib.sqla import ModelView

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", "sqlite:///database.db"
)

# The session signing key must be secret. Set SECRET_KEY in the environment for a
# stable key; otherwise a random one is generated at startup, which keeps the app
# safe but signs everyone out whenever it restarts.
_secret_key = os.environ.get("SECRET_KEY")
if not _secret_key:
    _secret_key = secrets.token_hex(32)
    print("WARNING: SECRET_KEY is not set; using a random key for this run.")
app.config["SECRET_KEY"] = _secret_key

app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "static", "images")
app.config["ALLOWED_EXTENSIONS"] = {"jpg", "jpeg", "png", "gif"}
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # reject uploads over 5 MB
app.config['FLASK_ADMIN_SWATCH'] = 'cerulean'

# Usernames allowed to open /admin, from a comma-separated environment variable.
# If it is empty, nobody can use the admin panel.
ADMIN_USERNAMES = {
    name.strip()
    for name in os.environ.get("ADMIN_USERNAMES", "").split(",")
    if name.strip()
}

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
migrate = Migrate(app, db)


def is_admin(user):
    return user.is_authenticated and user.username in ADMIN_USERNAMES


class AdminOnlyMixin:
    """Only logged-in users listed in ADMIN_USERNAMES may use the admin views."""

    def is_accessible(self):
        return is_admin(current_user)

    def inaccessible_callback(self, name, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("login"))
        abort(403)


class SecureAdminIndexView(AdminOnlyMixin, AdminIndexView):
    pass


class SecureModelView(AdminOnlyMixin, ModelView):
    pass


class UserAdminView(SecureModelView):
    # Never show or edit password hashes in the admin panel.
    column_exclude_list = ["password"]
    form_excluded_columns = ["password"]


admin = Admin(
    app, name='Admin', template_mode='bootstrap3', index_view=SecureAdminIndexView()
)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


friends = db.Table(
    "friends",
    db.Column("user_id", db.Integer, db.ForeignKey("user.id"), primary_key=True),
    db.Column("friend_id", db.Integer, db.ForeignKey("user.id"), primary_key=True),
)

likes = db.Table(
    "likes",
    db.Column("user_id", db.Integer, db.ForeignKey("user.id"), primary_key=True),
    db.Column("post_id", db.Integer, db.ForeignKey("posts.id"), primary_key=True),
)


class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), nullable=False, unique=True)
    password = db.Column(db.String(80), nullable=False)
    friends = db.relationship(
        "User",
        secondary=friends,
        primaryjoin=(friends.c.user_id == id),
        secondaryjoin=(friends.c.friend_id == id),
        backref=db.backref("friend_of", lazy="dynamic"),
        lazy="dynamic",
    )


class RegisterForm(FlaskForm):
    username = StringField(
        validators=[InputRequired(), Length(min=4, max=20)],
        render_kw={"placeholder": "Username"},
    )

    password = PasswordField(
        validators=[InputRequired(), Length(min=8, max=20)],
        render_kw={"placeholder": "Password"},
    )

    submit = SubmitField("Register")

    def validate_username(self, username):
        existing_user_username = User.query.filter_by(username=username.data).first()
        if existing_user_username:
            raise ValidationError(
                "That username already exists. Please choose a different one."
            )


class LoginForm(FlaskForm):
    username = StringField(
        validators=[InputRequired(), Length(min=4, max=20)],
        render_kw={"placeholder": "Username"},
    )

    password = PasswordField(
        validators=[InputRequired(), Length(min=8, max=20)],
        render_kw={"placeholder": "Password"},
    )

    submit = SubmitField("Login")


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user:
            if bcrypt.check_password_hash(user.password, form.password.data):
                login_user(user)
                return redirect(url_for("dashboard"))
    return render_template("login.html", form=form)


@app.route("/dashboard", methods=["GET", "POST"])
@login_required
def dashboard():
    return render_template("dashboard.html")

@app.route("/notifications", methods=["GET", "POST"])
@login_required
def notifications():
    user = current_user
    friends = user.friends.all()
    posts = Posts.query.all()
    return render_template("notifications.html", friends=friends, posts=posts[::-1])

@app.route("/logout", methods=["GET", "POST"])
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    form = RegisterForm()

    if form.validate_on_submit():
        hashed_password = bcrypt.generate_password_hash(form.password.data)
        new_user = User(username=form.username.data, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for("login"))

    return render_template("register.html", form=form)


class PostForm(FlaskForm):
    image = FileField(validators=[InputRequired()])
    desc = StringField(
        validators=[InputRequired(), Length(max=200)],
        render_kw={"placeholder": "Write a caption..."},
    )
    submit = SubmitField("Post")


class Posts(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    by = db.Column(db.String(100))
    image = db.Column(db.String(255))
    desc = db.Column(db.String(200))
    date = db.Column(db.DateTime, default=datetime.now())

    likes = db.relationship(
        "User",
        secondary=likes,
        backref=db.backref("liked_posts", lazy="dynamic"),
        lazy="dynamic",
    )


@app.route("/create_post", methods=["GET", "POST"])
@login_required
def create_post():
    form = PostForm()
    if form.validate_on_submit():
        image_file = request.files["image"]

        # Never trust the client's file name: keep only a vetted extension and
        # store the file under a random name, so uploads cannot overwrite other
        # files or escape the upload folder.
        original = secure_filename(image_file.filename or "")
        extension = original.rsplit(".", 1)[-1].lower() if "." in original else ""
        if extension not in app.config["ALLOWED_EXTENSIONS"]:
            return render_template(
                "create_post.html",
                form=form,
                error="Please upload a JPG, PNG or GIF image.",
            ), 400

        stored_name = f"{uuid.uuid4().hex}.{extension}"
        os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
        image_file.save(os.path.join(app.config["UPLOAD_FOLDER"], stored_name))
        image_path = f"/static/images/{stored_name}"

        # create a new post object
        post = Posts(
            by=current_user.username,
            image=image_path,
            desc=form.desc.data,
            date=datetime.now(),
        )
        # add and commit the post to the database
        db.session.add(post)
        db.session.commit()

        # redirect to home page
        return redirect(url_for("posts"))

    return render_template("create_post.html", form=form)


@app.route("/post/<int:post_id>")
def view_post(post_id):
    post = Posts.query.get_or_404(post_id)
    numLikes = post.likes.count()
    # print("All users who liked post: ", post.likes.all())
    if current_user in post.likes:
        likeBtnText = "Unlike Post"
    else:
        likeBtnText = "Like Post"
    return render_template(
        "view_post.html", post=post, numLikes=numLikes, likeBtnText=likeBtnText
    )


@app.route("/like_post/<int:post_id>", methods=["POST"])
@login_required
def like_post(post_id):
    post = Posts.query.get_or_404(post_id)
    if current_user in post.likes:
        post.likes.remove(current_user)
    else:
        post.likes.append(current_user)
    db.session.commit()
    return redirect(url_for("view_post", post_id=post_id))


@app.route("/posts")
@login_required
def posts():
    posts = Posts.query.all()
    return render_template("all_posts.html", posts=posts[::-1])


@app.route("/search")
def search():
    query = request.args.get("q", "").strip()
    if not query:
        return redirect(url_for("dashboard"))
    users = User.query.filter(User.username.ilike(f"%{query}%")).all()
    return render_template("search.html", users=users, current_user=current_user)


@app.route("/add_friend/<int:user_id>", methods=["POST"])
@login_required
def add_friend(user_id):
    friend = User.query.get(user_id)
    if friend and friend != current_user:
        if friend not in current_user.friends:
            current_user.friends.append(friend)
            friend.friends.append(current_user)
            db.session.commit()
            flash("User added as a friend!", "success")
    return redirect(url_for("search", q=request.args.get("q", "")))


@app.route("/friends")
@login_required
def friends():
    user = current_user
    friends = user.friends.all()
    return render_template("friends.html", friends=friends)


@app.route("/delete_post/<int:post_id>", methods=["POST"])
@login_required
def delete_post(post_id):
    post = Posts.query.get_or_404(post_id)
    # Only the author (or an admin) may delete a post.
    if post.by != current_user.username and not is_admin(current_user):
        abort(403)
    db.session.delete(post)
    db.session.commit()
    return redirect(url_for("posts"))


class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender = db.Column(db.String(50), nullable=False)
    recipient = db.Column(db.String(50), nullable=False)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)


@app.route("/compose", methods=["GET", "POST"])
@login_required
def compose_message():
    if request.method == "POST":
        recipient = request.form["recipient"]
        content = request.form["content"]

        # Validate input
        if not recipient or not content:
            return render_template("compose.html", error="Please fill out all fields.")

        # Retrieve recipient's user ID from the database
        recipient_user = User.query.filter_by(username=recipient).first()
        if not recipient_user:
            return render_template("compose.html", error="Recipient not found.")

        # Insert message into messages table
        message = Message(
            sender=current_user.username,
            recipient=recipient_user.username,
            content=content,
        )
        db.session.add(message)
        db.session.commit()

        return redirect(url_for("inbox"))

    return render_template("compose.html")


@app.route("/inbox")
@login_required
def inbox():
    messages = (
        Message.query.filter(
            (Message.sender == current_user.username)
            | (Message.recipient == current_user.username)
        )
        .order_by(Message.timestamp.desc())
        .all()
    )
    return render_template("inbox.html", messages=messages)

@app.route('/friends/delete/<int:friend_id>', methods=['POST'])
@login_required
def delete_friend(friend_id):
    friend = User.query.get_or_404(friend_id)
    if friend in current_user.friends:
        current_user.friends.remove(friend)
        db.session.commit()
        flash('You have removed {} from your friends list.'.format(friend.username), 'success')
    return redirect(url_for('friends'))

admin.add_view(UserAdminView(User, db.session))
admin.add_view(SecureModelView(Message, db.session))
admin.add_view(SecureModelView(Posts, db.session))


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    # Flask's debugger allows remote code execution, so it is opt-in:
    # run with FLASK_DEBUG=1 for local development only.
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
