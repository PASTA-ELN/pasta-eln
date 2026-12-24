# UI audit: elements that do not do what they promise

116 issues, sorted by severity: data loss first. Checked on 2026-12-23 on branch `sb_staging`, with the example data and simulated servers.
All issues were reproduced; limits are noted in the issue. Line numbers refer to that date.
Not included: texts cut to 200 characters (new items, saved workplans), see GitHub issue #678.

## IMPORTANT: add to AGENTS.md later

- **Help users become more consistent over time.** Item types change: properties and list entries are added or renamed later. Old items should gradually get in sync with the current item type. PASTA supports the user in this, and does not just accept previous values (from issue 20)
- **Never preselect a value the user did not choose.** Drop-downs of list properties start with "- please select -", in new and in old items, if there is no valid value (from issue 20)
- **Tick and highlight always match.** Both mark the same items, and actions affect exactly these. Whatever changes one of them, e.g. sorting, changes the other in the same way (from issue 3). Exception: "Export list" always exports the whole list (from issue 114)
- **Important configuration entries have to be verified.** Whatever has a "Verify" button, e.g. server address and API key, can only be saved after it was verified successfully. The user cannot bypass this (from issue 85)
- **Menus of an item only show what is possible for this item.** Entries that do not apply are hidden, not greyed out and not without effect (from issues 6, 98 and 99). This is only about menus of an item: entries of the main menu stay greyed out
- **Never overwrite a file** when moving or importing it. If the name is taken, add a number: `data_1.csv` (from issue 2)
- **Dialogs save everything or nothing, and only on Save.** If a check fails, show a message and keep the dialog open with all entries. Escape, Cancel and the window button discard without asking; only the edit form asks if autosave is on (from issues 32, 39 and 43)
- **The decisions on the UI issues are in `UI_AUDIT.md`.** Read the **Decision** line before fixing an issue of GitHub #690: #690 has the same numbers, but not the decisions. Remove this line when all issues are fixed
- **Fixes for lost or wrongly saved data get a test in `testsData`.** The test does what the user does and then checks what is really in the database and on disk; no error message is not enough. Labels, menus and colours do not need one. Three tiers: `tests` (default, as today), `testsData` (every beta and full release, and singly after a fix; needs no server and no user configuration), `testsComplicated` (release, after `testsData`). Agents write these tests, but run them only when the user asks. `testsData` needs a `conftest.py` with a temporary home, like `tests`

Needed for this in `releaseVersion.py`, `runTests`: run the new folder `testsData`, and fix the check of `testsComplicated` (lines 315-321). It lacks the search for "FAILURES" and "ERRORS" that `tests` has (lines 301-302), so a failed test is reported as success

## Order of the fixing sessions

One theme per session, data loss first. Issues without a **Decision** line are plain bugs: the right behaviour is clear from the description.

| Session | Theme | Issues |
|---|---|---|
| 1 | Preparation: add the rules above to `AGENTS.md`, create `testsData`, fix `runTests` in `releaseVersion.py` | – |
| 2 | Whole items or projects are destroyed: rerun extractors, duplicate, example project | 1, 6, 12, 13, 62, 84, 98, 99 |
| 3 | Moving files and folders: 2 and 7 before 11 | 2, 7, 8, 9, 10, 11, 21, 46, 47, 48, 81, 95 |
| 4 | Lists: actions hit the wrong item: sorting, ticks, gallery, filters | 3, 4, 5, 50, 64, 65, 66, 67, 104, 106, 114 |
| 5 | Edit form: Save writes wrong values | 18, 19, 20, 28, 29, 52, 53, 54, 55, 112, 113 |
| 6 | Edit form: unsaved entries get lost | 33, 34, 41, 42, 43, 60, 100 |
| 7 | Item type editor and definitions editor: large because of 39: do 39 first | 22, 23, 24, 25, 35, 36, 37, 38, 39, 40, 68, 69, 70, 71, 72, 102 |
| 8 | Configuration: one Save, mandatory Verify: large because of 32: do 32 first | 17, 26, 27, 30, 31, 32, 44, 73, 75, 85, 90, 101 |
| 9 | Project groups and setup | 74, 76, 77, 78, 86, 87, 88, 89, 103, 109 |
| 10 | Export, import and upload | 14, 15, 16, 45, 79, 80, 82, 110, 115, 116 |
| 11 | Workplan | 56, 57, 58, 59 |
| 12 | Views and navigation: no data loss | 49, 51, 61, 63, 83, 91, 92, 93, 94, 96, 97, 105, 107, 108, 111 |

## Data loss: saved data, files or the hierarchy

### 1. "Rerun extractors" destroys folders and projects

**What you do:** Select a folder or project, then Actions > Extraction > Rerun extractors<br>
**What happens:** Its record is deleted, but the report says "successfully". The project can no longer be opened, or disappears from the sidebar. Files stay on disk<br>
**Cause:** The task handles folders like files: it gets a new type, is removed and added again (`worker.py:435`, `449-454`)<br>
**Similar:** "Rerun extractors" in the Folders list does the same

### 2. Moving a file overwrites another file

**What you do:** Drag `data.csv` onto a folder that holds a different `data.csv`<br>
**What happens:** The file in the target folder is overwritten without a message; both items point to the same file<br>
**Cause:** The move keeps the name without checking the target (`worker.py:240`, `sqlite.py:677`)<br>
**Decision:** Never overwrite a file when moving it. If the name is taken, add a number: `data_1.csv`, as "Import files" does

### 3. Sorted list: "Remove" deletes the wrong item

**What you do:** Select rows, sort, click another row, then remove<br>
**What happens:** The highlighted row stays, and a row that is still checked from before is deleted<br>
**Cause:** Sorting moves the checkmarks but not the highlight, and actions follow the checkmarks (`pandas_table_model.py`, `sort`)<br>
**Similar:** "Toggle selection" causes the same mismatch without sorting. Hide, group edit, rerun and export use the same selection<br>
**Decision:** Sorting moves the highlight together with the ticks, so both stay on the same items. Clicking a row still highlights and ticks it, as today

### 4. Gallery of a sorted list: "Remove" deletes the wrong item

**What you do:** Sort a list, switch to gallery view, remove a card<br>
**What happens:** The card "simple.png" deletes `simple.csv`; image and Details also belong to the other item<br>
**Cause:** Names are in the unsorted order, item IDs in the sorted order (`table.py:245`, `329`)<br>
**Similar:** Issues 5 and 50 mix the two orders in the same way

### 5. "View in list" marks the wrong row in a sorted list

**What you do:** Sort a list, open an item in Home, then Details > View > View in list<br>
**What happens:** Another row is highlighted and checked, so "Remove" deletes that one<br>
**Cause:** The row is looked up in the unsorted list (`table.py:213-214`)

