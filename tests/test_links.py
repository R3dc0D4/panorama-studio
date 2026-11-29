import unittest
from yandex_panorama_gui import identify


class YandexLinksTests(unittest.TestCase):
    def test_panorama_point(self):
        kind, data = identify("https://yandex.com.tr/maps/?panorama%5Bpoint%5D=27.256962%2C36.983768")
        self.assertEqual(kind, "coords")
        self.assertEqual(data, (36.983768, 27.256962))

    def test_coordinates(self):
        self.assertEqual(identify("27.25,36.98"), ("coords", (36.98, 27.25)))

    def test_reject_unknown_host(self):
        with self.assertRaises(ValueError):
            identify("https://not-yandex.example/maps/?ll=1,2")


if __name__ == "__main__":
    unittest.main()
