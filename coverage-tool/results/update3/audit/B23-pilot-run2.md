# B23, pilot run2: context+boxes against strict and lenient

Every number in the summary for this run comes from the tables below.

## Scores

| Level | Mode | Recall | Precision | F1 | Counted |
|---|---|---|---|---|---|
| L1 nodes | strict | 44.4 | 33.3 | 38.1 | 4 of 9 answer-set nodes found; 12 generated nodes |
| L2 arrows | strict | 25.0 | 66.7 | 36.4 | 2 of 8 answer-set pairs found; 3 generated pairs |
| L3 tests | strict | 50.0 | 33.3 | 40.0 | 2 of 4 routes walked; 1 of 3 paths needed; test cases covered 1/3 |
| L4 sparkles | strict | 0.0 | | | 0 of 5 |
| L1 nodes | lenient | 55.6 | 41.7 | 47.6 | 5 of 9 answer-set nodes found; 12 generated nodes |
| L2 arrows | lenient | 25.0 | 40.0 | 30.8 | 2 of 8 answer-set pairs found; 5 generated pairs |
| L3 tests | lenient | 50.0 | 33.3 | 40.0 | 2 of 4 routes walked; 1 of 3 paths needed; test cases covered 1/3 |
| L4 sparkles | lenient | 0.0 | | | 0 of 5 |
| L1 nodes | context | 55.6 | 41.7 | 47.6 | 5 of 9 answer-set nodes found; 12 generated nodes |
| L2 arrows | context | 25.0 | 33.3 | 28.6 | 2 of 8 answer-set pairs found; 6 generated pairs |
| L3 tests | context | 50.0 | 33.3 | 40.0 | 2 of 4 routes walked; 1 of 3 paths needed; test cases covered 1/3 |
| L4 sparkles | context | 20.0 | | | 1 of 5 |
| L1 nodes | context+boxes | 55.6 | 41.7 | 47.6 | 5 of 9 answer-set nodes found; 12 generated nodes |
| L2 arrows | context+boxes | 25.0 | 33.3 | 28.6 | 2 of 8 answer-set pairs found; 6 generated pairs |
| L3 tests | context+boxes | 50.0 | 33.3 | 40.0 | 2 of 4 routes walked; 1 of 3 paths needed; test cases covered 1/3 |
| L4 sparkles | context+boxes | 20.0 | | | 1 of 5 |

## Step 3. What each generated node stands for

| Generated node or box | Strict | Lenient | context+boxes | How (context+boxes) | Credited at L1 (context+boxes) |
|---|---|---|---|---|---|
| Anchor Rendered In Contrast? | nothing | nothing | nothing | none | no |
| Rendering Non-Conformant | nothing | nothing | nothing | none | no |
| Page Displayed | nothing | nothing | nothing | none | no |
| Click On Anchor | nothing | nothing | Anchor content? | semantic | yes |
| Push Current Page Into Back Stack | Pushing “current” Document into the “Back” Stack | Pushing “current” Document into the “Back” Stack | Pushing “current” Document into the “Back” Stack | semantic | yes |
| Href Matches Forward Stack Top? | Anchor’s “href” = top of the “Forward” Stack? | Anchor’s “href” = top of the “Forward” Stack? | Anchor’s “href” = top of the “Forward” Stack? | semantic | yes |
| Pop Forward Stack | “Forward” Stack Popped | “Forward” Stack Popped | “Forward” Stack Popped | semantic | yes |
| Clear Forward Stack | “Forward” Stack Cleared | “Forward” Stack Cleared | “Forward” Stack Cleared | semantic | yes |
| Attempt To Download Document | nothing | nothing | nothing | none | no |
| Download Successful? | nothing | nothing | nothing | none | no |
| New Document Becomes Current Document | nothing | Document of the “Forward” Stack’s Top Displayed as “current” | Pushing “current” Document into the “Back” Stack | semantic | no, duplicate |
| Current Document Unchanged | nothing | nothing | nothing | none | no |

