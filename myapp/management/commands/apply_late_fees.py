# Applies/updates a single "Late Fee" line item per unpaid, sent invoice.
# The amount equals $5/day * days late, starting after a 4-day grace period from sent_at.
# Run nightly (e.g., midnight) via scheduler: `python manage.py apply_late_fees`

from django.core.management.base import BaseCommand
from django.utils import timezone
from decimal import Decimal
from myapp.models import Invoice, InvoiceLineItem

LATE_FEE_DESCRIPTION = "Late Fee"

class Command(BaseCommand):
    help = "Apply or update late fees on unpaid, sent invoices."

    def handle(self, *args, **options):
        today = timezone.localdate()
        updated = 0

        # Only invoices that are sent and unpaid can accrue late fees.
        qs = Invoice.objects.filter(is_sent=True, is_paid=False)

        for inv in qs:
            # How much should be owed as of 'today'?
            should_owe = inv.current_late_fee_amount(today=today)

            # Find existing late fee line item (single item per invoice).
            fee_item = inv.line_items.filter(description=LATE_FEE_DESCRIPTION).first()

            if should_owe == Decimal("0.00"):
                # If not late (or grace window), remove any prior fee line to avoid confusion.
                if fee_item:
                    fee_item.delete()
                    updated += 1
                # Recompute total without fee and continue
                inv.total_amount = sum(i.amount for i in inv.line_items.all())
                inv.save(update_fields=["total_amount"])
                continue

            if not fee_item:
                # Create a new late fee line item
                fee_item = InvoiceLineItem.objects.create(
                    invoice=inv,
                    description=LATE_FEE_DESCRIPTION,
                    service_date=today,  # using today's date for clarity in the table
                    amount=should_owe,
                )
                # Optional: mark the guard flag once fee exists
                if not inv.late_fee_applied:
                    inv.late_fee_applied = True
                updated += 1
            else:
                # Update existing line to reflect the current total days late
                if fee_item.amount != should_owe or fee_item.service_date != today:
                    fee_item.amount = should_owe
                    fee_item.service_date = today  # keeps the fee line at the bottom when sorted by date
                    fee_item.save()
                    updated += 1

            # Recompute invoice total with the (new/updated) fee
            inv.total_amount = sum(i.amount for i in inv.line_items.all())
            inv.save(update_fields=["late_fee_applied", "total_amount"])

        self.stdout.write(self.style.SUCCESS(f"Late fee job complete. Invoices updated: {updated}"))
