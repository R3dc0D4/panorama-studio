import unittest
from PIL import Image
from panorama_projection import is_panorama_size, perspective


class ProjectionTests(unittest.TestCase):
    def test_dimensions_and_constant_image(self):
        source = Image.new("RGB", (800, 400), (27, 114, 201))
        result = perspective(source, 320, 180, yaw=170, pitch=-35, fov=65)
        self.assertEqual(result.size, (320, 180))
        self.assertEqual(result.getpixel((160, 90)), (27, 114, 201))

    def test_invalid_size(self):
        with self.assertRaises(ValueError):
            perspective(Image.new("RGB", (20, 10)), 0, 100)

    def test_yandex_wide_strip_recognized(self):
        self.assertTrue(is_panorama_size((9000, 3000)))
        self.assertTrue(is_panorama_size((8000, 4000)))
        self.assertFalse(is_panorama_size((1920, 1080)))

    def test_vertical_mapping_uses_partial_panorama_coverage(self):
        # In a 3:1 Yandex strip the vertical extent is about 120 degrees.
        # Looking 30° up lands a quarter of the way down the source.
        source = Image.new("RGB", (900, 300), (0, 0, 0))
        for y in range(300):
            for x in range(900):
                source.putpixel((x, y), (y, 0, 0))
        result = perspective(source, 101, 101, pitch=30, fov=60)
        self.assertAlmostEqual(result.getpixel((50, 50))[0], 75, delta=2)

    def test_horizon_offset_for_partial_yandex_image(self):
        # A Yandex strip may place the true horizon at 73% image height.
        source = Image.new("RGB", (900, 300))
        for y in range(300):
            for x in range(900):
                source.putpixel((x, y), (y, 0, 0))
        result = perspective(source, 101, 101, pitch=0, fov=70, horizon=.73)
        self.assertAlmostEqual(result.getpixel((50, 50))[0], 218, delta=2)


if __name__ == "__main__":
    unittest.main()