### 6. "Duplicate item" changes the original

**What you do:** Duplicate an item that has a file, change the name, save<br>
**What happens:** No copy is made. The original is renamed and loses its extracted metadata; in a folder, it also leaves that folder<br>
**Cause:** Only the ID and metadata are dropped, so the same file is found again and the original is edited (`form.py:765-767`, `backend.py:213-236`)<br>
**Similar:** An item with two locations fails with an error. Copies of items without a file keep the eLabFTW ID of the original. In group edit, no copy is made<br>
**Decision:** Offer "Duplicate item" only for items without a file: PASTA recognises a file by its content, so the same content is the same item. This includes procedures (MD files)

### 7. Reordering two folders with the same name nests them

**What you do:** Two sibling folders "Data": drag the second above the first<br>
**What happens:** On disk, one folder ends up inside the other; PASTA no longer finds its files<br>
**Cause:** The check for existing folders looks in the wrong directory, because the path is relative (`sqlite.py:664`, `worker.py:238`)<br>
**Similar:** Issue 10 has the same cause

### 8. Fold arrow renames folders on disk

**What you do:** Hide a folder, do not show hidden items, then click the fold arrow of a later folder<br>
**What happens:** The folder and all later ones are renamed. If the hidden folder has the same name, the folded one is moved into it<br>
**Cause:** Folding is mistaken for a move, because the visible row differs from the stored position (`project.py:497`)<br>
**Similar:** "Compact item view" uses the same code (read only, not run)

### 9. "Edit project", then Cancel renames the project folder

**What you do:** Two projects with the same name: edit the second, then cancel<br>
**What happens:** The folder on disk gets a new name, the database keeps the old one, so its files are missing<br>
**Cause:** The folder is renamed after the dialog, whether it was saved or not (`project.py:241-245`)

### 10. "Add child folder" takes over an existing folder

**What you do:** Remove the first of two folders, the other is still called "new item"; add a child folder, then cancel<br>
**What happens:** The existing folder and its files become `trash_…`; its item stays without files<br>
**Cause:** The new folder gets the same number and name, and the check uses a relative path (`backend.py:188`)<br>
**Similar:** With Save and an existing "Data": error message, and two items share one folder

### 11. Changing the project in the form breaks folders

**What you do:** Edit a folder, select another project, save<br>
**What happens:** The database has the new path, but the folder is not moved, and its children keep the old project<br>
**Cause:** The path is changed before the move, so the move is skipped (`worker.py:207-216`)<br>
**Similar:** File items change the project, but the file stays in the old folder. Hidden items become visible. Unassigned items and "Edit group" ignore the new project without a message<br>
**Decision:** Bring back the behaviour of v3.1.11: if the project is changed in the form, the folder or file is really moved to the other project, on disk and with everything inside a folder; also in "Edit group". It worked until the worker rewrite in v3.2.0 (`51d98bfd`): the form called `updateBranch` (v3.1.11: `GUI/form.py:530-553`), `EDIT_DOC` (`worker.py`) does not. Fix issues 2 and 7 first, because `updateBranch` can overwrite files and nest folders with the same name. No test covers this: add one

### 12. A failing extractor replaces the item

**What you do:** Rerun extractors on a file that cannot be read<br>
**What happens:** The item loses its type and second location and gets a new ID; the report says "successfully"<br>
**Cause:** The type is emptied before the run and not restored (`worker.py:435`, `449-454`)<br>
**Similar:** If the type really changes, the second location is lost too

### 13. Setup: the example project deletes the data of "research"

**What you do:** Work in another project group, then Configuration > Setup > create example project<br>
**What happens:** All data of the group "research" is deleted, and the example is created there<br>
**Cause:** The active group is not passed on, so the default is used (`setup.py:113`)<br>
**Similar:** Without a group "research", it fails without a message<br>
**Decision:** Add the example to the project group that is currently open, and do not delete the data folder. If a project "PASTAs Example Project" already exists, remove it first, in the same way as "Remove project" does: its folder becomes `trash_…`. Setup moves from the configuration to the menu "Developer tools" (issue 32). Setup calls `exampleData` without `force`; the tests keep using `force=True`. `exampleData` has to use the ID of the project it created, not the first project in the list (`installation_tools.py`). Adapt the warning text (`constants.py`, `exampleDataString`)

### 14. Importing your own ELN export loses the item types

**What you do:** Export a project as ELN, then import it into another project<br>
**What happens:** Samples and devices become folders, measurements and workflows become unidentified; the report says "Success"<br>
**Cause:** The import checks for "PASTA ELN", the export writes "PASTA-ELN" since v3.3.0 (`input_output.py:333`, `344`, `677`)

### 15. Repository upload contains only folders

**What you do:** Upload a project to Zenodo or Dataverse with all item types checked<br>
**What happens:** Measurements, samples and files are missing in the published dataset; the report says "successfully"<br>
**Cause:** The dialog sends the titles ("Measurements") instead of the item types ("measurement") (`upload_gui.py:149`)

### 16. Dataverse upload has no metadata

**What you do:** Enter title, description and author, then upload to Dataverse<br>
**What happens:** None of them are sent<br>
**Cause:** Two functions expect different structures (`dataverse.py`, `prepareMetadata` and `createDataset`)

### 17. Removing a project group changes another group

**What you do:** Two groups, the remaining one uses eLabFTW: remove the other one, save<br>
**What happens:** The remaining group points to a different storage block, and a note is written to that wrong block even before saving<br>
**Cause:** Both server checks run for the remaining group, and the first block in the list is taken (`project_group.py:391-392`, `298`)<br>
**Similar:** Without a server: KeyError. Removing the only group cannot be saved

### 18. Group edit of a rating or tag deletes all other tags

**What you do:** Select items, Edit group, set a rating or add one tag, save<br>
**What happens:** All existing tags of these items are replaced<br>
**Cause:** The new list replaces the old one instead of being added (`form.py:748-754`)<br>
**Decision:** Intended for tags: the entered tags replace all existing tags of the selected items. Perhaps make this clear in the UI. Rating and tags are independent, although the rating is stored as a tag: if only a rating is entered, the tags stay; if only tags are entered, the rating stays. The form (`form.py`) sends what was entered, and `EDIT_DOC` (`worker.py`) keeps the other part from the stored tags of each item; a few lines, no new function

### 19. Saving a sample damages its QR codes

**What you do:** Open a sample with two QR codes, save<br>
**What happens:** Both codes are merged into one<br>
**Cause:** The codes are shown with blanks, but split at "/" (`form.py:697`)<br>
**Similar:** Group edit of samples deletes all their QR codes, even without a change

