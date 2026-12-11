---
title: "Spring Boot Virtual Threads Pass, HikariCP Times Out (2026)"
description: "A runnable probe: 60 tasks, 8 connections. Platform threads all succeed slowly; virtual threads time out 52 of 60. See what the pool sees."
pubDate: 2026-12-11
category: "spring-boot-4"
tags: ["spring boot 4", "virtual threads", "hikariCP", "connection pool", "java 21", "spring boot 4.2", "java-ai-cluster", "java testing"]
image: "/og-spring-boot-virtual-threads-hikari.jpg"
imageAlt: "Virtual threads vs platform threads: 60 tasks, 8 connections, 52 timeouts"
keywords: ["spring boot virtual threads hikari pool", "virtual threads connection pool exhausted", "spring threads virtual enabled hikari timeout", "HikariCP connection is not available virtual threads", "spring boot 4 virtual threads default", "virtual threads SQLTimeoutException", "virtual threads maximumPoolSize"]
updatedDate: 2026-12-11
faq:
  - question: "Are virtual threads enabled by default in Spring Boot 4?"
    answer: "No, not by the property I could verify. Spring Boot's own reference describes the virtual-thread executor as active when spring.threads.virtual.enabled is set to true on Java 21+, and the 4.0 and 4.1 release notes do not list a default flip. Many secondary articles claim Boot 4.1 turns them on by default; I could not find that in the primary documentation, so treat the claim with care and check the exact build you deploy."
  - question: "Why do virtual threads cause connection timeouts when platform threads do not?"
    answer: "A fixed platform pool is its own throttle. With 8 threads, at most 8 tasks can hold a connection, so the pool rarely sees more than a couple of waiters. A virtual-thread executor creates a thread per task, so all 60 tasks reach the 8-slot pool at once. In my probe the virtual arm peaked at 57 waiters; when hold time exceeded the borrow timeout, 52 of 60 tasks threw 'Connection is not available'."
  - question: "Does raising maximumPoolSize fix it?"
    answer: "It moves the limit rather than removing it. Virtual threads let far more requests run concurrently, so any fixed downstream resource — database connections, HTTP sockets, a third-party quota — can become the new ceiling. Raising the pool to match an unbounded concurrency number just pushes the bottleneck to the database. Limit the scarce resource at its source instead."
  - question: "What did the platform arm score under the same burst?"
    answer: "With an 800 ms hold and a 500 ms borrow timeout, the fixed 8-thread arm completed all 60 tasks with zero timeouts; it took 6.6 seconds. The virtual arm under the identical parameters completed only 8 tasks and timed out the other 52 in 0.9 seconds. Same work, same pool, only the executor differs."
  - question: "Is a connection timeout the only symptom?"
    answer: "No. With a borrow timeout longer than the hold time, no task errored, but the virtual arm accumulated 57 waiters and about 35 seconds of total connection-wait time across 60 tasks. Requests get slower rather than failing. A build that only checks for exceptions will stay green while latency degrades."
  - question: "Can I reproduce the numbers?"
    answer: "Yes. The probe source, the verification script and the recorded results are in the virtual-thread-hikari-lab directory of my verification repository, alongside the other runnable labs. It needs a JDK 21 or later and uses HikariCP over an in-memory H2 database, so no database server or network is required."
---

I enabled virtual threads on a service the way the documentation shows: Java 21, one property, no other changes. The load test looked better immediately — more requests in flight, no thread-pool queue, CPU comfortable. Then the database calls started throwing `Connection is not available, request timed out after 5000ms`.

Nothing about the datasource had changed. The connection pool was the same size it had always been. What changed was the number of tasks that could reach it at the same instant.

This article reports that failure mode as a reproducible experiment, not as a production incident or a benchmark. I built and ran a small probe on December 11, 2026 that puts a fixed platform pool and an unbounded virtual-thread executor through the identical burst of blocking JDBC work. The numbers below are the output of that probe. It belongs with the other measured cases on the [hub](/blog/ai-for-java-developers/) and continues the "green build, changed behaviour" thread from the [Boot 4.2 redirect case](/blog/spring-boot-4-2-relative-redirects/).

## The claim I checked first

Before blaming the pool, I wanted the enablement story right, because a lot of secondary writing gets it wrong.

