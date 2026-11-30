"""Requeue all reviews after a controlled model release."""

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.analysis.models import AnalysisResult
from apps.analysis.services import enqueue_review
from apps.reviews.models import Review


class Command(BaseCommand):
    help = "Requeue every review for the active MODEL_VERSION."

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true", dest="all_reviews")

    def handle(self, *args, **options):
        if not options["all_reviews"]:
            raise CommandError("Pass --all to reanalyze every review.")

        queued = 0
        review_ids = Review.objects.order_by("pk").values_list("pk", flat=True)
        for review_id in review_ids.iterator(chunk_size=200):
            with transaction.atomic():
                review = Review.objects.select_for_update().filter(pk=review_id).first()
                if review is None:
                    continue
                AnalysisResult.objects.filter(review_id=review.pk).delete()
                enqueue_review(review)
                queued += 1

        self.stdout.write(self.style.SUCCESS(f"Queued {queued} reviews."))
