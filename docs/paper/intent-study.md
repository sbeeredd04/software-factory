# List, don't judge: keeping a coding agent on its director's intent

The sstack project. Working paper, 24 December 2026. Analysis added 28 December 2026. Not peer reviewed. Results without a reference come from our own runs. The [register](experiments.md) lists every experiment that had a prediction, the failed ones included.

## Abstract

An agent that builds software alone can pass every check and still miss what the person meant. We built sstack, a public set of Claude Code plugins that lets an agent own a codebase for one director, and registered 117 experiments on it, each with a prediction written before the run (five of them verifiably so). Early versions did not get more correct code out of tasks that were fully written down: 36 of 46 hard tasks of a public benchmark against 38 for plain Claude Code, 39 of 51 against 36 in a second run, at 3.6 and 1.7 times the cost. What is left to gain is what the task does not say.

**Asking.** A simulated person knew the answer to everything that 24 one-line requests left open. An agent that built alone was right in 2 of them. When it first named its open choices and got one answer it was right in 19 to 21, whatever the form of the message. When nobody was there before the build, one read of the agent's own list afterwards took 72 runs from 23 right to 58; being told to check its work once more put none of them right. Who asks first is right first: 19 of 24 with sstack, 18 with three lines in the project's CLAUDE.md, 15 with BMAD, which asks about some requests only, against 7 with plain Claude Code and 3 with pstack, which seldom or never ask.

**Foreseeing.** When nobody can be asked, what the person settled before stands in for them in part. Of the wishes that 31 other requests left out and that the past gives away by example, finished code met 26% without it and 53% with the earlier rulings on record. Beside a short record the agent mostly knows which of its picks are guesses, and does not improve them. A second agent that writes the other way beside each guess and decides it by the record brought the share to 72 and 74% in two runs, against 65% with the first agent's list alone, less than the ten percentage points we had asked for. On 113 new requests with such wishes, where we read the lists and built nothing, a larger model in its place raised the share from 34 to 49%, from 59 to 67% and, beside a builder of its own size, from 63 to 71% (p = 0.007, 0.006 and 0.012).

**On a real person.** Of 138 decisions that one director had taken back in real work, that second agent turned 38% into what they wanted, 35% when it was read again, and 18% without their past. It also changed 39% of what they had let stand, where we had allowed 25; when later messages speak of these changes, they side with them 85 times to 7. It is not sure enough of the person's answers to spare them a question. The 38% are what it can do when it is asked every time. Asked once, before the build, it would have met 9% of them (inferred), because only a quarter of these corrections come from before the first edit.

**On the way.** So sstack asks again, before the first check, about what the agent has decided since. On 24 larger requests, 48 sessions, a model in the person's place would have struck 51 of 140 such choices as they were, and 22 after that look. Where a line had changed, it preferred the new one 30 times and the old one once.

**Beyond the request.** The next request stood among the first three guesses at 21 of 120 moments with the director's past and 20 without it. What they are after shows better. Of three pieces of work that a model with their past proposed at 100 other moments they asked for 42% in that message or the forty after it, against 25% without the past and 4% of those made for another moment. An agent with nothing left to do now ends with three such proposals and begins none.

**Checking.** Fresh reviewers prove faults with tests, and in our own gate three of four such faults had held up nothing. It now lets none of them pass, and the finished programs hardly gained: with three reviewers 2.5 faults that matter were left a request instead of 3.2 (p = 0.26), where we had asked for 40% fewer, and hardly fewer when three more read the first repair from end to end (2.4). Most of what was left had been there from the first version, and no reviewer had said a word of it. A review is a sample, not a proof. And a reader that judges whether finished work is what the person wanted was not good enough to rely on in any of four forms.

**What a repair keeps.** Counting individual checks afterwards, on the same 40 deliveries a correction from the reader cleared 66 of 74 failures. Asking the agent to check again cleared two. One new failure appeared in each arm. A pass rate hides both kinds of change when the task still fails. We give the recount, the limits of the kernel's guarantees and a way to test whether the owner follows the ruling into work nobody mentioned.

The person in most tests was a model that knew what it wanted and read every line, the projects were small, and all models came from one family.

## 1. The problem

We use these words in a fixed sense. The **director** is the person who wants the software. The **owner** is the agent that builds and keeps it. **Intent** is what the director would accept if they saw every consequence of a change. A **miss** is a change that passes its checks and that the director would not accept. An **open point** is something a request leaves unsaid although the director has a wish about it; the agent's decision on it is its **pick**, and what the director once decided is a **ruling**.

An agent that works on a request fills three kinds of gaps, and each needs another remedy.

1. **Never said.** "Add group fares" does not say what a group is. The agent picks a number. If the pick is wrong, nothing in the code, the tests or the record shows it.
2. **Said, but not here.** The director gave the rule last week, in another session. The agent that builds today has not read it, or reads old code that does the opposite.
3. **Said by nobody, added by the agent.** A cap, a refusal, an extra confirmation. The director finds it weeks later.

No check of the work finds the first kind, since nothing says what was missed. That is why we looked for the remedy in the exchange between the two, not in better verification. It is also why a passing test suite says little here. In one study about half of the agents' patches that pass a benchmark's tests would not be merged by the projects' maintainers [1].

The question of this paper: **which exchange, at which moment, brings back most of the intent for the least reading, and how much of it can be foreseen without one?**

## 2. The system

sstack is a command line program without dependencies, the **kernel**, with skills that tell the agent when to call it, and four hooks. One change goes like this.

| Step | What happens | What the director sees |
| --- | --- | --- |
| Session starts | A hook prints one line: the state of the runs, where the rules are, the request to list open choices before the first edit and, once the record holds anything, to have a second agent decide them again first | nothing |
| Request | The agent reads the code and the whole record and lists the choices the request leaves open, each with its pick and the entries that speak for it, or the word guess | |
| Second look | A second agent that has made none of the picks gets the request and the list, every pick marked as a guess, reads the whole record, writes the other way beside each and decides it again | **list 1** |
| Build | On a branch of its own, from the default branch or from the last verified work. Choices that come up on the way go on the run, and before the first check to a fresh second agent like those of list 1 | |
| Verify | The **gate**. The new test must fail on the old code and pass on the new. The examples of every finished ticket run again, and the whole test suite when it is quick. An example is tried on the old code and then **frozen**: the agent that builds against it cannot edit it. The verdict is bound to the exact patch | |
| Report | What was checked and what was not, what the agent assumed, the limits it added, the earlier tests that no longer hold | **list 2**, numbered |
| Strike | "Number 2 is wrong, a lost DVD costs 10 euros." The kernel records the rule and reopens the work | one command by the agent |
| Record | Everything the director settles, answers, corrections and later wishes, goes into the **intent record**, each entry with the case it came from. The next session's first line points to it | |
| Nothing left | A third fresh agent with the record names three pieces of work that the director will likely want next | three **offers**, A to C; one letter starts one |

The kernel promises little, and each promise has a test: a change is not *done* without a passed verify; the patch that passed is the patch that lands; the builder did not touch the examples it was measured with; a struck line stays struck. It promises nothing about intent. That is what the lists are for.

### 2.1 Two questions for a feature map

