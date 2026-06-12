from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    # Free Quiz
    path('start/', views.start_quiz, name='start_quiz'),
    path('play/<str:session_id>/', views.quiz_play, name='quiz_play'),
    path('api/question/<str:session_id>/', views.get_question_data, name='get_question'),
    path('api/submit/<str:session_id>/', views.submit_answer, name='submit_answer'),
    path('result/<str:session_id>/', views.quiz_result, name='quiz_result'),

    # Leaderboard
    path('classement/', views.leaderboard, name='classement'),

    # Challenges
    path('challenge/new/', views.create_challenge, name='create_challenge'),
    path('challenge/<str:challenge_code>/', views.challenge_accept, name='challenge_accept'),
    path('challenge/<str:challenge_code>/play/<str:session_id>/', views.quiz_play_challenge, name='quiz_play_challenge'),
    path('challenge/<str:challenge_code>/api/question/<str:session_id>/', views.get_challenge_question, name='get_challenge_question'),
    path('challenge/<str:challenge_code>/api/submit/<str:session_id>/', views.submit_challenge_answer, name='submit_challenge_answer'),
    path('challenge/<str:challenge_code>/result/', views.challenge_result, name='challenge_result'),

    # Tournaments
    path('tournoi/', views.tournament_list, name='tournament_list'),
    path('tournoi/<str:slug>/', views.tournament_detail, name='tournament_detail'),
    path('tournoi/<str:slug>/enskripsyon/', views.tournament_register, name='tournament_register'),
    path('tournoi/<str:slug>/paiement/<int:reg_id>/', views.tournament_payment_confirmation, name='tournament_payment_confirmation'),
    path('paiement/moncash/retour/<str:order_id>/', views.moncash_return, name='moncash_return'),
    path('tournoi/<str:slug>/jwe/<str:session_id>/', views.tournament_play, name='tournament_play'),
    path('tournoi/<str:slug>/api/question/<str:session_id>/', views.tournament_get_question, name='tournament_get_question'),
    path('tournoi/<str:slug>/api/submit/<str:session_id>/', views.tournament_submit_answer, name='tournament_submit_answer'),
    path('tournoi/<str:slug>/rezilta/<int:reg_id>/', views.tournament_result, name='tournament_result'),

    # Private Rooms
    path('room/', views.private_room_list, name='room_list'),
    path('room/kreye/', views.private_room_create, name='room_create'),
    path('room/<str:room_id>/options/', views.private_room_addons, name='room_addons'),
    path('room/<str:room_id>/paiement/', views.private_room_payment, name='room_payment'),
    path('room/<str:room_id>/', views.private_room_play_setup, name='room_play_setup'),
    path('room/<str:room_id>/jwe/', views.private_room_play, name='room_play'),
    path('room/<str:room_id>/api/question/', views.room_get_question, name='room_get_question'),
    path('room/<str:room_id>/api/submit/', views.room_submit_answer, name='room_submit_answer'),
    path('room/<str:room_id>/result/', views.room_result, name='room_result'),

    # Player Profile
    path('jwè/<str:player_name>/', views.player_profile, name='player_profile'),

    # Auth
    path('kont/enskri/', views.register, name='register'),

    # Òganizatè Dashboard
    path('match/', views.dashboard, name='dashboard'),
    path('match/kredi/', views.buy_credits, name='buy_credits'),
    path('match/kredi/konfimasyon/', views.credit_pending, name='credit_pending'),
    path('match/abonman/<int:plan_id>/', views.subscribe, name='subscribe'),
    path('match/abonman/konfimasyon/', views.subscription_pending, name='subscription_pending'),
    path('match/kreye/', views.create_match, name='create_match'),
    path('match/<str:slug>/', views.match_detail, name='match_detail'),
    path('match/<str:slug>/patisipan/<int:participant_id>/valid/', views.approve_participant, name='approve_participant'),
    path('match/<str:slug>/patisipan/<int:participant_id>/refize/', views.reject_participant, name='reject_participant'),
    path('match/<str:slug>/lanse/', views.launch_match, name='launch_match'),
    path('match/<str:slug>/jwe/<int:participant_id>/', views.play_match, name='play_match'),
    path('match/<str:slug>/api/question/<int:participant_id>/', views.match_get_question, name='match_get_question'),
    path('match/<str:slug>/api/submit/<int:participant_id>/', views.match_submit_answer, name='match_submit_answer'),
    path('match/<str:slug>/rezilta/<int:participant_id>/', views.match_result, name='match_result'),
    path('jwen/<str:slug>/jwe/<str:token>/', views.play_match_token, name='play_match_token'),
    path('match/<str:slug>/note/', views.rate_organizer, name='rate_organizer'),
    path('match/<str:slug>/export-csv/', views.export_match_csv, name='export_match_csv'),
    path('match/<str:slug>/import-excel/', views.import_participants_excel, name='import_participants_excel'),

    # Join match (public)
    path('jwen/', views.match_list, name='match_list'),
    path('jwen/<str:slug>/', views.join_match, name='join_match'),
]