### 20. Saving changes the project status

**What you do:** Open a project whose status is empty or not in the list, save<br>
**What happens:** The status becomes "active"<br>
**Cause:** The drop-down selects its first entry if the value is missing (`form.py:483`)<br>
**Similar:** Group edit of projects changes "finished" to "active". Applies to every field with a fixed list<br>
**When it matters:** A list property is added to an item type that already has items, or a list entry is renamed. Projects created in PASTA always have a status today, because the first entry is preselected<br>
**Decision:** Do not just keep the old or missing value: support the user in bringing old items in sync with the current item type, see "add to AGENTS.md later". If the value is missing or not in the list, the drop-down starts with "- please select -" or "- please select (was: paused) -". Saving without a selection is allowed, except for mandatory properties (issue 53): the stored value stays as it was, and the form asks again next time. New items, including projects, also start with "- please select -" instead of the first entry; without a selection the property stays empty

### 21. Moving a folder into a hidden folder locks the project

**What you do:** Hide a folder, move a folder with children into it, hide the hidden items<br>
**What happens:** "Project hierarchy error": the project is empty and has no menus, also after a restart. No data is lost<br>
**Cause:** The children are marked as visible although their parent is hidden (`sqlite.py:702`)<br>
**Similar:** Issue 46 has the same cause

### 22. "Move up" on the first row deletes the property

**What you do:** Item type editor: click the arrow in the first row, save<br>
**What happens:** The property is deleted, even the mandatory "name"<br>
**Cause:** There is no check for the first row (`data_hierarchy/editor.py`, `_moveRowUp`)

### 23. Escape in a list cell deletes the other list

**What you do:** Item type editor: open "free list" of a property with an item list, press Escape, save<br>
**What happens:** The item list is empty<br>
**Cause:** The other column is cleared when the cell opens, not when a value is entered (`list_free_delegate.py:27`, `list_item_delegate.py:39`)<br>
**Similar:** The same happens the other way round

### 24. Importing a removed item type does not restore it

**What you do:** Export an item type, remove it, import the file with the default action<br>
**What happens:** The import reports success, but the type is missing<br>
**Cause:** The list of item types is only refreshed when the editor closes (`doc_types_eln.py:92`, `data_hierarchy/editor.py`, `closeDialog`)<br>
**Similar:** Issues 38 and 70 have the same cause

### 25. Enter in the terminology search deletes the PURL

**What you do:** Definitions editor: open the search of an entry with a PURL, type a term, press Enter, save<br>
**What happens:** The dialog closes at once and the PURL is empty<br>
**Cause:** Enter also presses the accept button, and an empty selection is accepted (`terminology_lookup_dialog.py:73`, `150`)<br>
**Similar:** "Use selected identifiers" with nothing ticked does the same

### 26. Add-on parameters: saving deletes stored API keys

**What you do:** Scan, fill in only one field, save<br>
**What happens:** All other stored parameters are empty<br>
**Cause:** The fields start empty and all of them are saved (`add_on_parameter.py:77`, `99`)<br>
**Similar:** A second scan shows every row twice and drops the text of the first rows

### 27. Saving the Repository tab deletes the sub-dataverse

**What you do:** Open Configuration > Repository, save without a change<br>
**What happens:** The stored sub-dataverse is gone<br>
**Cause:** The entry is shown without its stored value (`repositories/config.py:118`, `207`)<br>
**Similar:** "Verify" selects the first sub-dataverse instead of the stored one

### 28. Links to projects are deleted on save

**What you do:** Item type with a field that links to projects: open such an item, save<br>
**What happens:** The drop-down is empty and the link is deleted<br>
**Cause:** The project list is used for the project selector only (`form.py:241`)

### 29. Units are lost on save

**What you do:** Open an item whose property has its own unit, e.g. 9 cm, save<br>
**What happens:** The unit is gone and the default is shown: 9 cm becomes 9 mm<br>
**Cause:** Only the text is saved, not the unit (`form.py:721`)

### 30. New project group can replace an existing one

**What you do:** Create a project group and enter an existing name<br>
**What happens:** Path, server and key of the existing group are replaced in the dialog. The data stays. Saving it was not run<br>
**Cause:** The name is not checked (`project_group.py:203-207`)<br>
**Similar:** Empty names and names with two letters are accepted too

### 31. Author: Cancel does not discard organizations

**What you do:** Remove an organization, cancel, close PASTA<br>
**What happens:** The organization is gone from the configuration<br>
**Cause:** The dialog edits the live configuration instead of a copy (`authors.py:35`)

## Loss of unsaved entries

### 32. Configuration: saving one tab drops the others

**What you do:** Change entries in two tabs, save one<br>
**What happens:** The dialog closes, and the changes of the other tab are lost without a message<br>
**Cause:** Each tab saves only its own fields and closes the whole dialog (`config/main.py:91`)<br>
**Similar:** Escape hides the tab and leaves an empty dialog; its entries cannot be reached any more<br>
**Decision:** One Save and one Cancel button for the whole configuration dialog (`config/main.py`) instead of one pair per tab. Save stores the entries of all tabs. Only tabs that were opened exist and have to be saved. Reload the project group once at the end, not once per tab. Careful: "Project group" works on its own copy of the configuration and replaces the whole configuration when it saves (`project_group.py:190-191`), so it would undo the other tabs: save it first. Everything or nothing: first check all tabs, then save. If a check fails, show the message, switch to that tab, save nothing and keep the dialog open with all entries. Escape, Cancel and the window button close the whole dialog and discard without asking (issue 43). "Setup" acts at once and restarts PASTA, so it is no longer a tab of the configuration: it gets its own entry in the menu "Developer tools" (`main_window.py`). Without a valid configuration it still opens by itself at the start

### 33. Image menu in the form discards all changes

**What you do:** Change something, right-click the image, then "Open folder in file browser"<br>
**What happens:** All unsaved changes are gone<br>
**Cause:** The form reloads after every command of this menu (`form.py:625-628`)<br>
**Similar:** "Save image" and changing the extractor do the same. Saving before the reload is done gives a KeyError

### 34. Clicking a label to rename a key closes the form

**What you do:** Click the label of a property, enter a new name, OK<br>
**What happens:** The form closes, the key keeps its name, other changes are lost<br>
**Cause:** The arguments arrive in a different order (`form.py:568`)

### 35. Item type editor: an invalid table is lost on save

**What you do:** Add a second "tags" property, save<br>
**What happens:** A message appears, but then the editor closes and all changes are lost<br>
**Cause:** The failed check is ignored (`data_hierarchy/editor.py`, `closeDialog`, `changeDocType`)<br>
**Similar:** Switching the item type or removing a group does the same

