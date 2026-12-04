from tempfile import TemporaryDirectory
from unittest import TestCase

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.dependencies import get_db
from app.main import app
from app.models import Marketplace


class PersonalLibraryStory(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        engine = create_engine(f"sqlite:///{directory.name}/library.db")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        sessions = sessionmaker(bind=engine)
        with sessions.begin() as db:
            db.add(Marketplace(id=1, name="Ozon"))

        def test_db():
            with sessions() as db:
                yield db

        app.dependency_overrides[get_db] = test_db
        self.addCleanup(app.dependency_overrides.pop, get_db)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def account(self, login):
        password = "library-test-password"
        response = self.client.post("/auth/register", json={"login": login, "password": password})
        self.assertEqual(response.status_code, 201, response.text)
        token = self.client.post("/auth/login", data={"username": login, "password": password})
        self.assertEqual(token.status_code, 200, token.text)
        return {"Authorization": "Bearer " + token.json()["access_token"]}

    def test_seller_creates_private_folder_and_finds_it_on_return(self):
        owner = self.account("seller")
        folder = {"name": "Телефоны", "marketplace_id": 1}
        created = self.client.post("/folders", headers=owner, json=folder)
        self.assertEqual(created.status_code, 201, created.text)
        duplicate = self.client.post("/folders", headers=owner, json=folder)
        self.assertEqual(duplicate.status_code, 409)
        library = self.client.get("/folders", headers=owner)
        self.assertEqual(library.json()["folders"], [dict(folder, id=created.json()["id"])])
        other = self.account("other-seller")
        self.assertEqual(self.client.get("/folders", headers=other).json()["folders"], [])
