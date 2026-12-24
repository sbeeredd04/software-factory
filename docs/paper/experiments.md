# Register of experiments

Every experiment of the [paper](README.md) that had a prediction or a bar written down first, with what came out. The numbers are ours. The scripts, rows and full
write-ups of H7 to H45 are on the research branch `feat/factory-lab-losses` under `docs/research/factory-v2/lab/experiments/`. The results of H45n and everything of H46
and later are not public yet.

**Verdict** is on the claim being tested: held, refuted, or open (mixed, inconclusive, not finished). A held claim is not always good news: H10 predicted a defect of ours.

**Registered** says what an outsider can check:

- `P`: the prediction is public and older than the result.
- `S`: prediction and result became public together, in one squashed or shared commit. The order rests on our word and on a private branch.
- `L`: committed locally before the run. The first time is the registration, the last one the result (UTC, 2026-12-22 to 24; a last time that is earlier than the first falls on the next day). Those commits are not public yet, so the order rests on our word.

Only the five marked `P` meet the usual meaning of *pre-registered*.

## Does the process make better code?

| | Question | Result | Verdict | |
| --- | --- | --- | --- | --- |
| H21 | Does the loop draw more out of the person than other stacks? | 61.8% of the points only the person knows, against 70.6 (plain), 72.5, 75.5 | refuted | S |
| H26 | Are the stalls on wrong "reject" examples fixed? | 7 of 18 runs stalled, then 0 of 18; cost still 2.1x | held for the stalls; the cost fell by 22% where 25 was predicted | S |
| H26b | Does the repaired build ask as well as the others? | 61.8% against 72.5%; 12 of 36 tasks against 20 | refuted | S |
| H26c | Does it ask when it is not told to run alone? | 65.7%; 16 of 36 tasks | refuted | S |
| H28 | Should questions about principles wait until after the task? | 17 of 36 tasks, no such questions in 54 runs | open | S |
| H29 | Do the repairs hold on six new tasks? | 9 of 36 with the questions put off as in H28, 16 without that, 21 plain; the repair of H26 held | refuted | S |
| H30 | Was it only the wording? | 11 of 36 | refuted | S |
| H36 | Can the stop for principles go? | cheaper, but 8 of 36 vague tasks against 16 | refuted | S |
| H37 | Keep the stop only where it helps | partly run, never scored | open | S |
| H38a | Does our loop miss effects on existing features? | 13 of 24 against 16 of 17 for plain, on one of two tasks; the other could not be measured | held | S |
| H38b | Does a sweep of the consequences repair that? | 11 of 11 on that task; on the other one 7 of 12 runs right against 9 before | held on one task | S |
| H39 | Four stacks on six held-out vague tasks | 15, 15, 14, 15 of 36 | open | S |
| H40 | The same with nobody to answer | 9 of 36 in every arm as graded, 10 to 12 without the two broken tests | refuted | S |

Two hidden tests of the set behind H39 and H40 could not pass for any patch. The rows give the results as graded, where nothing else is said. In H21 to H30 a script played the
person, by matching keywords. H31 found that it misses a quarter to a third of the questions; for H29 we checked that the order of the arms stands.

## Does the checking work?

