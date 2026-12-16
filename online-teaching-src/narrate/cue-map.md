# Cue map: what each line's picture shows

Written by `python screens.py`. Each spoken line gets one 1280x720 picture of the real page. Lines marked **guess** were matched from a loose cue and are worth a look in `shots/`. To change one, add it to `screens.json` (see README.md), then run `python screens.py <script number>`.

## 1. Home (`walkthrough-index`)

| Line | Starts | Cue(s) | Picture | Notes |
|---|---|---|---|---|
| 1-01 | Hi, I'm Justin Lewis. I teach English... | Open index.html. Start with the top of the page showing your photo. | index.html, top of page | **exact** |
| 1-02 | This portfolio is about the part of... | (none: stays as before) | index.html, top of page | **exact** |
| 1-03 | I keep my online classes personal with... | Scroll to "Who I am and what I teach." | index.html, top of page | **guess**: heading "Who I am and what I teach" not found on index.html; showing the top of the page |
| 1-04 | There are three courses here. ENGL&101 is... | Scroll to the three course cards. Pause on each. | index.html, top of page | **guess**: heading "Three courses" not found on index.html; showing the top of the page |
| 1-05 | I've taught thirty-seven asynchronous sections at Olympic... | Scroll to "The basics." | index.html, top of page | **guess**: heading "The basics" not found on index.html; showing the top of the page |
| 1-06 | With ten minutes, I'd start with my... | Scroll to "Where would you like to go?" | index.html, top of page | **guess**: heading "Where would you like to go?" not found on index.html; showing the top of the page |
| 1-07 | Thanks for taking a look.... | (none: stays as before) | index.html, top of page | **exact** |

## 2. Philosophy (`walkthrough-philosophy`)

| Line | Starts | Cue(s) | Picture | Notes |
|---|---|---|---|---|
| 2-01 | When I'm never in the room with... | Open philosophy.html at the top. | philosophy.html, top of page | **exact** |
| 2-02 | I was a first-generation college student who... | Scroll to "Where this comes from." | philosophy.html, top of page | **guess**: heading "Where this comes from" not found on philosophy.html; showing the top of the page |
| 2-03 | Every week has one overview page that... | Scroll to "How a week is set up." | philosophy.html, top of page | **guess**: heading "How a week is set up" not found on philosophy.html; showing the top of the page |
| 2-04 | On Monday and Thursday mornings I go... | Scroll to "Checking in on students." | philosophy.html, top of page | **guess**: heading "Checking in on students" not found on philosophy.html; showing the top of the page |
| 2-05 | Students see the rubric before they start,... | Scroll to "Rubrics and my comments." | philosophy.html, top of page | **guess**: heading "Rubrics and my comments" not found on philosophy.html; showing the top of the page |
| 2-06 | Most of what I do about equity... | Scroll to "Course policies and equity." | philosophy.html, heading "Course policies and equity" | **exact** |
| 2-07 | My rules on AI differ by course.... | Scroll to "AI in my courses." | philosophy.html, heading "AI in my courses" | **exact** |
| 2-08 | Finally, as English coordinator I work on... | Scroll to the last section. | philosophy.html, heading "Where my administrative work fits" | **override**: override from screens.json |

## 3. Course tour (`walkthrough-course-tour`)

| Line | Starts | Cue(s) | Picture | Notes |
|---|---|---|---|---|
| 3-01 | I'm going to take you through some... | Open course-tour.html at the top. For each exhibit, click through to the exhibit page, talk, and come back. | course-tour.html, top of page | **exact** |
| 3-02 | I'll start with the first page a... | Click "Welcome to ENGL&102." Scroll slowly down the page while you talk. / Pause on the five tasks. | exhibits/welcome-eng102.html, top of page | **exact** |
| 3-03 | ENGL&102 students interview and survey real people,... | Return. Click "Informed Consent Plan." Scroll to the rubric. / Point to the rubric. | exhibits/asg-consent.html, heading "Rubric" | **exact** |
| 3-04 | Now ENGL&101. This is the start page... | Return. Click "Course overview and start here." / Scroll. | exhibits/start-eng101.html, top of page | **exact** |
| 3-05 | In Week 1, I introduce rhetoric with... | Click "Week 1: Rhetoric, dissent, and your own examples." | exhibits/week1-eng101.html, top of page | **exact** |
| 3-06 | Last, ENGL&235. Students pick an object, decide... | Return. Click "User Manual." / Scroll to the rubric. | exhibits/asg-manual.html, heading "Rubric" | **exact** |
| 3-07 | To see how I stay in touch... | Return to the top of the course tour page. | course-tour.html, top of page | **exact** |

