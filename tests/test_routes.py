"""
Account API Service Test Suite

Test cases can be run with the following:
  nosetests -v --with-spec --spec-color
  coverage report -m
"""
import os
import logging
from unittest import TestCase
from tests.factories import AccountFactory
from service.common import status  # HTTP Status Codes
from service.models import db, Account, init_db
from service import app, talisman

DATABASE_URI = os.getenv(
    "DATABASE_URI", "postgresql://postgres:postgres@localhost:5432/postgres"
)

BASE_URL = "/accounts"
HTTPS_ENVIRON = {"wsgi.url_scheme": "https"}


######################################################################
#  T E S T   C A S E S
######################################################################
class TestAccountService(TestCase):
    """Account Service Tests"""

    @classmethod
    def setUpClass(cls):
        """Run once before all tests"""
        app.config["TESTING"] = True
        app.config["DEBUG"] = False
        app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URI
        app.logger.setLevel(logging.CRITICAL)
        talisman.force_https = False
        init_db(app)

    @classmethod
    def tearDownClass(cls):
        """Runs once before test suite"""

    def setUp(self):
        """Runs before each test"""
        db.session.query(Account).delete()  # clean up the last tests
        db.session.commit()

        self.client = app.test_client()

    def tearDown(self):
        """Runs once after each test case"""
        db.session.remove()

    ######################################################################
    #  H E L P E R   M E T H O D S
    ######################################################################

    def _create_accounts(self, count):
        """Factory method to create accounts in bulk"""
        accounts = []
        for _ in range(count):
            account = AccountFactory()
            response = self.client.post(BASE_URL, json=account.serialize())
            self.assertEqual(
                response.status_code,
                status.HTTP_201_CREATED,
                "Could not create test Account",
            )
            new_account = response.get_json()
            account.id = new_account["id"]
            accounts.append(account)
        return accounts

    ######################################################################
    #  A C C O U N T   T E S T   C A S E S
    ######################################################################

    def test_index(self):
        """It should get 200_OK from the Home Page"""
        response = self.client.get("/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_health(self):
        """It should be healthy"""
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["status"], "OK")

    def test_create_account(self):
        """It should Create a new Account"""
        account = AccountFactory()
        response = self.client.post(
            BASE_URL,
            json=account.serialize(),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # Make sure location header is set
        location = response.headers.get("Location", None)
        self.assertIsNotNone(location)

        # Check the data is correct
        new_account = response.get_json()
        self.assertEqual(new_account["name"], account.name)
        self.assertEqual(new_account["email"], account.email)
        self.assertEqual(new_account["address"], account.address)
        self.assertEqual(new_account["phone_number"], account.phone_number)
        self.assertEqual(new_account["date_joined"], str(account.date_joined))
        read_response = self.client.get(location)
        self.assertEqual(read_response.status_code, status.HTTP_200_OK)
        self.assertEqual(read_response.get_json(), new_account)

    def test_bad_request(self):
        """It should not Create an Account when sending the wrong data"""
        response = self.client.post(BASE_URL, json={"name": "not enough data"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unsupported_media_type(self):
        """It should not Create an Account when sending the wrong media type"""
        account = AccountFactory()
        response = self.client.post(
            BASE_URL,
            json=account.serialize(),
            content_type="test/html"
        )
        self.assertEqual(response.status_code, status.HTTP_415_UNSUPPORTED_MEDIA_TYPE)

    # ADD YOUR TEST CASES HERE ...

    def test_read_an_account(self):
        """It should Read an Account"""
        account = AccountFactory()
        create_response = self.client.post(
            BASE_URL, json=account.serialize()
        )
        self.assertEqual(
            create_response.status_code, status.HTTP_201_CREATED
        )
        created_account = create_response.get_json()

        response = self.client.get(
            f"{BASE_URL}/{created_account['id']}"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.get_json(), created_account)

    def test_account_not_found(self):
        """It should return 404 when an account does not exist"""
        response = self.client.get(f"{BASE_URL}/0")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_method_not_allowed(self):
        """It should reject unsupported HTTP methods"""
        response = self.client.delete(BASE_URL)

        self.assertEqual(
            response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED
        )
        self.assertEqual(
            response.get_json()["status"],
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_update_an_account(self):
        """It should Update an Account and save the changes"""
        account = AccountFactory(phone_number="555-1212")
        create_response = self.client.post(
            BASE_URL, json=account.serialize()
        )
        self.assertEqual(
            create_response.status_code, status.HTTP_201_CREATED
        )
        original_account = create_response.get_json()
        account_url = f"{BASE_URL}/{original_account['id']}"

        updated_account = original_account.copy()
        updated_account["phone_number"] = "555-1111"

        update_response = self.client.put(
            account_url, json=updated_account
        )
        self.assertEqual(update_response.status_code, status.HTTP_200_OK)
        self.assertEqual(update_response.get_json(), updated_account)

        db.session.remove()
        read_response = self.client.get(account_url)
        self.assertEqual(read_response.status_code, status.HTTP_200_OK)
        self.assertEqual(read_response.get_json(), updated_account)

    def test_update_account_not_found(self):
        """It should return 404 when updating a missing account"""
        account = AccountFactory()

        response = self.client.put(
            f"{BASE_URL}/0", json=account.serialize()
        )

        self.assertEqual(
            response.status_code, status.HTTP_404_NOT_FOUND
        )

    def test_update_account_bad_request(self):
        """It should leave an account unchanged after an invalid update"""
        account = AccountFactory(name="Original Customer")
        create_response = self.client.post(
            BASE_URL, json=account.serialize()
        )
        self.assertEqual(
            create_response.status_code, status.HTTP_201_CREATED
        )

        original_account = create_response.get_json()
        account_url = f"{BASE_URL}/{original_account['id']}"

        invalid_account = original_account.copy()
        invalid_account["name"] = "Changed Customer"
        del invalid_account["email"]

        update_response = self.client.put(
            account_url, json=invalid_account
        )
        self.assertEqual(
            update_response.status_code, status.HTTP_400_BAD_REQUEST
        )

        read_response = self.client.get(account_url)
        self.assertEqual(
            read_response.status_code, status.HTTP_200_OK
        )
        self.assertEqual(read_response.get_json(), original_account)

    def test_delete_an_account(self):
        """It should Delete an Account from the database"""
        account = AccountFactory()
        create_response = self.client.post(
            BASE_URL, json=account.serialize()
        )
        self.assertEqual(
            create_response.status_code, status.HTTP_201_CREATED
        )

        created_account = create_response.get_json()
        account_url = f"{BASE_URL}/{created_account['id']}"

        delete_response = self.client.delete(account_url)
        self.assertEqual(
            delete_response.status_code, status.HTTP_204_NO_CONTENT
        )
        self.assertEqual(delete_response.data, b"")

        db.session.remove()
        read_response = self.client.get(account_url)
        self.assertEqual(
            read_response.status_code, status.HTTP_404_NOT_FOUND
        )

    def test_delete_account_not_found(self):
        """It should return 204 when deleting a missing account"""
        response = self.client.delete(f"{BASE_URL}/0")

        self.assertEqual(
            response.status_code, status.HTTP_204_NO_CONTENT
        )
        self.assertEqual(response.data, b"")

    def test_list_all_accounts(self):
        """It should List all Accounts"""
        accounts = self._create_accounts(3)

        response = self.client.get(BASE_URL)
        self.assertEqual(
            response.status_code, status.HTTP_200_OK
        )

        data = response.get_json()
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 3)

        for account in accounts:
            self.assertIn(account.serialize(), data)

    def test_list_accounts_empty(self):
        """It should return an empty list when no accounts exist"""
        response = self.client.get(BASE_URL)

        self.assertEqual(
            response.status_code, status.HTTP_200_OK
        )
        self.assertEqual(response.get_json(), [])

    def test_security_headers(self):
        """It should return the required security headers"""
        response = self.client.get(
            "/", environ_overrides=HTTPS_ENVIRON
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.headers.get("X-Frame-Options"),
            "SAMEORIGIN",
        )
        self.assertEqual(
            response.headers.get("X-Content-Type-Options"),
            "nosniff",
        )
        self.assertEqual(
            response.headers.get("Content-Security-Policy"),
            "default-src 'self'; object-src 'none'",
        )
        self.assertEqual(
            response.headers.get("Referrer-Policy"),
            "strict-origin-when-cross-origin",
        )

    def test_cors_headers(self):
        """It should return the CORS header"""
        response = self.client.get(
            "/", environ_overrides=HTTPS_ENVIRON
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.headers.get("Access-Control-Allow-Origin"),
            "*",
        )
