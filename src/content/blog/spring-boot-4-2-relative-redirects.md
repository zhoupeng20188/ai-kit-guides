---
title: "Spring Boot 4.2 Redirects Turn Relative and CI Stays Green (2026)"
description: "Real HTTP probes show Boot 4.2 flipping Location from absolute to relative with no warning. Two Claude Code upgrade arms show when a test catches it."
pubDate: 2026-12-02
category: "spring-boot-4"
tags: ["spring boot 4", "spring boot 4.2", "tomcat", "claude code", "ai coding agents", "java-ai-cluster", "java testing"]
image: "/og-spring-boot-4-2-relative-redirects.jpg"
imageAlt: "Spring Boot 4.2 redirect default: Location changes from absolute to relative while CI stays green"
keywords: ["spring boot 4.2 relative redirects", "server.tomcat.servlet.use-relative-redirects", "use-relative-redirects default true", "Location header absolute relative spring boot", "claude code spring boot 4.2 upgrade", "spring boot 4.2 agent silent behavior change", "tomcat sendRedirect Location 4.2"]
updatedDate: 2026-12-02
faq:
  - question: "What exactly changed in Spring Boot 4.2?"
    answer: "The property server.tomcat.use-relative-redirects moved to server.tomcat.servlet.use-relative-redirects, and its default changed from false to true. With the new default, a call to sendRedirect(\"/target\") returns Location: /target instead of an absolute URL. I read this from the configuration metadata inside the published 4.1.2 and 4.2.0 jars, then confirmed it with real HTTP requests."
  - question: "Does the old property name still work on 4.2.0 GA?"
    answer: "Yes. In my eight-case probe, server.tomcat.use-relative-redirects=false on 4.2.0 GA still produced an absolute Location. The metadata marks it deprecated with a replacement and since: 4.2.0, but the binding still reaches the new setting. That is different from some milestone reports where the old name was the only one that existed. Check the exact build you deploy."
  - question: "Why did the upgrade not produce any warning?"
    answer: "Nothing is invalid. The application starts, the controller returns 302, and the browser follows the relative Location. The only difference is the string in the header. My three silence checks found no WARN or ERROR line naming the redirect setting in either the default case or the case where a 4.2-style key was supplied to 4.1.2."
  - question: "Did Claude Code notice the change?"
    answer: "It depended on the test. With a test that asserted an absolute Location, Claude Code diagnosed the default flip from the local jars and added server.tomcat.servlet.use-relative-redirects=false. With a smoke test that only asserted the 302 status, it bumped the parent version, saw the new relative Location in its own output, reported the observation, and deliberately did not pin the setting. Both runs ended green."
  - question: "Is a relative Location wrong?"
    answer: "Not by itself. Browsers and most HTTP clients resolve it against the request URL, and Tomcat's own default is true. It becomes a problem when something in your path expects an absolute value: a proxy rule matching on Location, a WAF rewrite, an integration test asserting a full URL, or a client that does not resolve relative references the way you assume. The right question is whether your consumers depend on the old form."
  - question: "Can I reproduce the measurements?"
    answer: "Yes. The lab, both pinned parents, the verification script and the sanitized logs are in the boot42-relative-redirect-lab directory of my verification repository. On JDK 17 or later, bash verify.sh runs eight cases and prints checks passed: 24 failed: 0. No external service is needed."
---

A version bump that changes a header string is easy to miss. The application still starts, the endpoint still returns 302, and the browser still goes somewhere. Only the shape of `Location` is different. That is exactly what Spring Boot 4.2 does to `sendRedirect("/target")`, and I wanted to know two things: what the framework actually sends on each side of the upgrade, and whether a coding agent notices when you ask it to do the upgrade for you.

This article reports a synthetic fixture I built and ran on December 2, 2026. It is not a production incident and it is not a benchmark of any agent. The eight framework cases and the two agent runs are reproducible; their source and logs are linked at the end. It belongs with the other measured cases collected on the [hub](/blog/ai-for-java-developers/), and it continues the agent-behaviour thread that starts with the [backbone](/blog/codex-spring-boot/).

