import unittest
from PIL import Image
from panorama_projection import perspective


class ProjectionTests(unittest.TestCase):
    def test_dimensions_and_constant_image(self):
        source = Image.new("RGB", (800, 400), (27, 114, 201))
        result = perspective(source, 320, 180, yaw=170, pitch=-35, fov=65)
        self.assertEqual(result.size, (320, 180))
        self.assertEqual(result.getpixel((160, 90)), (27, 114, 201))

    def test_invalid_size(self):
        with self.assertRaises(ValueError):
            perspective(Image.new("RGB", (20, 10)), 0, 100)


if __name__ == "__main__":
    unittest.main()