| | Question | Result | Verdict | |
| --- | --- | --- | --- | --- |
| H7 | Do frozen examples judge the change in every language? | no example was written in the runs that should have shown it | refuted | S |
| H8 | Should an example that cannot run fail instead of being skipped? | yes, by replay | held | S |
| H9 | Does the fast lane freeze an example before the code? | 0 of 6 runs | refuted | S |
| H10 | Does the loop rarely reach its own judge? | in 0 of 7 runs | held | S |
| H13 | Is a clean worktree an unfair base for "fails before the change"? | wrong verdict class in 4 of 4 tasks | held | S |
| H15 | Do the agent's own tests on a fair base fail wrong patches? | hardly: under the looser rule 2 of 4 wrong patches pass, and 3 of 4 right ones | open | S |
| H16 | Does running a check command once find the ones that cannot run? | not run | open | S |
| H17 | Do the agent's own tests agree with the hidden ones? | they pass on 19 of 29 right patches | refuted | S |
| H19 | Does throughput you can trust rise with the process? | not run; plain Claude Code alone made no error on the bench | open | S |
| H20 | Does a map of features find breakage elsewhere? | 26 of 54 planted faults through dependents, 54 of 54 with every touched feature (nearly given by the design: that arm always runs the tests of the broken feature, on a map that is right by construction) | held | S |
| H24 | Do check recipes notice that they are out of date? | false alarms on 20% and 47% of commits; no recipe went out of date there, so the noticing itself is not tested | refuted for the false alarms | S |
| H31 to H34 | Is the simulated person in our benches valid? | keyword matching no, one small model no, a majority of three no, a majority of a larger model yes (precision 0.97, recall 0.94) | open, refuted twice, then held | S |
| H41 | Is a check proven on a planted break a better judge? | 17 of 29 right patches kept against 19, one wrong patch less | held, on one patch | S |
| H45a to c | The same on more material; is a verdict bound to its patch? | a) 6 of 11 test commands fail when they should, 0 of 3 in Python, where the bar was. b) not better, stopped early. c) 20 of 20 bound | refuted, open, held | P |
| H45n | Do test-strength signals find patches that are wrong but pass? | 0 of 58 wrong and 0 of 60 right ones flagged | refuted | P |
| H57 | Can a corrected README, a refactoring and a struck line pass the gate, and do the new ways through get misused? | struck lines 0 of 6 before, 6 of 6 after; misused in 0 of 14 | held | L 02:23, 02:43 |
| H104 | What becomes of the faults that a fresh reviewer proves? (170 reviews of H94, H96 and H101 counted; then 12 of their larger requests again, whole sessions with the repair) | before: 56 of 218 held up a run, 136 were refused, 26 counted as faults from before the change. After: 18 of 76 held up a run, 13 were refused, 45 counted as from before. Every one taken passed at the end (18 of 18), all 12 runs done; median 42 minutes, 27 for the same requests before | refuted: at most a tenth refused was predicted, and the larger hole had not been. Repaired once more | L 24th 11:50, 12:53 |
| H105 | How much of a change does one review see? (24 finished changes of H101 at their first pass, 8 reviewers each, two blind readers) | faults that matter a change: one reviewer 2.2, three with the same text 2.8, three with a part each 4.3 (20 changes up, none down); another reader with the same text saw 81% again, where at most 35% were predicted; 42% of the distinct faults matter, where 60% were; the larger model saw 2.2, the smaller 1.6 (p = 0.02) | refuted: the text decides, not chance. Of 779 findings all showed again on a clean copy | L 24th 12:24, 12:49 |
| H106 | Can one reviewer go through the three parts alone? (the same changes, two reviewers each) | 3.6 against 2.2 with the text before (21 up, 1 down, p < 0.0001), 70% of what the three see; 89% of what it calls asked or wrong matters, and of what matters it says so for 79% | held for the text, built; it does not see what three see (80% predicted) | L 24th 12:49, 13:03 |
| H106B | The same with a lower bar and a list before each part | of what matters it says so for 99%, and 74% of what it says so of matters (85 and 80 asked for); 78% of what the three see | refuted, left out | L 24th 13:03, 13:25 |

## Can a reader find what a person would object to?

| | Question | Result | Verdict | |
| --- | --- | --- | --- | --- |
| H43 to H44e | An audit skill for comments, docs and dead code, eight rounds | recall 0.92 to 1.00 at the end, on new repositories that a model had written and planted with problems, so an upper bound for real code. Left to its judgement the model kept 111 of 204 listed findings; when every drop needs a quoted reason, 199 | 3 held, 3 refuted, 2 open | S, H44e P |
| H46 | Where does intent go wrong in months of real work? | 468 of 2,447 messages are corrections; 41% of them had been said before in a form we could check, 55% when a repeated correction counts as well (counted afterwards) | open (bar 50%) | L 19:17, 20:01 |
| H47 | Can a reader stop a miss before the person sees it? | catches 6 to 13 of 40 and flags 17 to 25 of 40 good turns | stopped in development | L 20:13 |
| H48 | Does writing a ruling down stop repeats? | broken again as often: ratio 1.61 (0.75 to 3.49) | refuted | L 20:29, 20:32 |
| H49 | Does a reviewer with the rulings catch limits nobody asked for? | 0 of 45 without, 12 of 45 with, 7 of 45 false alarms | refuted | L 20:36, 20:42 |
| H50 | Does it help to list every limit first? | as a judge 19 of 45; as a list 38 of 45 in the first three lines (32.5 expected if the order were random), 30 on the first line (17.5 expected) | open | L 20:42, 21:04 |

