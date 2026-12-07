# B7, pilot run3: context+boxes against strict and lenient

Every number in the summary for this run comes from the tables below.

## Scores

| Level | Mode | Recall | Precision | F1 | Counted |
|---|---|---|---|---|---|
| L1 nodes | strict | 66.7 | 36.4 | 47.1 | 4 of 6 answer-set nodes found; 11 generated nodes |
| L2 arrows | strict | 20.0 | 20.0 | 20.0 | 1 of 5 answer-set pairs found; 5 generated pairs |
| L3 tests | strict | 60.0 | 50.0 | 54.5 | 3 of 5 routes walked; 2 of 4 paths needed; test cases covered 0/2 |
| L4 sparkles | strict | 50.0 | | | 2 of 4 |
| L1 nodes | lenient | 100.0 | 27.3 | 42.9 | 6 of 6 answer-set nodes found; 11 generated nodes |
| L2 arrows | lenient | 80.0 | 33.3 | 47.1 | 4 of 5 answer-set pairs found; 12 generated pairs |
| L3 tests | lenient | 100.0 | 25.0 | 40.0 | 5 of 5 routes walked; 1 of 4 paths needed; test cases covered 2/2 |
| L4 sparkles | lenient | 50.0 | | | 2 of 4 |
| L1 nodes | context | 33.3 | 18.2 | 23.5 | 2 of 6 answer-set nodes found; 11 generated nodes |
| L2 arrows | context | 20.0 | 50.0 | 28.6 | 1 of 5 answer-set pairs found; 2 generated pairs |
| L3 tests | context | 20.0 | 25.0 | 22.2 | 1 of 5 routes walked; 1 of 4 paths needed; test cases covered 0/2 |
| L4 sparkles | context | 50.0 | | | 2 of 4 |
| L1 nodes | context+boxes | 33.3 | 18.2 | 23.5 | 2 of 6 answer-set nodes found; 11 generated nodes |
| L2 arrows | context+boxes | 20.0 | 50.0 | 28.6 | 1 of 5 answer-set pairs found; 2 generated pairs |
| L3 tests | context+boxes | 20.0 | 25.0 | 22.2 | 1 of 5 routes walked; 1 of 4 paths needed; test cases covered 0/2 |
| L4 sparkles | context+boxes | 50.0 | | | 2 of 4 |

## Step 3. What each generated node stands for

| Generated node or box | Strict | Lenient | context+boxes | How (context+boxes) | Credited at L1 (context+boxes) |
|---|---|---|---|---|---|
| Browser Displays Toolbar | Toolbar | Toolbar | Toolbar | semantic | no, duplicate |
| Toolbar on Left Side Under Menu Bar? | Toolbar | Toolbar | Toolbar | semantic | yes |
| Position Defect (Fail) | nothing | nothing | nothing | none | no |
| Back, Forward, Home, Reload Present? | nothing | Back or <--, Forward or -->, Home, Reload | Reload | semantic | yes |
| Required Button Missing (Fail) | nothing | nothing | nothing | none | no |
| Other Action Buttons Present? | Other(s) | Other(s) | nothing | none | no |
| Render Other Buttons | Other(s) | Other(s) | nothing | none | no |
| Icon Rendering Possible? | nothing | nothing | nothing | none | no |
| Render Arrow/Home Icons | Home | Home | nothing | none | no |
| Render Text Labels (e.g. "Back", "<--") | Back or <-- | Back or <-- | nothing | none | no |
| Toolbar Complete (Pass) | Toolbar | Toolbar | Toolbar | semantic | no, duplicate |

Answer-set nodes not found (context+boxes): Back or <--, Forward or -->, Home, Other(s)

## L2. Arrows between shared nodes (context+boxes)

* Found in both: Toolbar -> Reload
* In the answer set only: Toolbar -> Back or <--; Toolbar -> Forward or -->; Toolbar -> Home; Toolbar -> Other(s)
* In the generated graph only: Reload -> Toolbar

## L3. Test paths

How each path was read (arrow labels taken from the graph are in round brackets, arrow labels written in the path in square brackets, unknown steps between question marks):

### strict

