from django.core.management.base import BaseCommand
from authentication.models import Budget
from datetime import datetime

class Command(BaseCommand):
    help = 'Backfill serial numbers for existing budgets'

    def handle(self, *args, **kwargs):
        year = datetime.now().year
        existing_budgets = Budget.objects.order_by('created_at')
        counter = 1

        for budget in existing_budgets:
            if budget.serial_number.startswith("TEMP"):
                budget.serial_number = f"BUDG-{year}-{str(counter).zfill(4)}"
                budget.save()
                counter += 1
                self.stdout.write(self.style.SUCCESS(f'Updated {budget.name} with serial {budget.serial_number}'))

        self.stdout.write(self.style.SUCCESS('All serial numbers have been backfilled successfully.'))
