# Error examples for context (threshold 0.45)

Picked automatically: for each failure type the pairs with the highest score, the median score and the lowest score (distinct label pairs only).

## alias-contradicted (FP), 26 pairs

* B16 pilot/run1 (node): generated "Page2 Current (1 Previous Page)" vs answer-set CPP "Current Page = Previous Page", score 0.8936
* B16 pilot/run2 (arrow): generated "click Back, two or more pages still remain" vs answer-set (previous page exists) "previous page exists", score 0.677
* B15 pilot/run1 (node): generated "Additional Info Shown" vs answer-set RDV "Release Date and Version Number", score 0.3014

## context (FN), 7 pairs

* B23 pilot/run1 (node): generated "New Document Becomes Current" vs answer-set DFT "Document of the “Forward” Stack’s Top Displayed as “current”", score 0.4835
* B19 pilot/run2 (node): generated "Page Displayed" vs answer-set BR "Browser", score 0.3547
* B12 pilot/run3 (node): generated "Main Window" vs answer-set BR "Browser", score 0.2984

## event_word (FN), 12 pairs

* B16 pilot/run2 (node): generated "One Previous Page (Back Enabled)" vs answer-set BBC "“Back” Button Clickable", score 0.5514
* B16 pilot/run2 (node): generated "One Previous Page (Back Enabled)" vs answer-set (yes) "yes", score 0.0212
* B16 pilot/run2 (node): generated "Two or More Previous Pages (Back Enabled)" vs answer-set (yes) "yes", score 0.0

## lexical-miss (FN), 26 pairs

* B7 pilot/run1 (node): generated "Forward Icon Feasible?" vs answer-set FWD "Forward or -->", score 0.4938
* B7 pilot/run1 (node): generated "Home Icon Feasible?" vs answer-set HOME "Home", score 0.3544
* B2 official/run2 (box): generated "Fixed Browser Components" vs answer-set FIX "Fixed", score 0.0925

## multi_node (FN), 6 pairs

* B12 pilot/run1 (node): generated "Dialog Closes; Contents Remembered and Copied to Address Field" vs answer-set CPW "Closing Pop-up Window", score 0.5136
* B7 pilot/run3 (node): generated "Back, Forward, Home, Reload Present?" vs answer-set HOME "Home", score 0.3769
* B15 pilot/run3 (arrow): generated "name, CS 585 mention, release date, version # shown" vs answer-set NP "Name of Programmer", score 0.2883

## override-matched (FP), 3 pairs

* B15 pilot/run1 (node): generated "About Pop-up Window Closed" vs answer-set PW "Pop-up Window", score 0.6974
* B11 pilot/run3 (arrow): generated "the current page is cleared" vs answer-set CP "Current Page", score 0.6693
* B20 pilot/run2 (node): generated "Document Is Current" vs answer-set DLC "Displaying the Last “current” Document", score 0.6285

## spurious (FP), 55 pairs

* B12 pilot/run3 (arrow): generated "Cancel pressed" vs answer-set CB "“Cancel” Button", score 0.8892
* B16 pilot/run1 (arrow): generated "Open Page2" vs answer-set (previous page exists) "previous page exists", score 0.5792
* B20 pilot/run3 (node): generated "Back Button Pressed" vs answer-set DLC "Displaying the Last “current” Document", score 0.2805

## synonym (FN), 18 pairs

* B16 pilot/run3 (arrow): generated "click Back (previous page still remains)" vs answer-set CPP "Current Page = Previous Page", score 0.642
* B15 pilot/run1 (node): generated "Additional Info Shown" vs answer-set OTH "Other(s)", score 0.3004
* B16 pilot/run2 (node): generated "No Previous Page (Back Disabled but Visible)" vs answer-set BBD "“Back” Button Disabled", score 0.0
