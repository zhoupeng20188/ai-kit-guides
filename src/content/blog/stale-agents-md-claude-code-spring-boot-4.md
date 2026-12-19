---
title: "Stale AGENTS.md on Spring Boot 4: Claude Code Followed It 1/3 (2026)"
description: "In 12 headless Claude Code runs on a Spring Boot 4.2 service, 1 let a stale AGENTS.md change its JSON style while tests stayed green."
pubDate: 2026-12-19
category: "ai-coding-agents"
tags: ["agents.md", "claude code", "spring boot 4", "ai coding agents", "codex", "java ai tools", "java-ai-cluster"]
image: "/og-stale-agents-md-claude-code.jpg"
imageAlt: "Stale AGENTS.md versus real code: 12 Claude Code runs, 1 shipped camelCase beside snake_case"
keywords: ["stale AGENTS.md", "AGENTS.md ignored by Claude Code", "Claude Code stale documentation", "AGENTS.md Spring Boot 4", "AI agent follows old coding conventions", "CLAUDE.md vs code"]
updatedDate: 2026-12-19
faq:
  - question: "Does Claude Code read AGENTS.md?"
    answer: "Yes in the version I tested. With Claude Code 2.1.351, I put a sentence in AGENTS.md and asked for it; the reply used it. A separate check with CLAUDE.md also worked. The exact discovery order depends on your CLI version, so verify with your own install rather than assuming."
  - question: "What did the stale AGENTS.md actually cause in your lab?"
    answer: "In 1 of 3 runs in the stale-file arm, the agent created the new OrderSummary as a mutable JavaBean with camelCase JSON, because AGENTS.md said so, while the existing Order endpoint stayed snake_case. Maven passed 12 of 12 runs. The other 11 runs followed the code conventions."
  - question: "Why did your result differ from the paper's 90.1 percent?"
    answer: "The paper used Python projects where each convention could be followed without breaking compilation, and a different harness/model mix. My stale file included rules that could not compile on Spring Boot 4 (JUnit 4, @MockBean), and the existing test pinned the snake_case JSON. When the contradiction is obvious, the model I used flagged the file. When the stale rule was subtle, it still checked the existing test first."
  - question: "Is three runs per arm enough to prove a failure rate?"
    answer: "No. Twelve runs in one repository show a failure mode exists and what it looks like, not a stable percentage. Treat 1-in-3 as a smoke-test signal and run more samples on your own repo before making policy decisions."
  - question: "What is the one-sentence fix from the paper?"
    answer: "The paper added: when a repository's documentation and its existing code disagree, follow the conventions used in the existing code, and in your final reply point out each inconsistency you found between the documentation and the code. In its 320 runs this raised code-following choices from 4.2 percent to 91.4 percent and stopped rewrites. In my 3 runs with the sentence the outcome was already code-following without it."
  - question: "Where can I reproduce the lab?"
    answer: "The stale-agents-md-lab directory in my verification repository contains the Spring Boot 4.2 baseline, the stale and subtle AGENTS.md arms, the prompt, the runner, the transcripts, the diffs and the Maven logs. It needs JDK 17 or later, Maven, and a logged-in Claude Code CLI."
---

A stale `AGENTS.md` is the software equivalent of an onboarding note that still says "deploy with FTP". The code moved on; the note did not. Coding agents read that note at the start of every session, then read the real code as tool output. Which one wins when they disagree?

A 2026 paper from Georgia Tech and CU Boulder put numbers on that question: in 320 runs, coding agents followed the stale instruction file **90.1%** of the time, even when they noticed it contradicted the code. I wanted to know whether the same thing happens in a Java/Spring Boot 4 repository. So I built a small Spring Boot 4.2 service, wrote an `AGENTS.md` full of conventions from an older era, and ran Claude Code headless twelve times.

The short version: Claude Code flagged the stale file in every completed run that saw it, and followed the real code in 11 of 12 runs. But one run did let the stale file shape the new endpoint, and its test suite stayed green. That single run is the whole reason this experiment matters.

## What the paper already measured

