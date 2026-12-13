## State
Backend complete (133 tests). Frontend: 6A verified; 6B and 6C delivered, verification pending.
6C files: i18n/LanguageContext.tsx (study/qa/eval/verdict/ask keys), components/{EvaluationResult,AskBox,QuestionSession}.tsx, pages/DocumentPage.tsx (real study page).
DevCheck.tsx is still TEMPORARY. Landing page has no link into the app yet.
After an evaluation the backend stores the attempt; progress is not shown anywhere in the UI yet.

## Exact next step
Get the user's 6B + 6C checklist results (including the out-of-scope test and Hindi test). If OK, deliver Batch 6D:
Weak topics page (GET /documents/{id}/weak-topics + progress; provisional topics labelled clearly, never "weak"), Practice workspace
(POST /practice/weak-topic, then QuestionSession reuse, then show updated progress), progress summary on Dashboard/DocumentPage,
landing page CTA ("Start" -> /dashboard), responsive check, remove DevCheck and its route.