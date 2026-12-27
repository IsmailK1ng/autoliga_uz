"""Admin login limits: opening the page is never limited, guessing passwords is.

Run: manage.py test main.test_admin_login_limit"""
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase

URL = '/admin/login/?next=/admin/'


class AdminLoginLimitTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        get_user_model().objects.create_superuser('boss', 'boss@example.com', 'right-pass-123')

    def login(self, password):
        return self.client.post(URL, {'username': 'boss', 'password': password}).status_code

    def test_opening_the_page_is_not_limited(self):
        self.assertEqual({self.client.get(URL).status_code for _ in range(60)}, {200})
        self.assertEqual(self.login('right-pass-123'), 302)

    def test_many_correct_logins_from_one_office(self):
        self.assertEqual({self.login('right-pass-123') for _ in range(15)}, {302})

    def test_wrong_passwords_still_lock(self):
        self.assertEqual([self.login('wrong') for _ in range(5)], [200] * 5)
        self.assertEqual(self.login('right-pass-123'), 403)

    def test_flood_of_posts_is_limited(self):
        codes = [self.login('right-pass-123') for _ in range(31)]
        self.assertEqual(codes[-1], 429)

    def test_public_api_limit_unchanged(self):
        codes = [self.client.get('/api/no-such/').status_code for _ in range(101)]
        self.assertNotIn(429, codes[:100])
        self.assertEqual(codes[100], 429)