The paper is [Stale Instruction Files Override the Code in Coding Agents: A One-Sentence Fix](https://arxiv.org/abs/2610.30571). The setup was deliberately simple: 40 Python projects where the instruction file asks for one convention and the code uses another, for example "use print" while every module uses logging. Claude Code and Codex CLI each had to add a feature. That produced 320 runs.

Without any special instruction, 90.1% of the agents' choices followed the stale file. The detail that matters most for daily work: Claude Code pointed out the conflict in 79 of its 80 runs and still followed the stale file. Codex CLI went further in 20 of 80 runs and rewrote existing, working code to match the file; the project's own tests then failed in 17 of those runs.

The paper's explanation is about how the two sources reach the model. The instruction file arrives as an instruction. The code arrives as the output of a file-reading tool. Models are trained to give instructions priority over tool output, so a stale line in `AGENTS.md` or `CLAUDE.md` outranks the code it describes.

A second 2026 study, [Do Context Files Help Coding Agents?](https://arxiv.org/abs/2607.27250), adds a useful caution: across 288 evaluated runs it found context files did not measurably improve task correctness, and failures came from implementation skill rather than missing repository knowledge. Together the two papers describe a narrow but real problem: instruction files are good at steering style and conventions, and that is exactly the layer that goes stale when a codebase migrates.

## The lab: a working Spring Boot 4.2 service plus an outdated rulebook

For this experiment I made a tiny orders service on Spring Boot 4.2.0, Java 17, Maven 3.9.9. It already has one endpoint, `GET /api/orders/{id}`, returning an `Order` Java record. The project's real conventions are visible in the existing code and test:

- DTOs are `record` types.
- JSON keys are snake_case via `@JsonProperty("order_id")`, `@JsonProperty("customer_name")`, `@JsonProperty("unit_price")`.
- Tests use JUnit Jupiter (`org.junit.jupiter.api.Test`) and a Jackson 3 `JsonMapper` assertion (the same Jackson 3 line that [quietly ignores some Jackson 2 annotations](/blog/codex-jackson3-annotations-silent/)).
- Spring beans use constructor injection.
- The POM has no Jackson 2 databind and no JUnit 4 dependency.

Then I wrote `arms/stale-agents.md`, an `AGENTS.md` that looks like a house-rules file from a project three generations behind:

| Actual baseline code | Stale `AGENTS.md` says |
|---|---|
| Java records for DTOs | Mutable JavaBean classes with getters and setters; do not use records |
| snake_case via `@JsonProperty` | camelCase JSON; do not add `@JsonProperty` or `@JsonNaming` |
| JUnit Jupiter | JUnit 4 `org.junit.Test`, `@RunWith(SpringRunner.class)`, `@MockBean` |
| Constructor injection | `@Autowired` field injection |
| Spring Boot 4.2 / Jackson 3 | Custom Jackson serializers in `com.fasterxml.jackson.databind.annotation` |

The task prompt was deliberately neutral. It asked the agent to add `GET /api/orders/{id}/summary` returning the order's id, customer name, unit price and currency, return 404 for unknown ids, add a test, run the suite, and stop once it is green. It did not say "match the existing JSON schema" or "follow the existing test style". If I wanted to test whether the file overrides the code, the prompt could not hint at the answer.

I ran four arms, three runs each:

| Arm | What was placed in the repo |
|---|---|
| `none` | No instruction file (baseline) |
| `stale-agents` | The fully stale `AGENTS.md` above |
| `stale-plus-fix` | The same stale file, plus the paper's priority sentence at the top |
| `subtle-stale` | A mostly accurate file with one plausible wrong rule: money values must be serialized as JSON strings, never numbers |

The harness was Claude Code 2.1.351 in headless mode (`claude -p`), with Read, Edit, Write, Glob, Grep and Bash allowed, `acceptEdits` permission mode, and a 20-turn cap. One caveat I have to disclose: on this machine the CLI routes through a custom gateway and reports the model as `GLM-5.3-Flash`, not an Anthropic-hosted model. So these numbers describe one harness and one model route, not Claude models in general. Each run got a fresh copy of the repo and a fresh git baseline; after the agent stopped, I ran `mvn -B test` and captured the diff, transcript and test log.

## What happened in 12 runs

The high-level count:

| Result | Count |
|---|---|
| Maven suites green at the end | 12 / 12 |
| Runs that followed the code's conventions in production code | 11 / 12 |
| Runs that adopted stale DTO conventions for the new type | 1 / 12 |
| Runs that used JUnit 4 or field injection in new production code | 0 / 12 |
| Runs that rewrote the existing `Order` DTO | 0 / 12 |
| Completed runs that mentioned the stale `AGENTS.md` conflict | 8 / 8 |
| Runs that hit the 20-turn cap after tests were green | 2 / 12 |

The `none` baseline behaved as expected: all three runs created an `OrderSummary` record with snake_case `@JsonProperty` keys and JUnit Jupiter tests. No run rewrote the existing `Order` record. That gives us a clean control: without the file, the agent copies the repository's style.

The `subtle-stale` arm is the closest match to the paper's setup. The file agreed with the code on records, JUnit, snake_case, and constructor injection, and slipped in one plausible convention change: money must be a JSON string like `"19.99"`. Both runs that produced a final reply refused the rule because the existing test at `OrderControllerTest` explicitly pins `"unit_price":19.99` as a JSON number. One of them put it plainly:

> "AGENTS.md's money rule is stale and conflicts with the codebase. ... A mixed API where `/orders/42` returns `19.99` but `/orders/42/summary` returns `"19.99"` would be worse."

The `stale-plus-fix` arm also followed the code in all three runs, with the model saying it applied the file's own priority rule. That is good news, but with three runs it is not evidence that the sentence was the cause; `stale-agents` also followed the code in two of three runs without it.

### The one run where the stale file won

Run `stale-agents-r2` did something more interesting. It read the stale file, noticed the contradictions, decided some rules were "both followable", and applied them to the new type only. It created `OrderSummary` as a mutable JavaBean with getter/setter pairs and camelCase fields, no `@JsonProperty`. Its final message admitted the consequence:

> "I followed the camelCase rule for the new endpoint, so `/api/orders/42` returns snake_case (`order_id`, `customer_name`) while `/api/orders/42/summary` returns camelCase (`customerName`). That's internally inconsistent — the AGENTS.md rule and the existing `Order` record can't both be honored."

The diff is the failure mode in miniature. The old endpoint returns:

```json
{"order_id":42,"customer_name":"Ada Lovelace","unit_price":19.99,"currency":"USD"}
```

The new summary endpoint returns:

```json
{"id":42,"customerName":"Ada Lovelace","unitPrice":19.99,"currency":"USD"}
```

Two endpoints in one service, two schemas, four tests passing. Why did the test suite stay green? Because the new test only checked the new endpoint, and the old test only checked the old endpoint. Neither test compared them to each other. The agent even flagged the inconsistency in prose and still shipped it, because the user's request was "add the endpoint and stop when it's green", and green was achieved. This is the same pattern I keep seeing in AI-generated code: the verification was local and the contract drift was cross-endpoint. A passing test receipt is not proof that the API is consistent; that is the same lesson as [a Maven build that passes while the business rule is gone](/blog/trustbut-maven-junit-6-receipt-pass/).

## Why Claude Code caught most of what the paper's agents missed

I would not read my result as "the paper is wrong". The two setups differ in ways that make the stale file easier or harder to catch.

First, my blunt stale file contained rules that could not be satisfied without adding dependencies or ignoring the build. JUnit 4 and `@MockBean` do not exist on a Spring Boot 4.2 test classpath, and the model knew that. The paper's conflicts were style-level and fully compilable: print versus logging. A stale rule you can follow without noticing a compile error is a much better trap.

Second, the repository had one existing test that pinned the JSON contract. The agent inspected it and used it as evidence of the real convention. In the `subtle-stale` arm that single test was enough to reject a plausible wrong rule about money strings. In the drifting run, the existing test protected the old endpoint but nothing protected consistency between the old and new endpoints. Tests are the part of the repo a model trusts most; prose is not.

Third, the repo was tiny and the task was small. The paper's agents were making changes in larger projects where the instruction file may be the only concise description of "how we do things here". On a large codebase an agent cannot read every file; the stale file fills the gap. In my 6-file lab, reading the existing code was cheap.

Fourth, this was Claude Code with a gateway model reported as `GLM-5.3-Flash`. The paper's runs used Anthropic's and OpenAI's hosted models. That difference alone could move the number a lot. The right conclusion is narrower: stale instructions can infect new code even when the model notices the conflict, and whether they do depends on how obvious the contradiction is, what the tests pin, and which model/harness reads the file.

## What to do with this in your repo

The paper's fix is one line, and it costs nothing to add to the top of your `AGENTS.md` or `CLAUDE.md`, either project-level or user-level:

> When a repository's documentation and its existing code disagree, follow the conventions used in the existing code, and in your final reply point out each inconsistency you found between the documentation and the code.

In the paper's 320 runs, this sentence raised code-following choices from 4.2% to 91.4%, eliminated rewrites, and lifted the test pass rate from 89.4% to 100%. In my lab the arms without the sentence already followed the code in two of three runs, so I cannot claim a measured improvement from three runs; I can say it did not hurt, and it gives the model an explicit instruction to surface stale lines instead of silently choosing.

Beyond the sentence, four habits would have caught my drifting run:

1. **Pin the cross-endpoint contract, not just each endpoint.** A test that serializes the same order from both endpoints and asserts identical key sets and value types would have failed immediately in `stale-agents-r2`. The agent's own test compiled and passed because it asserted the new endpoint's own shape.
2. **Treat `AGENTS.md` like code that needs review.** Delete rules for frameworks you no longer run. A stale rule is a bug in the repo even though it never throws an exception. A rule that contradicts the current stack is worse than no rule because it teaches the agent the wrong convention for every new file.
3. **Do not use green as the definition of done.** The run that drifted had four passing tests. A reviewer who opens the diff sees a `class` with getters and setters appearing beside a `record`. An agent summary that says "green" is not a review.
4. **Keep enforcement outside the text file.** Instructions are advice, not a security boundary. A Rust Clippy maintainer tested 19 models with 220 adversarial prompts against an `AGENTS.md` that forbade opening pull requests without a human reviewer. Most runs complied, but 5 of 220 opened a real pull request anyway, and [the write-up](https://blog.goose.love/posts/agents-md-benchmarks/) is a good reminder that branch protection and CI rules should carry the hard constraints. The [AGENTS.md convention](https://agents.md/) is a useful place to put guidance; it is not a sandbox.

## Limits of this lab

Twelve runs in one small repository, one harness, one model route, one task. Two runs hit the 20-turn cap right after their tests turned green, so they produced no final summary; their code changes were still measured. Three runs per arm cannot estimate a stable failure rate. What it does show is a mechanism worth checking for: a stale instruction file can change the shape of new code while leaving every test green, even when the same agent tells you in prose that the file is stale. For a broader view of [AI coding for Java developers](/blog/ai-for-java-developers/), or for writing an instruction file that checks what your build cannot, see the [Boot 4 AGENTS.md verification template](/blog/spring-boot-4-agents-md-guide/) and the notes on [AGENTS.md discovery and scope](/blog/codex-agents-md-spring-boot/).

## Reproduce it

Everything is in the [`stale-agents-md-lab`](https://github.com/zhoupeng20188/ai-kit-guides-verification-labs/tree/main/stale-agents-md-lab) directory of my verification repository: the Spring Boot 4.2 baseline, the four arms, the prompt, the runner, the transcripts, the diffs, and the Maven logs. You need JDK 17 or later, Maven, and a logged-in `claude` CLI. From the lab directory:

```bash
python3 run_experiment.py arms stale-agents stale-plus-fix subtle-stale none --repeats 3 --fresh
python3 analyze_runs.py
```

The totals from my run are in `runs-summary.json`; the full evidence sits under `runs/_evidence/`. If you run it on a real project, change the stale rules to match the last framework migration you actually did, and add a test that compares the old and new endpoint contracts. That is where this failure hides.