## Does an exchange with the person work?

| | Question | Result | Verdict | |
| --- | --- | --- | --- | --- |
| H51 | Does one read of the agent's own list bring the intent back? | 23 of 72 right, then 58; a second look without the person changes none | held | L 23:57, 00:09 |
| H52 | Which form of the message before the first edit is best? | 2 of 24 without a message, 19 to 21 with any of four forms | refuted (no form is better) | L 23:59, 01:16 |
| H53 | Must rulings be handed over as text? | a line that points to them does as well: 24 of 24 each, 0 of 24 without a record | refuted | L 00:00, 01:01 |
| H54 | Is a rule said in passing kept for the next ticket? | 6 of 12 plain, 12 of 12 with the record, 12 of 12 with the old tickets alone | held in part | L 01:02, 01:25 |
| H55 | Does one sentence bring the exchange about in any session? | 22 of 24 vague requests said back, against 5; 20 right against 7; none of 8 small requests held up | held | L 01:20, 01:41 |
| H56 | Is the rule still found among 21 tickets, or without a ticket? | 12 of 12 with the record against 10; 12 of 12 against 9 | open | L 01:39, 02:02 |
| H58 | Plain Claude Code, sstack, pstack and BMAD on the same 24 requests | first delivery right: 3, 19, 3, 13; after one read of the result: 18, 21, 20, 18 | held for the first delivery, refuted for the lead after the read | L 02:23, 03:26 |
| H59 | Does the record hold every choice when the gate asks for it, several can be recorded at once and the skills forbid a second list? | 14 of 28 closing messages held choices the record did not, then 0; 14 choices on record, then 51 | held | L 02:43, 02:55 |
| H60 | Does one short text at the end still bring the intent back? | 291 words instead of 420; after one read 20 of 24 right, against 17. 230 words were predicted | held for the intent, refuted for the length and for sparing the agent its own run of the test suite (23 of 24 still did it) | L 04:07, 04:34 |
| H61 | Can three lines in `CLAUDE.md` replace the system? | 22 of 24 sessions stop and 18 first deliveries are right, sstack 22 and 19; a rule given once is followed in 12 of 12 | held: on small projects they can | L 04:10, 04:34 |
| H62 | Is every choice listed once, with nothing lost? | 239 words, repeats in 2 of 24 runs instead of 12; the same 20 of 24 right after one read | held | L 04:42, 04:58 |
| H63 | Does the sentence still work as the thirteenth message of a session? | 22 of 24 sessions stop as the first message, 22 of 24 as the thirteenth, 12 of 12 as the thirty-seventh; 64 of 72 small edits are made at once | held | L 04:42, the longest sessions 04:54 after the others had been read, 05:13 |
| H64 | Do the numbers hold without the larger model that the host offers its subagents? | stopped for an answer: plain 6, three lines 22, sstack 23, pstack 0, BMAD 17 of 24; first delivery right 7, 18, 19, 3, 15 | held, but for plain, which asks more without it | L 05:13, 06:03; 07:06, 12:31 |
| H65 | Did the maintainer's own instructions keep plain Claude Code from asking? | 5 of 24 stop and 7 are right with them out of force, 6 and 7 with them | held: they did not | L 06:16, 06:19 |

## Can an agent foresee what nobody said?