### 36. Item type editor: adding a group discards changes

**What you do:** Edit the table, click "+", enter a group name<br>
**What happens:** All unsaved changes of the table are gone<br>
**Cause:** The table is reloaded without saving it first (`data_hierarchy/editor.py`, `createNewTab`)

### 37. Item type editor: group names are not checked

**What you do:** Add the group "default", or rename a group to an existing name, save<br>
**What happens:** Saving fails without a message, and all changes are lost<br>
**Cause:** Existing names and "default" are not rejected (`data_hierarchy/editor.py`, `renameTab`, `createNewTab`)<br>
**Similar:** A new group with an existing name fails in the same way

### 38. Item types with a broken link cannot be saved

**What you do:** Remove an item type, then edit another type that links to it, save<br>
**What happens:** Nothing happens; only Cancel works, so the changes are lost<br>
**Cause:** The unknown link causes an IndexError (`data_hierarchy/editor.py`, `table2schema`)<br>
**Similar:** Also with a free list that has only one entry, and with links to a type created in the same session. Editing such a new type shows an empty form

### 39. Item type editor: "saved immediately" is not true

**What you do:** Change a unit, cancel<br>
**What happens:** The change is lost, although the header says that changes are saved immediately<br>
**Cause:** Table changes are only saved by Save or by switching the type (`data_hierarchy/editor.py:58`)<br>
**Similar:** After switching the type, Cancel does not undo the changes<br>
**Decision:** Nothing is saved until Save, and Cancel undoes everything, as in the configuration dialog (issue 32). Escape, Cancel and the window button discard without asking (issue 43). Remove the text "Changes to an item type are saved immediately". Today these write to the database at once and have to wait for Save: new, edited and removed item types, added and removed groups, switching the item type, import; export saves the shown table before it writes the file, which it must no longer do (`data_hierarchy/editor.py`, `doc_type_edit.py`, `doc_types_eln.py`). Users expect this: GitHub issues #530 and #30

### 40. "Autofill PURL" discards changes

**What you do:** Definitions editor with this add-on enabled: type a label and a PURL, click "Autofill PURL"<br>
**What happens:** The label is reset and the typed PURL is overwritten<br>
**Cause:** The add-on gets the stored data, not the table (`definitions/editor.py:129`)

### 41. Alt+Up or Alt+Down deletes the first line

**What you do:** Text editor: cursor in the first line, press Alt+Up or Alt+Down<br>
**What happens:** The line is deleted. Undo brings it back<br>
**Cause:** The line is removed before the limits are checked (`text_editor.py:130-134`)<br>
**Similar:** Moving the last line up, or the second-last down, does nothing

### 42. Autosave is incomplete

**What you do:** Set a rating or add a key-value pair, cancel and save temporarily, open the item again<br>
**What happens:** The rating and the new pair are missing<br>
**Cause:** They are not part of the autosave (`form.py:589`)<br>
**Similar:** The timer stops for good after "Save & Next" or a failed check. In group edit, saving temporarily fails with an error

### 43. Escape closes the form without a question

**What you do:** Change something, press Escape<br>
**What happens:** The form closes and the changes are lost; Cancel would have asked<br>
**Cause:** Escape is not handled by the form (`form.py`, no `reject`)<br>
**Similar:** Cancel > No does the opposite: the discarded changes are offered again next time (`form.py:656-667`)<br>
**Decision:** Escape, Cancel and the window button run the same code: they close and discard without asking, because the user intended it. Only if autosave is switched on (default: off), the existing question stays, because it offers to save the entries temporarily. The same rule applies to the configuration (issue 32) and the item type editor (issue 39), which have no autosave and never ask

### 44. First organization of an author is lost

**What you do:** Author without an organization: type one, save<br>
**What happens:** It is not saved<br>
**Cause:** Text is only stored for an existing entry (`authors.py:136`)<br>
**Similar:** Uploading with an author without an organization fails with "list index out of range"

## Wrong result

### 45. Failed upload reports "Success"

**What you do:** Upload to an eLabFTW storage block that is archived or read-only<br>
**What happens:** Nothing is uploaded, but the report says "Success"<br>
**Cause:** An empty result counts as success (`elab_ftw_sync.py`, `sync`; `worker.py:379-391`)

### 46. Hidden state is wrong after moving a folder

**What you do:** Hide an item, move its parent folder, show the item again<br>
**What happens:** The item stays hidden<br>
**Cause:** The hidden state is rebuilt with one level too many (`sqlite.py:702`)<br>
**Similar:** Children of a folder that was moved out of a hidden folder stay hidden. Existing databases need a repair

### 47. Order is lost if a neighbour is hidden

**What you do:** Show hidden items, drop a folder next to a hidden one, open the project again<br>
**What happens:** The order has changed<br>
**Cause:** The saved order ignores hidden items, the tree counts them (`worker.py:244`, `259`)

### 48. "Import files" uses the wrong folder

**What you do:** Two folders with the same name: select the second as destination<br>
**What happens:** The files go into the first<br>
**Cause:** The folder is looked up by its name (`project.py:234`)

### 49. Removed project stays open

**What you do:** Remove the current project<br>
**What happens:** Home still shows it. Scan and export fail, and a new sample does not appear in the list<br>
**Cause:** The current project is not reset (`main_window.py:266-269`)

### 50. Table add-ons get mixed-up rows

**What you do:** Sort a list, select a row, start an add-on<br>
**What happens:** The add-on gets the ID of one item with the values of another<br>
**Cause:** Sorted IDs are combined with unsorted data (`table.py:338-341`)

### 51. "Analyze data" labels curves with the wrong file

**What you do:** Select one file with data and one without, start the add-on<br>
**What happens:** The curve has the name of the other file, and its checkbox does nothing<br>
**Cause:** Skipped files shift the numbering (`table_plot_data.py:142-148`, `187`)<br>
**Similar:** X maximum and the Y limits are ignored until X minimum is filled

### 52. Saving an item with attachments adds junk properties

**What you do:** Open "Big instrument", save<br>
**What happens:** 14 properties called `_attachments…` appear<br>
**Cause:** The attachments are saved as if they were properties (`worker.py:218-223`)

### 53. Mandatory fields are not checked

**What you do:** Mark a property as mandatory, leave it empty, save<br>
**What happens:** The item is saved without a message<br>
**Cause:** A bracket is missing in the check (`form.py:686`)<br>
**Similar:** If comment or tags are mandatory, saving never works and shows no message<br>
**Decision:** Mandatory blocks saving, for new and old items and also for drop-downs without a selection (issue 20). Show a message that names the property, keep the form open and lose nothing. In group edit an empty field means "no change", so it does not block

### 54. "Save & Next" keeps the value of the first item

