import unittest
from io import BytesIO
from tempfile import TemporaryDirectory
from datetime import datetime, timedelta, timezone
from werkzeug.security import generate_password_hash
from PIL import Image

from sqlalchemy import func, select
from backend import create_app
from backend.extensions import db
from backend.models import Car, Customer, Enquiry, PickupRecord, Rental, StaffProfile, User
from backend.api.errors import APIError
from backend.services.storage import validate_image
from backend.services.operations import record_pickup, record_return, update_enquiry


class TestConfig:
    TESTING = True
    SECRET_KEY = "unit-test-secret-key-with-more-than-32-bytes"
    JWT_SECRET_KEY = "unit-test-jwt-secret-key-with-more-than-32-bytes"
    JWT_COOKIE_SECURE = False
    JWT_COOKIE_CSRF_PROTECT = True
    JWT_TOKEN_LOCATION = ["cookies"]
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    FRONTEND_ORIGINS = ["http://localhost:5174"]
    RATELIMIT_ENABLED = False
    RATELIMIT_STORAGE_URI = "memory://"
    STORAGE_BACKEND = "local"


class ApiSmokeTests(unittest.TestCase):
    def setUp(self):
        self.media_dir = TemporaryDirectory()
        TestConfig.LOCAL_MEDIA_DIR = self.media_dir.name
        self.app = create_app(TestConfig)
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()
        self.media_dir.cleanup()

    def _create_staff(self, email, role):
        user = User(email=email, password_hash=generate_password_hash("test-password-123"))
        db.session.add(user)
        db.session.flush()
        db.session.add(StaffProfile(user_id=user.id, full_name=role.replace("_", " ").title(), role=role))
        db.session.commit()
        return user

    def _login(self, email):
        response = self.client.post("/api/auth/login", json={"email": email, "password": "test-password-123"})
        self.assertEqual(response.status_code, 200)
        return response

    def test_public_catalogue_reads_database_and_hides_registration(self):
        db.session.add(Car(slug="test-sedan", name="Test Sedan", brand="Test", model="Sedan", registration_number="MP00XX0000", rental_price_per_day="1250.00", status="available"))
        db.session.commit()
        response = self.client.get("/api/cars")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["meta"]["total"], 1)
        self.assertEqual(response.json["data"][0]["name"], "Test Sedan")
        self.assertNotIn("registration_number", response.json["data"][0])

    def test_enquiry_deduplicates_customer_and_status_lookup_is_private(self):
        db.session.add(Car(slug="test-suv", name="Test SUV", brand="Test", model="SUV", status="available"))
        db.session.commit()
        pickup = datetime.now(timezone.utc) + timedelta(days=10)
        return_at = pickup + timedelta(days=2)
        payload = {"full_name": "A Customer", "phone": "9876543210", "email": None, "car_slug": "test-suv", "pickup_at": pickup.isoformat(), "return_at": return_at.isoformat(), "pickup_location": "Jabalpur", "return_location": "Jabalpur", "pickup_method": "customer", "return_method": "customer"}
        first = self.client.post("/api/enquiries", json=payload)
        self.assertEqual(first.status_code, 201)
        reference = first.json["data"]["reference"]
        payload["full_name"] = "A Different Submitted Name"
        second = self.client.post("/api/enquiries", json=payload)
        self.assertEqual(second.status_code, 201)
        self.assertNotEqual(reference, second.json["data"]["reference"])
        self.assertEqual(db.session.scalar(select(func.count()).select_from(Customer)), 1)
        self.assertEqual(db.session.scalar(select(func.count()).select_from(Enquiry)), 2)
        status = self.client.post("/api/enquiries/status", json={"reference": reference})
        self.assertEqual(status.status_code, 200)
        self.assertEqual(status.headers["Cache-Control"], "no-store")
        self.assertEqual(set(status.json["data"]), {"reference", "status", "car_name", "pickup_at", "return_at"})
        self.assertEqual(self.client.post("/api/enquiries/status", json={"reference": "invalid-reference"}).status_code, 404)

    def test_admin_reports_and_operations_require_staff_authentication(self):
        for path in ("/api/admin/staff", "/api/reports/summary", "/api/operations/queue"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 401)

    def test_staff_login_logout_and_role_permissions(self):
        owner = self._create_staff("owner@example.com", "owner")
        second_owner = self._create_staff("second-owner@example.com", "owner")
        self._create_staff("admin@example.com", "admin_staff")
        login = self._login("admin@example.com")
        self.assertTrue(login.json["data"]["csrf_token"])
        self.assertEqual(self.client.get("/api/admin/staff").status_code, 200)
        response = self.client.patch(f"/api/admin/staff/{owner.id}", json={"is_active": False}, headers={"X-CSRF-TOKEN": login.json["data"]["csrf_token"]})
        self.assertEqual(response.status_code, 403)
        csrf = login.json["data"]["csrf_token"]
        logged_out = self.client.post("/api/auth/logout", headers={"X-CSRF-TOKEN": csrf})
        self.assertEqual(logged_out.status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)
        owner_login = self._login("owner@example.com")
        disable_other_owner = self.client.patch(f"/api/admin/staff/{second_owner.id}", json={"is_active": False}, headers={"X-CSRF-TOKEN": owner_login.json["data"]["csrf_token"]})
        self.assertEqual(disable_other_owner.status_code, 200)
        self.assertEqual(self.client.post("/api/auth/login", json={"email": "second-owner@example.com", "password": "test-password-123"}).status_code, 401)

    def test_owner_can_export_csv_without_customer_phone(self):
        self._create_staff("owner@example.com", "owner")
        self._login("owner@example.com")
        response = self.client.get("/api/reports/rentals.csv")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response.content_type)
        self.assertIn(b"Rental reference", response.data)
        self.assertNotIn(b"Customer phone", response.data)

    def test_filtered_rental_report_and_csv_include_staff_names(self):
        staff, customer, car, rental, pickup, _return_at = self._rental_fixture()
        rental_id, staff_id, customer_id, car_slug = rental.id, staff.id, customer.id, car.slug
        db.session.commit()
        record_pickup(rental_id, {"actual_pickup_at": pickup.isoformat(), "pickup_location": "Jabalpur", "pickup_method": "customer"}, staff_id)
        self._create_staff("report-owner@example.com", "owner")
        self._login("report-owner@example.com")
        filters = {"date_from": "2030-01-01", "date_to": "2030-12-31", "status": "active", "car_slug": car_slug, "customer_id": str(customer_id), "staff_id": str(staff_id)}
        report = self.client.get("/api/reports/summary", query_string=filters)
        self.assertEqual(report.status_code, 200)
        self.assertEqual(report.json["data"]["total_rentals"], 1)
        self.assertEqual(report.json["data"]["rental_rows"][0]["pickup_staff"], "Test Owner")
        export = self.client.get("/api/reports/rentals.csv", query_string=filters)
        self.assertEqual(export.status_code, 200)
        self.assertIn(b"Test Owner", export.data)
        self.assertIn(b"NCJR-TEST000001", export.data)

    def test_staff_login_supports_cross_origin_csrf_and_requires_token_for_writes(self):
        owner = self._create_staff("owner@example.com", "owner")
        login = self.client.post("/api/auth/login", json={"email": "owner@example.com", "password": "test-password-123"}, headers={"Origin": "http://localhost:5174"})
        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.headers.get("Access-Control-Allow-Origin"), "http://localhost:5174")
        self.assertEqual(login.headers.get("Access-Control-Allow-Credentials"), "true")
        csrf = login.json["data"]["csrf_token"]
        self.assertEqual(self.client.patch(f"/api/admin/staff/{owner.id}", json={"role": "admin_staff"}).status_code, 401)
        self.assertEqual(self.client.patch(f"/api/admin/staff/{owner.id}", json={"role": "admin_staff"}, headers={"X-CSRF-TOKEN": csrf}).status_code, 409)

    def test_vehicle_and_private_rental_photo_uploads(self):
        staff, _customer, car, rental, pickup, _return_at = self._rental_fixture()
        rental_id, staff_id, car_id = rental.id, staff.id, car.id
        db.session.commit()
        record_pickup(rental_id, {"actual_pickup_at": pickup.isoformat(), "pickup_location": "Jabalpur", "pickup_method": "customer"}, staff_id)
        db.session.commit()
        self._create_staff("media-owner@example.com", "owner")
        login = self._login("media-owner@example.com")
        csrf = login.json["data"]["csrf_token"]
        png_buffer = BytesIO()
        Image.new("RGB", (1, 1), color=(18, 90, 120)).save(png_buffer, format="PNG")
        png = png_buffer.getvalue()
        vehicle_response = self.client.post(f"/api/admin/cars/{car_id}/images", data={"file": (BytesIO(png), "vehicle.png")}, headers={"X-CSRF-TOKEN": csrf})
        self.assertEqual(vehicle_response.status_code, 201)
        image_url = vehicle_response.json["data"]["image_url"]
        media_path = "/" + image_url.split("/", 3)[3]
        public_media = self.client.get(media_path)
        self.assertEqual(public_media.status_code, 200)
        with Image.open(BytesIO(public_media.data)) as processed_image:
            self.assertEqual(processed_image.format, "PNG")
            processed_image.verify()
        private_response = self.client.post(f"/api/operations/rentals/{rental_id}/photos", data={"record_type": "pickup", "file": (BytesIO(png), "condition.png")}, headers={"X-CSRF-TOKEN": csrf})
        self.assertEqual(private_response.status_code, 201)
        object_key = private_response.json["data"]["object_key"]
        record = db.session.scalar(select(PickupRecord).where(PickupRecord.rental_id == rental_id))
        self.assertIn(object_key, record.photos)
        self.assertEqual(self.app.test_client().get(f"/api/operations/media/{object_key}").status_code, 401)
        private_media = self.client.get(f"/api/operations/media/{object_key}")
        self.assertEqual(private_media.status_code, 200)
        self.assertEqual(private_media.data, public_media.data)
        self.assertEqual(private_media.headers["Cache-Control"], "private, no-store")

    def test_image_upload_rejects_mismatched_file_content(self):
        for payload in (b"not an image", b"\x89PNG\r\n\x1a\nbroken"):
            with self.subTest(payload=payload[:8]), self.assertRaises(APIError) as raised:
                validate_image(payload, "image/png")
            self.assertEqual(getattr(raised.exception, "code", None), "invalid_upload")

    def _rental_fixture(self):
        staff = User(email="owner@example.test", password_hash="test-only")
        db.session.add(staff)
        db.session.flush()
        db.session.add(StaffProfile(user_id=staff.id, full_name="Test Owner", role="owner"))
        customer = Customer(full_name="Test Customer", normalized_phone="+919876543210")
        car = Car(slug="test-rental-car", name="Test Rental Car", brand="Test", model="Rental Car", status="available", rental_price_per_day="1200.00")
        db.session.add_all([customer, car])
        db.session.flush()
        pickup = datetime(2030, 1, 10, 10, tzinfo=timezone.utc)
        return_at = datetime(2030, 1, 12, 10, tzinfo=timezone.utc)
        rental = Rental(rental_reference="NCJR-TEST000001", customer_id=customer.id, car_id=car.id, created_by_id=staff.id,
            customer_name_snapshot=customer.full_name, customer_phone_snapshot=customer.normalized_phone,
            vehicle_name_snapshot=car.name, vehicle_brand_snapshot=car.brand, vehicle_model_snapshot=car.model,
            status="confirmed", scheduled_pickup_at=pickup, scheduled_return_at=return_at,
            pickup_location="Jabalpur", return_location="Jabalpur", pickup_method="customer", return_method="customer",
            rental_price_per_day=car.rental_price_per_day)
        db.session.add(rental)
        db.session.commit()
        return staff, customer, car, rental, pickup, return_at

    def test_overlapping_enquiry_cannot_be_confirmed(self):
        staff, customer, car, _rental, pickup, return_at = self._rental_fixture()
        overlap = Enquiry(reference_hash="b" * 64, customer_id=customer.id, car_id=car.id, status="approved",
            pickup_at=pickup + timedelta(days=1), return_at=return_at + timedelta(days=2),
            pickup_location="Jabalpur", return_location="Jabalpur", pickup_method="customer", return_method="customer")
        db.session.add(overlap)
        db.session.commit()
        overlap_id, staff_id = overlap.id, staff.id
        db.session.commit()
        with self.assertRaises(APIError) as raised:
            update_enquiry(overlap_id, {"status": "confirmed"}, staff_id)
        self.assertEqual(raised.exception.code, "vehicle_date_conflict")
        self.assertEqual(db.session.scalar(select(func.count()).select_from(Rental)), 1)

    def test_pickup_and_return_update_rental_and_vehicle_status(self):
        staff, _customer, car, rental, pickup, return_at = self._rental_fixture()
        rental_id, staff_id, car_id = rental.id, staff.id, car.id
        db.session.commit()
        handover = record_pickup(rental_id, {"actual_pickup_at": pickup.isoformat(), "pickup_location": "Jabalpur", "pickup_method": "customer", "odometer_reading": 22000}, staff_id)
        self.assertEqual(handover["data"]["status"], "active")
        self.assertEqual(db.session.get(Car, car_id).status, "rented")
        db.session.commit()
        returned = record_return(rental_id, {"actual_return_at": return_at.isoformat(), "return_location": "Jabalpur", "return_method": "customer", "odometer_reading": 22100}, staff_id)
        self.assertEqual(returned["data"]["status"], "completed")
        self.assertEqual(db.session.get(Car, car_id).status, "available")


if __name__ == "__main__":
    unittest.main()
