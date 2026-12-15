---
title: "Spring Boot 4: Jackson 2 Annotations Ignored, JSON Changes (2026)"
description: "Boot 4.2 uses Jackson 3, yet your Jackson 2 databind annotations still compile. A 7-case probe shows why the JSON contract changes while CI stays green."
pubDate: 2026-12-15
category: "spring-boot-4"
tags: ["spring boot 4", "jackson 3", "jackson", "ai coding agents", "silent failure", "java", "java-ai-cluster", "java testing"]
image: "/og-jackson3-annotations-silent.jpg"
imageAlt: "Boot 4.2 + Jackson 3 ignores Jackson 2 annotations: unitPrice stays camelCase, CI stays green"
keywords: ["spring boot 4 jackson 2 annotations ignored", "jackson 3 @JsonSerialize not working spring boot 4", "@JsonNaming ignored jackson 3", "tools.jackson.databind.annotation JsonSerialize", "spring boot 4 jackson 3 silent json change", "ai agent writes jackson 2 annotations boot 4"]
updatedDate: 2026-12-15
faq:
  - question: "Why does a Jackson 2 annotation compile but do nothing in Spring Boot 4?"
    answer: "Spring Boot 4 auto-configures Jackson 3 (tools.jackson) as the HTTP mapper but still manages Jackson 2 (com.fasterxml.jackson) on the classpath for migration. Core annotations such as @JsonProperty live in the shared jackson-annotations jar, so they work in both. Databind-level annotations such as @JsonSerialize and @JsonNaming moved to tools.jackson.databind.annotation. The old classes still exist in the Jackson 2 jar, so the import resolves and the code compiles, but the Jackson 3 mapper never reads them."
  - question: "Which annotations are affected and which are not?"
    answer: "In my Boot 4.2.0 probe, @JsonProperty from com.fasterxml.jackson.annotation still produced unit_price. The same DTO's Jackson 2 @JsonNaming(SnakeCase) was ignored: the Jackson 3 mapper wrote unitPrice and totalAmount. Jackson 2 @JsonSerialize(using=...) was also ignored: the mapper wrote the bean's internal {amount,currency} object instead of the custom string. The split is by package, not by annotation name."
  - question: "Does spring.jackson.use-jackson2-defaults bring the old annotations back?"
    answer: "No. That switch restores older feature defaults such as property order and date format inside the Jackson 3 mapper; it does not change which annotation packages the mapper reads. A Jackson 2 databind annotation stays invisible. I did not measure this switch in this lab, so treat that as a reading of the documented purpose, not a tested result."
  - question: "What is the actual fix?"
    answer: "Change databind-level imports to tools.jackson.databind.annotation and use a tools.jackson serializer, or keep the DTO in Jackson 2 only if a library still requires it. My probe keeps the same DTO shape and only swaps the annotation import: naming returns to unit_price/total_amount and the custom serializer writes 9.99 USD again. Do not add a second mapper to paper over it; the Boot bean is the one MVC uses."
  - question: "Why didn't the test suite catch this?"
    answer: "Because most contract tests assert that a value is present, not the exact field name or serialized form. In my probe a smoke assertion that the body contains 9.99 and 19.98 stayed green on the degraded output; only an assertion on the literal unit_price key detected the change. A body-present test cannot distinguish unitPrice from unit_price."
  - question: "Can I reproduce the numbers?"
    answer: "Yes. The lab, both Jackson lines pinned in the dependency tree, the verification script and sanitized logs are in the jackson3-annotation-lab directory of my verification repository. On JDK 17 or later, bash verify.sh runs seven assertions and prints checks passed: 7 failed: 0. No external service is needed."
---

A DTO that looks fine, compiles clean, and passes its tests can still change what your API sends. That is what happens when Spring Boot 4 meets a Jackson 2 annotation. The application starts, the endpoint answers 200, and the JSON field names are quietly different from the contract you think you still have.

This is not a rare corner. Boot 4 switched the default JSON library to Jackson 3, but kept Jackson 2 on the classpath to make migration possible. The two generations share one annotations jar and disagree on another. That combination is exactly where a "silent" failure lives: the old annotation classes are present, so nothing fails to compile, while the mapper that actually handles your HTTP responses never reads them.

This article reports a reproducible experiment I built and ran on December 15, 2026. It is a synthetic fixture, not a production incident. I also look at why assistant-written code is a common way to end up with these imports — that part is reasoning tied to the published migration guide, not a measured agent run, and I label it as such. The seven executed checks and their logs are linked at the end. It belongs with the other measured cases on the [hub](/blog/ai-for-java-developers/).

## The set-up, and why it is realistic

