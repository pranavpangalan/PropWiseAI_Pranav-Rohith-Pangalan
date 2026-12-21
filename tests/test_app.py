import unittest

import app


class PropWiseApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()
        self.property_payload = {
            "locality": "Guduvanchery",
            "property_type": "Independent House",
            "land_area_sqft": 1200,
            "building_area_sqft": 1800,
            "bedrooms": 3,
            "age_years": 5,
            "road_width_ft": 30,
            "distance_station_km": 2,
            "distance_hospital_km": 1.5,
            "distance_school_km": 1,
            "demand_index": 6,
        }

    def test_health_endpoint(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "ok")

    def test_prediction_returns_transparent_demo_payload(self):
        response = self.client.post("/predict", json=self.property_payload)
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertGreater(body["predicted_value"], 0)
        self.assertLessEqual(body["low"], body["predicted_value"])
        self.assertGreaterEqual(body["high"], body["predicted_value"])
        self.assertIn("SYNTHETIC DEMO DATA", body["data_notice"])
        self.assertTrue(body["explanations"])

    def test_invalid_property_input_is_rejected(self):
        payload = {**self.property_payload, "age_years": -1}
        response = self.client.post("/predict", json=payload)
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())

    def test_ltv_screen(self):
        response = self.client.post("/lender-check", json={
            "property_value": 8_000_000,
            "loan_amount": 4_000_000,
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["ltv"], 50.0)


if __name__ == "__main__":
    unittest.main()
