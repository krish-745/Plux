# Plux product captures

All captures: real running app (local FastAPI + Next dev, dark theme), synthetic data only. Captured at the equivalent of a 1280x800 window at 125% browser zoom (Chromium viewport 1024x640 CSS px, deviceScaleFactor 2.5), so stills are 2560x1600 and the UI is 25% larger relative to the frame. Student ids S037, N01, C011, S013 are synthetic demo students.

## Stills (2560x1600) and crops (all at least 1200 px wide)
- transcript_confirm.png / _crop.png: transcript import review table (You > Record > Add a term). Ten parsed rows; the last two are flagged in text ("Not in our course list", "Grade not recognised"). Known product bug visible: the course-code and credit inputs render white text on a white field, so the codes are unreadable.
- board.png / _crop.png: Plan > Today, the trail board with chalk (not yet proven) creature cards.
- chat_change.png / _crop.png: Plux chat panel proposing a plan change (7 to 5 study hours) with Approve / Not now.
- proof.png / _crop.png: proof lesson, "What does factorial(4) return?" with the That's wrong / Looks right choices.
- cards.png / _crop.png: Recursion skill card in colour next to the chalk and in-progress states.
- admin_replan.png / _crop.png: admin "Hours a week" edit and the re-plan result. Contains the label "Plan version 5 -> 6".
- time_machine.png / _crop.png: admin time machine after +1/+3/+7 days and a strong quiz. Contains calendar dates in body text ("Mon 23 Nov") and a toast naming the sample persona "Riya" (outside the crop).
- rooms.png / _crop.png: Arena rooms (practice interview, pitch, viva).
- planner.png / _crop.png: semester planner with sample/preview labels.

## Loops (H.264 yuv420p faststart .mp4, VP9 .webm, _poster.png at 2560x1600)
Frames are captured at 1024x640 CSS px and upscaled to 2560x1600 (headless screencast does not return device-pixel frames), so video text is softer than the stills.
- transcript_confirm: upload, rows appear (wait cut out), fix flagged grade, drop unknown course, Confirm, "Saved 8 rows". 7.6 s, sped up 1.65x.
- chat_change: ask Plux to plan 5 hours, proposal appears (model wait cut), Approve, "Done. Your plan has moved." 7.9 s.
- admin_replan: weekly hours 8 to 4, Save, week re-plans. 4.6 s. Shows "Plan version" text.
- proof: practice step, Plux gives a wrong answer, learner taps That's wrong, "Caught it." 8.0 s.
- time_machine: +1/+3/+7 days, strong quiz. About 7 s, sped up 1.8x. Shows dates and the "Riya" toast.

Not captured: onboarding upload step (autopilot skips it), board chalk-to-colour loop.
