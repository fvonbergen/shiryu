---
title: Why Diátaxis
---

[Diátaxis](https://diataxis.fr/) separates documentation by what the reader needs.

```text
                      PRACTICAL STEPS
                            │
         Tutorials          │         How-To Guides
    (Learning-oriented)     │        (Goal-oriented)
                            │
LEARNING ───────────────────┼─────────────── WORK
(Study)                     │               (Task)
                            │
       Explanation          │          Reference
  (Understanding-oriented)  │    (Information-oriented)
                            │
                    THEORETICAL KNOWLEDGE
```

## Reasons

- A reader in a hurry is not slowed down by theory.
- A new reader gets a guided path.
- Writers know where each sentence belongs.
- Every generated project starts with the same structure.

## Choosing a kind

| Question the reader asks | Kind             | Directory        |
|--------------------------|------------------|------------------|
| Can you teach me?        | [Tutorial][]     | `tutorials/`     |
| How do I do this task?   | [How-to guide][] | `how-to-guides/` |
| What exactly is it?      | [Reference][]    | `reference/`     |
| Why is it this way?      | [Explanation][]  | `explanation/`   |

## Trade-off

One subject can need several pages. Link between them instead of mixing kinds in one page.

[Tutorial]: https://diataxis.fr/tutorials/
[How-to guide]: https://diataxis.fr/how-to-guides/
[Reference]: https://diataxis.fr/reference/
[Explanation]: https://diataxis.fr/explanation/
