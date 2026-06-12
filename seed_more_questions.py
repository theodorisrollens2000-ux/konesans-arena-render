#!/usr/bin/env python3
"""Add a richer question bank for demos and local testing."""
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kb.settings')

import django

django.setup()

from quiz.models import Category, Question


def category(slug, name, icon, description):
    obj, _ = Category.objects.get_or_create(
        slug=slug,
        defaults={'name': name, 'icon': icon, 'description': description},
    )
    return obj


def points_for(difficulty):
    return {
        'fasil': 20,
        'mwayen': 30,
        'difisil': 50,
        'elite': 100,
    }.get(difficulty, 30)


categories = {
    'syans': category('syans', 'Syans', '🔬', 'Biyoloji, fizik, chimi ak metòd syantifik'),
    'matematik': category('matematik', 'Matematik', '➗', 'Kalkil, jeyometri ak pwoblèm rapid'),
    'lang-kreyol': category('lang-kreyol', 'Lang Kreyòl', '🗣️', 'Gramè, vokabilè ak ekspresyon kreyòl'),
    'ekonomi': category('ekonomi', 'Ekonomi & Biznis', '💼', 'Lajan, biznis, mache ak finans debaz'),
    'sekerite-dijital': category('sekerite-dijital', 'Sekirite Dijital', '🛡️', 'Entènèt, kont, modpas ak anti-fwod'),
    'ayiti': category('ayiti', 'Ayiti', '🇭🇹', 'Istwa, jewografi ak kilti Ayiti'),
    'bible': category('bible', 'Bib', '📖', 'Kesyon biblik ak kilti relijye'),
    'geographie': category('geographie', 'Jewografi', '🌍', 'Peyi, kapital, kontinan ak lanmè'),
    'technologie': category('technologie', 'Teknoloji', '💻', 'Web, lojisyèl, done ak zouti dijital'),
    'logique': category('logique', 'Lojik', '🧠', 'Rezònman, seri ak ti pyèj entèlijans'),
}