**What you do:** Add a pair "color: red", Save & Next, change it to "blue", save<br>
**What happens:** The second item also has "red"<br>
**Cause:** Existing keys are skipped (`form.py:731`)<br>
**Similar:** A new pair with an existing key is ignored without a message

### 55. Group edit of content does not change the file

**What you do:** Edit the content of several procedures as a group, save<br>
**What happens:** The old text is back when you open one<br>
**Cause:** Only the database is changed, not the MD file (`form.py:702`)<br>
**Decision:** Do not show "Content" in group edit. Writing the text to all MD files would replace different procedures with the same text. "Comment" stays available

### 56. Workplan: default parameters are saved as empty

**What you do:** Add a procedure with "Default: 20" without typing a value, save<br>
**What happens:** The parameter is empty<br>
**Cause:** Empty fields overwrite the defaults (`center_main_widget.py:183`, `right_main_widget.py:114`)

### 57. Workplan: parameters without a default are misread

**What you do:** Select the shipped `procedure.md`<br>
**What happens:** The fields are named after pieces of the text<br>
**Cause:** The search pattern requires a default value (`workplan_functions.py:167`)

### 58. Workplan: two fast clicks mix procedures

**What you do:** Click two procedures quickly, then add<br>
**What happens:** The title of the second with the text and parameters of the first shown. It was tested without any pause between the clicks<br>
**Cause:** The first answer is taken for both requests (`workplan_functions.py:140`)

### 59. Workplan: tag search depends on the order

**What you do:** Search for "#v1,#none", then for "#none,#v1"<br>
**What happens:** The first finds nothing, the second one item<br>
**Cause:** A later tag shows an item again that an earlier one had hidden (`left_main_widget.py:112-120`)

### 60. Markdown buttons replace the selected text

**What you do:** Select a word, click bold<br>
**What happens:** The word is replaced by "**TEXT**"<br>
**Cause:** The selection is not used (`form.py:632`)<br>
**Similar:** "Auto" next to Content writes into Comment (`form.py:654`)

### 61. Hide item: the views are not updated

**What you do:** Details > Actions > Hide item<br>
**What happens:** The item stays visible; choosing it again shows the item again<br>
**Cause:** The views are not reloaded (`details.py:362-364`)<br>
**Similar:** For hidden items, the entry is still called "Hide item"

### 62. Details shows old data after an extractor run

**What you do:** Change the extractor in Details<br>
**What happens:** Image, type and metadata stay old until you select the item again<br>
**Cause:** The item is not requested again (`details.py:313-315`)

### 63. Relationship graph is empty

**What you do:** Open Relationships for an item without project and links<br>
**What happens:** The graph is empty instead of showing the item<br>
**Cause:** Division by zero for empty levels (`relationship_view.py:135`)<br>
**Similar:** Also with many levels, and with "Hierarchy" unticked for an item without links

### 64. "New item" in the Tags list creates a lost item

**What you do:** Open the Tags list, click New item, save<br>
**What happens:** The item does not appear in any list<br>
**Cause:** It gets the type "_tags_" (`table.py:272`)

### 65. Tags list handles items twice

**What you do:** Select both rows of an item with two tags, then hide it<br>
**What happens:** Nothing changes, because it is hidden and shown again<br>
**Cause:** The same item is in the selection twice (`table.py:534`)<br>
**Similar:** "Remove" works, but then shows an error

### 66. A list column can be added twice

**What you do:** Select list columns: add a property that is already shown<br>
**What happens:** Sorting and filtering by it fail<br>
**Cause:** ".chemistry" and "chemistry" are not recognised as the same (`table_header.py`, `addProperty`)

### 67. Filters and sorting do not follow a column change

**What you do:** Filter or sort by a column, then remove or move that column<br>
**What happens:** The filter is still shown but does nothing; another column is sorted<br>
**Cause:** The filter list is only filled once, and sorting remembers the position (`filter_row.py:22`, `table.py:188`)<br>
**Similar:** New columns are not offered in existing filters

### 68. Editing an item type deletes its icon

**What you do:** Edit the label of Devices, save<br>
**What happens:** The icon is gone<br>
**Cause:** The icon is not in the list of icons (`doc_type_edit.py:107`)

### 69. New item types accept invalid entries

**What you do:** Create the type "ab" with the shortcut "m"<br>
**What happens:** It is saved; two types now have Ctrl+M<br>
**Cause:** The checks are shown but not used (`doc_type_edit.py:61`, `144`)

### 70. Changed item types are not shown everywhere

**What you do:** Remove an item type, close the editor with the window button<br>
**What happens:** The type stays in the menus until a restart<br>
**Cause:** The item types are only reloaded by Save and Cancel (`data_hierarchy/editor.py`, `closeDialog`)<br>
**Similar:** Labels changed in the definitions editor appear after a restart. The item type editor shows the old label until it is reopened

### 71. Definitions editor accepts duplicate labels

**What you do:** Give Samples the label "Devices", save, open the item type editor<br>
**What happens:** Selecting Samples shows and edits Devices<br>
**Cause:** Labels are not checked, and types are looked up by label (`definitions/editor.py:139`)<br>
**Similar:** Empty labels are accepted too

### 72. Renaming an inherited group duplicates it

**What you do:** Rename the group "geometry" of a sample subtype, save<br>
**What happens:** Both the old and the new group exist<br>
**Cause:** Inherited groups can be renamed, and the original is added again (`data_hierarchy/editor.py`, `renameTab`)

### 73. Saving the interface settings halves the metadata limit

**What you do:** Configuration > Interface: save without a change<br>
**What happens:** The limit changes from 64 kB to 32 kB<br>
**Cause:** The default is not in the list (`constants.py:143`)

### 74. "Copy the add-ons from the old folder" copies others

**What you do:** Change the add-on folder and agree to copy<br>
**What happens:** Your own add-ons are missing in the new folder<br>
**Cause:** The shipped add-ons are copied instead (`project_group.py:245`)

### 75. "Verify" is green without checking

**What you do:** Enter any 60 characters as Zenodo key, click Verify<br>
**What happens:** It turns green, but no request is sent<br>
**Cause:** The check always succeeds (`zenodo.py`, `checkServer`)<br>
**Similar:** The eLabFTW address also accepts "404 not found" (`project_group.py:266`)<br>
**Fix:** For Zenodo, "Verify" requests `{url}/api/deposit/depositions?size=1` with the key (`zenodo.py`), the address that the upload also uses. A wrong key gives 403 (tested on zenodo.org and sandbox.zenodo.org on 2026-12-24); a valid key should give 200 (not tested, needs a real key). The existing `checkAPIKey` is no help: it only opens the home page. See issue 85