Spring Boot introduced virtual-thread support in 3.2. Its own documentation consistently frames it as opt-in: the virtual-thread executor is used "when virtual threads are enabled (using Java 21+ and `spring.threads.virtual.enabled` set to `true`)". The [`@ConditionalOnVirtualThreads` Javadoc](https://docs.spring.io/spring-boot/docs/3.2.0-M1/api/org/springframework/boot/autoconfigure/condition/ConditionalOnVirtualThreads.html) is explicit — the condition matches on `@ConditionalOnProperty(name="spring.threads.virtual.enabled", havingValue="true")`. I read the [Spring Boot 4.0 release notes](https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Release-Notes) and [Spring Boot 4.1 release notes](https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.1-Release-Notes) and found no line making that property default to `true`.

Yet search results for "Spring Boot 4.1 virtual threads" confidently state that Boot 4.1 "automatically replaces the Tomcat worker pool with virtual threads" and that you need no code change. I could not trace that to a primary source. Whether it is a misreading of a milestone build or a property someone saw set in a starter template, it matters: if you believe threads are already virtual, you never check what the pool is doing. This is the same class of mistake as assuming a renamed property still binds — the kind of quiet configuration failure I measured in the [Boot 4.2 properties migrator](/blog/spring-boot-4-2-properties-migrator-silent-gaps/).

So the probe does not depend on that claim at all. It compares two executors directly. If your Boot app runs its requests on one of them, the pool behaviour transfers.

## The probe: same work, two executors, one small pool

The experiment is deliberately small. HikariCP 5.0.1 over an in-memory H2 1.4.200 database, pool size 8, on Amazon Corretto 21.0.13.1. No Spring context, no network, no real disk I/O.

Each task runs one unit of work:

```java
try (Connection c = ds.getConnection()) {
    try (Statement s = c.createStatement(); ResultSet rs = s.executeQuery("SELECT 1")) {
        rs.next();
    }
    Thread.sleep(holdMs); // simulate work while the connection is checked out
}
```

Holding the connection while "working" is the important detail. It is also the part real applications get wrong most often — a wide `@Transactional` method that calls an external API, or a repository method that does more than query. I hold the connection on purpose in both arms so the only variable is the executor:

- `platform`: `Executors.newFixedThreadPool(8)` — eight platform threads, matching the pool size.
- `virtual`: `Executors.newVirtualThreadPerTaskExecutor()` — one virtual thread per task.

For every case, 60 tasks start together against 8 connection slots. I record how many finish (`ok`), how many throw `SQLException: Connection is not available` (`timeouts`), the peak number of threads waiting for a connection (`maxPending`), and total time spent waiting to borrow.

## Case 1: timeout longer than the work — no errors, just a queue

First I set the hold to 150 ms and the borrow timeout to 2 seconds, comfortably longer than the work.

| Arm | ok | timeouts | maxPending | total conn. wait | elapsed |
| --- | ---: | ---: | ---: | ---: | ---: |
| platform (8 threads) | 60 | 0 | 2 | 33 ms | 1288 ms |
| virtual | 60 | 0 | 57 | 34833 ms | 1387 ms |

Both arms end green: 60 successes, zero exceptions, nearly identical wall time. But look at `maxPending`. The platform pool never has more than two tasks waiting for a connection. The virtual executor has **57** — almost the whole burst is parked on `getConnection()` at once.

The difference is 33 ms of aggregate borrow wait versus about 35 seconds. Same tasks, same pool, same outcome. One of them is doing vastly more waiting inside the process.

This is the first thing virtual threads change: a fixed thread pool was quietly throttling access to every downstream resource. Remove that throttle and the queue does not disappear — it relocates into the connection pool.

A CI pipeline that asserts only "no exception" and "reasonable total duration" passes this case. Nothing here is slow enough, in wall-clock terms, to fail a typical threshold. The degraded signal is `maxPending` and borrowed-connection wait time, and most suites do not export either.

## Case 2: timeout shorter than the work — 52 failures

Now the same burst, but each task holds the connection for 800 ms while the borrow timeout is 500 ms. The work exceeds the time a task is willing to wait for a slot.

| Arm | ok | timeouts | maxPending | elapsed |
| --- | ---: | ---: | ---: | ---: |
| platform (8 threads) | 60 | 0 | 3 | 6598 ms |
| virtual | **8** | **52** | 57 | 880 ms |

This is the whole argument in one row. The platform executor finishes all 60 tasks — slowly, in 6.6 seconds, because eight threads trickle work through the pool. The virtual executor finishes 8 and throws `Connection is not available` for the other 52 in under a second.

The virtual arm is not "worse" at doing the work. It is faster at exposing the limit. With one thread per task, all 60 requests compete for 8 connections immediately; 57 find none, wait 500 ms, and fail. The platform arm never lets more than eight tasks compete, so no task ever waits long enough to time out.

I repeated the virtual arm with a 2-second borrow timeout:

| Arm | hold | timeout | ok | timeouts | total conn. wait |
| --- | ---: | ---: | ---: | ---: | ---: |
| virtual | 800 ms | 2000 ms | 24 | 36 | 20106 ms |

Longer patience recovers 16 more tasks, but 36 still fail. Changing `connectionTimeout` changes the count, not the mechanism. As long as burst concurrency exceeds pool size and work holds a connection, some tasks will either wait a long time or throw.

## Why the build stays green

The service starts. The health check passes. The unit tests call service methods directly and never go through concurrent request handling, so they see eight sequential calls and eight successes. Integration tests usually run a handful of requests, well under the pool size. Nothing in a typical suite creates a 60-task burst against 8 connections.

The failure needs three conditions at once: concurrency above the pool size, a connection held across the slow part of the work, and a borrow timeout shorter than that slow part. Any one of them alone looks harmless. This is why the case sits beside the [Surefire discovery trap](/blog/ai-junit-tests-not-running-spring-boot-4/) and the [Gradle cache trap](/blog/gradle-build-successful-zero-tests-spring-boot-4/) — all three are failures that a green build can hide because the test never asks the question that would reveal them.

The agent angle is worth stating briefly. Coding agents asked to "enable virtual threads and keep tests passing" will flip the property and run a suite whose bursts never exceed the pool. They will report success honestly, because by the suite's definition the change succeeded — the same gap between an agent's process result and the application's real acceptance that I described in [Codex in CI](/blog/codex-ci-spring-boot-green-build/). If you want the agent to catch this class of problem, the burst has to exist as a test, the same way the redirect case needed a contract assertion before the change became visible.

## What to do about it

The fix is not "more connections". Raising `maximumPoolSize` to match an unbounded thread count simply moves the ceiling to the database, which has its own hard `max_connections`. The useful moves bound demand or shrink the time a connection is held.

**1. Limit the scarce resource at its source.** Put a `Semaphore` in front of the database gateway, sized to what the database can actually serve, and acquire before borrowing the connection:

```java
@Component
class OrderGateway {
    private final Semaphore dbPermits = new Semaphore(20);

    Order load(long id) {
        dbPermits.acquire();
        try (Connection c = ds.getConnection()) {
            return query(c, id);
        } finally {
            dbPermits.release();
        }
    }
}
```

Blocking on `semaphore.acquire()` is cheap with virtual threads — that is exactly the trade they are good at. The pool stays inside its comfortable range.

**2. Keep transactions small.** Move external HTTP calls, file I/O, and computation outside the `@Transactional` boundary. The probe's `Thread.sleep` stands in for that slow work; the shorter the connection is checked out, the larger the burst the pool can absorb.

**3. Size the pool to the database, then stop.** Pick `maximumPoolSize` from the database's connection budget and the number of service instances, not from expected concurrency. Verify it with `getActiveConnections()` and `getThreadsAwaitingConnection()` from `HikariPoolMXBean` under a burst — those two counters are the early warning that Case 1 exposes.

**4. Add a burst test that can fail.** Eight sequential integration requests will never reproduce this. A test that fires more concurrent tasks than pool slots, holds a connection briefly, and asserts zero `Connection is not available` errors turns the mechanism into an executable contract. Run it in CI with the same executor configuration production uses.

**5. Decide the property deliberately.** If you actually want virtual threads, set `spring.threads.virtual.enabled=true` explicitly and treat the pool as a first-class limit. If you did not intend to set it, verify the effective value rather than trusting a blog post — including this one.

## What this lab does not prove

One executor pair, one pool library, one in-memory database, one fixed sleep standing in for application work. Eight platform threads were chosen to match the pool, which makes the throttling effect clear but is not a claim about a particular production thread pool size. The numbers are from a single local run on Corretto 21.0.13.1, not an average and not a load test.

I did not run Spring Boot, Tomcat, `@Transactional`, or a real database, and I did not measure `synchronized` pinning or `ScopedValue` migration. The probe shows a mechanism — unbounded concurrency plus a bounded downstream resource — not how much faster or slower any framework is. Your database's connection cost, your pool's `leakDetectionThreshold`, and your thread scheduling will all shift the numbers. What should transfer is the shape of the result: virtual threads remove the thread throttle, and the next bounded resource becomes the limit.

## Reproduce it

The probe source, the verification script, and the recorded results are in the `virtual-thread-hikari-lab` directory of my [verification repository](https://github.com/zhoupeng20188/ai-kit-guides-verification-labs/tree/main/virtual-thread-hikari-lab), next to the other runnable labs. You need a JDK 21 or later; the HikariCP and H2 jars come from the local Maven cache, so there is no database server to start.

```bash
git clone https://github.com/zhoupeng20188/ai-kit-guides-verification-labs
cd ai-kit-guides-verification-labs/virtual-thread-hikari-lab
export JAVA_HOME=/path/to/jdk-21/Contents/Home
bash verify.sh
```

The script prints six labelled cases; the decisive one ends in a row like:

```text
arm=virtual pool=8 tasks=60 holdMs=800 connTimeoutMs=500 platformThreads=8
ok=8 timeouts=52 otherErrors=0 elapsedMs=880 maxActive=8 maxPending=57
```

The default flip in the redirect case was invisible because a header string changed. Here nothing changes shape at all — the same requests simply stop fitting through a pool that never grew. Once you write the burst as a test, the fix is ordinary. Until then, the only place the limit shows up is a timeout in production.
