from django.contrib.staticfiles import finders
from django.test import SimpleTestCase


class PublicFrontendTests(SimpleTestCase):
    def test_home_is_frontend_not_api_redirect(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "booking/site.html")
        self.assertContains(response, "Креативные окрашивания")
        self.assertContains(response, 'data-page="booking"')
        self.assertContains(response, 'name="reference_images"')
        self.assertContains(response, "Фото увидит только мастер")
        self.assertContains(response, "Можно прикрепить фото-референсы ниже")
        self.assertContains(response, "/static/booking/site.js")

    def test_frontend_assets_exist(self):
        for name in (
            "favicon.svg",
            "admin.css",
            "site.js",
            "site.css",
            "images/atelier.jpg",
            "images/texture.jpg",
            "images/form.jpg",
        ):
            with self.subTest(name=name):
                self.assertIsNotNone(finders.find("booking/" + name))
