import { expect, test } from "@playwright/test";
import { execFileSync } from "node:child_process";
import path from "node:path";

const repoRoot = path.resolve(__dirname, "../../..");
const pythonPath = path.join(repoRoot, ".venv/bin/python");

function manage(args: string[]) {
  execFileSync(pythonPath, ["manage.py", ...args], {
    cwd: repoRoot,
    stdio: "inherit",
  });
}

function runDjangoShell(code: string) {
  execFileSync(pythonPath, ["manage.py", "shell", "-c", code], {
    cwd: repoRoot,
    stdio: "inherit",
  });
}

function grantOrganizerAccess(username: string) {
  runDjangoShell(`
from datetime import timedelta
from decimal import Decimal
from django.contrib.auth.models import User
from django.utils import timezone
from quiz.models import Category, OrganizerProfile, OrganizerSubscription, Question, SubscriptionPlan

user = User.objects.get(username=${JSON.stringify(username)})
profile, _ = OrganizerProfile.objects.get_or_create(user=user)
profile.credit_balance = 5
profile.save(update_fields=["credit_balance"])

plan, _ = SubscriptionPlan.objects.update_or_create(
    name="E2E Premium",
    defaults={
        "price_per_month": Decimal("0"),
        "max_matches_per_month": 20,
        "max_participants_per_match": 50,
        "max_questions_per_match": 10,
        "timer_customizable": True,
        "import_excel": True,
        "collect_email_phone": True,
        "public_ranking": True,
        "export_results": True,
        "organizer_logo": True,
        "question_bank": True,
        "random_questions": True,
        "anti_cheat": True,
        "sponsor_page": True,
        "winner_certificate": True,
        "pdf_report": True,
        "stats_dashboard": True,
        "priority_support": True,
        "full_branding": False,
        "description": "Plan lokal pou E2E.",
        "is_active": True,
    },
)
OrganizerSubscription.objects.update_or_create(
    organizer=profile,
    plan=plan,
    defaults={
        "start_date": timezone.now() - timedelta(days=1),
        "end_date": timezone.now() + timedelta(days=30),
        "auto_renew": False,
        "payment_verified": True,
    },
)

category, _ = Category.objects.update_or_create(
    slug="e2e-konesans",
    defaults={"name": "E2E Konesans", "description": "Kesyon pou flow E2E.", "icon": "T"},
)
Question.objects.filter(category=category, text__startswith="E2E kesyon ").delete()
for index in range(1, 7):
    Question.objects.create(
        category=category,
        text=f"E2E kesyon {index}",
        option_a="Bon repons",
        option_b="Move repons B",
        option_c="Move repons C",
        option_d="Move repons D",
        correct_answer="a",
        difficulty="fasil",
        points=20,
    )
`);
}

test.beforeAll(() => {
  manage(["migrate", "--noinput"]);
});

test("register -> login -> create match -> join -> approve -> play -> result", async ({ page }) => {
  const stamp = Date.now();
  const username = `e2e_${stamp}`;
  const password = "test12345";
  const matchTitle = `E2E Match ${stamp}`;
  const playerName = `Jwe E2E ${stamp}`;

  await page.goto("/register?next=/app/matches/new");
  await page.getByRole("textbox", { name: /non itilizatè/i }).fill(username);
  await page.getByRole("textbox", { name: /nimewo telefòn/i }).fill(`509${String(stamp).slice(-8)}`);
  await page.getByRole("textbox", { name: /email/i }).fill(`${username}@example.com`);
  await page.locator('input[name="password"]').fill(password);
  await page.locator('input[name="password2"]').fill(password);
  await page.getByTestId("register-submit").click();
  await page.waitForURL((url) => url.pathname === "/app/matches/new");

  grantOrganizerAccess(username);
  await page.evaluate(() => localStorage.clear());

  await page.goto("/login?next=/app/matches/new");
  await page.getByRole("textbox", { name: /non itilizatè/i }).fill(username);
  await page.locator('input[name="password"]').fill(password);
  await page.getByTestId("login-submit").click();
  await page.waitForURL((url) => url.pathname === "/app/matches/new");

  await page.locator('input[name="title"]').fill(matchTitle);
  await page.locator('select[name="theme"]').selectOption("general");
  const categoryValue = await page
    .locator('select[name="categoryId"] option')
    .filter({ hasText: "E2E Konesans" })
    .first()
    .getAttribute("value");
  expect(categoryValue).toBeTruthy();
  await page.locator('select[name="categoryId"]').selectOption(categoryValue ?? "");
  await page.locator('textarea[name="description"]').fill("Flow E2E pou verifye tout chemen jwè a.");
  await page.locator('input[name="scheduledAt"]').fill("2026-12-15T12:00");
  await page.locator('input[name="registrationEndDate"]').fill("2026-12-15T11:30");
  await page.locator('input[name="maxParticipants"]').fill("8");
  await page.locator('input[name="totalQuestions"]').fill("3");
  await page.locator('input[name="timePerQuestion"]').fill("5");
  await page.locator('input[name="quizDurationMinutes"]').fill("2");
  await page.locator('input[name="resultsDelayMinutes"]').fill("0");
  await page.locator('input[name="entryFee"]').fill("0");
  await page.getByTestId("create-match-submit").click();
  await page.waitForURL((url) => (
    url.pathname.startsWith("/app/matches/") && url.pathname !== "/app/matches/new"
  ));
  const slug = new URL(page.url()).pathname.split("/").filter(Boolean).at(-1);
  expect(slug).toBeTruthy();

  await page.goto(`/matches/${slug}`);
  await page.locator('input[name="playerName"]').fill(playerName);
  await page.locator('input[name="phone"]').fill("50930000000");
  await page.locator('input[name="email"]').fill(`${username}.player@example.com`);
  await page.getByTestId("public-register-submit").click();
  await expect(page).toHaveURL(/\/matches\/[^/]+\/confirmation\/[^/]+/);
  const confirmationUrl = page.url();

  await page.goto(`/app/matches/${slug}`);
  await page.getByTestId("participant-approve").click();
  await expect(page.getByTestId("participant-approve")).toHaveCount(0);
  await page.getByTestId("launch-match").click();
  await expect(page.getByText("Ap dewoule")).toBeVisible();

  await page.goto(confirmationUrl);
  await page.getByRole("link", { name: /jwe kounye a/i }).click();
  await expect(page).toHaveURL(/\/play\/matches\//);
  await page.getByTestId("start-match-play").click();

  for (let index = 0; index < 3; index += 1) {
    await expect(page.getByTestId("answer-option").first()).toBeVisible();
    await page.getByTestId("answer-option").first().click();
    await page.getByTestId("submit-answer").click();
    if (index < 2) {
      await page.getByTestId("continue-answer").click();
    }
  }

  await page.getByRole("link", { name: /wè rezilta mwen/i }).click();
  await expect(page).toHaveURL(/\/results\/matches\//);
  await expect(page.getByText("Rezilta mwen").first()).toBeVisible();
});
