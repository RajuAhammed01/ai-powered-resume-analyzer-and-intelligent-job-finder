import unittest

from app import create_app
from app.extensions import db
from app.models import User


class TestLoginBehavior(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "WTF_CSRF_ENABLED": False,
            "SECRET_KEY": "test-login-behavior",
        })
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()
            user = User(name="Login Tester", email="login@example.com")
            user.set_password("secret")
            db.session.add(user)
            db.session.commit()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def test_password_whitespace_is_not_silently_removed(self):
        response = self.client.post(
            "/login",
            data={"email": "login@example.com", "password": "secret "},
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("Location", response.headers)

    def test_remember_checkbox_controls_remember_cookie(self):
        response = self.client.post(
            "/login",
            data={"email": "login@example.com", "password": "secret"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(any("jobsnap_remember=" in value for value in response.headers.getlist("Set-Cookie")))

        self.client.get("/logout")
        response = self.client.post(
            "/login",
            data={"email": "login@example.com", "password": "secret", "remember": "on"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(any("jobsnap_remember=" in value for value in response.headers.getlist("Set-Cookie")))


if __name__ == "__main__":
    unittest.main()