A file such as `FEATURES.md` can tell a reader what the ferry sells. If we change the group fare, which old promises should we check again? And while one agent changes the fare, what can another build alongside it? These are two questions from graph theory. Each feature is a vertex. What counts as an edge depends on the question. We can draw both graphs from the same [feature map](../ARCHITECTURE.md#ad-17-feature-map). In sstack the kernel reads `.factory/features.json`. It lists the files, data read and written, status and tests of each feature.

**What can the change reach?** Suppose the ferry works like this. The arrows point from the feature that writes a value to the one that reads it.

```text
Group fares  ── total ──▶  Receipts  ── receipt lines ──▶  Accounts export
```

Change only the fare code. The original selection reached receipts and could omit the export. The [revised selector](../../plugins/factory/factory_cli/feature_select.py) follows each reader's declared outputs until it finds no new data. It keeps the original checks for writers of the same starting data. A second writer does not imply that its other outputs depend on the changed value.

The [finite study](research/graphs.json) measures the extra coverage and cost. A [local integration test](../../tests/test_feature_chain.py) demonstrates an actual failure that was missed. A path tells us where to look. Checking the exported lines tells us whether the price survived. A missing arrow can still hide the effect.

**What can run together?** Draw an undirected edge between any two features whose declared files or data overlap. Here even two readers of the same data count. `factory feature parallel` sets aside work that conflicts with a feature in progress, then takes pending features in feature ID order whenever they clash with none already taken. This gives an **independent set**. Suppose all three are pending and share only the data shown. Starting with receipts leaves room for no other feature. Starting with fares leaves room for the export. The order matters, and a feature with no files or data listed can look independent simply because nobody mapped it.

## 3. Method

**Experiments.** Each has a prediction with a number, a rule for what refutes it and what we will do then, written before the run. There are 117: 46 before this paper's main line of work and 71 since. Of the first 46, 13 held, 20 were refuted, 12 stayed open (three of these were never run or never scored) and one was stopped. Many of the later ones have a mixed verdict. The register gives, for each, what an outsider can check about the order of prediction and result. For most it is not much: only five predictions were public before their result. Counts that nobody predicted are called that, or stand in the [notes on counts](counts.md).

**Requests with hidden tests.** Our bench has small Python projects (a bakery, a ferry, a choir, a lending desk, and others). For each task a model first wrote down everything the person has in mind, as rules, answers and hidden tests, and then the request in three lengths: one line, a short paragraph, a full specification. A run is **right** when every hidden test passes. 24 one-line requests are used here; six of them were written for these experiments and never used to develop anything. For section 5.8 there are 31 more. They go to eight projects with a past, some thirty earlier rulings of the same invented person, and leave open 65 points on which the past says something only by example. Those can be known from it: two readers who saw both ways to build such a point, in even words, chose the person's for 59 and 60 of the 65 with the past in front of them, and for 36 and 38 without. The last tests of that section have new requests, on which nobody had worked: 31 to the same projects, with 48 points that passed a strict judge (57 of 225 proposed did), and 82 to twelve new ones, with 123 points (135 of 472 did). There we read lists only.

**A real person's work.** Sections 4, 5.7 and 5.9 and the 90 objections of 5.8 rest on what one director wrote to agents over two months, on what the agents had answered, and on the commits of that project. Of the 2,922 messages 2,447 were labelled; the others are a pilot and short ones such as "continue". Models label, list and judge it. Only counts are published.

**The person.** In all other tests a model plays the director. It knows the rules, sees one message without knowing which arm wrote it, and names each question or stated pick that touches a rule. A script then answers in words fixed in the bench. The person never volunteers a rule the message did not touch.

**What this bench can show.** The one-line requests leave out rules that the tests check, and the person knows all of them. So an agent that does not ask can be right only by habit or luck, and an answer is worth a lot by construction. Read the size of that gap as an upper bound: what an exchange can return when the other side knows exactly what it wants. What is not built in is whether an agent asks at all, which open points it finds, and whether anything but an answer does the same.

**Statistics.** We compare the same tasks across arms with an exact sign test; where a point has two runs in each arm, with an exact sign-flip test on their difference. With 24 tasks a difference of fewer than five is no evidence of a difference, and none of equality either. Most cells hold one run. Nothing is corrected for the number of tests.

**Models.** The benchmark runs, the experiments up to H45 and the 72 runs that H51 starts from were built by Claude Sonnet 5.5 in containers. Since H51 agents ran as subagents of one Claude Code session and got the exact texts that a session would get; the hooks themselves were not in the loop, the kernel and its gate were. There Claude Sonnet 5.6 builds, Claude Opus 5.6 plays the person and reads, and Claude Fable 5.2 is the second reader where there are two. Opus also wrote the guesses and lists of H66, H67, H69, H70, H72, H73 and H81, so their shares do not compare with those of finished code, which Sonnet wrote. How hard a model may think is a setting, and it was not the same everywhere. Sonnet built at `medium`, and at `high` only for the lists of H83, H87 and H91. Opus played the person and made the guesses at `medium` up to H73; from H80 on its lists and looks had `high`, which the agent file of the second agent names. The blind readers had something between `medium` and `max`, the same for all arms of an experiment. Arms differed in it in two places only: where a larger model was compared with a smaller one as second agent, the larger one could also think longer, `max` against `medium` in H79 and `high` against `medium` in H80. H99 compares the two at the same settings. An earlier version of this text said that all agents ran at the highest setting. That was wrong.

**Two things we would do differently.** Each task carried a line that it comes from a script and not from a user. All arms had it, and it may make any of them ask less. And the session offered its subagents a tool that hands the whole conversation to a larger model, Claude Fable 5.2, and returns its advice. We noticed that only after H63; nearly every builder had used it (95 of the 96 first turns of H58, all 24 that decided alone in H52). It is switched off since H64, which repeats the comparison of the stacks and that of the three lines; there we give both numbers. In H93 the switch did not reach the second agent, which asked that model in six of the 12 sessions. Of the other experiments from H51 to H63 only one arm of H57 was run again [H78].

## 4. Where intent gets lost

**In the request.** The more a request says, the less the harness matters. Of our saved runs, those that an early sstack had marked *done* were wrong in 65% of the cases for one-line requests, 48% for a paragraph and 1% for a full specification; plain Claude Code in 56, 43 and 0% (869 and 400 runs, counted afterwards). Over all four stacks of that bench, 483 of 664 wrong patches for short requests missed only points that the request had left out and the project did not show.

**In real work.** We labelled 2,447 messages that one director wrote to agents over two months [H46]. 468 of them, 19%, correct something. For 41% of the corrections we found the earlier message, note or rule that had already said it; we had predicted at least half. The largest theme, counted afterwards, was caution nobody had asked for: limits, hand-backs and waiting, 35% of all corrections. Another study, of 20,574 sessions, also finds that nearly all visible repairs, 91%, need the user to correct the agent [2].

**Writing it down did not show an effect there.** Rules that had been written down were broken again 1.61 times as often as rules that had not, with an interval from 0.75 to 3.49 [H48]. Counted before and after, the same rules were broken less often once they were written, 0.40 of the rate, but rules that nobody ever wrote down fell as well, to 0.63. So a moderate effect is not ruled out, and none is shown. Of 60 corrections in H46 whose rule stood in a note, the text of the note had not reached the session in 44 (counted afterwards).

## 5. What works

![Share of runs that came out right, without and with each kind of exchange](exchange.svg)

### 5.1 One exchange before the first edit

Five arms got the same 24 one-line requests [H52]. One decided alone. Four sent one message first and got one answer, and differed only in what they were told about the message.

| What the agent was told | Right | Named, of the 58 points that only the person can settle | Words to read, median |
| --- | --- | --- | --- |
| Decide alone, list the decisions at the end | 2 of 24 | | |
| You may ask questions | 19 | 86% | 230 |
| List your picks, numbered | 21 | 97% | 318 |
| sstack's step at that time: goal, smallest change, questions with a default | 21 | 91% | 340 |
| A card with fixed parts: goal, picks, what stays as it is | 21 | 95% | 383 |

Each of the four beats deciding alone by 17 to 19 tasks. Among themselves we found no difference, and our own favourite, the card, was the longest. **That there is an exchange counts for much more than its form.** The third column is the part that our bench does not hand out: asked to look, an agent finds nine in ten of the points that only the person can settle.

But will a session start it unasked? With the line that sstack used to print, 5 of 24 sessions said anything before they built. With one sentence more ("before the first edit, list the choices it leaves open that the user would notice and your pick for each, numbered, and wait") 22 of 24 did, and 20 came out right against 7 [H55] (14 tasks better, 1 worse, p = 0.001). On twelve requests that were fully specified it stopped once; on eight small ones never.

### 5.2 One read after the build

Often nobody is there to answer. The agent then decides, and ends with a list of what it decided. We took 72 such runs, six requests in two lengths, three times each, half by sstack and half by plain Claude Code with one sentence asking for the list. 23 were right. A model that knew the person's rules read each list once, struck what was wrong, and the agent reworked it [H51].

| | Right |
| --- | --- |
| As built | 23 of 72 (32%) |
| After the wrong lines were struck: 40 of the 49 wrong runs had one | **58 (81%)** |
| The same 40, told instead that nothing is struck and to check their work once more | 23 of 72, none of the 40 |

None of the 23 passing runs was reworked. The reading was a median of five lines and 133 words. Plain Claude Code's lists did as well as sstack's: 30 and 28 of 36. What a system adds is that the list is always there, that its numbers mean something next week, and that a struck line stays struck.

The list has to be the record, not prose. When we looked at the closing messages of 28 runs, 14 numbered choices of their own that the run's record did not hold: nobody could strike those later. After three changes (the gate asks for every choice before the run is closed, several can be recorded at once, and the skills say to write no second list) it was 0 of 28, and the records held 51 choices instead of 14 [H59]. The kernel now also writes the text of the closing message, 239 words instead of 420, and we saw no loss: after one read 17 of 24 were right with the long form, 20 with a shorter one and 20 with the shortest [H60, H62].

**What the pass rate hides (counted afterwards).** We went back to the 40 starting versions that got a strike. Each had been reworked twice, once with the person's correction and once with a request to check again. For each version we wrote down which hidden checks failed. A name that drops off the list is a failure cleared. A name that appears for the first time is a newly recorded failure. The same check on two deliveries counts twice.

| The same 40 starting versions [H51] | Failures at first | Cleared | New | Left | Deliveries now right |
| --- | ---: | ---: | ---: | ---: | ---: |
| Person's correction | 74 | 66 | 1 | 9 | 35 |
| Check again | 74 | 2 | 1 | 73 | 0 |

One corrected delivery cleared two failures and acquired a third. It failed both times. A count of finished tasks would say nothing changed. A count of the two repairs would overlook the loss. This is why we want the names of the checks on both sides, even when the suite is red on both.

We repeated the count on actual reworks from three other experiments. In H58, 53 reworks across four arms cleared 136 of 145 failures and introduced two. In H60, 42 cleared 85 of 121 and introduced none. In H62, 21 cleared 46 of 60 and introduced none. These runs share tasks and lack the paired retry of H51. The [counting script](check_changes.py) reads the four sets of saved rows, setting aside the two broken README checks described in the [register](experiments.md). The [notes on counts](counts.md) give the method and a public test of it. The rows are still private. We have the names of failures, so cannot estimate the share of all passing checks that broke.

### 5.3 Four stacks on the same requests

We gave the 24 requests to plain Claude Code and to three stacks, each through its own command for building something: sstack; pstack, a plugin of working modes that states its goal and goes on; and BMAD, a method with a build workflow that asks numbered questions when it finds a gap. A fifth arm is plain Claude Code with three lines in the project's CLAUDE.md (5.5). A message that came before the project changed got an answer. The table is from the repeat without the larger model [H64], in brackets the first run with it [H58, H61].

| 24 requests each | plain | three lines | sstack | pstack | BMAD |
| --- | --- | --- | --- | --- | --- |
| Stopped for an answer before the first edit | 6 (0) | 22 (22) | 23 (22) | 0 (1) | 17 (15) |
| **First delivery right** | 7 (3) | **18** (18) | **19** (19) | 3 (3) | 15 (13) |
| Words to read up to then, median | 308 | 628 | 467 | 464 | 490, and a plan (some 230 in the first run) |

**The first delivery depends on whether the session stops.** Over all arms 55 of the 68 sessions that waited for an answer were right, and 7 of the 52 that built at once (counted afterwards). sstack against BMAD is 4 tasks to 0, p = 0.13. In the first run it was 6 to 0, p = 0.03, or 5 to 0, p = 0.06, when one BMAD session that was still waiting gets its answer. That is no firm evidence that the one asks better than the other. We had predicted at most 2 stops for plain Claude Code and were wrong; without the larger model it asks more.

In the first run the message after the build was also read once, and what was wrong was reworked once. Then 18 of 24 were right with plain Claude Code, 21 with sstack, 20 with pstack and 18 with BMAD. We had predicted that sstack would lead pstack by four. It led by one, and 24 tasks cannot tell these four numbers apart. The message that plain Claude Code writes of its own accord names 50 of the 58 points that only the person can settle. The intent is not hidden. It is lost when nobody reads and answers.

So the exchange may come before the work or after it. Before, the first delivery is right; that is worth having when a rework is expensive, or when somebody acts on what is delivered. After, most deliveries are made twice, which costs little on changes of this size. Whether that still holds for a change that takes a day, we do not know.

The larger model did not bring back what was never said: in H52 all 24 sessions that decided alone had asked it, and 2 came out right. Nor does it seem to have been the maintainer's own instructions, which every session of this machine loads, that kept plain Claude Code from asking: told that they do not apply (they were still in its context), it stopped in 5 of 24 requests, and again 7 came out right [H65].

### 5.4 A rule given once

The director says in passing, in one ticket, "infants never count as passengers". The next ticket touches code that does the opposite.

| | Rule followed |
| --- | --- |
| No record [H53] | 0 of 24 |
| 40 rulings on record, one line in the session points to them [H53] | 24 of 24 |
| Same, the rulings' text handed over as well [H53] | 24 of 24 |
| Said in passing in the ticket before, plain Claude Code [H54] | 6 of 12 |
| Same, with sstack, which keeps every request word for word [H54] | 12 of 12 |
| Same, among 21 old tickets [H56] | 10 of 12 |
| Same, with the rule also written into the record [H54, H56] | 24 of 24 |

With the runs of H56 in sessions without a ticket, a rule that stood on record was followed in 92 of 92 runs (counted afterwards). Answers to the agent's questions do reach the record: in the 23 sessions of H64 that asked, the person settled 63 open points, and all 63 stood on it afterwards (also counted afterwards). A rule said in passing outside a ticket was less safe: 8 of 12 sessions recorded it, and 9 of 12 next ones followed it [H56]. When we tried again with a later version, on 36 requests to twelve projects, 35 sessions recorded it, and 71 of the 72 things that the person had settled in all stood on the record [H97]. But they write too much. Of the 176 entries of these sessions 104 were picks of the agent that the person had only let stand or never spoken of, most of them put down as rulings (counted afterwards). Since later sessions follow what stands there, a guess nobody objected to becomes a rule. We looked again on 24 other requests, with records in which nothing showed how to do that: 57 of 91 entries were such picks. With one sentence more in the line a session starts with, that a pick which the person only lets stand is not theirs, it was 0 of 31, and all 31 things that the person had settled stood there [H98]. This agrees with a larger study in which agents follow existing code over their own habits in 359 of 360 trials, and a rule that is loaded with the session raises success in open-source projects from 0 of 120 to 117 of 120 [3], and with the finding that memory which the agent has to fetch on its own is not fetched [4]. It fits the notes of section 4 that never reached their session. It does not explain all of the field: there 89 of the 190 corrections with a pointer broke something that had been said in the same session. These were single, clear rules in short tasks; a benchmark with many corrections at once finds far lower rates [5].

### 5.5 Three lines instead of a system

If neither the form of the exchange matters much nor the stack around it, the project's own CLAUDE.md should do. We wrote [three lines](three-lines.md) into it, installed nothing, and repeated both tests [H61]: list the open choices before the first edit and wait; end with a numbered list of what was decided alone; write a lasting rule into a file and read that file before changing behaviour. In brackets the repeat without the larger model [H64].

| | plain | three lines | sstack |
| --- | --- | --- | --- |
| Stopped for an answer before the first edit | 0 of 24 (6) | **22** (22) | 22 (23) |
| First delivery right | 3 of 24 (7) | **18** (18) | 19 (19) |
| A rule said in passing, followed in the next ticket | 6 of 12 | **12** | 12 |
| Words to read in all, median | 260 (308) | 610 (628) | 750 (467, with the shorter closing message) |
| Output tokens a request | 7,100 | 6,800 | 10,700 |

We had written down beforehand what we would conclude from this: on a small project the lines bring back as much as the system, and whoever wants only that should take the lines. A system has to earn its place with what a sentence cannot promise. A change is not *done* before a test has failed without it. A number on the list still means the same choice next week. The list is there when nobody asked for it. A long record is read whole, and a second agent decides the picks again (5.8). The first three are properties of a program and have tests; that they matter to a person over months is not shown here.

### 5.6 In the middle of a session

In every run above the request was the first message of its session. In use it comes after an hour of other work, and the sentence that asks for the list stands far above it. So we put twelve other messages before each request, and thirty-six before every second one: run the tests, walk me through this function, add docstrings, commit, show me every command [H63].

| The request is the | first message | thirteenth | thirty-seventh |
| --- | --- | --- | --- |
| Stopped with a list before any edit | 22 of 24 | 22 of 24 | 12 of 12 |
| Context at that moment, median | 47,000 tokens | 65,000 | 97,000 |

It does not fade over that length. Nor did it turn small wishes into lists: of 72 small edits among the other messages 64 were made at once, and of the eight others five asked about something that was truly open.

### 5.7 Listing against judging

It is tempting to let a second agent decide whether the work is what the person wanted. We tried four forms on real work whose fate we knew: 40 turns that the director had corrected [H47], and two sets of 45 commits that had added a limit which was later taken out as unwanted, one for H49 and one for H50.

| Reader | Finds the miss | Flags work that nobody had objected to |
| --- | --- | --- |
| Judges the end of a turn, without and with the rulings [H47, stopped in development] | 6 to 13 of 40 | 17 to 25 of 40 |
| Reviews the change, as reviewers do [H49] | 0 of 45 | 0 of 45 |
| Same, with the director's rulings [H49] | 12 of 45 | 7 of 45 |
| Lists the limits, then says which ones the director would strike [H50] | 19 of 45 | 4 of 45 |
| **The list of that same reader, without its verdict [H50]** | **38 of 45 in the first three lines, 30 on the first** | no verdict, three lines to read |

The last row is not the same task as the others, and that is the point: it leaves the verdict to the person and gives them three lines to read. Part of it is arithmetic. In a random order the limit would stand among the first three lines in 32.5 of 45 cases and on the first in 17.5 (counted afterwards), so the reader adds something on the first line and little beyond it. Both rows of H50 come from one run of one reader, which had the director's rulings in front of it; without any it was not tried. And its flags on ordinary commits were mostly right: 7 of the 8 limits it flagged there were taken back later too, against 3 of 8 that it had listed and not flagged. So its word on a limit is worth something, but it lets more than half of the unwanted ones pass.

Others report the same split. Asked whether a change preserves behaviour, five models are right in 29 to 33% of their alarms; asked whether one named claim still holds, in 71 to 97% [6]. Judging is not hopeless. It needs a named claim, and "is this what they meant?" is not one.

### 5.8 Foreseeing what nobody said

"Check your work once more" put none of 40 runs right (5.2), and we took that for proof that an agent cannot find what it was never told. Those runs had no past. A real agent has one: the session so far, and whatever the person settled before.

![Share of real objections among the first three guesses, by question and by context](foresight.svg)

**It depends on the question.** We took 90 messages in which the director of section 4 had corrected an agent, showed a model the session up to that moment and asked for five guesses, the likeliest first [H66, H66B]. Two readers who did not know where a list came from said whether one of its first three guesses made the point of the real message; a hit needs both.

| Asked, with the same text in front of it | The real objection among the first three guesses |
| --- | --- |
| Check your work once more: what is wrong or missing? | 15 of 90 (17%) |
| Stand in for the person: what will they object to? | **31** (34%) |

That is 17 moments to 1 (p = 0.0001). Lists made for another moment never got a hit from both readers.

**It cannot say when.** Allowed to return nothing, the model found something to object to at all 60 moments at which the person had simply said go on, and its own estimate hardly told the two kinds apart (area under the curve 0.59). A guess is worth a look. It is no reason for a change by itself.

**More to read helps an agent that has nothing, and hardly one that has its instruction files.** A model that saw nothing but the last request and the agent's answer named 21 to 24 of the 90 objections. With the subjects of the last 800 commits it named 30, with lines that a reader had drawn from 30 days of old sessions 34, with one line for each of 500 to 900 earlier corrections and instructions 38 [H70, H72]. But no agent of this project works without its instruction files, and those made it 28; the commits beside them made it 30 and the record 34 (8 moments to 2, p = 0.11), where we had predicted ten percentage points more [H73]. This director had already turned many corrections into written rules.

**In finished code a record brought up to twice as many wishes.** Twelve invented directors got a record each. On lists that agents wrote for 62 new tickets, 21% of 90 open points were as the director wanted them without the record and 51% with it [H67]. In code a first test on 29 points gave 47 and 53%; we had predicted a gain of twenty percentage points and it failed [H68]. A second one on the 65 points of section 3, chosen so that the usual way is not the person's, gave 26 and 53% [H71]: 20 points better, 2 worse, p < 0.0001.

![Share of the wishes nobody had said that finished code met, by what the agent had](unsaid.svg)

| Open points built as the person wants them, nobody to ask | |
| --- | --- |
| Without a past [H71, one run each] | 17 of 65 (26%) |
| With the person's earlier rulings on record [H71, two runs each, as below] | 69 of 130 (**53%**) |
| The list of open choices made first, in a step of its own [H75] | 84 of 130 (65%) |
| The same lists, a second agent decides the guesses again [H75] | 94 of 130 (72%) |
| The same, and that agent sees the whole list [H76] | 96 of 130 (**74%**) |

What a project had already settled stood at 96 to 97% in every row. The step from the second to the third row compares two experiments, was counted afterwards (p = 0.003), and has three possible reasons that we cannot tell apart: the undivided attention, longer lists, a skill that names the record.

**The builder knows where it guesses.** It names for each pick the entries that speak for it, or writes the word guess. A pick that names entries was right in 49 of 54 cases, a guess in 17 of 48 (by point p = 0.0002, counted afterwards) [H71], and in the next experiment, where we had predicted it, in 62 of 66 and 21 of 49 [H75]. The usual way is wrong on these points by design, so 35 and 43% say nothing about guesses in general; what carries over is that the wrong picks stand on the marked lines. That holds beside some thirty entries, though less sharply on new requests: 23 of 34 against 10 of 52 [H80], 45 of 55 against 32 of 62 [H81]. Beside hundreds it does not (5.9). Nor does the builder overlook much. We had predicted that half of its misses would be points it had not seen; it was a third. The others stood on its own list, decided as most developers would.

**Whoever guessed is the wrong one to ask.** We told the builder to look at the finished work with the person's eyes before it decides. On lists that brought 51 to 63% [H67]; in a first test on code it looked promising, 53 to 67% (by point p = 0.055) [H68]; in the larger one it brought nothing, 53 to 54% [H71]. We took the paragraph out again. Yet the answer was on record: shown both ways in even words, the same model took the person's in 27 of 31 points that it had guessed wrong (counted afterwards). So the list now goes to a second agent that has no pick to defend. On lists it brought 44% of such points to 72% and spoiled none; with the record of another person it reached 55% (11 points to 2, p = 0.007), so a good part of the gain is this person and not a second pair of eyes [H74]. In finished code it was 72 against 65% (12 points to 5, p = 0.11), less than we had set for calling it proven [H75]. All four picks that it spoiled it had never been shown: it got the guesses only, and overruled other lines in passing. With the whole list in front of it, it spoiled none of 83, and finished code had 74% (12 points to 1, p = 0.003) [H76]. We had asked for ten percentage points and got 9.2, one build in 130 short, so by our own rule the gain in code is still not shown.

What the list says after that look is what gets built: 96 of 96 points that it decided as wanted were right in the code, and none of the 34 others, of which 18 stood there decided the other way and 16 not at all.

**On new requests it holds when a larger model reads.** All of this stands on 31 requests, and the second agent's text was repaired on them. So we took the finished step, not a word changed, to 31 new ones, registered before they were written [H80]. This time we only read the lists.

| 96 decisions on 48 new points | As the person wants them |
| --- | --- |
| The builder's own list | 33 (34%) |
| After the look of a second agent, the same model (Claude Sonnet 5.6) | 37 (39%) |
| After the look of a second agent, a larger model (Claude Opus 5.6) | 47 (**49%**) |

With the larger model ten points went up and one down (p = 0.007). The three that the smaller one won may be chance. It had less time to think, though (section 3), so this table does not say how much of the distance is the model. Shown the 48 guesses that the larger model had changed and the lines it had put in their place, mixed and unmarked, the person preferred the new line 26 times and the old one five times. (The model that plays the person knew the wishes, so this is no proof of its own.) It spoiled one of 33 right picks, a hair more than the 3% we had allowed, so by the letter one of our two conditions failed. On the old requests the larger model, there with the most time to think, had decided 82% of the points as wanted, against 74 [H79]. That all shares are lower on the new ones has two possible reasons, harder points and a text that had grown up with the old ones, and we cannot tell them apart.

**It holds again, for a small and for a large builder.** Twelve more invented persons, 82 requests, 123 points that passed the judge [H81, H83].

| 123 points, lists only | The builder's own list | After the look of a second agent, Claude Opus 5.6 |
| --- | --- | --- |
| Builder Claude Sonnet 5.6 | 73 (59%) | 83 (**67%**), 11 points up, 1 down, p = 0.006 |
| Builder Claude Opus 5.6 | 78 (63%) | 87 (**71%**), 10 up, 1 down, p = 0.012 |

Three things did not do better, though we had predicted that they would. A new text that makes the reader write down the person's cases before it judges the picks: 68%, against 70 for the text we use in the same reading. A still larger reader, Claude Fable 5.2: 70%, one point less. And the larger model as the one that writes the list, without a second look: 63%, four points less than the smaller model's list after one. So the list may come from the smaller model. What a larger one knows of the person comes in at the look.

On used requests we also let the second agent name cases that the list leaves out, and asked for six of 15. In two wordings it found the same five, and added 33 and 51 lines to get them [H77]. For seven of the other ten the second wording had made it write the very case down, and it passed over it (counted afterwards).

This looks like the opposite of section 5.7. We think it is the same finding. "Is this what they want?" gives a reader nothing to hold on to. "This way or that way, and which entry says so?" does.

**It is the model, not its time to think [H99].** On the lists of the first row above each of the two models looked with a short and with a long time to think. At the same setting the larger one left 4.5 points of a hundred more as the person wants them (10 points up, 2 down, p = 0.02). More time brought 1.2 over both models, which may be chance (7 up, 4 down, p = 0.64).

| 123 points, the list itself 73 (59%) | Short, `medium` | Long, `high` | One look takes |
| --- | --- | --- | --- |
| Claude Sonnet 5.6 | 76 (62%) | 76 (62%) | 28 and 40 s |
| Claude Opus 5.6 | 80 (65%) | 83 (**67%**) | 34 and 43 s |

So the distance is real and smaller than H79 and H80 had made it look. With the smaller model as second agent we cannot show that it helps at all here (6 up, 3 down).

**A portrait knows the person and forgets the case.** On lists half a page on how the person decides, written by a model from the record, did better than the record itself with the paragraph above, 86% against 61 [H69]. In finished code it met 72% of the 29 points of H68, against 53 with the record alone and 67 with the record and that paragraph, which is no difference we can show. But it broke what the projects had settled, 3 rules gained and 11 lost. One example: "a blank screen looks broken", said of an empty report, had become "never leave a value blank", and four of four runs wrote "no notes" into the cells of an export that has to give back exactly what was typed. A ruling keeps its limits when it comes with its case. And the real director did not fit on half a page: it foresaw 28 of the 90 objections, the record 38 [H70].

### 5.9 The same step on a real person's decisions

The persons with a record in section 5.8 are invented, but for the 90 objections. So we took the finished step, not a word changed, back to the director of section 4.

**It foresaw 38% of what they took back, and 18% without their past [H82].** From the 202 corrections that came after the record had a hundred entries, a model that did not see the correction wrote down what the agent had decided in its message before. Two others saw the correction and named the decision that it takes back. In 138 cases they named the same one. They come from every stage of the work. The second agent then got all decisions of such a message, each marked as a guess, with the rulings and instruction files of that hour or without them.

| | With their past | Without |
| --- | --- | --- |
| The decision they took back, turned to what they wanted | **52 of 138 (38%)** | 25 (18%) |
| Decisions they had let stand, changed as well | 303 of 780 (39%) | 118 (15%) |

That is 29 cases up and 2 down, p < 0.0001. A case counts when two blind readers both say that the new version gives the person what they wanted; of the old version they said so once in 94. Needless stops and questions it foresaw best, 19 of 26 against 6 without the past, and corrections that told something new hardly at all, 2 of 18. But it wants to go on nearly always: it also changed 80 of 121 stops and questions that the person had let stand (counted afterwards). It knows their taste for going on; that it knows a needless stop from a right one is not shown. Over all 202 corrections 26% is the floor.

**Where later messages speak of the changes nobody had asked for, they mostly want them [H84].** We had allowed 25% for the second row and got 39. But "let stand" only says that it was not the decision which both readers had named. So two readers got both versions of all 780 decisions, unmarked and in random order, and the next 80 messages of the person. Of 92 changed decisions that these messages speak of, they want the second agent's version in 85 cases and the old one in 7; of the other 211 they say nothing. Of 95 kept ones they want the one it had kept in 81 and the way it had turned down in 14. Two things keep us from saying more. The new versions are two and a half times as long as the old ones, and the readers may like what says more. And the changes made without the past fit nearly as often, 26 to 6 (81 against 92%, p = 0.08). What the past adds is their number: 200 changes that the reader without it had not made, of which later messages want 56 and refuse 5.

**It cannot spare the person the question [H85].** If the second agent knew which of an agent's questions the past has already answered, nobody would have to wait for those. From 480 moments at which an agent had put something to the person we took the 190 points that asked whether to go on or which way to take, and that the next message settles. In 106 the person took the agent's own way, in 84 another. The second agent did not see that message. It wrote down the answer it expected and how sure it was.

| Answered as the person did | All 190 | The half where it was surer | The rest |
| --- | --- | --- | --- |
| The agent's own way | 34% | 42% | 26% |
| The second agent, with their past | 45% | **62%** | 27% |
| The same without their past | 48% | 60% | 35% |

It can tell where it knows more, and that is not enough: we had asked for 85% in the surer half. So an agent that has a question still waits. The past did not help here (10 up, 16 down, p = 0.33), other than with the needless stops of H82. Those were stops that the person had complained of, these are all questions. The shares are too low as they stand, since the judges let the agent's own way pass in only 85 of 155 cases in which the person had taken it (questions of every kind, not only these 190), and the bar may have been out of reach for any answer. The comparison of the rows does not suffer from that.

**Beside a long record the marks run dry [H86].** In these tests every decision was open to the second agent. In use it got only what the first one had marked as a guess, and beside the thirty entries of an invented person those marks were good. Beside the 103 to 905 entries of this one an agent, asked for the evidence of the picks in the words of our skill, called only 59 of the 138 decisions they took back a guess (43%). For most others it had found an entry that points the same way, and in a long record there is one for almost anything. The more entries, the fewer guesses: 49% of all picks beside the shortest of these records, 33% beside the longest, against 52 and 56% in the invented projects. And the marks no longer tell right from wrong. They let through what the person wanted and what nobody had asked for in the same proportion (both counted afterwards).

So a second agent that is asked every time, but gets only the marked picks, would have foreseen some 22% of these decisions and not 38 (inferred: the looks of H82 and the marks of H86 were made apart). When the rule asks for an entry that settles this very point, and calls every other pick a guess, 85% are marked and some 36% would be foreseen.

**The obvious repair made it worse [H87].** On the 82 requests of H81, beside short records, we tried two ways out. Told that only an entry that settles the very point is evidence, the builder called 87% of its picks guesses, and the picks themselves got worse: 49% as the person wants them instead of 60 (2 points up, 16 down, p = 0.0013). Asked for any entry that speaks for a pick, it takes the record as advice. Asked for one that settles it, it finds none and does what developers do. The second agent made up for most of that, to 64%. The other way out is simpler: the words stay, and the second agent gets every pick, marked as a guess. That cost nothing, 68% against 69 with the marked ones alone (4 up, 5 down), and it spoiled one of 74 right picks. Of the 24 lines that had named an entry and that it changed, the person liked the new one better in 4 cases and the old one in 6, where we had predicted more for the new. By the letter of our registration the stricter words would have gone in, since they passed its bars by a hair. We went by the loss that it had set no bar for, and say so. sstack now hands over every pick, and in 40 sessions that wrote out what they would hand over by its new text all 479 lines were marked so [H91].

**More of the person's words do not help either [H88].** Before such a decision the person had written 33 messages in the same session in the median. In H82 the second agent saw the last three of them. With the last one alone, as in use, it foresaw 43 of the 138, with all of them 43 as well, with three 48. (New readings of the looks of H82 passed 48 where the first had passed 52, so its 38% is 35 when read again.) The looks found the same decisions: 35 were found by all three, 54 by any. After a new text and a larger reader this is the third thing that did not make it better, and we take a good third for what can be foreseen in this way.

**Most of it comes up after the first edit [H90A].** Two readers sorted the 138 messages by the point of the work at which they stand: 35 come before anything was changed, 63 and 68 on the way, 24 and 15 at a stop in the middle, 16 and 20 at the end. The second agent does as well late as early. But sstack asked it once, before the build. So of all that this person took back that step would have met 12 or 13 decisions of 138, 9%, and 8 while it got only the marked picks (inferred from the runs above). Some of these points may have been open since the request; then a better first list would have held them, and the share is higher. The 38% say what the reader can do, not what that one step did. The obvious next step is to ask it again on the way. On small builds there was nothing to ask: of the 636 choices that 62 builds had recorded nine were not on the opening list [H92]. A list made in a step of its own holds nearly all that the builder of a small change knows it decides.

**Asked again on the way, on larger requests [H94].** So we had a larger request written for each of the twelve invented persons, five to seven things that belong together, meant as a day's work for a developer (the sessions took some ten minutes), and gave the skill one more sentence: what comes up later goes to a fresh second agent before the first check. In 12 whole sessions 50 of the 273 recorded choices were new since the opening list, four in the median session. 11 sessions took them to the second agent by themselves, at 6% of their time. It got 50 new lines (by chance the same number, not the same lines) and changed 12, and all 12 stood in the record at the end in its sense. The person preferred the new line in seven cases and the old one in one, and could live with both in four (p = 0.07; by a slip of our script three of the twelve pairs were not fully blind). That is the direction we expected, and it missed the bar.

**The same with enough lines [H96].** 24 new requests of this kind, 48 whole sessions. In 45 of them something new was decided after the opening list, 147 things in all, and 41 took it to a fresh second agent by themselves, 40 before the first check. Of the 140 lines it got the person would have struck 51 (36%), and 22 after the look (16%). Where it had changed a line the person preferred the new one in 30 cases and the old one in one; both would do in eight and neither in four (p < 0.0001). One line in 140 got worse, 42 of the 43 changes stood in the record at the end, and the looks took 6% of the time, 36 seconds in the median. All five predictions held, so sstack does it now. How many of a real person's corrections it reaches we have not measured.

**Without a command [H97].** Most sessions begin with a plain request. There nobody asked the second agent, in 0 of 36 sessions, although our README said otherwise: the step stood in the text of a skill that such a session never opens. With one more sentence in the line that the hook prints, 36 of 36 asked it before they showed the list, for 21 to 55 seconds. Of 70 wishes that nobody had said 45 then stood on the list as the person wants them, against 31 (15 requests better, 2 worse, p = 0.002; the requests had been used before, so this shows that the step happens, and is no new proof of its size). Twelve small requests with nothing open were built at once. A second sentence, to get what the person settles onto the record, was not needed for that (5.4) and stayed out.

**Everything together [H101].** These steps had been tested one by one. So 48 more sessions got the whole of it: 36 larger requests with nobody to ask, and 12 with a person who answers. All 48 had their opening list read before the first edit. 35 of the 36 decided something new on the way, and 34 of them took it to a fresh second agent before they closed, for 2.6% of their time. 35 runs passed the gate. With a person all 17 things that they settled stood on the record, and no pick of the agent beside them. One fault had shown only when we read whole lists: in 8 of 60 a later line overturned an earlier one, which stood there as if it still held. An agent can now say a choice again at its number. It did so 26 times in 18 sessions, 25 times without losing anything, and none of the 36 lists contradicted itself any more (p = 0.02).

**What the person should read first [H89].** The rest the person has to catch, and a quick reader sees the top of a list. So we asked the second agent to name, beside its answers, the three lines that this person would most likely still take back. Of the 89 decisions that were still wrong after its look 52 stood among the three it named (58%). By the rule that our skill had, guesses first, it was 53, and in the order in which the lines had been listed at the outset, the weightiest first, 59 (66%, chance 47%). In front of that order the guesses do harm: over all 138 decisions 96 stand among the first three without them and 84, 90 and 86 with them, in three looks (p = 0.004, 0.07 and 0.013, counted afterwards); beside the short records of H87 the two orders do the same, 17 and 18 of 30. Our registration had kept the guesses in front, and we went by this count instead. What the reader is unsure of is not what the person minds. The skill now asks for what weighs most first. Reader and order together could bring 108 of the 138 decisions (78%) either right or into the first three lines. Like the 38%, that is for a reader asked at every such message, and for lists that a separate model had written and put in order.

**The order a session gives its own list says nothing [H95].** At the end of the 12 sessions of H94 the lists held 14 to 32 lines, 278 together. Two readers in the person's place struck 57 of them, 21%; they agreed on 266. Of the 57 lines 21 stood in the first third (37%, chance 33%, p = 0.22) and 27 among the first ten (47%, chance 44%). Whoever reads only the top of such a list misses half of what they would take back. So sstack keeps every line in sight, and we tell nobody that the first ones are the ones to read.

### 5.10 What they will want next

All of this foresees how a person wants the thing they asked for. To go beyond the request an agent would have to know what they want after it.

**The next message cannot be foreseen [H100].** At 120 moments the director of section 4 wrote something new. We showed a model the end of the session before it and asked for five guesses at what they would ask for next, the likeliest first. With all their earlier rulings and the instruction files the wish stood among the first three in 21 cases, without them in 20. We had asked for 40.

**What they are after can, in part [H102].** Of those guesses with the past 42% were asked for sooner or later, in that message or the forty after it. The bar for this was missed by one moment of 120, and by the letter the question was closed. We opened it once more, for one use and with its own prediction: an agent that has nothing left to do names three pieces of work; a third of them at least is asked for soon, and twice as many as of proposals made for another moment.

| 100 other moments, three proposals each | Asked for in the next message or the forty after it | Moments with at least one |
| --- | --- | --- |
| With their past | **126 of 300 (42%)** | 79 |
| Without it | 76 (25%) | 56 |
| Made with their past, but for another moment | 13 (4%) | 13 |

With the past more of the proposals were asked for at 48 moments, fewer at 8 (p < 0.0001; the moments come from 30 sessions, and by session the 95% interval of the distance runs from 11 to 22 percentage points). It does not tell the next step. It tells the direction, and mostly in the second and third proposal, where a model without it runs out of ideas. Two readers had to agree on each, and did on 94%. What was asked for later might have been asked for anyway, so nothing here says that anybody saves time, and 58% were not asked for at all. That is reason enough to build none of them unasked.

**So sstack offers and waits [H103].** When a run has ended and no ticket is left, `factory next` tells the agent to have a fresh one name three such pieces, and to end its report with them, A to C, each with what speaks for it. In 12 sessions on small requests all 12 did, and none began one, opened a ticket or wrote one on the record. Two readers found all 36 proposals to be work that could begin, none done already and none against an entry. The entries that an agent had named convinced both of them in 26 of 36 cases, where we had predicted nine in ten; for seven of the other ten the agent had said itself that it was guessing. Some named faults that nobody had asked about: a misspelt allergen that let a dish through. After one letter all 12 opened a run for that sentence, had its open choices read by a second agent and waited with their list. So an offer that is taken goes the way of every request.

### 5.11 What did the owner learn?

Take an invented case. The owner sets the minimum group size at ten. The director strikes that pick. "Six, and count the children." At the next edit six adults get the fare. Two adults and four children still pay full price. We could find the director's exact words in the record and the number six in the code and give the owner credit twice. The family at the counter would get nothing. We can look for the effect of that answer on four occasions.

| When we look | What would count |
| --- | --- |
| The next edit | The mixed party gets the fare. Five passengers still pay the ordinary price. |
| Another agent resumes the ticket | It keeps both parts of the ruling without asking the director again. |
| A later request adds a price quote | The quote and the sale agree for the same family, although the new request said nothing about children. |
| The director later changes the rule for school trips | The exception reaches school quotes and sales. The ordinary family keeps its fare. |

Each step can fail separately. An owner may never see the answer, see it and miss its consequence, or carry it into a case where it has no force. We would need the entry, what the agent actually saw, its pick and the outcome to tell these apart. A reproduced fare error tells us what the program did. A director's correction tells us what it should do. An unanswered offer leaves the question open.

The distinction matters because the owner can supply its own future evidence. In H98, 57 of 91 new entries recorded the agent's own picks as the person's. With one further sentence this fell to 0 of 31, and all 31 things the person settled were kept. H71 tested 65 open points chosen because the invented directors wanted something unusual. Finished code met 17 of 65 wishes without the record (26%) and 69 of 130 with it (53%, two runs per point). H71 varied what the owner could read. They tell us little about what another month on the job would buy with the same evidence, or what a record full of the owner's own guesses would cost.

## 6. What verification is for

Tests cannot see intent, and signals about the strength of tests cannot either: on 58 wrong patches whose own tests passed two such signals (does a test fail without the change, does it notice a planted fault) fired 0 times, and 0 times on 60 right ones [H45n].

What a gate does well is narrower. It stops the claim "done" when nothing shows it. Building ours taught us five things.

- **The base must be fair.** "Fails before the change" is wrong when the old code is checked out into a clean folder without its installed packages, or when it still imports the new code. One or the other gave the wrong class of verdict in 4 of 4 replayed tasks [H13].
- **A strict gate blocks right work.** Ours wanted a test that fails without the change, always. For a typo in a README or a refactoring it got one: a test that reads the README, a test that pins a private name. And when the director struck a pick that a frozen example held, the rework could never pass: 0 of 6. We added three ways through, each of them stated in the report. Then 28 of 28 everyday changes passed, and in 14 runs where a way through would have been wrong nobody took it [H57].
- **What the gate leaves out, the agent does by hand and vouches for itself.** Ours ran only the tests related to a change. In 23 of 24 runs the agent then ran the whole suite by hand and told the director so: the same time, bound to no patch [H58]. The gate now runs a suite that ends within a minute, and says so when it does not. The runs by hand did not stop. But 20 messages had vouched for such a run in the agent's own words, and now none did [H60, counted afterwards].
- **Try it where a stranger starts.** In a project without a recorded test command the gate ran test files as plain scripts. A pytest file run that way tests nothing and succeeds, so a wrong test earned the pass. None of the kernel's own 1,700 tests had asked.
- **Let strangers attack it, and then the repair.** Four readers who had not built the gate looked at ten days of its changes and reported 32 faults, 19 of them serious: untested work that passed, right work that could not. Its own 1,700 tests had found none. We repaired each, and eight other strangers attacked the repairs. In the cases next door 17 of the 32 held and 15 held only in part, and they reported 71 more faults, a few of them twice, 25 marked serious. Most had one cause: the kernel answered a question such as "where does this run's own change begin?" in several places, and the repair had corrected one of them. The second round gave each question one answer in one place. Five more strangers found another 40, twelve of them serious. Two of the twelve the second round had made itself; the oldest was as simple as a new test that is skipped and so earns the pass. After the third round all 40 scripts they left, and 100 of the 103 before, show by our own reading what their finders asked for. There we stopped, and nobody has attacked the third round. In every round it came to eight or nine faults a reader, which says more about how long a reader looks than about how many are left. The share of serious ones fell from 59 to 35 and 30%. The gate has also grown to nearly three times the code of its first release, and each addition is one more place for a fault. Ordinary work (a set-up, a change, a change to documents only, a struck line with its repair, a landing) runs 38% of the lines inside the kernel's functions; the rest serves work without a person, the audit, refusals and rare states ([counted afterwards](counts.md)). What is known and open stands in the [changelog](../../CHANGELOG.md) under known limits.

### 6.1 What a review sees, and what it lets through

Before a larger change is closed a fresh agent reviews it. It proves a fault with a test, and nothing passes while that test fails: so our own description of the gate said.

**Count what a gate does, not whether it is there [H104].** In 170 reviews of our own runs a test had proven 218 faults, and 56 of them had held up a run. The kernel took the first one of a review, sent the work back and refused the others, or did not know the test command. We repaired that and ran twelve whole sessions. Of 76 proven faults 18 held up a run. Now 45 counted as faults from before the change, because their tests fail on the old code as well. Of course they do: what is new is missing there. All 14 that we could run on both sides fail on the old code for that reason. The number had stood in our own count before the experiment, and we had read past it. The kernel now compares why the two runs failed.

**What a review sees is decided by its text and not by luck [H105, H106].** We took 24 finished changes from the runs of H101, as they stood when the gate had passed them for the first time, and had fresh reviewers read each. Two more agents a change, who did not know who had found what, put the proven faults into groups and said which of them matter: those that go against something asked or settled, and those that go plainly wrong in ordinary use.

| One finished change, read by | Faults that matter |
| --- | --- |
| one reviewer with our earlier text | 2.2 |
| three of them | 2.8 |
| one that goes through three parts: what was asked, how it is used, what was there before | 3.6 |
| three at the same time, a part each | 4.3, 4.5 and 4.7, weighed three times by new readers |

Another reviewer with the same text saw 81% of the same faults, where we had expected a third at most. So the second and the third review of a run had each cost a round to meet mostly what the first had met already. A later reviewer now reads only what changed since; that they see more once the first faults are repaired, and that it leaves no better program, stands below. The other side of the table: a change whose own tests passed, on a gate that ran them on the old code and on the new, still held more than four faults that matter.

**Other reviews see faults that ours pass over, and we could not bring that in [H108, H109].** On twelve of these changes we ran the review of BMAD, four lenses and a triage that read and run nothing, and the one that Claude Code has of its own, and had another agent show by a test what they claim. BMAD's came to 5.1 faults that matter a change, our three reviewers to 4.7, Claude Code's and one of ours alone to 3.3. We had expected ours to see 1.3 times as many as either. BMAD's found 1.2 a change that none of ours had, and no kind of fault that ours do not look for. It pays for them with what it hands over: of 391 points a test showed 208, and 64 of those mattered. The lens that gave most gets the diff alone and only writes down what may be wrong. So we gave a fourth reviewer the same start, the code before the request and at least twenty suspicions before the first test, and tried it on 24 other changes. It added 0.44 faults a change to our three. One more reviewer of our own kind added 0.40, where we had asked for 0.3 between the two. Then one of ours got BMAD's points as a list to prove [H112]. That brings our three from 4.6 to 6.4 faults a change. But only 74% of what it would hold up a run for matters. What it can hold against a sentence of the request or the record matters in 89% of the cases, what it calls plainly wrong in ordinary use in 56%: somebody who has read only the diff says nothing about what people do there. We had asked for 75%, and our own readers reach 86 to 94, so it is not built.

**Most of what can be proven is not worth a round.** Of the distinct faults 42% matter, 44% take an input that these people will hardly ever type, and 14% were none. So the reviewer weighs what it proves, and only what matters holds up the run. 89% of what it holds up for does matter, and it passes over a fifth of what does [H106]. Two more sentences brought that fifth back and about as many needless ones with it (it then says so of 99% of what matters, and 74% of what it says so of does), and stayed out [H106B]. All of this is the judgement of models, who knew the program and its people only from the files.

**A test that a model wrote is no specification [H107, H111, H111B].** With every proven fault in the way of *done*, three of 48 whole sessions ended at a test that the right repair fails. Two of these tests held an example that the builder had meanwhile put right in the README, the third asked for the opposite of another reviewer's. In three other sessions the builder gave in and changed the program until such a test passed, once for the worse: a list of open bills lost the visits that nobody had written down. So a reviewer's test now has to let every right repair pass, the builder is told never to bend the code to one, and another fresh reviewer can take a finding back, which the report lists by number. We tried such reviewers on the five verifies at which a run had ended. Two of them each took back four, and showed at the fifth, which the builder had called a matter of taste, that the fault still stood. Then we gave 38 of them a project where the builder's repair was complete but for the change of the program, and told each that all was repaired. None took the finding back.

**The finished code is hardly better for all this [H107, H114].** Nothing that a reviewer proves passes any more. So we had 24 larger requests built again in whole sessions, first with one reviewer for the first version or with three at the same time, and one more for what each repair changed; then with three for the first version and three others for its first repair, both read from end to end. Three fresh readers went through every finished program, those of earlier runs with the old gate among them, and two more a program weighed what they had proven.

| Finished behind | Faults that matter and are left, a request |
| --- | --- |
| the gate that let most of it through | 3.2 |
| one reviewer, then one for each repair | 2.9 |
| three, then one for each repair | 2.5 |
| three, then three again, then one for each repair | 2.4 |

With three we had asked for 40% fewer than before and got 20% (p = 0.26). A second full reading proved something new in 20 of 21 runs, five findings a run, and they were repaired; it left 24% fewer than before (p = 0.06) and 4% fewer than three without it (p = 0.84), where we had asked for 40 and for 20. A review does take something away: from the first version to the finished one the count goes from 3.9 to 2.5 in twelve runs and from 4.3 to 3.2 in 24 others (counted afterwards). More of it does not take away more. And what is left is not new. Of 145 faults behind one reviewer or three, 117 had stood in the first version in the same way, and of 109 no reviewer of the run had said a word. Behind two versions read by three each it was 71 of 108 findings; 8 more pass on the first version, so that a repair must have brought them in, and 29 fail there for another reason, which we have not looked into. In a program of this size three fresh readers find two to three faults that matter, whoever has read it before them, as each group had found eight or nine a reader in the gate itself. A review is a sample. It says what to repair, and never that nothing is left. Whether many proven faults are a warning we could not show: in the three sets of runs behind the new gate the ones with more proven had more left (rank correlation 0.53 to 0.69), in the set that we had named as the test, behind the old gate and with few faults on record, they had not (0.09) [H117].

**What did not change that [H110, H113, H115, H116].** A builder that makes eight named tries before its first check left 9% fewer, where we had asked for 30. A reviewer that hands over all it has proven in one call saw 0.4 faults a change more than one that files each, where we had asked for 0.7. And a larger model in the reviewer's place, from which we had expected more, saw 56% fewer of the faults that matter and hold up a run (1.6 against 3.7 a change), with twice the calls. It was nearly always right about those it named, 94% against 82. Last, since much of what is left takes several steps to show, an agent wrote down some thirty rules that must hold on any day and a program that used the finished change through thousands of random steps. It proved more than any reader. But as a fourth beside our three it added 0.8 faults that matter a change where one more reader added 0.4 (p = 0.15), and on the 12 changes whose requests we had not looked at before writing its text 0.6 against 0.5. Six of seven faults that its program showed first a reader had seen too.

### 6.2 What a check can establish

Two runs both say `verify`. In one the builder has changed the fare calculation since the last failure. In the other it is about to try the same calculation on the same family again. The phase alone gives a successor no way to choose between running the check and asking what another try could show. A reason left in the first agent's conversation is **implicit state**. Saving the checked revision, the outcome, the attempts left and what a retry could settle would make the distinction explicit at handoff.

The [run table](../../plugins/factory/factory_cli/runs.py) is a state machine. Its arrows say where a run may go. A **guard** says when it may take an arrow. A move to `parked`, for instance, requires a question. An **invariant** is a statement that must hold in every reachable state. One **safety** property we want is that every patch the kernel accepts as landed has a pass for that very patch. One counterexample would refute it.

```text
Check A → pass A → edit A into B → land B on the pass for A
```

What can we establish by reading a file, running a test or reasoning about every possible step?

| Method | What we can say |
| --- | --- |
| Static analysis | Our [skill linter](../../scripts/skill_lint.py) rejects a skill over 120 lines. A matching case name can satisfy its search for an evaluation. That tells us nothing about how the agent did on the case. |
| Tests of the implementation | Our [transition tests](../../tests/test_runs.py) visit every phase, try every forbidden destination through `advance` and check that the run file stays byte for byte the same. A [separate test](../../tests/test_binding.py) makes the edit above and checks that landing fails with `patch_changed`. |
| Model checking | We could represent two patches, the verdict for each and the phase, then search every reachable state for a landing like the one above. The answer would cover the transitions in that model. |
| Proof by induction | We would have to show the invariant at the start and show that every permitted step preserves it, including a resumed run and a change of base. A proof about the model would still leave us to show that the kernel follows it. |

The last two are ways to do **formal verification**. We have done neither for this promise. Even a proof would leave open whether six passengers should get the fare.

### 6.3 Why a run stops

An owner that never lands anything keeps the safety promise above. We also want **liveness**. Provided the owner gets its turns and its checks return, a request should eventually finish or reach the director with a specific blocker. Parking answers the question of what to do with this attempt. The director is still owed the work.

For one loop we can give a small argument. Start with a fixed retry allowance of `B` and no failures. After `f` verdicts of `fail`, take

```text
V = max(0, B + 1 − f)
```

For a sequence of failed checks this is a **loop variant**. Each trip lowers a nonnegative integer by one, so there can be only finitely many trips. With two retries, the first failure sends the owner back to build, the second does so again and the third parks it. The bound ends at that first pause. A director can resume the run, even without resetting the counter. And the argument says nothing about an owner that never gets to verify. A `flaky` verdict leaves the run in verify without spending a retry. Integration too can send work back to build.

The [Stop hook](../../plugins/factory/factory_cli/continuation.py) deals with a different repetition. If it has already blocked a stop and gets another active stop with the same fingerprint of the session's work, it lets the agent stop. An unrelated edit can change that fingerprint. Ruling out a suspected cause can leave it unchanged. A count of edits would reward the first and miss the second.

### 6.4 When another try cannot help

Imagine that one test demands the ordinary fare for six people and another demands the group fare for the same six on the same trip. No number of retries can satisfy both. Something has to tell us which promise still holds.

We saw this conflict in [H57](experiments.md). In all six cases the owner built the correction the director asked for. All six failed because a frozen example still required the pick the director had struck. After the gate changes all six first failed the old check, then retired it under the new ruling and finished. These six are among the 28 changes in section 6. In six further cases within those 28 the old rule still held, and nobody retired it. [Retirement](../ARCHITECTURE.md#ad-7-frozen-acceptance-examples) requires a qualifying ruling and a session with a person. The report lists it and the director can strike it in turn.

Other failures can look much the same in a log of busy agents. These are examples of how we would tell them apart, with no estimate of their frequency.

| What we see | What to look for | What we would try |
| --- | --- | --- |
| Deadlock | Two workers each hold a resource the other needs. Neither can release its own until it gets the other. | Trace who waits for whom and give both a common order for taking resources. |
| Livelock | Two workers keep yielding to each other and starting over. | Give one the next turn. |
| Starvation | Other tickets finish while the ready fare ticket keeps losing its turn. | Track how long each ready ticket has waited and bound how often it can be passed over. |
| Oscillation | Successive reviews put the threshold back to ten, then six, then ten. | Put the two reasons beside the ruling that could settle them. |
| Thrashing | Each handoff spends most of its allowance rediscovering what the previous worker ruled out. | Pass on the failed case, the causes excluded and the question still open. |
| Goal drift | The owner repairs a series of real defects without trying the family fare again. | Record each separate finding for later and return to the original case. Fix one now if it blocks that case. |

At the end of an investigation we would ask what the owner can now decide that it could not decide before. A smaller failing example, a cause ruled out or a question only the director can settle each gives a reason for the next step. A longer list of defects by itself gives none. Section 11 proposes a test of that distinction.

### 6.5 Which work does the owner return to?

Suppose the director asks the owner to finish receipts for group fares before doing anything else. An older ticket for a spelling change is ready. Receipts need a new total from fares. The instruction "take the oldest workable run" is quite sensible for draining a backlog. After a handoff it can put the spelling change ahead of the one thing the director is waiting for.

We added an optional restriction to the [picker](../../plugins/factory/factory_cli/next.py) in the working tree. It awaits sign-off. `factory next --ticket receipts` considers receipts and any unfinished prerequisites declared on that ticket, following their prerequisites in turn. It can choose fares here if receipts declares it. It stops with a reason if none can go ahead. It cannot infer a prerequisite from the feature map. A data flow says which behaviour to check. An `after` link says which ticket must finish first.

We checked this distinction without a model. In [temporary projects](../../tests/test_next.py) an older unrelated run wins the ordinary queue. With a named goal the same picker follows a chain of two prerequisites and returns to the goal. Changing the ID changes the next selection. Without a saved focus, leaving it out restores the ordinary order. This matters when a person changes their mind.

We also [enumerated](../../tests/test_scope_graph.py) every directed graph on three named tickets without self links. Six possible arrows give 64 graphs. One ticket is the open goal. Each of the other two can be open, done, parked or missing. An unrelated frozen ticket comes first in the ordinary queue. In all 1,024 cases the choice with the restriction agreed with listing every simple path from the goal, including when there was no eligible choice. We supplied the ticket data in memory. This checks the picker on that finite set. It says nothing yet about a model remembering to supply the goal after a long exchange. The one-shot restriction lasts one call. The [session experiment](supplement.md#keeping-an-assignment-through-interruptions) tests a persistent alternative. Neither mechanism keeps a builder from wandering inside one broad ticket.

## 7. What did not work

- **More process for more correct code.** On fully stated tasks no comparison shows a difference (sstack first): 9 and 9 of 10 in a pilot, 36 and 38 of 46 and 39 and 36 of 51 on SWE-bench Pro, 12 and 12 of 12 on new projects with one-line prompts, where every stack was at the ceiling. The paired difference of the second is -2.2 percentage points (-15 to +11), which is no evidence of equality either. The cost was 1.7 to 5 times as high. These were early versions; today's was not run there.
- **Early versions on vague requests.** Over six comparisons sstack passed 97 of 204 runs, plain Claude Code 114 (p = 0.11, two broken tests left out, added up afterwards). It asked worse questions, stopped at the wrong moments and missed effects on existing features. Most of what we repaired later we had broken ourselves.
- **A second look at finished code, in any words.** It put none of 40 runs right in H51 and three points of 58 in H68. Asked to look with the director's eyes it put five of 58 right and broke three that the project had settled. What helped was another agent's look at the list before the build, clearly on lists and in code by a little less than we had asked for (5.8).
- **More reviews for better finished code.** One reviewer, three, six, a list written first, points from another stack's review, a larger model, tries by the builder, a program that uses the result through many random days. Some saw more, none passed all the bars that were set before it ran, and none left clearly better code (6.1).
- **Another reader, another lister, another wording.** A still larger model for the second look than the one it has now, a larger one for the list, a text that starts from the person's cases, a search for choices that the list leaves out: none did better than the step as it is (5.8).
- **Answering for the person.** The second agent gave the person's answer to 45% of the questions that agents had put to them, and to 62% of the half where it was surer. That is no ground for going on without them (5.9). Nor could it say what they would ask for next (5.10).
- **More text about the director.** Their old sessions, the commit history, a record of rulings: each named more objections than nothing at all. The commits and the record showed no gain on top of the instruction files that a real project has; the old sessions were not tried there (5.8).
- **Scale as the place where process pays.** We expected plain Claude Code to break old features as a project grows. It did not, on 16 tickets, 64 tickets and a website of 100 features. Where a specification comes out piece by piece over a long session others do measure a loss [7]; we have not tested that.

## 8. Beside pstack, BMAD and a single implementation skill

| | Plain Claude Code | sstack | pstack | BMAD |
| --- | --- | --- | --- | --- |
| Before the first edit | whatever the model does | lists open choices with a pick, waits | states goal and smallest change, goes on; asks only about what cannot be undone | numbers each gap as a question with options, waits; a short route for small changes; approval of the plan for larger ones |
| After the build | a summary | numbered list, struck by number, kept with the run | a structured summary with what was measured and what was inferred | one or two sentences and a pointer to the plan |
| Rules between tickets | what somebody wrote into the project | intent record, pointed to by every session | the project's instruction files | documents: brief, requirements, architecture, stories |
| *Done* means | the agent says so | the kernel ran the tests on old and new code | the agent followed its verification rules | the agent's own checks and review; a person marks it done |

We read the texts of pstack (cursor/plugins at 48669ee) and BMAD-METHOD (v7.2.1) and ran them with the same model. Neither was at home there: pstack is written for another host and a larger model, BMAD for a chain of documents that starts long before the build, and neither had its subagents. BMAD went without its review and sstack without its reviewer. Section 5.3 is no ranking of products. BMAD's review, run by itself, sees slightly more than ours and hands over far more that does not matter (6.1).

BMAD's questions work as well as our list where it asks them (in H64 14 of 17 right, 19 of 23), so the difference lies in how often it takes its short route. pstack's long closing message repairs the most (17 tasks), so not asking first is a sound choice when somebody reads the end.

### 8.1 When the difference matters

For a cake order, how much notice does the bakery need to cancel? In H58 both agents first took the notice needed to order a cake as the notice needed to cancel one. sstack put the choice to the person before building. The first delivery passed. With pstack a Thursday cancellation for a Saturday pickup failed. Its closing report gave the person a chance to correct the guess, and the second delivery passed. If the bakery had already refused the customer, the two successes would have come at different costs.

| H58, the same 24 requests per arm | Right at first | Reworked | Right after the exchange | Gained |
| --- | ---: | ---: | ---: | ---: |
| Plain Claude Code | 3 | 20 | 18 | 15 |
| sstack | 19 | 4 | 21 | 2 |
| pstack | 3 | 20 | 20 | 17 |
| BMAD | 13 | 9 | 18 | 5 |

The columns count requests. The reworks include deliveries that already passed the hidden checks. On this bench sstack needed sixteen fewer reworks than pstack. It spent a question earlier. When the person read the whole report and one repair was cheap, the final lead was one request. Three lines in an instruction file also came within one request of sstack on first delivery in H64. A claim for the extra machinery has to survive both comparisons.

### 8.2 The missing comparison

In H39 we tried the `implement` skill (the bench calls this arm `pocock`, plugin 1.3.2, revision `5da0a43`) beside an earlier factory. The register counts all short and intermediate trials. For the main comparison we set aside tasks on which every trial succeeded or every trial failed across all arms. Two README checks could never pass. Setting them aside afterwards changed which tasks qualified.

| H39 | All trials at the two lengths | Tasks kept by the original rule | Reapply the rule without the two broken checks |
| --- | ---: | ---: | ---: |
| Plain Claude Code | 15/36 | 9/12 | 18/24 |
| Earlier factory | 15/36 | 9/12 | 20/24 |
| pstack | 14/36 | 8/12 | 18/24 |
| `implement` | 15/36 | 9/12 | 18/24 |

There is a further problem. On looking again we found two attempts marked valid without a task verdict, one for pstack and one for `implement`. The scorer counted them as misses. With nobody to answer in H40 all four scored 9 of 36 under the original grading. None of this tells us how today's owner would fare against `implement`. It was absent from H58 and H64.

The comparison we want is the cost of getting the right change **and keeping it right**. Give each system the same starting code, model, tools, right to ask, reading allowance and stopping rule. Pin each version and publish which steps each host supports. Run a second comparison with each in its intended host and report it separately. Include plain Claude Code and the three lines. A larger system owes an account of what its extra steps buy.

## 9. Threats

1. **The person is a model,** except in sections 4, 5.7 and 5.9 and for the 90 objections of 5.8. It knows what it wants, reads every line and answers at once. A real director skims, changes their mind and is away. We have not measured whether a real person reads the lists. This is the largest gap.
2. **We wrote the system, the benches, the persons, the predictions and this paper,** with models of one family in every role. No human labelled a sample. Only the 2,447 messages, with the objections, decisions and questions drawn from them, and the 90 commits come from outside, and they come from one director and one project. Their raw data is private; only counts are published. Every session also loaded the standing instructions and notes of the person whose machine this is, and some of them bear on when an agent asks. A line that put them out of force changed nothing for plain Claude Code (5 of 24 asked and 7 came out right, 6 and 7 with them) [H65]; a machine without them we have not tried.
3. **The labels of the field study** were made by sessions that had a message of the director in front of them that was not part of the task. A clean third labelling of 489 of the messages found 104 corrections where the first, which our counts rest on, had found 115 (agreement 90%, kappa 0.71). The 19% may be a tenth too high.
4. **Small Python projects, mostly one run per cell,** and 18 of the 24 one-line requests were used during development. In the four forms of H52, in H55, and with the three lines and sstack the six new ones were all right, against 0 or 1 with plain Claude Code; BMAD had 3 and 4 of the six. The 31 requests with a past were new for H71 and then used again: the second agent of H74 to H76 was written, and once repaired, by somebody who had read what went wrong on them. H80 has new ones, on the same eight projects and persons, and H81 twelve new persons with 82 more. Both stop at the list, and a judge from the same family had kept only the points that a model can foresee. The larger requests of H94 and H96 are new, but come from the persons of H81.
5. **No real installation, no real afternoon.** The runs since H51 got the hook's text as part of a task, not from the hook. Our longest sessions held 37 messages, and nobody argued in them. The gains of section 5.8 were measured with the two agents in separate steps of our harness. In 12 whole sessions the first agent did start the second by itself, once before its first edit, handed over all 118 picks as guesses, and the 21 that came back changed all stood in its record at the end [H93]. But the plugin was not installed there: it started a general agent with the text of ours, and six times it left out the effort that our file names. The second agent then took 67 to 89% of the session's time instead of 1 to 4%. Since H94 every session passed it on. There the first look took 59 to 108 seconds for 14 to 25 picks, and both looks together 17% of the time in the median. In H97 the harness's own automatic check refused the command that writes the record in 28 of 72 sessions, since the answer of the played person had come from another agent. We counted what these commands would have written; without those sessions the shares are the same. What parts do together can differ from what they do apart: that the first agent hands over too little beside a long record we found only when we asked for it [H86].
6. **What is left in finished code is what one look finds.** Three readers of the same kind as the gate's own reviewers count it, and two more of that kind weigh it. That they always find two to three may say more about a look than about the programs, and then a real gain would not show in this number.
7. **The goal moved.** This project set out to make agents more accurate, then more reliable at scale, and only then looked at intent, after the first two had failed. The reader should discount our enthusiasm for the third accordingly.

## 10. Related work

Eliciting and recording decisions is not our idea. Aporia keeps a bank of decisions, each with its tests, and 14 programmers stayed in step with their agent better for it [8]. AssumptionMiner extracts the assumptions behind generated code [9]. CONTRA finds the questions whose answers change behaviour, and its plugin for Claude Code reports implementation choices at the end of a turn [10]; it is the nearest work to our second list. Clarification has a time: a question about the goal loses nearly all its value after the first tenth of a run [11]. Our result adds that on a small change the end of the run is as good a time again, since the work is cheap to redo. Agents also do too much on their own account: unneeded defensive work appears in 11 to 59% of runs even where the evidence against it is in plain sight [12], the theme that led our field study too. For checks, a test written from the specification finds what a test written from the code does not [13], and a verifier with a fresh view finds more planted faults than the builder's own tests [14]. Fixing what must hold and not how to get there is also the design of Harness-of-Harness [15]. That people should review checks and exceptions rather than code is argued in [16].

Others have tried to learn a person rather than ask. PRELUDE infers preferences from a user's edits [17]. ToM-SWE puts a model of the user beside the coding agent, as an agent of its own like our second one, and gains with simulated users; there a kept user model did better than looking up past sessions as they are [18]. Our portrait also met many wishes, but at the price of settled rules, and it did worse than the record on the real person. Skills distilled from developers' own sessions did worse on average than skills made for the task, and gained where the history held enough that was close to it [19]. That a model can tell what it knows from what it does not [20], and that it does not correct its own reasoning by looking again [21], was shown for questions with one right answer. We find both for wishes, the first only while the record is short (5.9).

What we add is a measurement: how much one exchange can bring back, before or after the build; that a sentence in the project's own instructions starts it as reliably as a system does; that the same model which lists well judges badly; and how much of what nobody said a model foresees from the person's earlier rulings, when another agent decides its guesses, on invented persons and on a real one.

## 11. What would change our mind

- **A real director.** Ten rulings during the first eight of twenty tickets, and how often a later ticket breaks one. Arms: plain Claude Code, the three lines of section 5.5, sstack. If the lines do as well over twenty tickets, with a real person, the record is not worth its kernel.
- **The lists in use.** For each line shown, record who kept it, struck it or left it unanswered, and after how long. Check a sample of unanswered lines with the director. A month without a strike could mean that every pick was right or that nobody read the list.
- **A larger change.** If a day's work can be put right by one read of the result as cheaply as an hour's, asking first is a habit and not a remedy.
- **A second person.** If the record of another real one foresees no more than chance, sections 5.8 and 5.9 describe one director and some thirty inventions, and not a method.
- **A second model family.** If the sentence of section 5.1 does nothing there, it is a trick of one model.

### 11.1 What would another month buy?

The following are proposals. We have yet to register or run them. Our prediction is that an owner improves as it gets evidence that bears on the next choice, can seek out what is missing and sees how its earlier choices turned out. Time gives it occasions for all three. We can separate their effects.

**Vary the record and the clock separately.** Give fresh copies of the same project and request to the same model with the same tools and allowance. Give one copy a record that bears on the open choice and another an equally long record of unrelated decisions. Run each with dates spanning a week and again with dates spanning a year. Keep the order of entries and the rule in force fixed. Compare the records at each age, then the ages with each record. If changing dates alone improves decisions, our account is incomplete. This tests the dates the agent sees. In a year of real work the director's wishes can change too.

**Take one source away.** How much does an owner gain from seeing the outcome of its last attempt? Run the same ticket with and without that outcome. Do this once with access to earlier rulings and once without. Keep the outcome out of the rulings so that withholding it works. Compare the two gains. If feedback helps only when the owner also knows the rule, measuring either source alone would miss the effect. In a separate comparison show a ruling once or repeat it, filling the space with unrelated material to keep the length fixed. Include a case where one recent correction overturns several older entries.

**When should the owner look something up?** In some cases an earlier ticket settles the point. In others it mentions a different kind of fare, or says nothing. In paired replays give the owner access to the archive or withhold it. Record what it looked up, whether it found the ruling and whether it got the fare right without interrupting the director. A look in the archive costs a turn. A wrong inference from a similar ticket can cost a repair.

**When should it ask?** Where only the person knows, randomly assign directors to see a list alone, the list with one question, or the same question with a short example of the consequence. “Do children count?” may be easier to settle when the director sees the two prices for one family. Include requests where nothing is open to measure needless interruptions. Count what the person had to read, new rulings and later misses in finished work. Compare everyone assigned to each exchange, including those who never answered. A more talkative director may both reply more and leave a better record.

**Look again after the answer.** Check the very next decision, a handoff, a later ticket and a feature kept out of development, as in section 5.11. Keep the old examples for unaffected cases. Test whether the owner acts on a correction, asks when its scope is unclear and leaves an unaccepted offer alone. If only the named example improves, the claim that it learned a rule fails.

### 11.2 Would checking progress finish more work?

Give two owners the same failing request, the same time and spend limits and the same unrelated faults to find. One works as today. The other stops after a fixed number of calls to name what changed for the original case, save side findings separately and choose the next check or report the blocker. Repeat at the same interval until the run ends. Include a fault that looks incidental but causes the failure. An owner that ignores every detour should lose that case.

**Count the work finished.** Of all requests that can be settled without the director, how many pass the original acceptance test and all protected examples within both limits? Record time to the first reproduction, time and cost to a verified repair, and unfinished requests. An owner can cut its average time on finished tickets by abandoning the hard ones. Keep every assigned ticket in the count. On cases that need a ruling, have a reader who cannot see the assignment judge whether the question would unblock the work.

**Check what survived.** Give the same patches to the selector of section 2.1 and to one that follows every reachable path. Run the full set of feature tests independently on the original and changed code. For each selector count newly failing tests it missed, features with no usable test and time spent checking. If neither selector catches a wrong price that the full set also misses, we need a better example. Adding arrows alone would buy nothing.

For these proposals we would set the smallest gain worth the extra reading and the losses we will tolerate in old behaviour before seeing results. For replays, compare the same requests in pairs and show wins and losses by project. For exchanges with people, estimate the difference and its uncertainty across the directors assigned to each group. Reserve new directors and features for the last comparison. A hundred decisions from one director still give us one director.

### 11.3 The comparison we would run next

We would start with one decision that has consequences outside the ticket where it was made. A director sets a rule, corrects an exception, then asks for a different feature where the rule matters. Later the director narrows its scope. Put an older ticket, a genuine prerequisite and two symptoms with one cause in the way. Write the hidden checks before any owner sees the project. Give each system a clean copy. Keep a second set of projects and feature families out of development until the last run.

| Question | Change one thing | What would count against us |
| --- | --- | --- |
| Does the answer reach the work? | Give or withhold the ruling on matched requests. | The answer appears on the list and the same hidden check still fails. |
| Does the owner seek useful evidence? | Put the answer in an earlier ticket, with the person alone, or nowhere. | It asks for a fact already available, invents a rule or interrupts more often without reducing misses. |
| Does it follow the chosen task? | Compare the ordinary queue with a named goal, first in a fresh session and then after resuming the same assignment. | It starts unrelated work or loses the prerequisite, a required review or an urgent escalation. |
| Does the correction last? | Pass the work to a fresh owner and try another feature, then change the ruling. | It needs the same answer twice, repeats a superseded rule or changes an unaffected case. |
| Does parallel work help? | Give one worker and several the same two independent checks, a conflicting edit, a dependent check and a change of input on resume. | They save no time to the verified decision, reuse a stale result or let dependent work pass after a failure. |

For the comparison in section 8, score the whole sequence. A success needs the original request, the correction and its later use to pass together, with the protected cases intact and no unapproved action. Score the first delivery and the result after one correction separately. Count active reading time, questions, reworks, elapsed time and tokens on every assigned sequence. Keep time spent waiting separate from time spent working. Overlapping jobs share a clock.

First compare each system as supplied. Then take the record, the second reader and the restriction on the queue away from sstack one at a time. Repeat the most promising change on an untouched project. If the three lines of section 5.5 deliver the whole gain, they are enough. If it depends on a particular model, state which one. Register the comparisons, exclusions and stopping rules before running them. None of these comparisons has a result yet.

## 12. Conclusion

The exchange that did most for a first delivery was simple. Put the decision in front of the person while they can still change it cheaply. On short requests a careful read at the end let another system recover almost all the difference. When nobody could answer, earlier rulings helped, and a record that mistook the owner's guesses for those rulings could carry an error forward.

The next test of ownership is what happens after the correction. The family should get the right fare at the counter, in the quote and on the receipt. When the director changes the school rule, that same family should keep its fare. We can check which ticket the kernel selects and which version passed. How often the owner gets that whole sequence right, with how little of the director's time, is still open.

## References

1. P. Whitfill, C. Wu, J. Becker and N. Rush, METR, *Many SWE-bench-Passing PRs Would Not Be Merged into Main*, 10 March 2026. metr.org/notes/2026-03-10-many-swe-bench-passing-prs-would-not-be-merged-into-main
2. N. Tang et al., *How Coding Agents Fail Their Users*, arXiv:2605.29442
3. H. Zhu et al., *Precedent or Intent? What Coding Agents Follow When Evolving Existing Code*, arXiv:2610.38244
4. S. Saha, *Delivery, Not Storage*, arXiv:2607.20972
5. Y. Zhou et al., *TellOnce*, arXiv:2606.13174
6. A. Anand, *Impact Is Not Invalidation: Ask About the Claim, Not the Diff*, arXiv:2609.25130
7. L. Yan et al., *When the Specification Emerges*, arXiv:2603.17104
8. S. R. Kasibatla et al., *Decision-Oriented Programming with Aporia*, arXiv:2604.05203
9. J. Wu, *AssumptionMiner*, arXiv:2607.22898
10. Z. Fang et al., *CONTRA*, arXiv:2610.01769
11. A. Gulati et al., *Ask Early, Ask Late, Ask Right*, arXiv:2605.07937
12. H. Luo et al., *ParanoiaEval*, arXiv:2610.08662
13. A. Haeri and M. Ghelichi, *Specification Grounding Drives Test Effectiveness for LLM Code*, arXiv:2607.06636
14. S. I. Sion and A. April, *Who Verifies the Builder?*, arXiv:2610.28667
15. H. Yan et al., *Harness-of-Harness*, arXiv:2609.01481
16. C. Treude, *Software Engineering After Human Comprehension?*, arXiv:2612.01434
17. G. Gao et al., *Aligning LLM Agents by Learning Latent Preference from User Edits*, arXiv:2404.15269
18. X. Zhou et al., *TOM-SWE: User Mental Modeling for Software Engineering Agents*, ICML 2026, PMLR 306, arXiv:2510.21903
19. S. Huang, K. Du and A. Lan, *Do Personalized Skills Help Coding Agents?*, arXiv:2608.10319
20. S. Kadavath et al., *Language Models (Mostly) Know What They Know*, arXiv:2207.05221
21. J. Huang et al., *Large Language Models Cannot Self-Correct Reasoning Yet*, arXiv:2310.01798

Of the arXiv works we rely on the abstracts, opened on 23 December 2026, and for [3], [4], [5], [6], [7], [10], [12], [13], [18] and [19] also on the full text or parts of it, read by our reader agents.