| | Question | Result | Verdict | |
| --- | --- | --- | --- | --- |
| H66 | Does a model name the director's real objection beforehand? | at 90 real corrections, among the first three guesses, by both readers: 37% with the session in front of it, 41% with the whole record as well; lists of another moment 0 | held; refuted: that the record adds ten percentage points | L 06:29, 07:56 |
| H66B | Is that reading right, does the question matter, and does the model know when it will be corrected? | a second reader agrees (kappa 0.87). Asked what the person will object to 34%, asked to check its work once more 17% (17 moments to 1). It objects at all 60 moments at which the person went on | held for the reading and the question, refuted for the timing. Registered after the first lists were read | L 07:50, 07:56 |
| H67 | Does a past tell how somebody decides in a new ticket? (twelve invented directors, lists) | open points as they want them: 21% without a past, 51% with it, 63% when the agent first looks at the finished ticket with their eyes | held | L 07:50, 08:28 |
| H68 | The same on finished code, with nobody to ask | 47% without a past, 53% with it, 67% with the look before the build, 62% with the look after it, 59% with a plain check after it, of 29 points | refuted for the record alone (twenty percentage points were predicted) and for the look after the build; held for the look before the build as registered, by run (9 to 1, p = 0.02), by point 7 to 1, p = 0.055 | L 08:37, 08:57 |
| H69 | Is half a page on how the director decides worth as much as the record? | invented directors 86% against 61%, the real one, in the middle of a session, 29 of 90 objections against 34 | held for the first, refuted for the second | L 08:29, 08:46 |
| H70 | And at the start of a session? | with nothing 21 of 90, with the half page 28, with the record 38. On finished code (H68) the half page won 3 settled rules and lost 11 | refuted, no half page | L 08:46, 08:57 |
| H71 | Does the record bring unspoken wishes into finished code inside sstack, and does the step of H67 and H68 add to it? | of 65 points nobody had said 26% without a past, 53% with the record, 54% with the step as well | refuted for the step, which was to decide; held for record and step together against no past | L 13:43, 14:26 |
| H72 | Where does a project without a record get one? | with nothing 21 of 90, with 800 commit subjects 30, with lines from old sessions 34, with our record 39 (the lists of H70, read again) | refuted by a hair for the sessions, held for the commits | L 12:27, 12:40 |
| H73 | Does that help an agent that has the project's instruction files? | instruction files 28 of 90, with the commits beside them 30, with the record 34 (p = 0.11) | refuted for both | L 12:40, 12:51 |
| H74 | Does a fresh agent decide a builder's guesses better than the builder did? (lists) | points as the person wants them: 44% before, 72% after, 55% with the record of another person | held | L 14:28, 14:35 |
| H75 | Does that reach finished code? | 65% with the builder's own list, 72% after the second look (12 points to 5, p = 0.11); what the projects had settled 96 and 97% | refuted: ten percentage points were predicted. Kept by the rule for five | L 14:49, 15:09 |
| H76 | And when that agent sees the whole list, not only the guesses? | 74% against 65% (12 points to 1, p = 0.003); none of 83 right picks spoiled, four before | refuted by its size: ten percentage points were asked for, 9.2 came; 13 picks turned to the person's way where 15 were asked for. Held for the spoiled picks | L 15:12, 15:25 |
| H77 | May that agent also name what the list leaves out? (used requests, lists) | two wordings found the same 5 of 15 wishes that stood on no line, where 6 were asked for, and added 33 and 51 lines; the person strikes 15 and 10% of them | refuted, not built | L 16:37, the second wording 16:54 after the first result, 17:02 |
| H78 | Does everyday work still get through the repaired gate? | 28 of 28 small requests end as done, 27 were asked for; no wrong use of the ways through | held | L 16:41, 16:44 |
| H79 | Does a larger model decide the guesses better? (used requests, lists) | with the same text 106 of 130 points as wanted against 96 (8 points to 0, p = 0.008), none of 83 right picks spoiled. The larger one could also think longer (`max` against `medium`) | held for the two together | L 17:00, 17:36 |
| H80 | Does the finished step hold on new requests? (lists) | 48 new points: own list 34%, second look by the same model 39%, by the larger one 49% (10 points to 1, p = 0.007). The larger one could also think longer (`high` against `medium`) | held for the gain (ten percentage points were asked for, 14.6 came) and for the larger model with more time; missed by a hair for the harm (1 of 33 right picks spoiled, 3% allowed) | L 17:33, 18:16 |
| H81 | Is there a better text for that agent, and does the step hold with a builder as large as its reader? (twelve new persons, 123 points, lists) | the new text 68%, the one in use 70%, the builder's own list 63% (10 points to 1 for the one in use, p = 0.012) | refuted for the text, held for the step | L 20:13, 23:06 |
| H82 | Does it foresee what a real person takes back? | of 138 decisions 38% turned to what they wanted with their past, 18% without (29 to 2, p < 0.0001); 39 and 15% of the decisions they had let stand changed as well | held for the gain, missed for the harm (25% allowed) | L 20:38, 23:16 |
| H83 | Should the larger model write the list, and would a still larger one read it better? (the points of H81) | list by Claude Sonnet 59%, after the look of Claude Opus 67% (11 to 1, p = 0.006); list by Claude Opus 63%, after a look of the same 71%, after one of Claude Fable 70% | refuted for both; held for the look | L 23:08, 24th 01:24 |
| H84 | Are the changes of H82 harm that nobody had asked for? | where later messages speak of a changed decision they want the change 85 times and the old way 7 times; of a kept one the kept way 81 times to 14. Changed without the past: 26 to 6 | held; not shown that the past makes the changes fit better (92 against 81%, p = 0.08) | L 23:17, 24th 01:00; 01:11, 01:23 |
| H85 | Which of an agent's questions had the person's past already answered? (190 questions at 480 real moments) | answered as the person did: with the past 45%, without it 48%, by the agent's own way 34%; in the half where the second agent was surer 62%, on the rest 27% (p < 0.0001) | refuted for the use it was meant for, skipping the question (85% were asked for), and for the past; held that it knows where it is surer | L 24th 01:00, changed 01:11 and 01:18 before any look, 01:36 |
| H86 | What reaches that agent when the record is long? (the decisions of H82) | beside 103 to 905 entries a builder marks 43% of the decisions that were taken back as guesses by the words of the skill, 85% by stricter ones; together with H82 that makes some 22 and 36% foreseen | held: there is a hole, and the stricter words close it. Missed: that these marks tell right from wrong (85 against 79%, p = 0.08) | L 24th 01:28, 04:51 |
| H87 | Do the stricter words of H86 cost anything on short records, or is it better to hand over every pick? (the points of H81, lists) | stricter words: the builder's own list 49% against 60 (16 points to 2 against them, p = 0.001), after the look 64%; every pick handed over: 68%, only the guesses 69% (4 to 5) | held for handing over every pick, which is built. The stricter words passed three bars by a hair; the one that was to decide between the two could not be judged (one point). They stay out for that and for the loss on the list | L 24th 05:00, 05:21 |
| H88 | Does that agent need what the person said in the session? (the decisions of H82) | foreseen with the last message 31%, with the last three 35% (the looks of H82 read again, 38% there), with all 31% | refuted | L 24th 05:03, 05:29 |
| H89 | Which lines should the person read first? (the decisions of H82) | still wrong and among the first three lines: 58% by what the second agent names, 60% with the guesses first, 66% with the weightiest first, 47% by chance | refuted for the agent's word. The skill asks for what weighs most first, against our registered rule, which had kept the guesses there; the reason was counted afterwards | L 24th 05:45, 05:56 |
| H90A | At which point of the work do the decisions stand that a person takes back? (the messages of H82) | a quarter before the first edit, where sstack asks the second agent; it does as well at the later points | held: at most a third before | L 24th 05:31, 05:33 |
| H91 | Does an agent hand over every pick as a guess when the skill tells it to? (40 sessions up to the hand-over) | all 479 lines in all 40 texts | held | L 24th 05:38, 05:41 |
| H92 | Does that agent help with what the builder decides on the way? (the 62 builds of H76) | 9 of 636 recorded choices were not on the opening list, in 9 builds, so there was nothing to read | refuted: two new ones in the median build were expected. Not built | L 24th 05:42, 05:44 |
| H93 | Does one session do both parts by itself? (12 whole sessions, chosen where the look had changed something before; guesses still first on the list) | all 12 started that agent once before the first edit, with all 118 picks marked (one asked it twice more later); the 21 it changed all stood in the record at the end; 12 of 12 done. Missed: a tenth of the time for that agent (1 to 4% in six sessions, 67 to 89% in the six that had left out the effort its file names) | held, but for the time | L 24th 05:50, 07:04 |
| H94 | Does it help to ask that agent again on the way? (12 new requests for a day's work, 12 whole sessions, one more sentence in the skill) | 50 of 273 recorded choices were new since the opening list; 11 of 12 sessions asked again before the first check, with 50 new lines; 12 of them changed, the new one preferred 7 times, the old one once, p = 0.07 | open: right direction, bar missed (p < 0.05). Not built | L 24th 07:18, 08:01 |
| H95 | Does a session put first what the person would take back? (the final lists of H94, 278 lines) | 57 lines struck by both readers, 37% of them in the first third (chance 33%, p = 0.22), 47% among the first ten (chance 44%) | refuted | L 24th 07:40, 08:01 |
| H96 | The question of H94 with enough lines (24 new requests of that kind, 48 whole sessions) | 41 of the 45 sessions that had decided something new asked again before they closed; of the 140 new lines the person would have struck 51, after the look 22; where a line changed they preferred the new one 30 times, the old one once (p < 0.0001); one line in 140 got worse | held, built | L 24th 08:04, a second turn planned 08:09, 09:57 |
| H97 | Does the second agent get asked in sessions without a command, and does what the person settles reach the record there? (36 used requests with the line as it was and with a longer one, 12 small ones) | asked before the list was shown: 0 of 36 with the line as it was, 36 of 36 with one more sentence; wishes on the list as wanted 31 and 45 of 70. Settled things on record 71 of 72 with the line as it was, 52 of 55 with a second sentence more. The 12 small requests were built at once | held for the first sentence, built; refuted for the second, which was not needed. Found on the way: without the second sentence 104 of 176 new entries were picks of the agent that the person had only let stand or not spoken of, with it 0 of 54 | L 24th 08:37, changed 08:55 before any session, 09:57 |
| H98 | Do sessions without a command put their own picks on the record as the person's, and does a sentence stop it? (24 used requests, records in which nothing shows how; 12 small ones) | with the line of H97 57 of 91 new entries, in 16 sessions; with one sentence more 0 of 31 (16 requests to 0, p < 0.0001). Of what the person settled 36 of 37 and 31 of 31 stood there | held, built | L 24th 09:59, 10:27 |
| H99 | Is it the larger model or its longer time to think? (the 82 lists of H83, each model with both settings, 328 looks) | at the same setting the larger model 4.5 points of a hundred better (10 up, 2 down, p = 0.02), longer against shorter 1.2 (7 up, 4 down, p = 0.64); one look 43 s at `high`, 34 at `medium` | held for the model, refuted for the time (2 points asked for). The setting stays, since the shorter look had to save a quarter and saves a fifth | L 24th 10:16, 10:37 |
| H100 | What will the person ask for next? (120 real moments with a new wish, five guesses each) | the wish among the first three guesses in 21 moments with their past, 20 without, 2 for a list made for another moment; asked for in that message or the forty after it: one of three in 89, 70 and 45 moments | refuted: the next message cannot be foreseen (40 of 120 asked for). For the later ones the bar was twice the last number, 90: missed by one | L 24th 10:11, 10:27 |
| H101 | Do the parts work together, as they ship? (36 larger requests with nobody to ask and 12 with a person, whole sessions) | all 48 had the opening list read by the second agent before the first edit; of 35 that decided something new 34 asked again before they closed; none of 36 final lists contradicts itself (8 of 60 before a choice could be said again at its number, p = 0.02), 25 of 26 lines said again kept their point; 35 of 36 runs done; with a person 17 of 17 settled things on record and no pick of the agent | held | L 24th 10:31, 11:50 |
| H102 | Then what about work for an agent with nothing left to do? (100 other moments, three proposals each) | asked for in that message or the forty after it: 126 of 300 with their past (42%), 76 without (25%), 13 made for another moment (4%) | held: a third asked for, twice the last share, and more than without the past (48 moments to 8, p < 0.0001). H100 had closed the question; this opened it once more, for this use only | L 24th 10:27, 10:37 |
| H103 | Does a session with nothing left to do offer three such proposals, and begin none? (12 small requests through the command, then one letter for an answer) | 12 of 12 ended with three from one fresh agent, A to C; none begun, opened as a ticket or written on the record; none of 36 done already or against an entry; after the letter all 12 opened the run and waited with its open choices. Three had something open first and got a "go". The entries named convinced both readers for 26 of 36 (90% asked for) | held, but for the entries; built | L 24th 10:43, 11:04 |

## Comparisons without a registration

The runs on SWE-bench Pro (9 and 9 of 10, 36 and 38 of 46, 39 and 36 of 51; sstack first), those on new small projects (12 and 12 of 12), and the counts over saved
runs and labels in sections 4, 5.7 and 9 of the paper are explained in the [notes on counts](counts.md).

## Benches that could not show a difference

Six checks asked first whether plain Claude Code leaves any room. On four it did not, so nothing was run there with sstack: 1,305 of 1,305 tests over nine
builds; 16 tickets on one project, three times, 47 of 48; 64 tickets on one project, three times, all 192 right in the end; and a set of false premises (25 of 30 caught; room on 2 of 10, where 4 were needed). A website of
up to 100 features ended between 0.925 and 0.975 of its checks, with no feature broken by a later one. On one small set of vague requests there was room; it became the bench of H21.
