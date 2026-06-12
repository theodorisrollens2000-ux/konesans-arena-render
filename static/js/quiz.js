let currentScore = 0;
let timerInterval = null;
let isAnswered = false;
let timeLeft = 30;

function getSessionId() {
    const container = document.querySelector('.quiz-container');
    return container ? container.dataset.sessionId : null;
}

function getChallengeCode() {
    const container = document.querySelector('.quiz-container');
    return container ? container.dataset.challengeCode : null;
}

function isChallenge() {
    return !!getChallengeCode();
}

function getTimeLimit() {
    const container = document.querySelector('.quiz-container');
    const configured = container ? parseInt(container.dataset.timeLimit, 10) : 30;
    return Number.isFinite(configured) && configured > 0 ? configured : 30;
}

function setTimeLimit(limit) {
    const resolved = Number.isFinite(parseInt(limit, 10)) && parseInt(limit, 10) > 0 ? parseInt(limit, 10) : 30;
    const container = document.querySelector('.quiz-container');
    if (container) container.dataset.timeLimit = resolved;
    const timerText = document.getElementById('timer-text');
    if (timerText) timerText.textContent = resolved;
    return resolved;
}

function getBaseApiPath() {
    const sessionId = getSessionId();
    if (isChallenge()) {
        const code = getChallengeCode();
        return `/challenge/${code}/api`;
    }
    return '/api';
}

function startTimer(limit = null) {
    const duration = setTimeLimit(limit || getTimeLimit());
    timeLeft = duration;
    isAnswered = false;
    const timerFill = document.getElementById('timer-fill');
    const timerText = document.getElementById('timer-text');
    timerFill.style.width = '100%';
    timerFill.className = 'timer-fill';
    timerText.textContent = timeLeft;
    timerText.className = 'timer-text';

    if (timerInterval) clearInterval(timerInterval);
    timerInterval = setInterval(() => {
        timeLeft--;
        const pct = (timeLeft / duration) * 100;
        timerFill.style.width = pct + '%';
        timerText.textContent = timeLeft;

        if (timeLeft <= 10) {
            timerFill.className = 'timer-fill warning';
            timerText.className = 'timer-text warning';
        }
        if (timeLeft <= 5) {
            timerFill.className = 'timer-fill danger';
            timerText.className = 'timer-text danger';
        }

        if (timeLeft <= 0) {
            clearInterval(timerInterval);
            handleTimeout();
        }
    }, 1000);
}

function handleTimeout() {
    if (isAnswered) return;
    isAnswered = true;
    disableOptions();
    const currentQ = getCurrentQuestionId();
    if (currentQ) {
        submitAnswer(currentQ, '');
    }
}

function getCurrentQuestionId() {
    const quizContainer = document.querySelector('.quiz-container');
    return quizContainer ? parseInt(quizContainer.dataset.currentQuestionId) : null;
}

function setCurrentQuestionId(id) {
    const quizContainer = document.querySelector('.quiz-container');
    if (quizContainer) quizContainer.dataset.currentQuestionId = id;
}

function updateProgress(index, total) {
    const pct = ((index) / total) * 100;
    const bar = document.getElementById('progress-bar');
    if (bar) bar.style.width = pct + '%';
    const qIndex = document.getElementById('q-index');
    if (qIndex) qIndex.textContent = index + 1;
}

function updateScore(score) {
    const el = document.getElementById('score');
    if (el) el.textContent = score;
}

function disableOptions() {
    document.querySelectorAll('.option-btn').forEach(b => b.disabled = true);
}

function enableOptions() {
    document.querySelectorAll('.option-btn').forEach(b => b.disabled = false);
}

function selectOption(btn) {
    if (isAnswered) return;
    isAnswered = true;
    clearInterval(timerInterval);

    document.querySelectorAll('.option-btn').forEach(b => b.classList.remove('selected'));
    btn.classList.add('selected');
    disableOptions();

    const selected = btn.dataset.key;
    const questionId = getCurrentQuestionId();
    submitAnswer(questionId, selected);
}

function selectOptionChallenge(btn) {
    if (isAnswered) return;
    isAnswered = true;
    clearInterval(timerInterval);

    document.querySelectorAll('.option-btn').forEach(b => b.classList.remove('selected'));
    btn.classList.add('selected');
    disableOptions();

    const selected = btn.dataset.key;
    const questionId = getCurrentQuestionId();
    submitChallengeAnswer(questionId, selected);
}

function scoreLine(data) {
    if (!data || data.points_awarded === undefined || data.question_points === undefined) return '';
    const answeredIn = data.answered_in !== undefined ? ` • ${data.answered_in}s` : '';
    if (data.correct) return `+${data.points_awarded}/${data.question_points} pwen${answeredIn}`;
    return `0/${data.question_points} pwen${answeredIn}`;
}