Answer-set nodes not found (context+boxes): Browser, Content Click Disabled, Content Click Enabled, Document of the “Forward” Stack’s Top Displayed as “current”

## L2. Arrows between shared nodes (context+boxes)

* Found in both: Anchor’s “href” = top of the “Forward” Stack? -> “Forward” Stack Cleared; Anchor’s “href” = top of the “Forward” Stack? -> “Forward” Stack Popped
* In the answer set only: Browser -> Anchor content?; Content Click Enabled -> Anchor’s “href” = top of the “Forward” Stack?; Content Click Enabled -> Pushing “current” Document into the “Back” Stack; Anchor content? -> Content Click Disabled; Anchor content? -> Content Click Enabled; Anchor’s “href” = top of the “Forward” Stack? -> Document of the “Forward” Stack’s Top Displayed as “current”
* In the generated graph only: Anchor content? -> Pushing “current” Document into the “Back” Stack; “Forward” Stack Cleared -> Pushing “current” Document into the “Back” Stack; “Forward” Stack Popped -> Pushing “current” Document into the “Back” Stack; Pushing “current” Document into the “Back” Stack -> Anchor’s “href” = top of the “Forward” Stack?

## L3. Test paths

How each path was read (arrow labels taken from the graph are in round brackets, arrow labels written in the path in square brackets, unknown steps between question marks):

### strict

| # | Path as read | Valid in its own graph | Routes it walks | Needed |
|---|---|---|---|---|
| 1 | Start → Anchor Rendered In Contrast? → (No) → Rendering Non-Conformant | yes | none | no |
| 2 | Start → Anchor Rendered In Contrast? → (Yes) → Page Displayed → Click On Anchor → Push Current Page Into Back Stack → Href Matches Forward Stack Top? → (Match) → Pop Forward Stack → Attempt To Download Document → Download Successful? → (Success) → New Document Becomes Current Document | yes | Pushing “current” Document into the “Back” Stack | no |
| 3 | Start → Anchor Rendered In Contrast? → (Yes) → Page Displayed → Click On Anchor → Push Current Page Into Back Stack → Href Matches Forward Stack Top? → (No Match) → Clear Forward Stack → Attempt To Download Document → Download Successful? → (Failure) → Current Document Unchanged | yes | Pushing “current” Document into the “Back” Stack; “Forward” Stack Cleared | yes |

| Route (answer set) | Test case(s) | Walked by path(s) |
|---|---|---|
| Content Click Disabled | T1 | none |
| Pushing “current” Document into the “Back” Stack | T2, T3 | 2, 3 |
| “Forward” Stack Cleared | T2 | 3 |
| Document of the “Forward” Stack’s Top Displayed as “current” -> “Forward” Stack Popped | T3 | none |

Test cases covered: T2 (1 of 3).

### lenient

| # | Path as read | Valid in its own graph | Routes it walks | Needed |
|---|---|---|---|---|
| 1 | Start → Anchor Rendered In Contrast? → (No) → Rendering Non-Conformant | yes | none | no |
| 2 | Start → Anchor Rendered In Contrast? → (Yes) → Page Displayed → Click On Anchor → Push Current Page Into Back Stack → Href Matches Forward Stack Top? → (Match) → Pop Forward Stack → Attempt To Download Document → Download Successful? → (Success) → New Document Becomes Current Document | yes | Pushing “current” Document into the “Back” Stack | no |
| 3 | Start → Anchor Rendered In Contrast? → (Yes) → Page Displayed → Click On Anchor → Push Current Page Into Back Stack → Href Matches Forward Stack Top? → (No Match) → Clear Forward Stack → Attempt To Download Document → Download Successful? → (Failure) → Current Document Unchanged | yes | Pushing “current” Document into the “Back” Stack; “Forward” Stack Cleared | yes |

