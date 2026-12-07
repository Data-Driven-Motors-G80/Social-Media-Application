"""Security regression tests: admin access, uploads, ownership and login checks."""
import io
import os

import pytest

os.environ["DATABASE_URL"] = "sqlite://"  # in-memory database for the tests
os.environ["ADMIN_USERNAMES"] = "boss"
os.environ["SECRET_KEY"] = "test-secret-key"

import app as app_module  # noqa: E402

PASSWORD = "password123"


@pytest.fixture()
def client(tmp_path):
    flask_app = app_module.app
    flask_app.config.update(
        TESTING=True,
        WTF_CSRF_ENABLED=False,
        UPLOAD_FOLDER=str(tmp_path),
    )
    with flask_app.app_context():
        app_module.db.drop_all()
        app_module.db.create_all()
        for name in ("boss", "alice", "mallory"):
            hashed = app_module.bcrypt.generate_password_hash(PASSWORD)
            app_module.db.session.add(app_module.User(username=name, password=hashed))
        app_module.db.session.commit()
    with flask_app.test_client() as test_client:
        yield test_client


def login(client, username):
    return client.post("/login", data={"username": username, "password": PASSWORD})


def upload(client, filename, content=b"\x89PNG fake image"):
    return client.post(
        "/create_post",
        data={"image": (io.BytesIO(content), filename), "desc": "hello"},
        content_type="multipart/form-data",
    )


# --- admin panel ---------------------------------------------------------


def test_admin_requires_login(client):
    response = client.get("/admin/", follow_redirects=False)
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_admin_forbidden_for_regular_user(client):
    login(client, "alice")
    assert client.get("/admin/").status_code == 403
    assert client.get("/admin/user/").status_code == 403


def test_admin_allowed_for_listed_username(client):
    login(client, "boss")
    assert client.get("/admin/").status_code == 200


def test_admin_user_list_hides_password_hashes(client):
    login(client, "boss")
    page = client.get("/admin/user/").get_data(as_text=True)
    assert "$2b$" not in page


# --- uploads -------------------------------------------------------------


def test_upload_requires_login(client):
    response = upload(client, "photo.png")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_upload_rejects_non_image_extension(client, tmp_path):
    login(client, "alice")
    response = upload(client, "shell.php")
    assert response.status_code == 400
    assert list(tmp_path.iterdir()) == []


def test_upload_ignores_path_traversal_in_filename(client, tmp_path):
    login(client, "alice")
    response = upload(client, "../../evil.png")
    assert response.status_code == 302
    saved = [p.name for p in tmp_path.iterdir()]
    assert len(saved) == 1
    assert saved[0].endswith(".png")
    assert "evil" not in saved[0] and ".." not in saved[0]


def test_uploads_get_unique_names(client, tmp_path):
    login(client, "alice")
    upload(client, "same.png")
    upload(client, "same.png")
    assert len(list(tmp_path.iterdir())) == 2


# --- ownership and login checks -------------------------------------------


def make_post(author):
    with app_module.app.app_context():
        post = app_module.Posts(by=author, image="/static/images/x.png", desc="hi")
        app_module.db.session.add(post)
        app_module.db.session.commit()
        return post.id


def test_cannot_delete_someone_elses_post(client):
    post_id = make_post("alice")
    login(client, "mallory")
    assert client.post(f"/delete_post/{post_id}").status_code == 403
    with app_module.app.app_context():
        assert app_module.db.session.get(app_module.Posts, post_id) is not None


def test_author_can_delete_own_post(client):
    post_id = make_post("alice")
    login(client, "alice")
    assert client.post(f"/delete_post/{post_id}").status_code == 302
    with app_module.app.app_context():
        assert app_module.db.session.get(app_module.Posts, post_id) is None


def test_delete_missing_post_is_404(client):
    login(client, "alice")
    assert client.post("/delete_post/9999").status_code == 404


def test_compose_requires_login(client):
    response = client.get("/compose")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_secret_key_is_not_the_old_default(client):
    assert app_module.app.config["SECRET_KEY"] != "dev-secret-key-change-me"