| # | Path as read | Valid in its own graph | Routes it walks | Needed |
|---|---|---|---|---|
| 1 | Start → Browser Displays Toolbar → Toolbar on Left Side Under Menu Bar? → (No) → Position Defect (Fail) | yes | none | no |
| 2 | Start → Browser Displays Toolbar → Toolbar on Left Side Under Menu Bar? → (Yes) → Back, Forward, Home, Reload Present? → (No) → Required Button Missing (Fail) | yes | none | no |
| 3 | Start → Browser Displays Toolbar → Toolbar on Left Side Under Menu Bar? → (Yes) → Back, Forward, Home, Reload Present? → (Yes) → Other Action Buttons Present? → (No) → Icon Rendering Possible? → (Yes) → Render Arrow/Home Icons → Toolbar Complete (Pass) | yes | Toolbar -> Home; Toolbar -> Other(s) | yes |
| 4 | Start → Browser Displays Toolbar → Toolbar on Left Side Under Menu Bar? → (Yes) → Back, Forward, Home, Reload Present? → (Yes) → Other Action Buttons Present? → (Yes) → Render Other Buttons → Icon Rendering Possible? → (No) → Render Text Labels (e.g. "Back", "<--") → Toolbar Complete (Pass) | yes | Toolbar -> Back or <--; Toolbar -> Other(s) | yes |

| Route (answer set) | Test case(s) | Walked by path(s) |
|---|---|---|
| Toolbar -> Back or <-- | T1, T2 | 4 |
| Toolbar -> Forward or --> | T1, T2 | none |
| Toolbar -> Home | T1, T2 | 3 |
| Toolbar -> Reload | T1, T2 | none |
| Toolbar -> Other(s) | T2 | 3, 4 |

Test cases covered: none (0 of 2).

### lenient

| # | Path as read | Valid in its own graph | Routes it walks | Needed |
|---|---|---|---|---|
| 1 | Start → Browser Displays Toolbar → Toolbar on Left Side Under Menu Bar? → (No) → Position Defect (Fail) | yes | none | no |
| 2 | Start → Browser Displays Toolbar → Toolbar on Left Side Under Menu Bar? → (Yes) → Back, Forward, Home, Reload Present? → (No) → Required Button Missing (Fail) | yes | Toolbar -> Back or <--; Toolbar -> Forward or -->; Toolbar -> Home; Toolbar -> Reload | no |
| 3 | Start → Browser Displays Toolbar → Toolbar on Left Side Under Menu Bar? → (Yes) → Back, Forward, Home, Reload Present? → (Yes) → Other Action Buttons Present? → (No) → Icon Rendering Possible? → (Yes) → Render Arrow/Home Icons → Toolbar Complete (Pass) | yes | Toolbar -> Back or <--; Toolbar -> Forward or -->; Toolbar -> Home; Toolbar -> Reload; Toolbar -> Other(s) | yes |
| 4 | Start → Browser Displays Toolbar → Toolbar on Left Side Under Menu Bar? → (Yes) → Back, Forward, Home, Reload Present? → (Yes) → Other Action Buttons Present? → (Yes) → Render Other Buttons → Icon Rendering Possible? → (No) → Render Text Labels (e.g. "Back", "<--") → Toolbar Complete (Pass) | yes | Toolbar -> Back or <--; Toolbar -> Forward or -->; Toolbar -> Home; Toolbar -> Reload; Toolbar -> Other(s) | no |

| Route (answer set) | Test case(s) | Walked by path(s) |
|---|---|---|
| Toolbar -> Back or <-- | T1, T2 | 2, 3, 4 |
| Toolbar -> Forward or --> | T1, T2 | 2, 3, 4 |
| Toolbar -> Home | T1, T2 | 2, 3, 4 |
| Toolbar -> Reload | T1, T2 | 2, 3, 4 |
| Toolbar -> Other(s) | T2 | 3, 4 |

Test cases covered: T1, T2 (2 of 2).

### context