| Route (answer set) | Test case(s) | Walked by path(s) |
|---|---|---|
| Content Click Disabled | T1 | none |
| Pushing “current” Document into the “Back” Stack | T2, T3 | 2, 3 |
| “Forward” Stack Cleared | T2 | 3 |
| Document of the “Forward” Stack’s Top Displayed as “current” -> “Forward” Stack Popped | T3 | none |

Test cases covered: T2 (1 of 3).

### context

| # | Path as read | Valid in its own graph | Routes it walks | Needed |
|---|---|---|---|---|
| 1 | Start → Anchor Rendered In Contrast? → (No) → Rendering Non-Conformant | yes | none | no |
| 2 | Start → Anchor Rendered In Contrast? → (Yes) → Page Displayed → Click On Anchor → Push Current Page Into Back Stack → Href Matches Forward Stack Top? → (Match) → Pop Forward Stack → Attempt To Download Document → Download Successful? → (Success) → New Document Becomes Current Document | yes | Pushing “current” Document into the “Back” Stack | no |
| 3 | Start → Anchor Rendered In Contrast? → (Yes) → Page Displayed → Click On Anchor → Push Current Page Into Back Stack → Href Matches Forward Stack Top? → (No Match) → Clear Forward Stack → Attempt To Download Document → Download Successful? → (Failure) → Current Document Unchanged | yes | Pushing “current” Document into the “Back” Stack; “Forward” Stack Cleared | yes |

| Route (answer set) | Test case(s) | Walked by path(s) |
|---|---|---|
| Content Click Disabled | T1 | none |
| Pushing “current” Document into the “Back” Stack | T2, T3 | 2, 3 |
| “Forward” Stack Cleared | T2 | 3 |
| Document of the “Forward” Stack’s Top Displayed as “current” -> “Forward” Stack Popped | T3 | none |

Test cases covered: T2 (1 of 3).

### context+boxes

| # | Path as read | Valid in its own graph | Routes it walks | Needed |
|---|---|---|---|---|
| 1 | Start → Anchor Rendered In Contrast? → (No) → Rendering Non-Conformant | yes | none | no |
| 2 | Start → Anchor Rendered In Contrast? → (Yes) → Page Displayed → Click On Anchor → Push Current Page Into Back Stack → Href Matches Forward Stack Top? → (Match) → Pop Forward Stack → Attempt To Download Document → Download Successful? → (Success) → New Document Becomes Current Document | yes | Pushing “current” Document into the “Back” Stack | no |
| 3 | Start → Anchor Rendered In Contrast? → (Yes) → Page Displayed → Click On Anchor → Push Current Page Into Back Stack → Href Matches Forward Stack Top? → (No Match) → Clear Forward Stack → Attempt To Download Document → Download Successful? → (Failure) → Current Document Unchanged | yes | Pushing “current” Document into the “Back” Stack; “Forward” Stack Cleared | yes |

| Route (answer set) | Test case(s) | Walked by path(s) |
|---|---|---|
| Content Click Disabled | T1 | none |
| Pushing “current” Document into the “Back” Stack | T2, T3 | 2, 3 |
| “Forward” Stack Cleared | T2 | 3 |
| Document of the “Forward” Stack’s Top Displayed as “current” -> “Forward” Stack Popped | T3 | none |

Test cases covered: T2 (1 of 3).

## L4. Sparkles

| Sparkle (from the notes) | Check | Strict | context+boxes |
|---|---|---|---|
| S1: the “Anchor content?” conditional check | concepts | not met: missing: DEC1 | met: all present |
| S2: explicitly modeling “Content Click Disabled” along the “no” branch | concepts | not met: missing: CCD | not met: missing: CCD |
| S3: the split after “click anchor element” that leads to one action and one conditional check | fanout | not met: no split into the required nodes | not met: no split into the required nodes |
| S4: the conditional check of “Anchor’s “href” = top of the “Forward” Stack?” is modeled after/inside a split | in_split | not met: DEC2 is not a branch of a split | not met: DEC2 is not a branch of a split |
| S5: one has to display the top first, and then pop the top | sequence | not met: no ordering between the two | not met: no ordering between the two |