### 76. Declined database upgrade changes the project group

**What you do:** Change to a group with an old database, answer No<br>
**What happens:** The next start asks again, and No closes PASTA<br>
**Cause:** The new group is saved before the question (`main_window.py:279-281`)

### 77. Wrong question "Upgrade database?"

**What you do:** Select a new, empty data folder, save<br>
**What happens:** PASTA often asks to upgrade an old database (4 of 6 runs)<br>
**Cause:** The backend is started twice (`project_group.py:191-192`)

### 78. Setup: "remove all content" removes nothing

**What you do:** Incomplete configuration: select a folder with files, agree to remove the content<br>
**What happens:** Nothing is removed, and the selected folder is ignored<br>
**Cause:** The folder is only used for a new configuration (`setup.py:91`)

### 79. eLabFTW messages are misleading

**What you do:** Upload without a configured server<br>
**What happens:** "SYNC_ELAB failed: 'url'"<br>
**Cause:** The missing address is not handled (`elab_ftw_sync.py:107-108`)<br>
**Similar:** Offline: PASTA asks for a server address and key, although both are configured

### 80. Upload counts newer server items as failed

**What you do:** Change an item on the server only, then upload<br>
**What happens:** "1 item(s) failed" and "ERROR"; nothing is changed<br>
**Cause:** There is no case for this situation (`elab_ftw_sync.py`, `updateEntry`)

### 81. Add-on "Sort child items" does not sort

**What you do:** Sort a folder with two subfolders in descending order<br>
**What happens:** The order stays the same<br>
**Cause:** Moving down ends one place too early (`project_sort_children.py:45`)

### 82. HTML report has the wrong items

**What you do:** Compact one item, hide another, create the report<br>
**What happens:** The compact one is missing, the hidden one is included<br>
**Cause:** "Compact" is mistaken for "hidden" (`project_html_report.py:66`)

### 83. Tab dragged before Home shows the wrong content

**What you do:** Drag the tab Samples in front of Home<br>
**What happens:** Samples is selected, but Home is shown<br>
**Cause:** The tab is moved again while Qt still handles the first move (`tabBar.py:22`, `86`)

## No effect

### 84. "Hide" in the image menu fails

**What you do:** Edit an item, right-click the image, then Hide<br>
**What happens:** "Action failed", nothing is hidden<br>
**Cause:** The form has no "docID" (`_context_menu.py:77`)

### 85. Server entries are not saved without "Verify"

**What you do:** Enter an eLabFTW address and key, save<br>
**What happens:** The dialog closes, but the entries are not saved<br>
**Cause:** They are only stored by Verify (`project_group.py:263`, `282`)<br>
**Similar:** Zenodo behaves the same. A stored eLabFTW server cannot be removed<br>
**Decision:** Verification is mandatory, see "add to AGENTS.md later". If an entry was changed but not verified successfully, Save shows a message, saves nothing and keeps the dialog open (issue 32). Changing an entry after "Verify" makes it unverified again. Stored entries that were not changed count as verified, as today for eLabFTW. Fix issue 75 as well: "Verify" is green for any Zenodo key and for some wrong eLabFTW addresses, which would bypass this. If both address and key are empty, the server is removed without verification; the data stays

### 86. New project group without an add-on folder cannot be saved

**What you do:** Create a group with only a data folder, save<br>
**What happens:** Nothing happens<br>
**Cause:** The default folder is not stored as text and does not exist (`project_group.py:177`)

### 87. A second new project group has no name field

**What you do:** Create two project groups without closing the dialog<br>
**What happens:** The second time, there is no field for the name<br>
**Cause:** The field stays hidden (`project_group.py:210`)<br>
**Similar:** A typed server address disappears at the first button click (`project_group.py:206`)

### 88. Image menu fails after changing the add-on folder

**What you do:** Change the add-on folder, then right-click an image in a form<br>
**What happens:** KeyError, and no menu<br>
**Cause:** The list of add-ons is emptied (`project_group.py:249`)<br>
**Similar:** The add-on menus of projects and tables are empty until "Update add-on list"

### 89. "Show hidden items by default" does nothing

**What you do:** Change the setting, restart<br>
**What happens:** Nothing changes<br>
**Cause:** The setting is not used anywhere (`GUI.showHidden`)<br>
**Decision:** Remove the setting (`constants.py:125`). The project list, the item lists and the project view each remember their own "Show/Hide hidden items", also after a restart

### 90. "Folder for common files" is not saved

**What you do:** Change or empty the field, save<br>
**What happens:** The old value is back<br>
**Cause:** The field is never stored (`project_group.py:121`)

### 91. "Hide hidden items" does nothing in the Projects list

**What you do:** Hide a project, open the Projects list, hide the hidden items<br>
**What happens:** The project stays in the list<br>
**Cause:** The sidebar requests all projects, and the list shows that answer (`table.py:178`, `sidebar.py:89`)

### 92. Project menu is disabled although a project is shown

**What you do:** Open a list, then click the tab Home<br>
**What happens:** All entries of the Project menu are disabled<br>
**Cause:** The current project is cleared and not restored (`main_window.py:274`, `body.py:168-171`)

### 93. Three-dots button does not open the menu

**What you do:** Close Details, click the three dots of an item<br>
**What happens:** Details opens instead of the menu<br>
**Cause:** The tree gets narrower before the button is released (`project.py:398`, `project_leaf_renderer.py:149`)

### 94. "Compact view / Full view" has the wrong label

**What you do:** New project: View > Full view<br>
**What happens:** The first click does nothing<br>
**Cause:** One setting is used for all projects (`project.py:167`)<br>
**Similar:** Can also happen after switching projects

### 95. A file that is twice in a folder cannot be moved

**What you do:** Move one of the two to another folder, open the project again<br>
**What happens:** It is back in the old folder, without a message<br>
**Cause:** The two cannot be told apart (`worker.py:229`)

### 96. "Analyze metadata" does not open

**What you do:** List with a numeric column: start the add-on<br>
**What happens:** "expected 1D vector for x"<br>
**Cause:** X and Y both start with the same column (`table_plot.py:180`, `197`)

### 97. F2 does nothing

**What you do:** Select an item, press F2<br>
**What happens:** Nothing happens, although the Shortcuts dialog lists it for "Test extraction"<br>
**Cause:** The shortcut does not exist (`constants.py:223`)<br>
**Decision:** Remove the line from the Shortcuts dialog (`constants.py:223`). "Test extraction" stays in Details > Actions > Extraction. The shortcut was dropped when the menus were reorganised (`1e11cf6d`)

### 98. "View in project" does nothing

