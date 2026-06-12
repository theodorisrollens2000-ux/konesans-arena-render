#!/usr/bin/env python3
"""Seed match credit packs."""
import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kb.settings')
django.setup()
from quiz.models import MatchCreditPack

packs = [
    {'name': 'Ti Pak', 'matches_count': 5, 'price': 50},
    {'name': 'Mwayen Pak', 'matches_count': 15, 'price': 100},
    {'name': 'Gwo Pak', 'matches_count': 45, 'price': 150},
]
for p in packs:
    obj, created = MatchCreditPack.objects.get_or_create(name=p['name'], defaults=p)
    print(f"  {'✓ Kreye' if created else '- Egziste'}: {obj}")
print("✅ Done")