The probe uses Spring Boot 4.2.0 with the auto-configured `JsonMapper`, and deliberately leaves Jackson 2 databind on the classpath. That is not a contrived state. Boot 4's BOM manages both Jackson 3 and Jackson 2, and libraries such as SolrJ still pull in the older databind for their own use. A real upgrade often arrives with both lines present.

| Component | Version in the probe | Role |
|---|---|---|
| Spring Boot parent | 4.2.0 | auto-configures the HTTP mapper |
| `tools.jackson.core:jackson-databind` | 3.1.8 | the Boot 4 default, used for MVC |
| `com.fasterxml.jackson.core:jackson-databind` | 2.21.8 | explicit, simulates a transitive library |
| `com.fasterxml.jackson.core:jackson-annotations` | 2.21 | shared by both generations |

The shared annotations jar is the reason this is confusing rather than obvious. As the [Spring introduction to Jackson 3 support](https://spring.io/blog/2025/10/07/introducing-jackson-3-support-in-spring/) explains, `jackson-annotations` stays at `com.fasterxml.jackson` for backward compatibility, while `jackson-core` and `jackson-databind` move to `tools.jackson`. Core annotations such as `@JsonProperty`, `@JsonIgnore` and `@JsonFormat` keep working. Databind-level annotations such as `@JsonSerialize` and `@JsonNaming` move. A team that migrates imports with a global find-and-replace can end up with a mix that compiles in more than one way.

## Case 1: the annotation that still works

I started with the case that lulls you into confidence. A record with `@JsonProperty("unit_price")` from the shared annotations package:

```java
public record CoreDto(@JsonProperty("unit_price") String unitPrice) {}
```

The boot mapper wrote:

```
{"unit_price":"9.99"}
```

Correct. The shared annotation was read. If this is the only annotation your smoke test touches, you conclude the Jackson 3 switch is fine. The next two cases show why that conclusion is too broad.

## Case 2: @JsonNaming is read by one mapper, ignored by the other

The second DTO carries Jackson 2's naming annotation:

```java
@JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
public record LegacyNamingDto(String unitPrice, String totalAmount) {}
```

Both imports resolve to `com.fasterxml.jackson.databind.annotation` and `com.fasterxml.jackson.databind.PropertyNamingStrategies`. That is the Jackson 2 pair. I serialized the same object with the Boot mapper and with a hand-built Jackson 2 `ObjectMapper`:

```
PROBE naming-j3={"unitPrice":"9.99","totalAmount":"19.98"}
PROBE naming-j2={"unit_price":"9.99","total_amount":"19.98"}
```

Same class, same annotation, two different contracts. The annotation is valid in Jackson 2 — the second line proves it — but Boot's Jackson 3 mapper never applies it, so camelCase field names go out over the wire. A frontend expecting `unit_price` now receives `unitPrice`. Nothing throws.

## Case 3: @JsonSerialize fails and the internal shape leaks

The naming case changes a field name. The serialization case is worse, because it can change the *type* of a value. A `Money` record is wrapped so a custom serializer writes it as a single string:

```java
public static class J2MoneySerializer extends JsonSerializer<Money> {
    @Override
    public void serialize(Money value, JsonGenerator gen, SerializerProvider provider) throws IOException {
        gen.writeString(value.amount() + " " + value.currency());
    }
}

public static class LegacySerializeDto {
    @JsonSerialize(using = J2MoneySerializer.class)
    public Money price;
}
```

The results:

```
PROBE serialize-j3={"price":{"amount":"9.99","currency":"USD"}}
PROBE serialize-j2={"price":"9.99 USD"}
```

Under Jackson 3 the custom serializer does not run. The mapper falls back to bean introspection and walks into `Money`, exposing its internal `{amount, currency}` structure where the API promised one string. This is the same class of failure recorded in a public migration ADR from the [EBISPOT OxO2 project](https://github.com/EBISPOT/oxo2/blob/dev/docs/adr/0046-spring-boot-4-and-jackson-3.md), where a Jackson 2 `@JsonSerialize` being ignored turned `"subject_id": "MONDO:0005148"` into a nested object on every mapping-bearing endpoint. Their write-up calls it what it is: no compile error, no exception, internal representation leaked into the public contract.

## Why assistant-written code lands here

Coding assistants and older code samples overwhelmingly show `com.fasterxml.jackson.databind.*` imports, because that is what most Jackson code written over the last decade looks like. When a Boot 4 project asks for a DTO with a naming policy or a custom serializer, the natural output is the Jackson 2 annotation. It compiles in exactly the situation described above: Jackson 2 databind is still on the classpath, so the symbol resolves, and the build gives the assistant no signal that anything is wrong.

To be precise about evidence: I did not run a coding agent in this experiment and I am not claiming an agent produced the failing code. The explanation above is reasoning grounded in the [official migration guidance](https://github.com/FasterXML/jackson/blob/main/jackson3/MIGRATING_TO_JACKSON_3.md), which states that 2.x databind annotations are silently ignored by Jackson 3 and that the fix is to import from the new package. The measured part of this article is the mapper behaviour, not an agent's choice of imports.

## The fix, measured

I kept the DTO shapes identical and changed only the annotation imports to `tools.jackson.databind.annotation`, with a serializer extending `tools.jackson.databind.ValueSerializer`:

```java
@tools.jackson.databind.annotation.JsonNaming(
    tools.jackson.databind.PropertyNamingStrategies.SnakeCaseStrategy.class)
public record FixedNamingDto(String unitPrice, String totalAmount) {}
```

The same mapper now wrote:

```
PROBE fixed-naming={"unit_price":"9.99","total_amount":"19.98"}
PROBE fixed-serialize={"price":"9.99 USD"}
```

Both contracts are restored. Note that `ValueSerializer.serialize` takes a `SerializationContext` and throws `JacksonException` in Jackson 3, not the Jackson 2 `SerializerProvider` and `IOException` — the method signature also has to move, not just the annotation.

Changing `spring.jackson.use-jackson2-defaults` is not the fix. That property aligns feature defaults such as date and ordering behaviour inside the Jackson 3 mapper; it does not make the mapper read a Jackson 2 databind annotation. I did not test that switch here, so I am not making a measured claim about it — only that it targets a different layer of the problem.

## Why CI stays green

This is the part that turns a manageable migration into a quiet one. In a second test class I wrote two styles of contract check over the degraded naming output:

```
PROBE smoke-naming={"unitPrice":"9.99","totalAmount":"19.98"} -> GREEN (degraded)
PROBE strict-naming={"unitPrice":"9.99","totalAmount":"19.98"} -> promisedContractMet=false
```

The smoke check asserts that the body contains `9.99` and `19.98` and is non-empty. It passes. The strict check looks for the literal `unit_price` key and reports that the promised contract is not met. A test that only checks values cannot tell `unitPrice` from `unit_price`, so a migration that changes field names will sail through it.

If you want a contract test that catches this class of change, pin the serialized form of at least one representative DTO, not just the presence of its values. That is a small test with an outsized payoff during a library major-version switch.

## How to check your own project

Four steps, in order:

1. Run `mvn dependency:tree` and look for both `tools.jackson.core:jackson-databind` and `com.fasterxml.jackson.core:jackson-databind`. Both present is normal during migration, and is the precondition for this trap.
2. Search `src/main` for `com.fasterxml.jackson.databind` imports. Core imports under `com.fasterxml.jackson.annotation` are fine; databind-level ones are the risk.
3. For each DTO used in a response, serialize it with the auto-configured `JsonMapper` in a test and assert the exact field names you publish.
4. Move remaining databind annotations and custom serializers to `tools.jackson`, and update the serializer method signature at the same time.

This is the same verification habit that matters for other Boot 4 migrations: check the contract the running framework produces, not the one the source appears to describe. I used the same approach for [configuration keys that stop binding](/blog/spring-boot-4-2-properties-migrator-silent-gaps/) and for [Hibernate 7 mapping changes](/blog/spring-boot-4-hibernate-7-silent-failures/).

## Scope and limits

This is one pinned environment: Boot 4.2.0, Jackson 3.1.8 and Jackson 2.21.8 on JDK 17. Other 4.x or 3.x patch releases may differ, so record the versions you actually deploy. The probe covers `@JsonProperty`, `@JsonNaming` and `@JsonSerialize`; it does not claim every annotation behaves the same way. The OxO2 case is a third party's public ADR, included as a documented real-world example, not as my own production history. And the discussion of assistant-written imports is explicitly reasoning, not an experiment.

The practical takeaway is narrow and testable: on Boot 4, a Jackson 2 databind annotation is not a compile error, it is a silent contract change. Check the output of the mapper you actually run.

## Reproduce it

The lab, the pinned dependency tree, the verification script and sanitized logs are in the [`jackson3-annotation-lab` directory](https://github.com/zhoupeng20188/ai-kit-guides-verification-labs/tree/main/jackson3-annotation-lab) of my verification repository. On JDK 17 or later, `bash verify.sh` runs seven assertions and prints `checks passed: 7 failed: 0`. No network or external service is needed once Maven has cached the dependencies.

It continues the migration-verification thread with [what a resolved dependency does not guarantee](/blog/codex-spring-boot-4-dependencies-silent-failures/) and the [AI-agent migration checklist](/blog/spring-boot-4-migration-ai-agents/).