| # | Path as read | Valid in its own graph | Routes it walks | Needed |
|---|---|---|---|---|
| 1 | Start → Browser Displays Toolbar → Toolbar on Left Side Under Menu Bar? → (No) → Position Defect (Fail) | yes | none | no |
| 2 | Start → Browser Displays Toolbar → Toolbar on Left Side Under Menu Bar? → (Yes) → Back, Forward, Home, Reload Present? → (No) → Required Button Missing (Fail) | yes | Toolbar -> Reload | yes |
| 3 | Start → Browser Displays Toolbar → Toolbar on Left Side Under Menu Bar? → (Yes) → Back, Forward, Home, Reload Present? → (Yes) → Other Action Buttons Present? → (No) → Icon Rendering Possible? → (Yes) → Render Arrow/Home Icons → Toolbar Complete (Pass) | yes | Toolbar -> Reload | no |
| 4 | Start → Browser Displays Toolbar → Toolbar on Left Side Under Menu Bar? → (Yes) → Back, Forward, Home, Reload Present? → (Yes) → Other Action Buttons Present? → (Yes) → Render Other Buttons → Icon Rendering Possible? → (No) → Render Text Labels (e.g. "Back", "<--") → Toolbar Complete (Pass) | yes | Toolbar -> Reload | no |

| Route (answer set) | Test case(s) | Walked by path(s) |
|---|---|---|
| Toolbar -> Back or <-- | T1, T2 | none |
| Toolbar -> Forward or --> | T1, T2 | none |
| Toolbar -> Home | T1, T2 | none |
| Toolbar -> Reload | T1, T2 | 2, 3, 4 |
| Toolbar -> Other(s) | T2 | none |

Test cases covered: none (0 of 2).

### context+boxes

| # | Path as read | Valid in its own graph | Routes it walks | Needed |
|---|---|---|---|---|
| 1 | Start → Browser Displays Toolbar → Toolbar on Left Side Under Menu Bar? → (No) → Position Defect (Fail) | yes | none | no |
| 2 | Start → Browser Displays Toolbar → Toolbar on Left Side Under Menu Bar? → (Yes) → Back, Forward, Home, Reload Present? → (No) → Required Button Missing (Fail) | yes | Toolbar -> Reload | yes |
| 3 | Start → Browser Displays Toolbar → Toolbar on Left Side Under Menu Bar? → (Yes) → Back, Forward, Home, Reload Present? → (Yes) → Other Action Buttons Present? → (No) → Icon Rendering Possible? → (Yes) → Render Arrow/Home Icons → Toolbar Complete (Pass) | yes | Toolbar -> Reload | no |
| 4 | Start → Browser Displays Toolbar → Toolbar on Left Side Under Menu Bar? → (Yes) → Back, Forward, Home, Reload Present? → (Yes) → Other Action Buttons Present? → (Yes) → Render Other Buttons → Icon Rendering Possible? → (No) → Render Text Labels (e.g. "Back", "<--") → Toolbar Complete (Pass) | yes | Toolbar -> Reload | no |

| Route (answer set) | Test case(s) | Walked by path(s) |
|---|---|---|
| Toolbar -> Back or <-- | T1, T2 | none |
| Toolbar -> Forward or --> | T1, T2 | none |
| Toolbar -> Home | T1, T2 | none |
| Toolbar -> Reload | T1, T2 | 2, 3, 4 |
| Toolbar -> Other(s) | T2 | none |

Test cases covered: none (0 of 2).

## L4. Sparkles

| Sparkle (from the notes) | Check | Strict | context+boxes |
|---|---|---|---|
| S1: composition | composition | not met: no composition notation around the parts (boxes not counted in strict mode) | not met: no composition notation around the parts |
| S2: modeling OPTIONALS as a child node | optional_child | met: optional items modelled as 'Other Action Buttons Present?' | met: optional items modelled as 'Other Action Buttons Present?' |
| S3: modeling “<--” and “-->” as part of the “Back” and “Forward” respectively | label_has | not met: missing for: FWD | not met: missing for: BACK, FWD |
| S4: an annotation note about the LOCATION of the “Toolbar” (i.e., to the LEFT and DIRECTL UNDER) | text_has | met: found in: 'toolbar on left side under menu bar?' | met: found in: 'toolbar on left side under menu bar?' |