## 4. Being present (`walkthrough-rsi`)

| Line | Starts | Cue(s) | Picture | Notes |
|---|---|---|---|---|
| 4-01 | The federal definition of regular and substantive... | Open rsi.html. | rsi.html, top of page | **exact** |
| 4-02 | I built this plan for my two... | (none: stays as before) | rsi.html, top of page | **exact** |
| 4-03 | Before the quarter, I set up an... | Scroll to "Before the quarter." | rsi.html, heading "Before the quarter" | **exact** |
| 4-04 | During the quarter, on Monday and Thursday... | Scroll to "During the quarter." | rsi.html, heading "During the quarter" | **exact** |
| 4-05 | That plan also promises weekly announcements, and... | (none: stays as before) | rsi.html, heading "During the quarter" | **exact** |
| 4-06 | The table matches each of the federal... | Scroll to the table. Move the cursor down each row as you speak. | rsi.html, table | **exact** |
| 4-07 | If your team would like the whole... | Scroll to the note at the bottom. | rsi.html, top of page | **guess**: "the note at the bottom" read as heading "Next"; heading "Next" not found on rsi.html; showing the top of the page |

## 5. Feedback (`walkthrough-feedback`)

| Line | Starts | Cue(s) | Picture | Notes |
|---|---|---|---|---|
| 5-01 | When I can't see a student, the... | Open feedback.html. | feedback.html, top of page | **exact** |
| 5-02 | This is a comment of the kind... | Scroll to the sample comment. | feedback.html, heading "A sample comment" | **exact** |
| 5-03 | I put the rubric up front so... | Scroll to "Rubrics, as students see them." Open one rubric exhibit, such as the Informed Consent Plan, then return. | exhibits/asg-consent.html, heading "Rubric" | **guess**: 'Open one rubric exhibit': shows the first one (the consent plan), at its rubric, and stays there for the whole paragraph; override to show the five cards instead |
| 5-04 | I create a Google Doc for each... | Scroll to "Google Docs and Process Replay." | feedback.html, heading "Google Docs and Process Replay" | **exact** |
| 5-05 | In ENGL&102 I restrict generative AI, with... | Scroll to "AI policy." | feedback.html, heading "AI policy" | **exact** |
| 5-06 | In Fall 2025 I returned most Project... | Scroll to "Recorded feedback." | feedback.html, heading "Recorded feedback" | **exact** |

## 6. Access and inclusion (`walkthrough-design-accessibility`)

| Line | Starts | Cue(s) | Picture | Notes |
|---|---|---|---|---|
| 6-01 | I design my courses so students don't... | Open design-accessibility.html. | design-accessibility.html, top of page | **exact** |
| 6-02 | I made short instructional videos for ENGL&101... | Scroll to the first video. Play about ten seconds of it with the sound on, then turn the sound off and show the captions. / Click the transcript. | design-accessibility.html, video | **guess**: nothing on design-accessibility.html matches the click "transcript"; picture left as it was |
| 6-03 | This is the syllabus tour that ENGL&101... | Scroll to the second and third videos. | design-accessibility.html, video #2 | **guess**: "the second and third videos" read as video #2 |
| 6-04 | In ENGL&235, accessibility is also a subject.... | Scroll to "Accessibility as a subject." | design-accessibility.html, heading "Accessibility as a subject" | **exact** |
| 6-05 | For inclusion, I write the extension policy... | Scroll to "Inclusion." | design-accessibility.html, heading "Inclusion" | **exact** |
| 6-06 | My assignment sheets begin with the task,... | Click the Project One card and scroll the top of the sheet. | exhibits/asg-project1.html, top of page | **guess**: click "Project One card" matched the card "Project One: Research Site Proposal" |
| 6-07 | Here's what one student said about the... | Return and scroll to the student comments. | design-accessibility.html, top of page | **guess**: "the student comments" read as heading "What students have said"; heading "What students have said" not found on design-accessibility.html; showing the top of the page |