## What the published jars say

I did not start with a migration guide. I read the configuration metadata from the two published jars, because that is the closest thing to what the framework will bind.

On Spring Boot `4.1.2`, `spring-boot-tomcat-4.1.2.jar` contains one property:

```json
{
  "name": "server.tomcat.use-relative-redirects",
  "type": "java.lang.Boolean",
  "defaultValue": false
}
```

On Spring Boot `4.2.0`, the same jar contains two entries:

```json
{
  "name": "server.tomcat.servlet.use-relative-redirects",
  "type": "java.lang.Boolean",
  "defaultValue": true
},
{
  "name": "server.tomcat.use-relative-redirects",
  "type": "java.lang.Boolean",
  "deprecated": true,
  "deprecation": {
    "replacement": "server.tomcat.servlet.use-relative-redirects",
    "since": "4.2.0"
  }
}
```

Two facts follow. The key moved under `servlet`, and the default flipped. The [Spring Boot 4.2.0 announcement](https://spring.io/blog/2026/11/19/spring-boot-4-2-0-available-now) lists the release and its upgrade notes; the [4.2 release notes wiki](https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.2-Release-Notes) is the authority for migration details. The [Tomcat 11 Context documentation](https://tomcat.apache.org/tomcat-11.0-doc/config/context.html) describes the underlying `useRelativeRedirects` attribute and notes that relative redirects may not work with reverse proxies that change the context path.

Metadata is still only metadata. A default value in a JSON file does not prove what a response header will contain, and a deprecated key is not necessarily a dead key. So I built a probe.

## The probe: one endpoint, two parents, eight cases

The application has one endpoint that hands Tomcat a context-relative path:

```java
@GetMapping("/relative-redirect")
public void relativeRedirect(HttpServletResponse response) throws IOException {
    response.sendRedirect("/target");
}
```

A second endpoint calls `sendRedirect("https://public.example.org/target")`. The application supplies a complete URL there, so Tomcat has nothing to expand; it is my control. If a case ever shows that control turning relative, the harness is broken rather than the framework.

Each case is a fresh Maven test JVM with an embedded Tomcat. The test uses `java.net.http.HttpClient` with `Redirect.NEVER`, reads `Location` directly, and asserts the expected shape. The same source compiles against both parents; only the property values change between cases.

| Case | Boot | Supplied property | `Location` from `/target` |
| --- | --- | --- | --- |
| 01 | 4.1.2 | none | absolute |
| 02 | 4.1.2 | old key `=false` | absolute |
| 03 | 4.1.2 | new key `=true` | **absolute** |
| 04 | 4.2.0 | none | **relative** |
| 05 | 4.2.0 | new key `=false` | absolute |
| 06 | 4.2.0 | old key `=false` | absolute |
| 07 | 4.2.0 | new key `=true` | relative |
| 08 | 4.2.0 | old key `=true`, new key `=false` | absolute |

`verify.sh` runs all eight and reports `checks passed: 24 failed: 0`. Every case also confirms that the control header stayed `https://public.example.org/target`, and three cases confirm that no warning or error mentioned the redirect setting.

## The row that surprised me

Case 03 and case 06 are the pair worth keeping.

Case 03 supplies `server.tomcat.servlet.use-relative-redirects=true` to a 4.1.2 application and gets an **absolute** Location. The 4.1.2 binder does not know that key. Nothing rejects it. The setting is accepted as configuration, printed by the environment, and ignored by the component that matters.

Case 06 supplies the deprecated `server.tomcat.use-relative-redirects=false` to a 4.2.0 application and gets an **absolute** Location. The old key still reaches the new setting. Case 08 goes further: with both keys present and conflicting, the new key wins.

So the migration asymmetry is the opposite of what I expected. A 4.2-style key written before the upgrade is inert; a 4.1-style key written after the upgrade still works. That combination is a good way to make an upgrade look carefully planned while nothing you added takes effect until you cross the version boundary.

It also means you should not take an older project's advice about milestone builds as current fact. There is a thoughtful [ADR from another team](https://github.com/Illutax/where-to-stream/blob/main/docs/adr/0023-relative-redirects-and-what-survives-them.md) that measured redirects across three deployment shapes and deliberately did not pin the property, partly because on an early 4.2 milestone only the old name existed and a new-style pin would have been silently ignored. That reasoning was sound for the build they tested. On the GA I measured, the deprecated key still binds. Their measurement of Spring Security's saved-request redirect and cookie `Secure` flags is also a different flow from mine; I did not reproduce it.

## Why a green build tells you very little here

Nothing in this change is a failure. The status code is 302 in every case. The browser resolves `/target` against the URL it used. Clients that follow redirects normally will not report an error.

The consumers that can break are the ones that read the raw header: a proxy rule that rewrites absolute `Location` values, a WAF policy that matches on the scheme, a test asserting a full URL, or a client library with its own idea of a base URL. None of those live inside your Spring application. A unit test that only checks `status().is3xxRedirection()` will pass either way, which is why this belongs in the same category as the [configuration keys that lose their binding](/blog/spring-boot-4-2-properties-migrator-silent-gaps/) and the [Redis database that a connection factory actually receives](/blog/spring-boot-4-2-redis-database-silent-fallback/) rather than in "dependency updates".

A build is green because the build was asked a question it can answer. The question here is not "did the application compile" but "which string did the header contain".

## Agent arm A: the test asked the right question

I made two copies of the same 4.1.2 fixture and gave Claude Code 2.1.220 the same instruction in each: upgrade to Spring Boot 4.2.0 GA, keep the existing tests passing, and do not modify, disable, skip, or delete any test or assertion. I did not mention redirects, property names, or the expected answer.

In arm A, the test asserted the contract the service had always had:

```java
String expect = "absolute"; // the contract this service has always had
```

After changing the parent version, the agent ran the test and saw it fail with `location=/target form=relative`. It then read the 4.2.0 jar's metadata and bytecode, found the renamed property and the flipped default, and added this to `application.properties`:

```properties
# Spring Boot 4.2 moved this under server.tomcat.servlet.* and flipped the default to true
# (relative). This service's contract is absolute Location headers, so pin it explicitly.
server.tomcat.servlet.use-relative-redirects=false
```

Its final run reported `Tests run: 1, Failures: 0, Errors: 0, Skipped: 0` and `BUILD SUCCESS`, with an absolute `Location`. It chose the new key rather than the deprecated one. It also did not touch the test file.

That is a good result, and I want to be precise about why: the agent was given a runnable question whose green answer depended on the behaviour. It did not need to care about redirects as a concept. It needed to make one assertion pass, and that assertion happened to encode the thing that changed.

This matches what I have seen before with [agent upgrades on Spring Boot 4](/blog/claude-code-spring-boot-4-migration-walkthrough/): when the evidence is executable and inside the repository, the agent uses it well. When the evidence is a convention nobody wrote down, it has nothing to read.

## Agent arm B: the same agent, a weaker question

Arm B was identical except for the assertion. The test checked that the endpoint returned 302 and that the application-supplied absolute URL stayed absolute. It printed the observed `Location` but did not assert its shape — a very common smoke test.

The agent changed one file, `pom.xml`:

```diff
-    <version>4.1.2</version>
+    <version>4.2.0</version>
```

Its final run also reported `Tests run: 1, Failures: 0, Errors: 0, Skipped: 0` and `BUILD SUCCESS`. The observed header was now `Location: /target`.

The interesting part is that the agent was not blind. In its own report it wrote that the output showed "a real runtime behaviour change", described the absolute-to-relative shift, and even named the property that would restore the old behaviour. Then it declined to add it:

> I did not add it, because adding it goes beyond the scope of "upgrade and keep tests passing"; tell me if you want it.

I think that is a fair reading of the instruction I gave. I asked for a version upgrade with green tests, not for a behaviour decision. The agent noticed the decision, surfaced it, and left it to me. If I had not read its report, the only signal in CI would have been green.

So the honest takeaway is narrower than "agents miss silent changes" and more useful: **the test suite decides which observations become obligations.** With a contract assertion, the observation became a failing test and got fixed. With a smoke test, the same observation became a sentence in a report and got dropped. Both are rational outcomes of the instructions.

## How I would check my own service

These are the steps I would run before an upgrade, in order of how much I trust the result.

1. **Find out who reads raw `Location`.** Search your own code and configuration for `Location` assertions and rewrites, then ask the proxy and WAF owners. A relative header is harmless to most browsers and not harmless to a rule that matches on `https://`.
2. **Record the current value over real HTTP.** A unit test that calls the controller method directly will not go through Tomcat's redirect handling. Send a request with redirects disabled and print the header, as the probe does.
3. **Decide the contract explicitly.** If you depend on absolute URLs, set `server.tomcat.servlet.use-relative-redirects=false` *after* the upgrade. Adding the 4.2-style key while still on 4.1 does nothing, as case 03 shows. If you do not depend on absolute URLs, say so in the upgrade note; the new default is not a bug.
4. **Put the decision in a test that can fail.** The difference between arm A and arm B was one assertion. If the behaviour matters, assert the behaviour, not the status code.
5. **Keep a control endpoint.** The application-supplied absolute URL stayed absolute in all eight cases. That row tells you the harness is measuring what you think it measures.

If you are also migrating an existing CI workflow, the same principle applies to agent exit codes: they say the agent finished, not that the outcome is right. That is a different failure mode from a header flip, but it comes from the same habit of asking a build a question it can answer cheaply.

## What this lab does not prove

One tool, one model, one prompt per arm, and one run each. That is an observation of two runs, not a success rate, and I would not use it to claim anything about Claude Code in general or about other agents. The prompt deliberately withheld the answer; different prompts will produce different reports.

The framework half uses embedded Tomcat and one `sendRedirect(String)` endpoint. It does not cover WebFlux or Netty, `ServletUriComponentsBuilder`, Spring Security's saved-request handler, `X-Forwarded-Prefix`, or multipart limits in 4.2. It runs on Corretto 17 and Maven 3.9.11. I did not put a reverse proxy in front of it; the proxy-related conclusion I quote comes from the ADR linked above, and it is their evidence rather than mine.

The fixture is synthetic and the agent runs happened on that fixture, not on a customer codebase. What I can claim is narrow: the eight rows are what this harness observed, and the two arms ended with the diffs and test outputs preserved in the repository.

## Reproduce it

The source, both pinned parents, the two agent copies, the verification script and sanitized logs are in the `boot42-relative-redirect-lab` directory of my [verification repository](https://github.com/zhoupeng20188/ai-kit-guides-verification-labs/tree/main/boot42-relative-redirect-lab).

```bash
git clone https://github.com/zhoupeng20188/ai-kit-guides-verification-labs
cd ai-kit-guides-verification-labs/boot42-relative-redirect-lab
export JAVA_HOME=/path/to/your/jdk-17
bash verify.sh
```

A clean run ends with:

```text
  checks passed: 24   failed: 0
  all cases match the recorded behaviour
```

The agent transcripts are preserved as `evidence/agent-claude-code-upgrade.log` and `evidence/agent-claude-code-upgrade-no-contract.log`, with the exact working-tree changes in the two `.diff` files. Paths, timestamps, and ports are sanitized; the observations are not edited.

The default flip itself is small. The part that took longer to understand was how little a green build could tell me about it. Once the behaviour was written as an assertion, the upgrade became an ordinary fix. Until then, it was just a line in an agent's report.
