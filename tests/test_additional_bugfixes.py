import unittest

from app import create_app
from app.extensions import db
from app.models import JobPreference, SavedJob, User


class TestBugfixes(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "WTF_CSRF_ENABLED": False,
        })
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()
            user = User(name="Bugfix User", email="bugfix@example.com")
            user.set_password("Password123")
            db.session.add(user)
            db.session.commit()
            self.user_id = user.id

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def login(self):
        return self.client.post("/login", data={"email": "bugfix@example.com", "password": "Password123"})

    def test_preferences_reject_invalid_values(self):
        self.login()
        response = self.client.post("/preferences", data={
            "target_role": "Developer",
            "location": "Dhaka",
            "country": "Bangladesh",
            "experience_level": "Hacker",
            "job_type": "Full-time",
        })
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            pref = JobPreference.query.filter_by(user_id=self.user_id).first()
            self.assertTrue(pref is None or pref.experience_level.lower() != "hacker")

    def test_saved_job_status_rejects_invalid_status(self):
        self.login()
        with self.app.app_context():
            job = SavedJob(user_id=self.user_id, job_title="Test", company="TestCo", status="Saved")
            db.session.add(job)
            db.session.commit()
            job_id = job.id

        response = self.client.post(f"/update-job-status/{job_id}", json={"status": "Nonsense"})
        self.assertEqual(response.status_code, 400)

    def test_saved_job_status_is_normalized(self):
        self.login()
        with self.app.app_context():
            job = SavedJob(user_id=self.user_id, job_title="Test", company="TestCo", status="Saved")
            db.session.add(job)
            db.session.commit()
            job_id = job.id

        response = self.client.post(f"/update-job-status/{job_id}", json={"status": "applied"})
        self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            job = db.session.get(SavedJob, job_id)
            self.assertEqual(job.status, "Applied")


if __name__ == "__main__":
    unittest.main()