questions = [
    # SYANS
    ('syans', 'Ki fòmil chimik dlo?', 'H2O', 'CO2', 'O2', 'NaCl', 'a', 'fasil', 'Dlo fèt ak 2 atòm idwojèn ak 1 atòm oksijèn.'),
    ('syans', 'Ki ògàn ki ponpe san nan kò moun?', 'Poumon', 'Kè', 'Fwa', 'Ren', 'b', 'fasil', 'Kè a ponpe san nan tout kò a.'),
    ('syans', 'Ki planèt yo rele planèt wouj la?', 'Venis', 'Mas', 'Jipitè', 'Satin', 'b', 'fasil', 'Mas parèt wouj akoz oksid fè sou sifas li.'),
    ('syans', 'Ki gaz plant yo pran pandan fotosentèz?', 'Oksijèn', 'Azòt', 'Gaz kabonik', 'Elyòm', 'c', 'mwayen', 'Plant yo pran CO2 epi lage oksijèn.'),
    ('syans', 'Ki pati selil la kontwole aktivite selil la?', 'Nwayo', 'Manbràn', 'Mitokondri', 'Sitoplasm', 'a', 'mwayen', 'Nwayo a gen ADN epi li kontwole anpil aktivite selil la.'),
    ('syans', 'Ki inite yo itilize pou mezire fòs?', 'Watt', 'Newton', 'Joule', 'Volt', 'b', 'mwayen', 'Newton se inite fòs nan sistèm entènasyonal la.'),
    ('syans', 'Ki vitès limyè a apeprè nan vid?', '300 000 km/s', '30 000 km/s', '3 000 km/s', '300 km/s', 'a', 'difisil', 'Vitès limyè a apeprè 300 000 km pa segonn.'),
    ('syans', 'Ki pH yon solisyon net genyen?', '0', '7', '10', '14', 'b', 'mwayen', 'Yon solisyon net gen pH 7.'),
    ('syans', 'Ki vitamin kò a fabrike lè solèy touche po a?', 'Vitamin A', 'Vitamin C', 'Vitamin D', 'Vitamin K', 'c', 'mwayen', 'Solèy ede kò a pwodui vitamin D.'),
    ('syans', 'Ki fòs ki kenbe planèt yo an òbit bò kote solèy la?', 'Mayetis', 'Gravite', 'Friksyon', 'Presyon', 'b', 'fasil', 'Gravite kenbe planèt yo nan òbit.'),
    ('syans', 'Ki pati nan san an ede konbat enfeksyon?', 'Globil wouj', 'Globil blan', 'Plakèt', 'Plasma sèlman', 'b', 'mwayen', 'Globil blan yo ede defann kò a kont mikwòb.'),
    ('syans', 'Ki aparèy yo itilize pou wè bagay ki twò piti pou je?', 'Teleskòp', 'Mikwoskòp', 'Baromèt', 'Konpa', 'b', 'fasil', 'Mikwoskòp agrandi bagay piti anpil.'),

    # MATEMATIK
    ('matematik', 'Konbyen 12 × 12 bay?', '124', '144', '132', '122', 'b', 'fasil', '12 × 12 = 144.'),
    ('matematik', 'Ki sèl nonb pè ki premye?', '0', '1', '2', '4', 'c', 'fasil', '2 se sèl nonb ki pè epi ki premye.'),
    ('matematik', 'Konbyen degre ki nan yon triyang?', '90', '180', '270', '360', 'b', 'fasil', 'Sòm ang yon triyang se 180 degre.'),
    ('matematik', 'Ki 10% de 250?', '15', '20', '25', '30', 'c', 'fasil', '10% de 250 se 25.'),
    ('matematik', 'Si x + 7 = 20, konbyen x ye?', '11', '12', '13', '14', 'c', 'fasil', '20 - 7 = 13.'),
    ('matematik', 'Ki fòmil sifas yon rektang?', 'Longè + lajè', 'Longè × lajè', '2 × longè', 'Lajè ÷ longè', 'b', 'fasil', 'Sifas rektang = longè × lajè.'),
    ('matematik', 'Konbyen 3/4 ekri an desimal?', '0.25', '0.5', '0.75', '1.25', 'c', 'mwayen', '3 divize pa 4 bay 0.75.'),
    ('matematik', 'Ki rasin kare 81?', '7', '8', '9', '10', 'c', 'fasil', '9 × 9 = 81.'),
    ('matematik', 'Si yon atik koute 500 G epi li bese 20%, nouvo pri a se?', '300 G', '350 G', '400 G', '450 G', 'c', 'mwayen', '20% de 500 se 100; 500 - 100 = 400.'),
    ('matematik', 'Ki pwochen nonb nan seri 2, 4, 8, 16?', '18', '24', '32', '64', 'c', 'mwayen', 'Chak nonb double; apre 16 se 32.'),
    ('matematik', 'Konbyen minit ki genyen nan 2.5 èdtan?', '120', '130', '150', '180', 'c', 'mwayen', '2.5 × 60 = 150 minit.'),
    ('matematik', 'Ki valè pi souvan itilize pou π?', '2.14', '3.14', '4.13', '1.34', 'b', 'fasil', 'Pi souvan awondi a 3.14.'),

    # LANG KREYOL
    ('lang-kreyol', 'Ki fraz ki pi klè?', 'Mwen pral lekòl.', 'Mwen lekòl pral.', 'Pral mwen lekòl.', 'Lekòl mwen pral mwen.', 'a', 'fasil', 'Lòd natirèl la se sijè + vèb + konpleman.'),
    ('lang-kreyol', 'Ki mo ki vle di menm ak "vit"?', 'Rapid', 'Lou', 'Fwad', 'Lwen', 'a', 'fasil', 'Rapid se sinonim vit.'),
    ('lang-kreyol', 'Ki kontrè mo "fò"?', 'Solid', 'Djanm', 'Fèb', 'Rapid', 'c', 'fasil', 'Fèb se kontrè fò.'),
    ('lang-kreyol', 'Nan fraz "Li ap li liv la", ki aksyon an?', 'Li', 'Liv', 'La', 'Ap', 'a', 'mwayen', 'Aksyon an se li.'),
    ('lang-kreyol', 'Ki fòm ki pi bon pou poze kesyon?', 'Ou vini?', 'Ou vini.', 'Ou vini!', 'Ou vini,', 'a', 'fasil', 'Mak kesyon an montre fraz la se kesyon.'),
    ('lang-kreyol', 'Ki mo ki se yon non?', 'Kouri', 'Bèl', 'Kay', 'Vit', 'c', 'fasil', 'Kay se yon non.'),
    ('lang-kreyol', 'Ki mo ki se yon adjektif?', 'Manje', 'Gwo', 'Tab', 'Mache', 'b', 'fasil', 'Gwo dekri yon bagay, kidonk li se adjektif.'),
    ('lang-kreyol', 'Ki fraz ki gen tan pase?', 'Mwen pral manje.', 'Mwen te manje.', 'Mwen ap manje.', 'Mwen manje demen.', 'b', 'mwayen', 'Mo "te" make tan pase.'),
    ('lang-kreyol', 'Ki ekspresyon ki vle di pale klè?', 'Kreyòl pale, kreyòl konprann', 'Dèyè mòn gen mòn', 'Men anpil chay pa lou', 'Piti piti zwazo fè nich', 'a', 'mwayen', 'Ekspresyon sa a mande pou moun pale klè.'),
    ('lang-kreyol', 'Ki mo ki pi apwopriye pou salye nan maten?', 'Bonswa', 'Bonjou', 'Bonn nwit', 'Orevwa', 'b', 'fasil', 'Bonjou sèvi nan maten oswa pandan jounen.'),

    # EKONOMI
    ('ekonomi', 'Ki sa pwofi vle di?', 'Lajan ou pèdi', 'Revni apre depans', 'Pri acha sèlman', 'Taks leta', 'b', 'fasil', 'Pwofi se sa ki rete apre depans yo.'),
    ('ekonomi', 'Si ou vann 10 pwodwi a 50 G chak, total lavant lan se?', '100 G', '250 G', '500 G', '1 000 G', 'c', 'fasil', '10 × 50 = 500.'),
    ('ekonomi', 'Ki sa bidjè ede w fè?', 'Depanse san kontwòl', 'Planifye lajan', 'Kache dèt', 'Ogmante pri otomatik', 'b', 'fasil', 'Bidjè ede w planifye antre ak sòti lajan.'),
    ('ekonomi', 'Ki diferans ant revni ak pwofi?', 'Yo menm bagay', 'Revni avan depans; pwofi apre depans', 'Pwofi toujou pi gwo', 'Revni se dèt', 'b', 'mwayen', 'Revni se lajan ki antre; pwofi se sa ki rete.'),
    ('ekonomi', 'Ki sa kliyan peye lè li antre nan yon salon peye?', 'Frè antre', 'Salè òganizatè', 'Taks sèlman', 'Pèt', 'a', 'fasil', 'Jwè a peye frè antre pou patisipe.'),
    ('ekonomi', 'Ki sa komisyon platfòm vle di?', 'Pati platfòm nan kenbe pou sèvis', 'Tout lajan gayan an', 'Dèt kliyan', 'Rabè òganizatè', 'a', 'mwayen', 'Komisyon se pati platfòm nan kenbe pou sèvis li bay.'),
    ('ekonomi', 'Ki dokiman ki montre antre/sòti lajan?', 'Ledger', 'Afich', 'Kalandriye', 'Modpas', 'a', 'mwayen', 'Ledger se rejis mouvman lajan.'),
    ('ekonomi', 'Ki sa "cash flow" vle di?', 'Koulè lajan', 'Mouvman lajan antre/soti', 'Yon kalite bank', 'Yon kontra travay', 'b', 'mwayen', 'Cash flow se mouvman lajan nan biznis la.'),
    ('ekonomi', 'Ki bon pratik avan peye prim yo?', 'Peye san verifye', 'Verifye rezilta ak peman yo', 'Efase tout done', 'Chanje règ apre match', 'b', 'fasil', 'Rezilta ak peman dwe verifye avan distribisyon.'),
    ('ekonomi', 'Ki sa yon refund ye?', 'Ranbousman', 'Pwofi', 'Komisyon', 'Peman sponsor', 'a', 'fasil', 'Refund vle di ranbousman.'),

    # SEKIRITE DIJITAL
    ('sekerite-dijital', 'Ki sa yon modpas fò dwe genyen?', 'Sèlman non w', 'Melanj lèt, chif ak senbòl', 'Dat nesans sèlman', '123456', 'b', 'fasil', 'Yon modpas fò melanje plizyè kalite karaktè.'),
    ('sekerite-dijital', 'Ki sa 2FA vle di?', 'Dezyèm faktè verifikasyon', 'De dosye foto', 'De fòm adrès', 'Yon kalite wifi', 'a', 'mwayen', '2FA ajoute yon lòt etap sekirite apre modpas.'),
    ('sekerite-dijital', 'Ki aksyon ki pi danjere?', 'Sèvi ak modpas diferan', 'Klike sou link ou pa verifye', 'Aktive 2FA', 'Mete app ajou', 'b', 'fasil', 'Link fo ka mennen nan phishing.'),
    ('sekerite-dijital', 'Ki sa phishing ye?', 'Yon atak ki twonpe moun pou pran enfòmasyon', 'Yon jwèt', 'Yon kalite ekran', 'Yon fichye mizik', 'a', 'mwayen', 'Phishing twonpe moun pou vòlè modpas/oswa done.'),
    ('sekerite-dijital', 'Ki sa HTTPS endike sou yon sit?', 'Pa gen imaj', 'Koneksyon an pi sekirize', 'Sit la gratis', 'Sit la pa gen kont', 'b', 'fasil', 'HTTPS chifre koneksyon ant navigatè ak sit la.'),
    ('sekerite-dijital', 'Ki pi bon aksyon sou òdinatè piblik?', 'Sove modpas la', 'Dekonekte apre ou fini', 'Kite kont lan ouvè', 'Pataje token an', 'b', 'fasil', 'Toujou dekonekte sou aparèy piblik.'),
    ('sekerite-dijital', 'Ki sa rate-limit ede anpeche?', 'Twòp tantativ rapid', 'Bon koneksyon', 'Pi bon koulè', 'Kreye kont', 'a', 'mwayen', 'Rate-limit limite twòp demann oswa tantativ.'),
    ('sekerite-dijital', 'Ki sa token jwè a dwe ye?', 'Piblik pou tout moun', 'Inik pou yon sèl jwè', 'Menm pou tout match', 'Pa nesesè', 'b', 'mwayen', 'Token inik ede bloke replay ak pataj lyen.'),
    ('sekerite-dijital', 'Ki sa audit log kenbe?', 'Koulè bouton', 'Tras aksyon enpòtan yo', 'Mizik app la', 'Logo sponsor', 'b', 'mwayen', 'Audit log ede verifye ki moun ki fè ki aksyon.'),
    ('sekerite-dijital', 'Ki bagay ou pa dwe voye nan chat piblik?', 'Nòt match', 'Modpas oswa OTP', 'Non yon kategori', 'Tit yon quiz', 'b', 'fasil', 'Modpas ak OTP se enfòmasyon sekrè.'),

    # AYITI
    ('ayiti', 'Ki lajan ofisyèl Ayiti?', 'Peso', 'Goud', 'Dola Kanadyen', 'Euro', 'b', 'fasil', 'Lajan ofisyèl Ayiti se goud.'),
    ('ayiti', 'Ki fò istorik ki nan Nò Ayiti?', 'Citadelle Laferrière', 'Fort Jacques sèlman', 'Fort Liberté sèlman', 'Fort Royal', 'a', 'mwayen', 'Citadelle Laferrière se youn nan pi gwo moniman istorik Ayiti.'),
    ('ayiti', 'Ki vil yo rele vil endepandans lan?', 'Gonayiv', 'Jakmèl', 'Okay', 'Pòtoprens', 'a', 'mwayen', 'Deklarasyon endepandans la te fèt Gonayiv.'),
    ('ayiti', 'Ki batay ki make viktwa final Revolisyon Ayisyen an?', 'Vertières', 'Savannah', 'Waterloo', 'Trafalgar', 'a', 'mwayen', 'Batay Vertières te fèt 18 novanm 1803.'),
    ('ayiti', 'Ki lang ofisyèl Ayiti genyen?', 'Kreyòl sèlman', 'Franse sèlman', 'Kreyòl ak franse', 'Anglè ak panyòl', 'c', 'fasil', 'Konstitisyon an rekonèt kreyòl ak franse.'),
    ('ayiti', 'Ki lanmè ki bò nò Ayiti?', 'Lanmè Karayib', 'Oseyan Pasifik', 'Oseyan Endyen', 'Lanmè Nò', 'a', 'fasil', 'Ayiti nan rejyon Karayib la.'),
    ('ayiti', 'Ki dat fèt drapo Ayiti?', '18 me', '1 janvye', '18 novanm', '2 janvye', 'a', 'fasil', 'Fèt drapo Ayiti selebre 18 me.'),
    ('ayiti', 'Ki depatman Kap Ayisyen ladan?', 'Nò', 'Sid', 'Lwès', 'Nip', 'a', 'fasil', 'Kap Ayisyen se nan depatman Nò.'),
    ('ayiti', 'Ki vil ki popilè pou kanaval ak atizana?', 'Jakmèl', 'Miragwàn', 'Okay', 'Pòdpè', 'a', 'mwayen', 'Jakmèl popilè pou kanaval, mas ak atizana.'),
    ('ayiti', 'Ki peyi ki pataje zile Ispanyola ak Ayiti?', 'Kiba', 'Dominikani', 'Jamayik', 'Bahamas', 'b', 'fasil', 'Ayiti pataje zile a ak Repiblik Dominikèn.'),

    # BIBLE
    ('bible', 'Ki moun ki te resevwa Dis Kòmandman yo?', 'Moyiz', 'David', 'Pyè', 'Pòl', 'a', 'fasil', 'Moyiz te resevwa Dis Kòmandman yo.'),
    ('bible', 'Ki moun ki te bat Golyat?', 'Samson', 'David', 'Jozye', 'Salomon', 'b', 'fasil', 'David te bat Golyat ak yon fistibal.'),
    ('bible', 'Konbyen disip Jezi te chwazi?', '10', '11', '12', '13', 'c', 'fasil', 'Jezi te chwazi 12 disip.'),
    ('bible', 'Ki liv ki kòmanse Bib la?', 'Egzòd', 'Jenèz', 'Sòm', 'Matye', 'b', 'fasil', 'Jenèz se premye liv Bib la.'),
    ('bible', 'Ki moun ki te pase nan vant gwo pwason an?', 'Jonas', 'Jòb', 'Eli', 'Danyèl', 'a', 'mwayen', 'Jonas te pase nan vant gwo pwason an.'),
    ('bible', 'Ki vil miray li yo te tonbe apre mach pèp la?', 'Jeriko', 'Babilòn', 'Niniv', 'Damas', 'a', 'mwayen', 'Miray Jeriko yo te tonbe nan liv Jozye.'),
    ('bible', 'Ki moun yo jete nan twou lyon yo?', 'Danyèl', 'Jozèf', 'Samyèl', 'Ezayi', 'a', 'fasil', 'Danyèl te nan twou lyon yo.'),
    ('bible', 'Ki kote Jezi te fè premye mirak li selon Jan?', 'Kana', 'Betleyèm', 'Nazaret', 'Jeriko', 'a', 'difisil', 'Nan Kana, Jezi te chanje dlo an diven.'),
    ('bible', 'Ki apot ki te renye Jezi twa fwa?', 'Jan', 'Pyè', 'Toma', 'Andre', 'b', 'mwayen', 'Pyè te renye Jezi twa fwa.'),
    ('bible', 'Ki liv ki fini Nouvo Testaman an?', 'Travay', 'Women', 'Revelasyon', 'Ebre', 'c', 'mwayen', 'Revelasyon se dènye liv Nouvo Testaman an.'),

    # GEOGRAPHIE
    ('geographie', 'Ki kapital Kanada?', 'Toronto', 'Vancouver', 'Ottawa', 'Montréal', 'c', 'mwayen', 'Ottawa se kapital Kanada.'),
    ('geographie', 'Ki kapital Lafrans?', 'Paris', 'Lyon', 'Marseille', 'Nice', 'a', 'fasil', 'Paris se kapital Lafrans.'),
    ('geographie', 'Ki kapital Brezil?', 'Rio de Janeiro', 'São Paulo', 'Brasília', 'Salvador', 'c', 'mwayen', 'Brasília se kapital Brezil.'),
    ('geographie', 'Ki peyi ki gen kapital Tokyo?', 'Kore di Sid', 'Japon', 'Lachin', 'Tayland', 'b', 'fasil', 'Tokyo se kapital Japon.'),
    ('geographie', 'Ki oseyan ki bò lès Etazini?', 'Pasifik', 'Atlantik', 'Endyen', 'Aktik', 'b', 'fasil', 'Oseyan Atlantik sou bò lès Etazini.'),
    ('geographie', 'Ki kontinan Sahara ladan?', 'Azi', 'Afrik', 'Ewòp', 'Oseyani', 'b', 'fasil', 'Sahara se nan Afrik.'),
    ('geographie', 'Ki kapital Repiblik Dominikèn?', 'Santo Domingo', 'Santiago', 'Punta Cana', 'La Romana', 'a', 'fasil', 'Santo Domingo se kapital Repiblik Dominikèn.'),
    ('geographie', 'Ki peyi ki pi pre Ayiti pa fwontyè tè?', 'Kiba', 'Dominikani', 'Jamayik', 'Bahamas', 'b', 'fasil', 'Ayiti pataje fwontyè tè ak Dominikani.'),
    ('geographie', 'Ki kanal ki separe Ayiti ak Kiba?', 'Canal du Vent', 'Panama', 'Suez', 'La Manche', 'a', 'difisil', 'Canal du Vent se ant Ayiti ak Kiba.'),
    ('geographie', 'Ki kapital Espay?', 'Madrid', 'Barcelone', 'Valence', 'Séville', 'a', 'fasil', 'Madrid se kapital Espay.'),

    # TECHNOLOGIE
    ('technologie', 'Ki sa CPU ye?', 'Memwa tanporè', 'Sèvo prensipal òdinatè a', 'Ekran an', 'Batri a', 'b', 'fasil', 'CPU a trete enstriksyon òdinatè a.'),
    ('technologie', 'Ki sa RAM sèvi pou?', 'Depo pèmanan sèlman', 'Memwa tanporè rapid', 'Voye imèl', 'Chaje telefòn', 'b', 'mwayen', 'RAM kenbe done tanporè pandan pwogram ap mache.'),
    ('technologie', 'Ki sa HTML sèvi pou?', 'Estrikti paj web', 'Fè elektrisite', 'Kalkile taks', 'Pwoteje pòt', 'a', 'fasil', 'HTML bay estrikti paj web yo.'),
    ('technologie', 'Ki sa CSS sèvi pou?', 'Style ak aparans paj web', 'Sere modpas', 'Fè backup sèlman', 'Konekte bank', 'a', 'fasil', 'CSS kontwole koulè, layout ak style.'),
    ('technologie', 'Ki sa API vle di nan lojisyèl?', 'Yon koòdone pou sistèm kominike', 'Yon kalite ekran', 'Yon lang pale', 'Yon batri', 'a', 'mwayen', 'API pèmèt aplikasyon yo kominike.'),
    ('technologie', 'Ki zouti ki kontwole vèsyon kòd?', 'Git', 'Excel', 'Photoshop', 'Bluetooth', 'a', 'fasil', 'Git sèvi pou version control.'),
    ('technologie', 'Ki sa database ye?', 'Yon kote pou sere done', 'Yon klavye', 'Yon kamera', 'Yon kalite kab', 'a', 'fasil', 'Database òganize epi sere done.'),
    ('technologie', 'Ki modèl hosting ki bon pou Next.js frontend?', 'Vercel', 'Papye', 'USB sèlman', 'Radyo', 'a', 'mwayen', 'Vercel se yon hosting popilè pou Next.js.'),
    ('technologie', 'Ki sa PWA pèmèt?', 'Enstale app web sou telefòn', 'Fè dlo', 'Koupe entènèt', 'Efase tout done', 'a', 'mwayen', 'PWA fè web app la ka sanble ak app mobil.'),
    ('technologie', 'Ki sa JSON ye?', 'Fòma echanj done', 'Yon kat grafik', 'Yon kalite ekran', 'Yon bank', 'a', 'fasil', 'JSON se fòma done ki fasil pou API yo itilize.'),

    # LOGIQUE
    ('logique', 'Si tout A se B, epi tout B se C, ki sa A ye?', 'C', 'Pa B', 'D', 'Okenn bagay', 'a', 'mwayen', 'Si A antre nan B, epi B antre nan C, A antre nan C.'),
    ('logique', 'Yon tren elektrik ap ale nò. Lafimen an ale ki kote?', 'Nò', 'Sid', 'Lès', 'Pa gen lafimen', 'd', 'mwayen', 'Tren elektrik pa bay lafimen.'),
    ('logique', 'Ki mo ki pa menm fanmi: chat, chen, bèf, tab?', 'Chat', 'Chen', 'Bèf', 'Tab', 'd', 'fasil', 'Tab pa yon bèt.'),
    ('logique', 'Si 6 moun manje 6 pen nan 6 minit, 12 moun manje 12 pen nan konbyen minit?', '3', '6', '12', '24', 'b', 'difisil', 'Rapò a rete menm: chak moun manje yon pen nan 6 minit.'),
    ('logique', 'Ki pwochen nan seri A, C, E, G?', 'H', 'I', 'J', 'K', 'b', 'mwayen', 'Seri a sote yon lèt: A C E G I.'),
    ('logique', 'Ki bagay ki vin pi gwo lè ou retire ladan?', 'Twou', 'Kay', 'Liv', 'Wòch', 'a', 'difisil', 'Yon twou vin pi gwo lè ou retire tè ladan.'),
    ('logique', 'Si ou depase moun ki dezyèm nan yon kous, ki plas ou ye?', 'Premye', 'Dezyèm', 'Twazyèm', 'Dènye', 'b', 'mwayen', 'Ou pran plas moun ou depase a: dezyèm.'),
    ('logique', 'Ki nimewo ki manke: 1, 1, 2, 3, 5, ?', '6', '7', '8', '10', 'c', 'mwayen', 'Se seri Fibonacci: 1,1,2,3,5,8.'),
]

created = 0
updated_points = 0

for slug, text, a, b, c, d, correct, difficulty, explanation in questions:
    normalized_difficulty = 'difisil' if difficulty == 'elite' else difficulty
    question, was_created = Question.objects.get_or_create(
        text=text,
        defaults={
            'category': categories[slug],
            'option_a': a,
            'option_b': b,
            'option_c': c,
            'option_d': d,
            'correct_answer': correct,
            'difficulty': normalized_difficulty,
            'points': points_for(difficulty),
            'explanation': explanation,
        },
    )
    if was_created:
        created += 1
    elif question.points == 30 and points_for(difficulty) != 30:
        question.points = points_for(difficulty)
        question.save(update_fields=['points'])
        updated_points += 1

print(
    f'✅ More questions seed complete: +{created} new, {updated_points} points updated, '
    f'{Question.objects.count()} total questions across {Category.objects.count()} categories.'
)