## 7. Syllabi (`walkthrough-syllabi`)

| Line | Starts | Cue(s) | Picture | Notes |
|---|---|---|---|---|
| 7-01 | In an asynchronous course the syllabus also... | Open syllabi.html, then click through to the ENGL&102 syllabus. | syllabi/engl102.html, top of page | **guess**: click "ENGL&102 syllabus" matched the card "Composition II" |
| 7-02 | This is my Fall 2026 ENGL&102 syllabus,... | Scroll down the syllabus slowly. / Pause at the schedule. | syllabi/engl102.html, top of page | **exact** |
| 7-03 | There's a video tour of my ENGL&101... | Return to the Syllabi page and scroll to the last section. | syllabi.html, the last h2 section | **guess**: "the last section" read as the last h2 section |

## 8. What students say (`walkthrough-evidence`)

| Line | Starts | Cue(s) | Picture | Notes |
|---|---|---|---|---|
| 8-01 | Students wrote about a hundred and forty... | Open evidence.html. / Scroll to the quotes. | evidence.html, heading "In their words" | **exact** |
| 8-02 | The numbers are Olympic course evaluations from... | Scroll to "In the numbers." | evidence.html, heading "In the numbers" | **exact** |
| 8-03 | For the items that make sense in... | (none: stays as before) | evidence.html, heading "In the numbers" | **exact** |
| 8-04 | Thirteen of the twenty-eight sections had fewer... | (none: stays as before) | evidence.html, heading "In the numbers" | **exact** |
| 8-05 | The two tables below list every item... | Open one of the two tables. | evidence.html, details | **guess**: 'Open one of the two tables': opens the first drop-down table (the online/hybrid comparison) |

## 9. Record (`walkthrough-record`)

| Line | Starts | Cue(s) | Picture | Notes |
|---|---|---|---|---|
| 9-01 | I've completed three online-teaching certifications through Olympic's... | Open record.html. | record.html, top of page | **exact** |
| 9-02 | I've taught thirty-seven online asynchronous sections at... | Scroll to the table. | record.html, table | **exact** |
| 9-03 | I also teach ENG 302 Technical Communication... | Scroll to WWU. | record.html, heading "Teaching at Western Washington" | **exact** |
| 9-04 | As English coordinator I work on placement... | Scroll to program work. | record.html, heading "Program work" | **exact** |
| 9-05 | I received the Noonan Outstanding Faculty Award... | Scroll to awards and grants. | record.html, heading "Awards" | **exact** |
| 9-06 | The Zine Archive holds zines from my... | Scroll to the Zine Archive. | record.html, heading "The Zine Archive" | **exact** |

## 10. CV (`walkthrough-cv`)

| Line | Starts | Cue(s) | Picture | Notes |
|---|---|---|---|---|
| 10-01 | My full CV is here as a... | Open cv.html. | cv.html, top of page | **exact** |
| 10-02 | My PhD is in Composition and Cultural... | Scroll to the summary. | cv.html, heading "Summary" | **exact** |
| 10-03 | I teach and research academic writing, first-year... | (none: stays as before) | cv.html, heading "Summary" | **exact** |
| 10-04 | Among my recent publications, there's an article... | Scroll to the embedded PDF. Scroll to the publications. | cv.html, iframe | **guess**: "the publications" read as iframe |
| 10-05 | Thanks for watching, and my email is... | (none: stays as before) | cv.html, iframe | **exact** |