function showFeedback(isCorrect, correctAnswer, explanation, scoreMeta = null) {
    const overlay = document.getElementById('feedback-overlay');
    const icon = document.getElementById('feedback-icon');
    const text = document.getElementById('feedback-text');
    const expl = document.getElementById('feedback-explanation');
    const nextBtn = document.getElementById('next-btn');

    overlay.style.display = 'flex';

    if (isCorrect) {
        icon.textContent = '✅';
        text.textContent = 'Kòrèk!';
        text.style.color = '#06D6A0';
    } else {
        icon.textContent = '❌';
        text.textContent = `Repons se: ${correctAnswer.toUpperCase()}`;
        text.style.color = '#EF476F';
    }
    const scoring = scoreLine(scoreMeta);
    expl.textContent = scoring ? `${scoring}${explanation ? ' — ' + explanation : ''}` : (explanation || '');

    // Show correct answer on options
    document.querySelectorAll('.option-btn').forEach(btn => {
        if (btn.dataset.key === correctAnswer) {
            btn.classList.add('correct');
        }
        if (btn.classList.contains('selected') && btn.dataset.key !== correctAnswer) {
            btn.classList.add('wrong');
        }
    });
}

function submitAnswer(questionId, answer) {
    const sessionId = getSessionId();
    fetch(`/api/submit/${sessionId}/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCSRFToken() },
        body: JSON.stringify({ question_id: questionId, answer: answer })
    })
    .then(r => r.json())
    .then(data => {
        if (isChallenge()) {
            handleChallengeResponse(data);
        } else {
            handleResponse(data);
        }
    });
}

function submitChallengeAnswer(questionId, answer) {
    const code = getChallengeCode();
    const sessionId = getSessionId();
    fetch(`/challenge/${code}/api/submit/${sessionId}/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCSRFToken() },
        body: JSON.stringify({ question_id: questionId, answer: answer })
    })
    .then(r => r.json())
    .then(data => handleChallengeResponse(data));
}

function handleResponse(data) {
    if (data.correct !== undefined) {
        if (typeof data.score === 'number') currentScore = data.score;
        else if (data.correct) currentScore++;
        updateScore(currentScore);
        showFeedback(data.correct, data.correct_answer, data.explanation, data);
    }
    if (data.done) {
        document.getElementById('next-btn').onclick = () => {
            window.location.href = data.redirect;
        };
    } else {
        document.getElementById('next-btn').onclick = () => {
            loadNextQuestion(data.next_question, data.question_index, data.total);
        };
    }
}

function handleChallengeResponse(data) {
    if (data.correct !== undefined) {
        if (typeof data.score === 'number') currentScore = data.score;
        else if (data.correct) currentScore++;
        updateScore(currentScore);
        showFeedback(data.correct, data.correct_answer, data.explanation, data);
    }
    if (data.done) {
        document.getElementById('next-btn').onclick = () => {
            window.location.href = data.redirect;
        };
    } else {
        document.getElementById('next-btn').onclick = () => {
            loadNextQuestion(data.next_question, data.question_index, data.total);
        };
    }
}

function loadNextQuestion(qData, index, total) {
    document.getElementById('feedback-overlay').style.display = 'none';
    document.querySelectorAll('.option-btn').forEach(b => {
        b.className = 'option-btn';
        b.disabled = false;
    });

    document.getElementById('question-text').textContent = qData.text;
    const options = qData.options;
    const btns = document.querySelectorAll('.option-btn');
    btns.forEach((btn, i) => {
        if (options[i]) {
            btn.dataset.key = options[i].key;
            btn.querySelector('.option-key').textContent = options[i].key.toUpperCase();
            btn.querySelector('.option-text').textContent = options[i].text;
        }
    });

    setCurrentQuestionId(qData.id);
    updateProgress(index, total);
    startTimer(qData.time_limit);
}

function getCSRFToken() {
    const name = 'csrftoken';
    const cookies = document.cookie.split(';');
    for (let c of cookies) {
        c = c.trim();
        if (c.startsWith(name + '=')) {
            return decodeURIComponent(c.substring(name.length + 1));
        }
    }
    return '';
}

document.addEventListener('DOMContentLoaded', function() {
    const quizContainer = document.querySelector('.quiz-container');
    if (quizContainer) {
        const firstText = document.getElementById('question-text');
        if (firstText) {
            setCurrentQuestionId(parseInt(quizContainer.dataset.questionId) || 0);
        }
        startTimer();
    }

    const menuToggle = document.querySelector('.mobile-menu-toggle');
    const mobileNav = document.querySelector('.mobile-nav-panel');

    if (menuToggle && mobileNav) {
        const closeMenu = () => {
            menuToggle.classList.remove('is-open');
            menuToggle.setAttribute('aria-expanded', 'false');
            mobileNav.classList.remove('is-open');
            mobileNav.hidden = true;
        };

        const openMenu = () => {
            menuToggle.classList.add('is-open');
            menuToggle.setAttribute('aria-expanded', 'true');
            mobileNav.hidden = false;
            mobileNav.classList.add('is-open');
        };

        menuToggle.addEventListener('click', event => {
            event.stopPropagation();
            if (menuToggle.classList.contains('is-open')) {
                closeMenu();
            } else {
                openMenu();
            }
        });

        mobileNav.addEventListener('click', event => {
            event.stopPropagation();
        });

        mobileNav.querySelectorAll('a').forEach(link => {
            link.addEventListener('click', closeMenu);
        });

        document.addEventListener('click', event => {
            if (!mobileNav.hidden && !mobileNav.contains(event.target) && !menuToggle.contains(event.target)) {
                closeMenu();
            }
        });

        document.addEventListener('keydown', event => {
            if (event.key === 'Escape') {
                closeMenu();
            }
        });

        window.addEventListener('resize', () => {
            if (window.innerWidth > 1060) {
                closeMenu();
            }
        });
    }
});
