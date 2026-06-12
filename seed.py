import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kb.settings')

import django
django.setup()

from quiz.models import Category, Question

categories = {
    'ayiti': {'name': 'Ayiti', 'icon': '🇭🇹', 'desc': 'Kesyon sou peyi Ayiti'},
    'sport': {'name': 'Sport', 'icon': '⚽', 'desc': 'Foutbòl, baskèt, atletism...'},
    'musique': {'name': 'Mizik', 'icon': '🎵', 'desc': 'Mizik Ayisyen ak entènasyonal'},
    'bible': {'name': 'Bible', 'icon': '📖', 'desc': 'Kesyon sou Bib la'},
    'general': {'name': 'Kilti Jeneral', 'icon': '🌍', 'desc': 'Kilti jeneral'},
    'geographie': {'name': 'Jewografi', 'icon': '🗺️', 'desc': 'Jewografi mondyal'},
    'histoire': {'name': 'Istwa', 'icon': '📜', 'desc': 'Istwa inivèsèl ak Ayisyen'},
    'cinema': {'name': 'Sinema', 'icon': '🎬', 'desc': 'Film ak seri'},
    'technologie': {'name': 'Teknoloji', 'icon': '💻', 'desc': 'Teknoloji ak syans'},
    'proverbes': {'name': 'Pwovèb', 'icon': '💬', 'desc': 'Pwovèb ak diksyon'},
    'logique': {'name': 'Loji Rapid', 'icon': '🧩', 'desc': 'Kesyon loji ak matematik'},
}

for slug, data in categories.items():
    Category.objects.get_or_create(
        slug=slug,
        defaults={'name': data['name'], 'icon': data['icon'], 'description': data['desc']}
    )

ayiti = Category.objects.get(slug='ayiti')
sport = Category.objects.get(slug='sport')
musique = Category.objects.get(slug='musique')
bible = Category.objects.get(slug='bible')
general = Category.objects.get(slug='general')
geographie = Category.objects.get(slug='geographie')
histoire = Category.objects.get(slug='histoire')
cinema = Category.objects.get(slug='cinema')
technologie = Category.objects.get(slug='technologie')
proverbes = Category.objects.get(slug='proverbes')
logique = Category.objects.get(slug='logique')

