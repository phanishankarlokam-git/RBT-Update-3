# B19, pilot run3: context+boxes against strict and lenient

Every number in the summary for this run comes from the tables below.

## Scores

| Level | Mode | Recall | Precision | F1 | Counted |
|---|---|---|---|---|---|
| L1 nodes | strict | 0.0 | 0.0 | 0.0 | 0 of 3 answer-set nodes found; 7 generated nodes |
| L2 arrows | strict | 0.0 | 0.0 | 0.0 | 0 of 2 answer-set pairs found; 0 generated pairs |
| L3 tests | strict | 0.0 | 0.0 | 0.0 | 0 of 2 routes walked; 0 of 2 paths needed; test cases covered 0/1 |
| L4 sparkles | strict | 0.0 | | | 0 of 2 |
| L1 nodes | lenient | 100.0 | 42.9 | 60.0 | 3 of 3 answer-set nodes found; 7 generated nodes |
| L2 arrows | lenient | 50.0 | 50.0 | 50.0 | 1 of 2 answer-set pairs found; 2 generated pairs |
| L3 tests | lenient | 100.0 | 50.0 | 66.7 | 2 of 2 routes walked; 1 of 2 paths needed; test cases covered 1/1 |
| L4 sparkles | lenient | 50.0 | | | 1 of 2 |
| L1 nodes | context | 100.0 | 42.9 | 60.0 | 3 of 3 answer-set nodes found; 7 generated nodes |
| L2 arrows | context | 50.0 | 33.3 | 40.0 | 1 of 2 answer-set pairs found; 3 generated pairs |
| L3 tests | context | 100.0 | 50.0 | 66.7 | 2 of 2 routes walked; 1 of 2 paths needed; test cases covered 1/1 |
| L4 sparkles | context | 50.0 | | | 1 of 2 |
| L1 nodes | context+boxes | 100.0 | 42.9 | 60.0 | 3 of 3 answer-set nodes found; 7 generated nodes |
| L2 arrows | context+boxes | 50.0 | 33.3 | 40.0 | 1 of 2 answer-set pairs found; 3 generated pairs |
| L3 tests | context+boxes | 100.0 | 50.0 | 66.7 | 2 of 2 routes walked; 1 of 2 paths needed; test cases covered 1/1 |
| L4 sparkles | context+boxes | 50.0 | | | 1 of 2 |

## Step 3. What each generated node stands for

| Generated node or box | Strict | Lenient | context+boxes | How (context+boxes) | Credited at L1 (context+boxes) |
|---|---|---|---|---|---|
| Current Page Displayed | nothing | Browser | Browser | semantic | yes |
| History Stacks Empty | nothing | nothing | Keeping History Stack Unchanged | semantic | no, duplicate |
| History Stacks Populated | nothing | nothing | Keeping History Stack Unchanged | semantic | yes |
| Reload Pressed | nothing | nothing | nothing | none | no |
| Page Re-Downloaded From Same Location | nothing | Downloading Current Page Again | Downloading Current Page Again | semantic | yes |
| Back and Forward Stacks Unchanged | nothing | Keeping History Stack Unchanged | Keeping History Stack Unchanged | semantic | no, duplicate |
| Reloaded Page Displayed | nothing | nothing | Downloading Current Page Again | semantic | no, duplicate |

Answer-set nodes not found (context+boxes): none

## L2. Arrows between shared nodes (context+boxes)

* Found in both: Browser -> Keeping History Stack Unchanged
* In the answer set only: Browser -> Downloading Current Page Again
* In the generated graph only: Downloading Current Page Again -> Keeping History Stack Unchanged; Keeping History Stack Unchanged -> Downloading Current Page Again

## L3. Test paths

How each path was read (arrow labels taken from the graph are in round brackets, arrow labels written in the path in square brackets, unknown steps between question marks):

### strict

| # | Path as read | Valid in its own graph | Routes it walks | Needed |
|---|---|---|---|---|
| 1 | Current Page Displayed → History Stacks Empty → Reload Pressed → Page Re-Downloaded From Same Location → Back and Forward Stacks Unchanged → Reloaded Page Displayed | yes | none | no |
| 2 | Current Page Displayed → History Stacks Populated → Reload Pressed → Page Re-Downloaded From Same Location → Back and Forward Stacks Unchanged → Reloaded Page Displayed | yes | none | no |

| Route (answer set) | Test case(s) | Walked by path(s) |
|---|---|---|
| Keeping History Stack Unchanged | T1 | none |
| Downloading Current Page Again | T1 | none |

Test cases covered: none (0 of 1).

### lenient

| # | Path as read | Valid in its own graph | Routes it walks | Needed |
|---|---|---|---|---|
| 1 | Current Page Displayed → History Stacks Empty → Reload Pressed → Page Re-Downloaded From Same Location → Back and Forward Stacks Unchanged → Reloaded Page Displayed | yes | Keeping History Stack Unchanged; Downloading Current Page Again | yes |
| 2 | Current Page Displayed → History Stacks Populated → Reload Pressed → Page Re-Downloaded From Same Location → Back and Forward Stacks Unchanged → Reloaded Page Displayed | yes | Keeping History Stack Unchanged; Downloading Current Page Again | no |

| Route (answer set) | Test case(s) | Walked by path(s) |
|---|---|---|
| Keeping History Stack Unchanged | T1 | 1, 2 |
| Downloading Current Page Again | T1 | 1, 2 |

Test cases covered: T1 (1 of 1).

### context

| # | Path as read | Valid in its own graph | Routes it walks | Needed |
|---|---|---|---|---|
| 1 | Current Page Displayed → History Stacks Empty → Reload Pressed → Page Re-Downloaded From Same Location → Back and Forward Stacks Unchanged → Reloaded Page Displayed | yes | Keeping History Stack Unchanged; Downloading Current Page Again | yes |
| 2 | Current Page Displayed → History Stacks Populated → Reload Pressed → Page Re-Downloaded From Same Location → Back and Forward Stacks Unchanged → Reloaded Page Displayed | yes | Keeping History Stack Unchanged; Downloading Current Page Again | no |

| Route (answer set) | Test case(s) | Walked by path(s) |
|---|---|---|
| Keeping History Stack Unchanged | T1 | 1, 2 |
| Downloading Current Page Again | T1 | 1, 2 |

Test cases covered: T1 (1 of 1).

### context+boxes

| # | Path as read | Valid in its own graph | Routes it walks | Needed |
|---|---|---|---|---|
| 1 | Current Page Displayed → History Stacks Empty → Reload Pressed → Page Re-Downloaded From Same Location → Back and Forward Stacks Unchanged → Reloaded Page Displayed | yes | Keeping History Stack Unchanged; Downloading Current Page Again | yes |
| 2 | Current Page Displayed → History Stacks Populated → Reload Pressed → Page Re-Downloaded From Same Location → Back and Forward Stacks Unchanged → Reloaded Page Displayed | yes | Keeping History Stack Unchanged; Downloading Current Page Again | no |

| Route (answer set) | Test case(s) | Walked by path(s) |
|---|---|---|
| Keeping History Stack Unchanged | T1 | 1, 2 |
| Downloading Current Page Again | T1 | 1, 2 |

Test cases covered: T1 (1 of 1).

## L4. Sparkles

| Sparkle (from the notes) | Check | Strict | context+boxes |
|---|---|---|---|
| S1: split | fanout | not met: no split into the required nodes | not met: no split into the required nodes |
| S2: make sure that “Keeping History Stack Unchanged” is explicitly modeled | concepts | not met: missing: KHSU | met: all present |
