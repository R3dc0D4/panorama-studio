import unittest
from google_viewer import google_coordinates, provider_for_url


class GoogleLinkTests(unittest.TestCase):
    def test_google_streetview(self):
        self.assertEqual(provider_for_url("https://www.google.com/maps/@36.9,27.2,3a,75y"), "google")

    def test_short_link(self):
        self.assertEqual(provider_for_url("https://maps.app.goo.gl/AbCdEF"), "google")

    def test_yandex(self):
        self.assertEqual(provider_for_url("https://yandex.com.tr/maps/?ll=27.2,36.9"), "yandex")

    def test_no_host_spoof(self):
        self.assertIsNone(provider_for_url("https://google.com.evil.example/maps/"))

    def test_coordinates(self):
        self.assertEqual(google_coordinates("https://www.google.com/maps/@36.983768,27.256962,3a,75y"), (36.983768, 27.256962))

    def test_short_requires_full_link(self):
        with self.assertRaises(ValueError):
            google_coordinates("https://maps.app.goo.gl/Example")


if __name__ == "__main__":
    unittest.main()