**What you do:** Use it for a project, or for an item without a project<br>
**What happens:** Nothing happens<br>
**Cause:** There is no parent project (`details.py:309`)<br>
**Decision:** Hide "View in project" for projects and for items without a project (`details.py`), see "add to AGENTS.md later"

### 99. Extraction entries for items without a file

**What you do:** Sample: Actions > Extraction > Test extraction<br>
**What happens:** Nothing happens<br>
**Cause:** The entries are shown for all items (`details.py:317`, `worker.py:442`)<br>
**Similar:** "Rerun extractors" reports success, also if a download fails<br>
**Decision:** Hide the menu "Extraction" for items without a file, which includes projects and folders (`details.py`, `paintActionsMenu`), see "add to AGENTS.md later" and issue 1. Same rule in the context menu of the project tree: hide "Add item" for anything that is not a folder, today it is greyed out (`project_tree_view.py:114-115`)

### 100. "Show all fields" is incomplete

**What you do:** Edit an item, then More > Show all fields<br>
**What happens:** The fields shown in the form are missing<br>
**Cause:** They are removed from the data beforehand (`form.py:504`)<br>
**Similar:** In group edit, it fails with an error

### 101. Errors without a message in the configuration

**What you do:** Verify a Dataverse address that cannot be reached<br>
**What happens:** Nothing happens; the error is only in the log<br>
**Cause:** The error is not handled (`repositories/config.py:167`)<br>
**Similar:** eLabFTW key or storage block (`project_group.py:284`, `308`), ORCID offline (`authors.py:110`), invalid JSON in the upload dialog (`upload_gui.py:155`)

### 102. Terminology search hides network errors

**What you do:** Search without a network<br>
**What happens:** Empty list and 100 %, but no message<br>
**Cause:** The error is only written to the log (`terminology_lookup_service.py:85`)

### 103. Repository "Help" opens an unknown page

**What you do:** Configuration > Repository > Help<br>
**What happens:** It opens `repositories.html`, which is not in the documentation. The website was not checked<br>
**Cause:** Probably an old name (`repositories/config.py:212`)

## Cosmetic

### 104. Numbers are sorted as text

**What you do:** Sort a column with numbers<br>
**What happens:** 10, 200, 30, 9<br>
**Cause:** All values are sorted as text (`pandas_table_model.py`, `sort`)

### 105. Clicking a node in the graph does nothing

**What you do:** Click a node in Relationships<br>
**What happens:** It is not centred, although the hand cursor suggests an action. One node was tried<br>
**Cause:** The view always shows the whole graph (`relationship_view.py:155`)<br>
**Decision:** A click opens the item in Details, with the same call as links in Details (`details_hier_item.py:123`), and the graph shows the relationships of that item. Remove `centreOnNode` (`relationship_view.py`). To check when fixing: does the graph stay open when the item changes, and the graph must not be cleared while its clicked node still handles the click

### 106. Right-click on an icon triggers it

**What you do:** Right-click a trash or arrow icon in a table<br>
**What happens:** The action runs. Tested on the icon itself, not in the editors<br>
**Cause:** The mouse button is not checked (`utility_functions.py:27`)

### 107. Cancelled extractor test still runs

**What you do:** Other > Test extraction from a file, cancel<br>
**What happens:** A report for the file "." appears<br>
**Cause:** Qt returns an empty text, not None (`main_window.py:299`)

### 108. "Import files" shows "new item"

**What you do:** Create a folder, then import files<br>
**What happens:** The new folder is listed as "new item" until the project is reopened<br>
**Cause:** The list is not updated after saving (`project.py`, `onNewFolder`)

### 109. Setup reports a shortcut that was not created

**What you do:** Create the shortcut without a Desktop folder<br>
**What happens:** "Shortcut was created"<br>
**Cause:** The error is only logged (`setup.py:103`)

### 110. "Upload to Dataverse" without Dataverse

**What you do:** Save the Repository tab without entries, open the upload dialog<br>
**What happens:** The button is offered<br>
**Cause:** Only the presence of the entry is checked, not its content (`upload_gui.py:131`)

### 111. Home shows old names after a download

**What you do:** Download from eLabFTW (developer mode)<br>
**What happens:** The old name stays until the project is reopened<br>
**Cause:** The project is not reloaded (`main_window.py:353-354`)

## Possibly intended: please decide

### 112. A typed tag without Enter is dropped

**What you do:** Type a tag, click Save without Enter<br>
**What happens:** The tag is not saved<br>
**Cause:** Only confirmed tags are saved (`form.py`)<br>
**Decision:** Save also takes over the tag that is still typed in the field, if it is a valid tag (`form.py`, `otherChoices` with its validator)

### 113. Saving rewrites MD files

**What you do:** Open an item with an MD file, save without a change<br>
**What happens:** The empty line at the end of the file is removed<br>
**Cause:** The text is always trimmed and written (`form.py:699`)<br>
**Decision:** Write the MD file only if its text was changed in the form, and then exactly as it is in the editor, without trimming. Qt already knows this: `document().isModified()` of the text field, no own tracking (`form.py:699`). Careful: restoring an autosaved text uses `setPlainText`, which resets this to "not changed" (tested), so call `document().setModified(True)` after restoring, otherwise the restored text is not written

### 114. CSV export ignores the sort order

**What you do:** Sort a list, export as CSV<br>
**What happens:** The file has the original order<br>
**Cause:** The unsorted data is written (`table.py:336`)<br>
**Decision:** The CSV file has the same filter and order as the list on screen: write the data of the table model, not `self.tableData` (`table.py:336`). It always contains the whole list, also if only some rows are ticked: this is an exception to "Tick and highlight always match"

### 115. Project export leaves out items

**What you do:** Export a project with unidentified items<br>
**What happens:** They are missing in the ELN, without a message<br>
**Cause:** The type "-" is not included (`main_window.py:251`)<br>
**Similar:** Hidden items are left out too<br>
**Decision:** Hidden and unidentified items stay out of the project export, since unidentified files can also be unimportant, e.g. log files. The report says so with numbers: "2 hidden items and 4 unidentified items were not exported" (`exportELN` in `input_output.py`)

### 116. Cancel in "Import item types" does not stop the import

**What you do:** Import an ELN with other item types, cancel this dialog<br>
**What happens:** All items are still imported<br>
**Cause:** The answer is ignored (`main_window.py:257-258`)<br>
**Decision:** Cancel stops the whole import, no items are imported. To import only the items, set the item types to "skip" in the dialog and click Import. `importDocTypes` (`doc_types_eln.py`) returns `[]` for "cancelled" and for "nothing to import": it has to tell them apart, and `main_window.py:257` stops if cancelled. Also adapt the call in `data_hierarchy/editor.py:278`

## Reproduction scripts

