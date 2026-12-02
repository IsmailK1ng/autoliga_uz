"""Review form honeypot: a filled "website" field gets the normal success answer but saves nothing.

Lives outside main/tests/ because main/tests/__init__.py does not import (broken encoding)."""
from django.core.cache import cache
from django.test import TestCase, override_settings

from main.models import Review

URL = '/api/uz/reviews/'
REVIEW = {'name': 'Test User', 'rating': 5, 'text': 'Great car', 'recaptcha_token': 'no-recaptcha'}


@override_settings(RECAPTCHA_SECRET_KEY='')  # no call to Google in tests
class ReviewHoneypotTests(TestCase):
    def setUp(self):
        cache.clear()  # the review throttle (1/hour per IP) and the rate limit live in the cache
        self.addCleanup(cache.clear)

    def post(self, **extra):
        return self.client.post(URL, {**REVIEW, **extra}, REMOTE_ADDR='203.0.113.7')

    def test_filled_honeypot_answers_success_saves_nothing_and_logs_once(self):
        normal = self.post(website='')
        cache.clear()
        Review.objects.all().delete()

        with self.assertLogs('django', level='WARNING') as logs:
            bot = self.post(website='http://spam.example')

        self.assertEqual(bot.status_code, 201)
        self.assertEqual(bot.json(), normal.json())  # same answer as a real submission
        self.assertFalse(Review.objects.exists())
        warnings = [r for r in logs.records if r.levelname == 'WARNING']
        self.assertEqual(len(warnings), 1)
        message = warnings[0].getMessage()
        for personal in ('Test User', 'Great car', '203.0.113.7', 'spam.example'):
            self.assertNotIn(personal, message)

    def test_empty_honeypot_creates_a_pending_review(self):
        response = self.post(website='')
        self.assertEqual(response.status_code, 201)
        review = Review.objects.get()
        self.assertEqual((review.name, review.status), ('Test User', 'pending'))

    def test_request_without_the_field_still_works(self):
        # pages cached before the deploy do not send "website"
        self.assertEqual(self.post().status_code, 201)
        self.assertEqual(Review.objects.count(), 1)

    def test_whitespace_only_counts_as_empty(self):
        self.assertEqual(self.post(website='   ').status_code, 201)
        self.assertEqual(Review.objects.count(), 1)