questions = [
    # AYITI
    (ayiti, 'Ki vil kapital Ayiti?', 'Pòtoprens', 'Kap Ayisyen', 'Okay', 'Jakmèl', 'a', 'fasil', 'Pòtoprens se kapital Ayiti depi 1804.'),
    (ayiti, 'Ki dat Endepandans Ayiti?', '1ye janvye 1804', '18 novanm 1803', '1ye janvye 1800', '15 out 1804', 'a', 'fasil', 'Ayiti te deklare endepandans li 1ye janvye 1804.'),
    (ayiti, 'Ki moun ki te premye prezidan Ayiti?', 'Alexandre Pétion', 'Jean-Jacques Dessalines', 'Toussaint Louverture', 'Henri Christophe', 'b', 'mwayen', 'Dessalines te premye chèf eta a, men se Pétion ki te premye prezidan.'),
    (ayiti, 'Ki gwo zile toupre Ayiti?', 'Dominikani', 'Kiba', 'La Española', 'Pòtoriko', 'c', 'fasil', 'Ayiti se sou zile La Española ak Dominikani.'),
    (ayiti, "Ki non ansyen koloni fransèz ki te vin Ayiti?", 'Saint-Domingue', 'Hispaniola', 'Quisqueya', 'Bohio', 'a', 'fasil', 'Anvan endepandans, Ayiti te rele Saint-Domingue.'),
    (ayiti, "Ki moun ki te rele 'Papa D'? ak 'Baby Doc'?", 'François ak Jean-Claude Duvalier', 'Aristide ak Préval', 'Toussaint ak Dessalines', 'Pétion ak Boyer', 'a', 'mwayen', 'François Duvalier (Papa Doc) ak Jean-Claude Duvalier (Baby Doc).'),
    (ayiti, 'Ki koulè drapo Ayiti a?', 'Ble ak wouj', 'Wouj ak blan', 'Ble, blan, wouj', 'Vèt ak jòn', 'a', 'fasil', 'Drapo Ayiti a se ble ak wouj.'),
    (ayiti, 'Ki bèt ki sou anblèm Ayiti a?', 'Kòk', 'Lyon', 'Malfini', 'Papiyon', 'c', 'mwayen', 'Se malfini (kodenn) ki sou anblèm peyi a.'),
    (ayiti, 'Ki moun ki te lidè revòlt esklav ki te mennen nan endepandans?', 'Dessalines', 'Louverture', 'Christophe', 'Pétion', 'b', 'mwayen', 'Toussaint Louverture se te lidè prensipal revolisyon an.'),
    (ayiti, 'Ki depatman ki gen plis moun ann Ayiti?', 'Latibonit', 'Lwès', 'Nò', 'Sid', 'b', 'difisil', 'Depatman Lwès (Pòtoprens) se pi peple a.'),

    # SPORT
    (sport, 'Ki ekip ki te genyen Coupe du Monde FIFA 2022?', 'Ajantin', 'Frans', 'Brezil', 'Almay', 'a', 'fasil', 'Ajantin bat Frans nan final la.'),
    (sport, 'Ki jwè foutbòl ki gen plis Ballon d\'Or?', 'Cristiano Ronaldo', 'Lionel Messi', 'Neymar', 'Mbappé', 'b', 'fasil', 'Messi gen 8 Ballon d\'Or.'),
    (sport, 'Ki gwo evènman sportif ki fèt chak 4 an?', 'Jwèt Olenpik', 'Coupe du Monde', 'NBA Finals', 'Super Bowl', 'a', 'fasil', 'Jwèt Olenpik fèt chak 4 an.'),
    (sport, 'Nan ki vil te fèt Jwèt Olenpik 2024?', 'Lond', 'Tokyo', 'Paris', 'Los Angeles', 'c', 'mwayen', 'Paris te akèyi Jwèt Olenpik 2024.'),
    (sport, 'Ki jwè baskèt ki genyen plis pwen nan NBA istwa?', 'Michael Jordan', 'Kobe Bryant', 'LeBron James', 'Kareem Abdul-Jabbar', 'c', 'mwayen', 'LeBron James se pi gwo makeur NBA.'),
    (sport, 'Ki peyi ki genyen plis Coupe du Monde FIFA?', 'Brezil', 'Almay', 'Itali', 'Ajantin', 'a', 'mwayen', 'Brezil gen 5 tit mondyal.'),
    (sport, "Ki non nonm Ayisyen ki te jwe nan NBA?", 'Samuel Dalembert', 'Jean-Michel Fortin', 'Pierre Jackson', 'Johnny Celestin', 'a', 'difisil', 'Samuel Dalembert te jwe nan NBA pandan 13 sezon.'),
    (sport, 'Ki espò Roger Federer jwe?', 'Foutbòl', 'Tenis', 'Baskèt', 'Gòlf', 'b', 'fasil', 'Roger Federer se yon jwè tenis.'),
    (sport, "Ki ekip foutbòl ki gen plis tit UEFA Champions League?", 'FC Barcelona', 'Real Madrid', 'Bayern Munich', 'AC Milan', 'b', 'mwayen', 'Real Madrid gen 14 tit Champions League.'),
    (sport, 'Ki atlèt ki gen rekò mondyal sou 100m?', 'Usain Bolt', 'Carl Lewis', 'Tyson Gay', 'Justin Gatlin', 'a', 'fasil', 'Usain Bolt gen rekò 9.58 segonn.'),

    # MIZIK
    (musique, "Ki mizisyen Ayisyen ki rele 'Manno'?", 'Manno Charlot', 'Manno Sanon', 'Manno Saintil', 'M. Anthologie', 'a', 'mwayen', 'Manno Charlot se yon gwo mizisyen Ayisyen.'),
    (musique, "Ki zouk group ki chante 'Ou pa ka peye'?", 'Zouk Machine', 'Kassav\'', 'Les Aiglons', 'Malavoi', 'b', 'difisil', 'Kassav\' se gwo group zouk la.'),
    (musique, "Ki chantè Ayisyen ki konnen pou 'Mwen gen yon bagay'?", 'Alan Cave', 'Beethova Obas', 'BélO', 'James Germain', 'c', 'difisil', 'BélO se yon gwo chantè Ayisyen.'),
    (musique, 'Ki peyi kote mizik reggaea soti?', 'Jamayik', 'Kiba', 'Ayiti', 'Trinidad', 'a', 'fasil', 'Reggae soti Jamayik ak Bob Marley.'),
    (musique, 'Ki group mizik ki te vin soti Kongo?', 'Kassav\'', 'Wenge Musica', 'Orchestre Septentrional', 'Tabou Combo', 'b', 'difisil', 'Wenge Musica se yon group mizik Kongolè.'),
    (musique, 'Ki enstriman mizik ki gen 6 kòd?', 'Veyon', 'Gita', 'Pyano', 'Tanbou', 'b', 'fasil', 'Gita (guitare) gen 6 kòd.'),
    (musique, "Ki chantè ki chante 'We Are the World' la?", 'Michael Jackson', 'Prince', 'Stevie Wonder', 'Lionel Richie', 'a', 'mwayen', 'Michael Jackson te ko-ekri chante sa a.'),
    (musique, 'Ki konpa group Ayisyen ki pi ansyen?', 'Tabou Combo', 'Septentrional', 'Skah Shah', 'DP Express', 'b', 'difisil', 'Septentrional te fonde an 1948.'),
    (musique, 'Ki mizisyen Ayisyen ki chante "Haiti Cherie"?', 'Manno Charlot', 'BélO', 'Alan Cave', 'Roosevelt Saillant', 'a', 'mwayen', 'Manno Charlot - Haiti Cherie se yon klasik.'),
    (musique, 'Ki chantè pop Amerika ki gen plis Grammy?', 'Beyoncé', 'Taylor Swift', 'Michael Jackson', 'Stevie Wonder', 'a', 'mwayen', 'Beyoncé gen plis Grammy nan istwa.'),

    # BIBLE
    (bible, 'Ki moun ki te bati gwo bato a (Lach) nan Bib la?', 'Moyiz', 'Noe', 'Abrahan', 'David', 'b', 'fasil', 'Noe te bati ach la pou sove fanmi l ak bèt yo.'),
    (bible, 'Ki non premye frè a ki te touye?', 'Jakòb', 'Jozèf', 'Kayen', 'Abèl', 'c', 'fasil', 'Kayen touye Abèl, frè li.'),
    (bible, 'Konbyen jou Bondye te kreye latè?', '6 jou', '7 jou', '10 jou', '3 jou', 'a', 'fasil', 'Bondye kreye latè nan 6 jou, li repoze 7yèm jou a.'),
    (bible, 'Ki moun Moyiz te delivre kite peyi Lejip?', 'Izrayèl yo', 'Madiyan yo', 'Jentil yo', 'Amalèk yo', 'a', 'fasil', 'Moyiz te delivre pèp Izrayèl la.'),
    (bible, 'Ki non wa ki te pi rich nan Bib la?', 'David', 'Salomon', 'Sayil', 'Jozefa', 'b', 'mwayen', 'Salomon se te wa ki pi rich ak pi saj.'),
    (bible, 'Ki non zannimo ki te pale nan Bib la?', 'Chwal', 'Bourik', 'Chat', 'Mouton', 'b', 'mwayen', 'Bourik Balaam te pale ak li.'),
    (bible, 'Ki non manman Jezi?', 'Mari', 'Eli zabèt', 'An', 'Rakabèl', 'a', 'fasil', 'Mari (Marie) se manman Jezi.'),
    (bible, 'Konbyen liv nan Bib la (Anjeneral)?', '27', '39', '66', '73', 'c', 'mwayen', 'Bib Pwotestan gen 66 liv, Katolik gen 73.'),
    (bible, 'Ki moun ki te pitit David ki te wa?', 'Salomon', 'Jonatan', 'Absalon', 'Shem', 'a', 'mwayen', 'Salomon se te pitit David.'),
    (bible, 'Nan ki vil Jezi te fèt?', 'Nazaret', 'Jerizalèm', 'Betleyèm', 'Tiberiad', 'c', 'fasil', 'Jezi te fèt nan Betleyèm nan jouda.'),

    # KILTI JENERAL
    (general, 'Ki pi gwo oseyan sou latè?', 'Oseyan Atlantik', 'Oseyan Pasifik', 'Oseyan Endyen', 'Oseyan Aktik', 'b', 'fasil', 'Pasifik se pi gwo oseyan.'),
    (general, 'Ki gaz ki pi enpòtan pou respire?', 'Oksijèn', 'Gaz kabonik', 'Azòt', 'Idwojèn', 'a', 'fasil', 'Oksijèn se gaz ki nesesè pou respire.'),
    (general, 'Konbyen kontinan ki genyen sou latè?', '5', '6', '7', '8', 'c', 'fasil', 'Gen 7 kontinan (Afrik, Antatik, Azi, Ewòp, Amerik Nò, Amerik Sid, Oseyani).'),
    (general, 'Ki plant ki pwodui kafe?', 'Kafe', 'Kakawo', 'Te', 'Vanly', 'a', 'fasil', 'Kafe-a se grenn plant kafe a.'),
    (general, 'Ki lang ki pale plis sou latè?', 'Angle', 'Mandarín', 'Espagnol', 'Hindou', 'b', 'mwayen', 'Mandarín (Chinwa) se lang ki gen plis moun ki pale l.'),
    (general, 'Ki pi gwo mamifè sou latè?', 'Elefan', 'Balèn', 'Jiraf', 'Rinosèros', 'b', 'fasil', 'Balèn ble se pi gwo mamifè.'),
    (general, 'Ki koulè ou jwenn lè w melanje ble ak jòn?', 'Vèt', 'Wouj', 'Mawon', 'Zoranj', 'a', 'fasil', 'Ble + Jòn = Vèt.'),
    (general, 'Ki moun ki te envante anpoul elektrik?', 'Nikola Tesla', 'Thomas Edison', 'Alexander Bell', 'Albert Einstein', 'b', 'mwayen', 'Thomas Edison envante anpoul elektrik an 1879.'),
    (general, 'Ki moun ki ekri pyès teyat "Hamlèt"?', 'Molière', 'Shakespeare', 'Sofokl', 'Aristòt', 'b', 'mwayen', 'William Shakespeare ekri Hamlèt.'),
    (general, 'Ki bagay ki pi difisil nan mond lan?', 'Lò', 'Dyamann', 'Fè', 'Titanyòm', 'b', 'mwayen', 'Dyamann se bagay ki pi di nan mond lan.'),

    # JEWOGRAFI
    (geographie, 'Ki pi gwo peyi nan mond lan (sipèfisi)?', 'Lachin', 'Etazini', 'Risi', 'Kanada', 'c', 'mwayen', 'Risi se pi gwo peyi sou latè.'),
    (geographie, 'Ki pi long fleuv nan mond lan?', 'Nil', 'Amazon', 'Misissippi', 'Yangtzé', 'a', 'mwayen', 'Fleuv Nil se pi long (6,650 km).'),
    (geographie, 'Ki pi gwo dezè nan mond lan?', 'Sahara', 'Gobi', 'Antatik', 'Kalahari', 'c', 'difisil', 'Antatik se dezè ki pi gwo.'),
    (geographie, 'Ki montay ki pi wo nan mond lan?', 'Kilimandjaro', 'Everest', 'Mont-Blanc', 'Makalu', 'b', 'fasil', 'Everest (8,848 m) se pi wo montay.'),
    (geographie, 'Ki peyi ki gen plis moun nan mond lan?', 'End', 'Lachin', 'Etazini', 'Endonezi', 'a', 'mwayen', 'End (India) depase Lachin an 2023.'),
    (geographie, 'Ki bèl rivyè ki separe Ayiti ak Dominikani?', 'Rivyè Latibonit', 'Rivyè Masak', 'Rivyè Artybonit', 'Rivyè Pédernales', 'b', 'difisil', 'Rivyè Masak se fwontyè ant Ayiti ak Dominikani.'),
    (geographie, 'Ki peyi ki gen fòm yon bòt?', 'Frans', 'Itali', 'Espay', 'Pòtigal', 'b', 'mwayen', 'Itali sanble yon bòt sou kat jewografi.'),
    (geographie, 'Ki kontinan ki gen plis moun?', 'Ewòp', 'Afrik', 'Azi', 'Amerik Nò', 'c', 'fasil', 'Azi se kontinan ki gen plis moun.'),
    (geographie, 'Ki peyi ki genyen plis zile?', 'Fenlann', 'Swèd', 'Grès', 'Endonezi', 'd', 'difisil', 'Endonezi gen plis pase 17,000 zile.'),
    (geographie, 'Ki vil ki pi peple nan mond lan?', 'Tokyo', 'Shanghai', 'Delhi', 'Meksiko', 'c', 'mwayen', 'Delhi gen plis pase 30 milyon moun.'),

    # ISTWA
    (histoire, 'Ki ane Dezyèm Gè Mondyal la te fini?', '1943', '1944', '1945', '1946', 'c', 'fasil', 'Dezyèm Gè Mondyal la fini an 1945.'),
    (histoire, 'Ki moun ki te premye prezidan Etazini?', 'Thomas Jefferson', 'George Washington', 'Benjamin Franklin', 'John Adams', 'b', 'fasil', 'George Washington te premye prezidan US.'),
    (histoire, 'Ki bato Christopher Columbus te vini ann Ayiti?', 'La Niña', 'La Pinta', 'La Santa María', 'La Concepción', 'c', 'mwayen', 'Santa María te bato prensipal Columbus.'),
    (histoire, 'Ki ane mòn lanmò te fèt ann Ayiti (tè tranbleman)?', '2008', '2010', '2012', '2015', 'b', 'fasil', 'Tranbleman tè 12 janvye 2010.'),
    (histoire, 'Ki moun ki te konn rele "Gwo Zòtèy" a?', 'Dessalines', 'Christophe', 'Toussaint', 'Pétion', 'b', 'difisil', "Henri Christophe te konn rele 'Gwo Zòtèy'. Nan istwa Ayiti sa refere a yon gwo tèt gwo zòtèy ki gen pouvwa."),
    (histoire, 'Ki moun ki te ekri "L\'Ouverture"?', 'Dessalines', 'Toussaint Louverture', 'Boisrond-Tonnerre', 'Anténor Firmin', 'c', 'difisil', 'Boisrond-Tonnerre te ekri zak endepandans la.'),
    (histoire, 'Ki ane Ayiti te anvayi pa Etazini?', '1900', '1915', '1930', '1945', 'b', 'mwayen', 'US te okipe Ayiti ant 1915-1934.'),
    (histoire, 'Ki bato ki te koule Titanic?', 'Yon glas', 'Yon resif', 'Yon torpiy', 'Yon min', 'a', 'fasil', 'Titanic te frape yon glas an 1912.'),
    (histoire, 'Ki moun ki te wa nan peyi Lejip ansyen?', 'Faraon', 'Seza', 'Rwa', 'Anperè', 'a', 'fasil', 'Chèf nan ansyen Lejip se faraon.'),
    (histoire, 'Ki moun ki te premye moun ki te mache sou lalin?', 'Neil Armstrong', 'Buzz Aldrin', 'Yuri Gagarin', 'John Glenn', 'a', 'fasil', 'Neil Armstrong 20 jiyè 1969.'),

    # SINEMA
    (cinema, 'Ki fim ki genyen plis Oscar nan istwa?', 'Titanic', 'Ben-Hur', 'The Lord of the Rings: ROTK', 'La La Land', 'c', 'difisil', 'ROTK gen 11 Oscar.'),
    (cinema, 'Ki aktè ki jwe wòl "Black Panther"?', 'Michael B. Jordan', 'Chadwick Boseman', 'Denzel Washington', 'Will Smith', 'b', 'fasil', 'Chadwick Boseman te jwe Black Panther.'),
    (cinema, 'Nan ki fim gen "I\'ll be back" li selèb?', 'Terminator', 'Rambo', 'Die Hard', 'Predator', 'a', 'fasil', 'Arnold Schwarzenegger nan Terminator.'),
    (cinema, 'Ki fim ki pi gran nan listwa (recettes)?', 'Avatar', 'Avengers: Endgame', 'Titanic', 'Star Wars: TFA', 'b', 'mwayen', 'Avengers: Endgame se #2, Avatar se #1.'),
    (cinema, 'Ki aktè ki jwe Harry Potter?', 'Daniel Radcliffe', 'Rupert Grint', 'Elijah Wood', 'Tom Holland', 'a', 'fasil', 'Daniel Radcliffe se Harry Potter.'),
    (cinema, 'Ki fim animasyon Disney ki pi popilè?', 'Lion King', 'Frozen', 'Aladdin', 'The Little Mermaid', 'a', 'mwayen', 'Lion King se youn nan pi gwo siksè Disney.'),
    (cinema, 'Ki reyalizatè ki te fè "Pulp Fiction"?', 'Steven Spielberg', 'Quentin Tarantino', 'Martin Scorsese', 'Christopher Nolan', 'b', 'mwayen', 'Quentin Tarantino te reyalize Pulp Fiction.'),
    (cinema, 'Nan ki fim chante "My Heart Will Go On" ye?', 'Titanic', 'The Bodyguard', 'Dirty Dancing', 'Grease', 'a', 'fasil', 'Celine Dion - My Heart Will Go On se chante Titanic.'),
    (cinema, 'Ki seri televizyon ki pi enpòtan (Game of ___)?', 'Thrones', 'Shadows', 'Death', 'Love', 'a', 'fasil', 'Game of Thrones.'),
    (cinema, 'Ki aktè ki jwe James Bond plis fwa?', 'Sean Connery', 'Roger Moore', 'Pierce Brosnan', 'Daniel Craig', 'b', 'difisil', 'Roger Moore te jwe Bond 7 fwa.'),

    # TEKNOLOJI
    (technologie, 'Ki konpayi ki envante iPhone a?', 'Samsung', 'Apple', 'Google', 'Microsoft', 'b', 'fasil', 'Apple envante iPhone an 2007.'),
    (technologie, 'Ki langaj pwogramasyon ki pi itilize?', 'Java', 'Python', 'JavaScript', 'C++', 'c', 'mwayen', 'JavaScript se lang ki pi itilize sou Web.'),
    (technologie, 'Ki SA (OS) ki pi itilize sou mobil?', 'iOS', 'Android', 'Windows', 'Linux', 'b', 'fasil', 'Android gen plis pase 70% mache mobil.'),
    (technologie, 'Ki konpayi ki fè Windows?', 'Microsoft', 'Apple', 'Google', 'IBM', 'a', 'fasil', 'Microsoft fè Windows.'),
    (technologie, 'Ki SA a Google?', 'Android', 'Google OS', 'Chrome', 'Linux', 'a', 'mwayen', 'Android se sistèm Google.'),
    (technologie, 'Ki langaj Web la?', 'Python', 'HTML/CSS', 'Swift', 'Kotlin', 'b', 'fasil', 'HTML/CSS se langaj Web baz.'),
    (technologie, 'Ki moun ki te envante "World Wide Web"?', 'Tim Berners-Lee', 'Bill Gates', 'Steve Jobs', 'Al Gore', 'a', 'mwayen', 'Tim Berners-Lee envante Web an 1989.'),
    (technologie, 'Ki konpayi ki fè jwèt Pokémon?', 'Sony', 'Nintendo', 'Sega', 'Microsoft', 'b', 'fasil', 'Nintendo fè Pokémon.'),
    (technologie, 'Ki platform ki pi gwo (Facebook/Insta/WhatsApp se ___)?', 'Apple', 'Meta', 'Google', 'Amazon', 'b', 'mwayen', 'Meta posede Facebook, Instagram, WhatsApp.'),
    (technologie, 'Ki langaj pou "Intelligence Artificielle" anpil?', 'Python', 'R', 'Java', 'C#', 'a', 'mwayen', 'Python se lang prensipal pou AI/ML.'),

    # PWOVÈB
    (proverbes, "Ki pwovèb ki di 'Men anpil, chay pa lou'?", 'Sekou', 'Inite', 'Pati', 'Kolektivite', 'b', 'mwayen', 'Sa vle di lè n ansanm, tout bagay pi fasil.'),
    (proverbes, 'Ravèt pa janm gen rezon devan poul (sa vle di?)', 'Petit pa ka bat gran', 'Ravèt pa bon', 'Poul se lènmi ravèt', 'Fòs toujou gen rezon', 'd', 'mwayen', 'Sa vle di moun ki gen plis pouvwa toujou gen rezon.'),
    (proverbes, 'Dèyè mòn, gen mòn (sa vle di?)', 'Ayiti gen anpil mòn', 'Toujou gen plis', 'Mòn yo bèl', 'Pa janm kite', 'b', 'fasil', 'Toujou gen plis bagay apre sa w konnen an.'),
    (proverbes, 'Kreyòl pale, kreyòl konprann (sa vle di?)', 'Pale kreyòl sèlman', 'Pale klè pou tout moun konprann', 'Kreyòl se yon lang', 'Pa pale anpil', 'b', 'mwayen', 'Pale klè pou tout moun ka konprann mesaj la.'),
    (proverbes, 'Woch nan dlo pa konnen doulè woch nan solèy (sa vle di?)', 'Chak moun gen pwoblèm pa yo', 'Woch yo pa menm', 'Dlo ak solèy pa bon', 'Woch nan dlo pi fre', 'a', 'difisil', 'Chak moun ap soufri, men chak gen pwòp doulè pa yo.'),
    (proverbes, 'Piti piti, zwazo fè nich li (sa vle di?)', 'Avèk pasians', 'Zwazo piti fè ti nich', 'Piti se bèl', 'Tout bagay pran tan', 'a', 'mwayen', 'Avèk pasians ak tan, ou ka reyisi.'),
    (proverbes, 'Se nan mal la moun konnen bon la (sa vle di?)', 'Mal la pi bon', 'Se aprè malè w konprann', 'Bon ak mal se menm', 'Pa fè mal', 'b', 'mwayen', 'Se lè w nan malè w apresye bon moman yo.'),
    (proverbes, 'Bay kou bliye, pote mak sonje (sa vle di?)', 'Moun ki fè mal bliye, moun ki soufri sonje', 'Pa bay kou', 'Kou yo pa grav', 'Pote mak se bèl', 'a', 'fasil', 'Moun ki fè mal souvan bliye, men moun ki soufri pa janm bliye.'),
    (proverbes, 'Lang pa gen zo, men li ka kase zo (sa vle di?)', 'Pawòl fè mal', 'Lang mou', 'Zo solid', 'Pa pale anpil', 'a', 'fasil', 'Pawòl ka fè plis mal pase fòs fizik.'),
    (proverbes, 'Sa k te soti nan jaden an, se li k ap peri nan dife a (sa vle di?)', 'Chak bagay gen fen li', 'Jaden boule', 'Dife se danje', 'Pa kite manje', 'a', 'difisil', 'Chak bagay fini kote li dwe fini.'),

    # LOJI RAPID
    (logique, 'Si 2 + 2 = 4, ki sa 3 + 3?', '5', '6', '7', '8', 'b', 'fasil', '3 + 3 = 6.'),
    (logique, 'Ki nimewo ki vini apre 9?', '10', '8', '11', '9', 'a', 'fasil', 'Se 10.'),
    (logique, 'Ki sifas yon kare ki gen 3m chak kote?', '6m²', '9m²', '12m²', '15m²', 'b', 'mwayen', '3 x 3 = 9 m².'),
    (logique, 'Si yon moun fèt 1 janvye 1990, ki laj li an 2026?', '34', '35', '36', '37', 'c', 'fasil', '2026 - 1990 = 36.'),
    (logique, 'Ki pati nan yon sèk ki pi long?', 'Radyon', 'Dyamèt', 'Sikonferans', 'Kòd', 'c', 'mwayen', 'Sikonferans se toupatou nan sèk la.'),
    (logique, 'Ki non pou yon triyang ki gen 3 kote egal?', 'Izosèl', 'Ekilateral', 'Skalen', 'Dwat', 'b', 'mwayen', 'Triyang ekilateral gen 3 kote egal.'),
    (logique, 'Si 5 zwazo chita, 2 vole. Konbyen rete?', '2', '3', '5', '7', 'b', 'fasil', '5 - 2 = 3 zwazo rete.'),
    (logique, 'Ki fraksyon ki egal a 0.5?', '1/4', '1/2', '3/4', '2/3', 'b', 'fasil', '1/2 = 0.5.'),
    (logique, 'Ki resipwòk (inverse) 4?', '1/2', '1/4', '4', '0', 'b', 'mwayen', 'Resipwòk 4 se 1/4.'),
    (logique, 'Si A > B ak B > C, ki sa A gen rapò ak C?', 'A = C', 'A < C', 'A > C', 'Pa konekte', 'c', 'mwayen', 'Si A > B > C, alò A > C.'),
]

for cat, text, a, b, c, d, correct, diff, expl in questions:
    q_category = cat
    Question.objects.get_or_create(
        text=text,
        defaults={
            'category': q_category,
            'option_a': a,
            'option_b': b,
            'option_c': c,
            'option_d': d,
            'correct_answer': correct,
            'difficulty': diff,
            'explanation': expl,
        }
    )

total = Question.objects.count()
print(f'✅ Seed konplete! {total} kesyon te kreye nan {Category.objects.count()} kategori.')