`ui_audit/run.sh <script>` runs a script on a temporary copy of the current code; your data and configuration are not touched. Settings such as `W=folder` go in front of the command. The scripts print what they find; they do not say "passed" or "failed".

| Issue | Script |
|---|---|
| 1 | `W=folder` or `W=project` `details/t5_rerun_folder.py`, `table/rerun_table.py` |
| 2 | `project/t8_overwrite.py` |
| 3 | `table/t2.py` |
| 4 | `table/t7.py` |
| 5 | `table/t15.py` |
| 6 | `form/t08_dup_csv.py`, `form/t07_next_dup.py` |
| 7 | `project/t9_samename.py` |
| 8 | `project/t13_arrow.py` |
| 9 | `project/t10_editproject.py` |
| 10 | `project/t24_cancelcollide.py`, `project/t21_addcollide.py` |
| 11 | `form/t21_move.py`, `form/t09_project_type.py`, `table/t16.py` |
| 12 | `M=badpng` or `M=unident` `details/t6_rerun_fail.py` |
| 13 | `MODE=example` or `MODE=nogroup` `config/t15_setup.py` |
| 14 | `mainwindow/t5_roundtrip.py` |
| 15 | `config/t13_upload.py` |
| 16 | `config/t13_upload.py` |
| 17 | `config/t18_delete_block.py`, `config/t7_pg2.py` |
| 18 | `form/t11_group.py` |
| 19 | `form/t01_identity.py`, `form/t11_group.py` |
| 20 | `form/t03_status_default.py`, `form/t11_group.py` |
| 21 | `project/t3_hidden2.py` |
| 22 | `editors/rows.py movefirstdef` |
| 23 | `editors/rows.py esc` |
| 24 | `editors/impexp.py roundtrip` |
| 25 | `editors/defs.py look2` |
| 26 | `config/t10_addon.py` |
| 27 | `config/t12_repo.py` |
| 28 | `form/t17_mand2.py` |
| 29 | `form/t02_edit_values.py` |
| 30 | `config/t5_pg.py`, `config/t16_misc.py` |
| 31 | `config/t4_authors.py` |
| 32 | `config/t14_cross.py` |
| 33 | `details/t12_ctx.py`, `form/t18_extractor.py`, `form/t20_saveimage.py` |
| 34 | `form/t05_more.py` |
| 35 | `editors/types_.py invalid` |
| 36 | `editors/groups.py newgroup` |
| 37 | `editors/groups.py defaultgroup`, `renamedup`, `dupgroup` |
| 38 | `editors/types_.py deltype`, `newlink`, `editors/rows.py freenocomma` |
| 39 | `editors/types_.py switch` |
| 40 | `editors/defs.py addon` |
| 41 | `form/t13_text.py` |
| 42 | `form/t12_autosave.py` |
| 43 | `form/t12_autosave.py` |
| 44 | `config/t4_authors.py` |
| 45 | `mainwindow/t8_sync.py` |
| 46 | `project/t2_hidden.py`, `project/t4_hidden3.py` |
| 47 | `project/t4_hidden3.py` |
| 48 | `project/t17_import.py` |
| 49 | `mainwindow/t6d_stale.py` |
| 50 | `table/t12.py` |
| 51 | `table/t12.py` |
| 52 | `form/t01_identity.py` |
| 53 | `form/t17_mand2.py`, `form/t15_mandatory.py` |
| 54 | `form/t07_next_dup.py`, `form/t05_more.py` |
| 55 | `form/t11_group.py` |
| 56 | `editors/wp.py defaults` |
| 57 | `editors/wp.py order` |
| 58 | `editors/wp.py rapid` |
| 59 | `editors/wp.py tagsearch` |
| 60 | `form/t13_text.py` |
| 61 | `details/t7_hide.py` |
| 62 | `details/t4_extract.py` |
| 63 | `details/t11_rel.py`, `details/t13_misc.py` |
| 64 | `table/t10b.py` |
| 65 | `table/t10.py` |
| 66 | `table/t9.py`, `table/t11b.py` |
| 67 | `table/t8.py`, `table/t14.py`, `table/t17.py` |
| 68 | `editors/types_.py icon` |
| 69 | `editors/types_.py newshort` |
| 70 | `editors/types_.py closex`, `edittype`, `editors/defs.py edit` |
| 71 | `editors/defs.py duptitle` |
| 72 | `editors/inherit.py sub` |
| 73 | `config/t1_interface.py` |
| 74 | `config/t5_pg.py` |
| 75 | `config/t12_repo.py`, `config/t6_server.py` |
| 76 | `mainwindow/t9_pg.py` |
| 77 | `config/t9_race.py` |
| 78 | `MODE=keep` `config/t15_setup.py` |
| 79 | `mainwindow/t8_sync.py` |
| 80 | `mainwindow/t8_sync.py` |
| 81 | `project/t23_sort.py` |
| 82 | `project/t18_addons.py` |
| 83 | `mainwindow/t3b_dragbefore.py` |
| 84 | `form/t14_image_keys.py` |
| 85 | `config/t6_server.py`, `config/t12_repo.py` |
| 86 | `config/t5_pg.py` |
| 87 | `config/t5_pg.py` |
| 88 | `config/t10_addon.py` |
| 89 | `config/t2_effects.py` |
| 90 | `config/t7_pg2.py` |
| 91 | `mainwindow/t2_sidebar.py` |
| 92 | `mainwindow/t1_menus.py` |
| 93 | `project/t20_overflow.py` |
| 94 | `project/t22_fullview.py` |
| 95 | `project/t7_dup.py` |
| 96 | `table/t12.py` |
| 97 | `mainwindow/t13_f2.py` |
| 98 | `details/t2_nav.py` |
| 99 | `details/t4_extract.py`, `details/t13_misc.py` |
| 100 | `form/t05_more.py`, `form/t11_group.py` |
| 101 | `config/t12_repo.py`, `config/t6_server.py`, `config/t4_authors.py`, `config/t13_upload.py` |
| 102 | `editors/defs.py offline` |
| 103 | `config/t12_repo.py` |
| 104 | `table/t18.py` |
| 105 | `details/t11_rel.py` |
| 106 | `table/t16.py` |
| 107 | `mainwindow/t10_addon_dock.py` |
| 108 | `project/t17_import.py` |
| 109 | `MODE=keep` `config/t15_setup.py` |
| 110 | `config/t14_cross.py` |
| 111 | `mainwindow/t11_lab_refresh.py` |
| 112 | `form/t04_tags.py` |
| 113 | `form/t01_identity.py` |
| 114 | `table/t5.py` |
| 115 | `mainwindow/t4_eln.py` |
| 116 | `mainwindow/t12_cancel_types.py` |
