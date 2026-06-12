#!/usr/bin/env python3
"""Seed script to create addon options for contest plans."""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kb.settings')
django.setup()

from quiz.models import ContestAddon

addons = [
    {'code': 'extra_participants', 'name': '50 patisipan anplis', 'description': 'Ajoute 50 plas anplis nan konkou a', 'price': 50, 'icon': '👥'},
    {'code': 'extra_questions', 'name': '10 kesyon anplis', 'description': 'Ajoute 10 kesyon anplis nan konkou a', 'price': 25, 'icon': '📝'},
    {'code': 'logo_personnalise', 'name': 'Logo / Banner personnalisé', 'description': 'Mete logo ou ak banner nan konkou a', 'price': 50, 'icon': '🖼️'},
    {'code': 'certificat', 'name': 'Sètifika pou ganyan', 'description': 'Sètifika ofisyèl pou 3 premye ganyan yo', 'price': 100, 'icon': '🎓'},
    {'code': 'featured', 'name': 'Montre sou paj prensipal', 'description': 'Konkou a parèt an vedèt sou paj prensipal app la', 'price': 200, 'icon': '⭐'},
    {'code': 'affiche_promo', 'name': 'Affiche promo', 'description': 'Nou fè yon bèl affiche pou konkou a', 'price': 300, 'icon': '🎨'},
    {'code': 'assistance_questions', 'name': 'Asistans mete kesyon', 'description': 'Nou ede w ekri kesyon yo', 'price': 300, 'icon': '🤝'},
    {'code': 'sponsor_page', 'name': 'Page Sponsor', 'description': 'Page espesyal pou montré sponsor konkou a', 'price': 50, 'icon': '📄'},
    {'code': 'export_list', 'name': 'Exporte lis patisipan', 'description': 'Telechaje lis tout patisipan yo ak nòt yo', 'price': 25, 'icon': '📥'},
]

for a in addons:
    obj, created = ContestAddon.objects.get_or_create(
        code=a['code'],
        defaults={
            'name': a['name'],
            'description': a['description'],
            'price': a['price'],
            'icon': a['icon'],
            'is_active': True,
        }
    )
    if created:
        print(f"  ✓ Kreye: {obj}")
    else:
        print(f"  - Egziste deja: {obj}")

print("\n✅ Tout addon yo kreye!")
