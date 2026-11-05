# Todoosy Format Specification

**Version:** 0.2
**Status:** Draft

## Overview

Todoosy is a personal Markdown-based todo system. This specification defines a format that remains valid CommonMark Markdown while embedding structured task metadata through text conventions.

The format is designed to be:
- Human-readable and editable in any text editor
- Valid CommonMark that renders meaningfully
- Machine-parseable for tooling (parser, formatter, linter, query engine)

---

## Normative Specification

### 1. Items

An **item** is defined as:

1. Any ATX heading line (`#`, `##`, `###`, etc.) — called a **heading-item**
2. Any list item line (`- `, `* `, or `N. ` where N is a number) — called a **list-item**

Items MAY have:
- Children (nested items per hierarchy rules)
- Comments (descriptive text)
- Metadata tokens (structured data in parentheses)

### 2. Hierarchy Rules

#### 2.1 Heading-Items

A heading-item's **region** is defined as all content from the heading line up to (but not including):
- The next heading line of any level, OR
- End of file (EOF)

Within a heading region:
- All list-items are descendants of the heading-item
- List-item parent/child relationships follow list indentation rules (Section 2.2)
- A heading-item is NEVER a child of a list-item

A new heading MUST terminate any currently active list subtree. Parsers MUST close all open list contexts when encountering a heading.

#### 2.2 List-Items

List indentation defines parent/child relationships:

- A list-item indented further than the previous list-item is a **child** of that item
- A list-item at the same indentation level as a previous list-item is a **sibling**
- A list-item at reduced indentation (dedenting) **closes** the current subtree and becomes a sibling of an ancestor

Indentation MUST be measured in spaces. Parsers SHOULD treat 2-4 spaces as one indentation level for flexibility, but formatters MUST output exactly 2 spaces per level.

List-items within a heading region are children of that heading-item, either directly (top-level list-items) or indirectly (nested list-items).

### 3. Comments (Commentary)

Comments are plain text lines that provide additional context for an item.

#### 3.1 General Rules

- Comments are lines immediately following an item
- Comments stop at:
  1. The first blank line, OR
  2. The next item (heading or list-item)

#### 3.2 Heading-Item Comments

Comments under heading-items:
- MUST be unindented (standard paragraphs)
- Appear within the heading's region
- End at the first blank line or next item

#### 3.3 List-Item Comments

Comments under list-items:
- MUST be indented to align with the list item's text content
- This indentation is REQUIRED for valid CommonMark rendering
- The formatter MUST enforce correct indentation
- The linter MUST warn if comment indentation is violated

### 4. Metadata Tokens

#### 4.1 Token Recognition

Metadata tokens are ONLY recognized inside parentheses `( … )`.

Rules:
- Tokens are **case-insensitive**
- Tokens within parentheses are **whitespace and/or comma separated**
- Multiple parentheses groups in a single item are combined into a **token bag**
- A parentheses group is metadata only when **every** word in it is part of a recognized token
- Parentheses containing NO recognized tokens are treated as normal text
- Parentheses containing recognized tokens **and** any other word are also normal text: none of their tokens apply. `(bought 2026-09-17, not yet installed)` is a note, not a due date. To add metadata next to a note, put the tokens in their own parentheses: `(bought 2026-09-17) (due 2026-11-14)`
- Parsers MUST NOT modify or strip non-metadata parentheses

#### 4.2 Recognized Token Forms

##### Due Date

Format: `due <date>` or `<date>` (standalone)

Due dates can be specified with or without the `due` keyword. Standalone dates (without `due`) are recognized when they appear as a token in parentheses.

###### Soft Dates

A soft date indicates a flexible or approximate target rather than a hard deadline. The tilde (`~`) carries the soft semantics in two related shapes:

- **Soft target (point):** `~<date>` or `due ~<date>` — a single flexible date.
- **Soft window (span):** `<date1>~<date2>` or `due <date1>~<date2>` — a span during which the task should be on the user's radar. The end is not a hard deadline.

Format examples:
- `~Jan 20` — soft date around January 20
- `~2026-01-20` — soft date around January 20, 2026
- `due ~Feb 15` — soft date around February 15
- `2026-04-24~2026-05-08` — soft window from April 24 to May 8, 2026
- `Apr 24 2026~May 8 2026` — same window in text form
- `due today~2w` — span from today through two weeks (relative input; persisted as concrete dates)

Parsers MUST:
- Store a `due_soft` boolean flag set to `true` whenever `~` is used in either shape
- Store a `due_start` field carrying the start ISO date when the source was a span; otherwise `null`
- Store the end of a span (or the single date for a point) in the existing `due` field
- Normalize all dates to ISO 8601 internally (the persisted form on disk is always concrete dates)
- Reject double-tilde (`~start~end`) and open-ended forms (`start~`) — these are not part of this format

Span queries:
- `queryUpcoming` MUST sort by `due_start ?? due` so a span surfaces from when it starts mattering, not when it ends.

###### Today / Tomorrow Keywords

The keywords `today` and `tomorrow` (case-insensitive) are accepted anywhere a date is accepted (after `due`, after `~`, in either side of a span, or standalone).

Resolution happens at parse time using the user's configured `# Timezone` (Section 7.2), or UTC if no timezone is set. The keyword never appears in formatted output — the resolved concrete date is what the formatter emits and what is persisted on disk.

Examples (assuming today is 2026-04-27 in the user's timezone):
- `(due today)` → stored as `due 2026-04-27`
- `(~tomorrow)` → stored as `due ~2026-04-28`
- `(today~2w)` → stored as `due 2026-04-27~2026-05-11`

###### Relative Date Offsets

Date inputs may be expressed as relative offsets from "now". Like the keywords, these resolve at parse time to concrete ISO dates.

Grammar (case-insensitive):

```
RelativeDate := ["in"] Count Unit ["from now" | "from today"]
              | ["in"] FusedOffset                    (e.g. 2w, 2years)

Count        := Digits | NumberWord
NumberWord   := one … twelve … twenty-one … thirty-one
                (1–31; both "twenty-one" and "twenty one" accepted)

Unit         := DayUnit | WeekUnit | MonthUnit | YearUnit
DayUnit      := "day" | "days"          (bare "d" rejected — it's an estimate)
WeekUnit     := "w" | "wk" | "wks" | "week" | "weeks"
MonthUnit    := "month" | "months"      (no "m" or "mo" — "m" is the minutes-estimate)
YearUnit     := "y" | "yr" | "yrs" | "year" | "years"

FusedOffset  := \d+(w|wk|wks|week|weeks|y|yr|yrs|year|years)
                (fused day-form rejected; bare 2d/2h/2m remain estimates)
```

Examples (assuming today is 2026-04-27):
- `(due 2w)` → `due 2026-05-11`
- `(due in 2 weeks)` → `due 2026-05-11`
- `(due 2 weeks from now)` → `due 2026-05-11`
- `(due in two weeks)` → `due 2026-05-11`
- `(due in twenty-one days)` → `due 2026-05-18`
- `(due in 1 month)` → `due 2026-05-27`
- `(due in 1 year)` → `due 2027-04-27`

Month and year arithmetic is **calendar-aware** — `Jan 31 + 1 month = Feb 28/29` (clipped), not `+30 days`.

The day-form unit collision: bare `2d`, `2h`, `2m` are time **estimates** (Section "Estimate"), not relative dates. To express "two days from now" use the long form `2 days` or `in 2 days` or `2 days from now`. The unambiguous short forms `2w`, `2y` are accepted as relative offsets.

Accepted date formats:
| Format | Example | Notes |
|--------|---------|-------|
| `YYYY-MM-DD` | `due 2026-01-10` or `2026-01-10` | ISO 8601 (preferred) |
| `MM/DD/YYYY` | `due 01/10/2026` or `01/10/2026` | US format, 4-digit year |
| `MM/DD/YY` | `due 01/10/26` or `01/10/26` | US format, 2-digit year |
| `Month D` | `due January 7` or `January 7` | Full month name, no year |
| `Mon D` | `due Jan 7` or `Jan 7` | 3-letter month abbreviation, no year |
| `D Month` | `due 7 January` or `7 January` | Day-first with full month name |
| `D Mon` | `due 7 Jan` or `7 Jan` | Day-first with 3-letter abbreviation |
| `Month D YYYY` | `due January 7 2028` | Full month name with year |
| `Mon D YYYY` | `due Jan 7 2028` | 3-letter month abbreviation with year |
| `D Month YYYY` | `due 7 January 2028` | Day-first with full month and year |
| `D Mon YYYY` | `due 7 Jan 2028` | Day-first with abbreviation and year |

Month names and abbreviations are case-insensitive.

Two-digit year interpretation:
- Years 00-99 map to 2000-2099

Year inference for text dates without year:
- If the date (in the current year) is more than 3 months in the past, the next year is assumed
- Example: If today is October 7, 2026, "due Aug 1" (about 2 months ago) is interpreted as August 1, 2026, but "due Jun 1" (more than 3 months ago) is interpreted as June 1, 2027

Parsers MUST normalize all date formats to ISO 8601 (`YYYY-MM-DD`) internally

###### Due Times

A due date may carry a time of day, written as a single ISO 8601 date-time token anywhere an ISO date is accepted (after `due`, after `~`, either side of a span, or standalone):

```
YYYY-MM-DDTHH:MM[:SS][offset]
offset := Z | ±HH:MM | ±HHMM | ±HH
```

| Input | `due` | `due_time` | Formatted |
|-------|-------|------------|-----------|
| `due 2026-03-15` | `2026-03-15` | `null` | `due 2026-03-15` |
| `due 2026-03-15T14:00` | `2026-03-15` | `14:00` | `due 2026-03-15T14:00` |
| `due 2026-03-15T09:30:15` | `2026-03-15` | `09:30:15` | `due 2026-03-15T09:30:15` |
| `due 2026-03-15T14:00z` | `2026-03-15` | `14:00Z` | `due 2026-03-15T14:00Z` |
| `due 2026-03-15T08:00+0530` | `2026-03-15` | `08:00+05:30` | `due 2026-03-15T08:00+05:30` |
| `due 2026-03-17T09:00~2026-03-17T17:00` | `2026-03-17` | `17:00` (`due_start_time` `09:00`) | unchanged |

Rules:
- A date with no time has **no time**. Parsers MUST store `due_time: null` and MUST NOT default it to midnight: "due on the 15th" and "due at 00:00 on the 15th" are different things. An explicit `T00:00` is kept as the time `00:00`.
- The offset is optional. Without one, the time is wall-clock time with no zone attached. With one, it is normalised to `Z` or `±HH:MM`.
- `due` always holds the `YYYY-MM-DD` day as written; the time and offset never shift it to another day.
- `due_start_time` holds the time of a span's start, under the same rules.
- A token with an out-of-range time (hour 24 or more, minute or second 60 or more, offset hour 15 or more) is not a date: it is not recognised, and the linter reports `INVALID_DATE_FORMAT`.
- `queryUpcoming` sorts a day's untimed items before its timed ones, and timed ones by the time as written.
- Keywords, text dates and relative offsets do not take a time.

##### Priority

Format: `pN` where N is a non-negative integer

Examples: `p0`, `p1`, `p10`, `p99`

- Lower numbers indicate higher priority
- `p0` is the highest priority
- Parsers MUST normalize to integer internally

##### Estimate

Format: `N<unit>` where:
- N is a positive integer
- Unit is one of: `m` (minutes), `h` (hours), `d` (days)

Examples: `30m`, `2h`, `1d`

Normalization:
- Parsers MUST normalize to minutes internally
- Conversion: 1h = 60m, 1d = 480m (8 working hours)

##### Progress

Format: Progress state name (case-insensitive)

Built-in progress states:
- `done` - Task is complete
- `deleted` - Task has been deleted/cancelled
- `in progress` - Task is currently being worked on
- `blocked` - Task is blocked by something

Examples: `done`, `deleted`, `in progress`, `blocked`

Progress tokens can appear anywhere within a parentheses group alongside other tokens:
- `(due Jan 6, in progress, 3h)` - Task due Jan 6, in progress, estimate 3 hours
- `(done, p1)` - Completed task with priority 1
- `(blocked)` - Blocked task

Parsers MUST normalize progress state names to lowercase internally.

Additional progress states MAY be defined in the scheme file (Section 7.4).

#### 4.3 Token Bag Combination

When multiple parentheses groups exist, all recognized tokens are merged:

```markdown
- Task (p1, in progress) with details (due 2026-01-15, 2h)
```

Results in token bag: `{priority: 1, progress: "in progress", due: "2026-01-15", estimate: 120}`

If duplicate token types appear, the **last occurrence wins**.

#### 4.4 Canonical Examples

```markdown
- Fix bug (due 2026-01-10 p0 2h)
# Project Alpha (p2)
- Call vendor (due 01/31/26)
- Review docs (p1, 30m) and notes (due 2026-02-01)
```

### 5. Reserved Misc Section

#### 5.1 Definition

By default, a heading with the exact text `# Misc` (case-sensitive) in a file named `todoosy.md` is the **reserved misc section**.

- Items under the misc heading are called **misc items**
- The misc section is intended for uncategorized or quick-capture items
- The misc section SHOULD contain a flat list (no deep nesting)
- The location and heading name can be configured in the scheme file (Section 7.5)

#### 5.2 Position Requirements

These requirements only apply to the file designated as the misc file:

- The misc heading MUST be the final heading in the document
- No other headings MAY appear after the misc heading
- The formatter MUST move the misc heading to EOF if it appears elsewhere
- The linter MUST warn if any heading appears after the misc heading

For files that are not the designated misc file, these requirements do not apply and no misc section is expected.

### 6. Views

Views are logical presentations of items filtered and sorted by criteria.

#### 6.1 Upcoming View

The **Upcoming** view includes all items with a due date.

Sort order (stable sort):
1. Due date ascending (earliest first)
2. Priority ascending within same date (p0 before p1; uses scheme file labels if defined)
3. Document order as tie-breaker (items appearing earlier in source come first)

Items without a due date are EXCLUDED from the Upcoming view.

### 7. Settings File

#### 7.1 File Definition

The settings file MUST be named exactly `todoosy.settings.md` and located in the same directory as the todoosy document (or a configured location).

The settings file is valid Markdown and defines:
- Timezone for date interpretation
- Priority labels and ordering
- Calendar format for date output
- Formatting style
- Custom extended settings

#### 7.2 Timezone Section

A heading `# Timezone` followed by a single line containing an IANA timezone identifier.

```markdown
# Timezone

America/Denver
```

- The timezone string MUST be a valid IANA Time Zone Database identifier
- If omitted, parsers SHOULD default to UTC

#### 7.3 Priorities Section

A heading `# Priorities` followed by priority definitions, one per line.

Format: `p<N> - <label>`

```markdown
# Priorities

p0 - Critical
p1 - High
p2 - Medium
p3 - Low
```

Rules:
- Each line explicitly defines a priority number and its label
- Priority order is determined by position (first line is highest priority)
- `N` MUST be a non-negative integer
- Label is freeform text after the ` - ` separator
- Priority numbers used in documents (`p0`, `p1`, etc.) map to these labels

#### 7.4 Progress Section

A heading `# Progress` followed by additional progress state definitions, one per line.

```markdown
# Progress

waiting
deferred
cancelled
```

Rules:
- Each line defines an additional progress state name
- Progress states are case-insensitive when matching tokens
- Custom progress states extend (do not replace) the built-in states: `done`, `deleted`, `in progress`, `blocked`
- If omitted, only the built-in progress states are recognized

#### 7.5 Calendar Format Section

A heading `# Calendar Format` followed by a single line specifying the preferred date output format for numerical dates.

```markdown
# Calendar Format

yyyy-mm-dd
```

Valid format values:
| Value | Output Example | Description |
|-------|----------------|-------------|
| `yyyy-mm-dd` | `2026-01-10` | ISO 8601 format (default) |
| `yyyy/mm/dd` | `2026/01/10` | Year-first with slashes |
| `mm/dd/yyyy` | `01/10/2026` | US format |
| `dd/mm/yyyy` | `10/01/2026` | European format |

Rules:
- Format values are case-insensitive
- If omitted, defaults to `yyyy-mm-dd`
- The linter MUST warn if an invalid format value is specified
- This setting affects how formatters output numerical dates
- Text date formats (e.g., `Jan 10`, `January 10`, `10 Jan`, `10 January`) are always accepted as input regardless of this setting
- Parsers MUST accept all input formats; this setting only affects output

#### 7.6 Formatting Style Section

A heading `# Formatting Style` followed by a single line specifying the whitespace style for formatted output.

```markdown
# Formatting Style

balanced
```

Valid style values:
| Value | Description |
|-------|-------------|
| `roomy` | Blank lines before and after all headings (default) |
| `balanced` | Blank lines before and after top-level (level 1) headings only |
| `tight` | No blank lines around headings |

Rules:
- The style affects how the formatter outputs whitespace around headings
- Style names are case-insensitive
- If omitted, defaults to `roomy`
- The linter MUST warn if an invalid style value is specified

#### 7.7 Misc Section

A heading `# Misc` followed by a single line specifying the location of the misc section.

Format: `filename/headingname`

```markdown
# Misc

todoosy.md/Misc
```

Rules:
- The format is `filename/headingname` where:
  - `filename` is the name of the file containing the misc section
  - `headingname` is the text of the heading that serves as the misc section
- Default value if omitted: `todoosy.md/Misc`
- This setting enables multi-file organization while maintaining a single designated misc section
- The linter and formatter only enforce misc section rules (position at EOF, etc.) when operating on the specified file
- For files that do not match the configured misc filename, no misc section requirements apply

#### 7.8 Extended Settings

Any heading that is not a known setting (Timezone, Priorities, Misc, Calendar Format, Formatting Style) is captured as an extended setting. Extended settings allow applications to store custom configuration in the settings file.

Value types are automatically inferred:

1. **Single Value** - First non-empty line after heading
   ```markdown
   # UI Color

   blue
   ```

2. **List Value** - Bulleted list items (- or *)
   ```markdown
   # Tags

   - work
   - personal
   - urgent
   ```

3. **Key-Value Map** - Lines with `key - value` format
   ```markdown
   # Theme Colors

   background - #ffffff
   foreground - #000000
   accent - #0066cc
   ```

Rules:
- Extended setting names preserve their original capitalization
- The parser automatically infers value types based on content structure
- Empty settings (no value content) are ignored
- Extended settings do not affect core Todoosy functionality

---

## Examples

### Example 1: Headings and Lists Mixed

```markdown
# Work Tasks

- Review PR #123
- Update documentation
  - API reference
  - Getting started guide

# Personal

- Buy groceries
- Call mom
```

**Interpretation:**
- `# Work Tasks` is a heading-item with 2 direct children and 2 grandchildren
- `# Personal` is a heading-item with 2 direct children
- The `# Personal` heading terminates the `# Work Tasks` region

### Example 2: Heading Terminating a List Subtree

```markdown
# Project A

- Task 1
  - Subtask 1.1
  - Subtask 1.2
    - Deep task

# Project B

- Task 2
```

**Interpretation:**
- When `# Project B` is encountered, the entire nested list under `# Project A` is closed
- `- Task 2` is a child of `# Project B`, not a sibling of the deep task

### Example 3: Comments Under List Items (Indented)

```markdown
- Fix login bug (p0)
  The bug occurs when users have special characters in passwords.
  Affects approximately 5% of users.
- Update tests
  Need to add edge cases for the login fix.
```

**Interpretation:**
- Lines 2-3 are comments for "Fix login bug"
- Line 5 is a comment for "Update tests"
- All comment lines are indented to align with list text

### Example 4: Comments Under Headings (Unindented)

```markdown
# Q1 Goals (p1)

These are the primary objectives for Q1 2026.
Focus on customer retention and new feature development.

- Reduce churn by 10%
- Launch feature X
```

**Interpretation:**
- Lines 3-4 are comments for `# Q1 Goals`
- Comments are unindented paragraphs
- The blank line after comments separates them from the list

### Example 5: Multiple Parentheses Groups

```markdown
- Prepare presentation (p2) for Monday meeting (due 2026-01-13, 4h)
```

**Interpretation:**
- Token bag: `{priority: 2, due: "2026-01-13", estimate: 240}`
- "for Monday meeting" is not in parentheses with tokens, treated as normal text
- All recognized tokens from both groups are combined

### Example 6: Parentheses That Are NOT Metadata

```markdown
- Call John (CEO) about the project
- Fix bug in parser (see issue #45)
- Review the Smith (and Jones) proposal (p1)
```

**Interpretation:**
- Line 1: `(CEO)` contains no recognized tokens → normal text
- Line 2: `(see issue #45)` contains no recognized tokens → normal text
- Line 3: `(and Jones)` is normal text; `(p1)` is metadata → token bag: `{priority: 1}`

### Example 6b: Notes That Contain Tokens

```markdown
- Install camera (bought 2026-09-17, not yet installed)
- Fix gate (done with the hinges, frame still loose) (p2)
- Review reminders (maybe due 2026-09-12)
```

**Interpretation:**
- Line 1: the group has words that are not tokens, so it is normal text; the item has no due date
- Line 2: `(done with the hinges, frame still loose)` is normal text, so the item is not done; `(p2)` is metadata → `{priority: 2}`
- Line 3: normal text, so no due date; linters SHOULD warn (`TOKENS_IN_TEXT`) because `due 2026-09-12` was probably meant as metadata

### Example 7: Misc Section at EOF

```markdown
# Active Projects

- Project Alpha (p1)
- Project Beta (p2)

# Misc

- Random thought to process later
- Quick idea from meeting
- Someday/maybe item
```

**Interpretation:**
- `# Misc` is the reserved misc section
- Items under it are misc items (flat list)
- Linter passes because `# Misc` is the final heading

### Example 8: Due Dates in Multiple Formats

```markdown
- Tax filing (due 2026-04-15, p0)
- Dentist appointment (due 03/20/2026)
- Renew license (due 06/15/26)
- Submit report (due 01/10/26, p1, 2h)
- Pick up dry cleaning (Jan 13)
- Call mom (15 February)
- Buy groceries (2026-01-15)
- Team meeting (Feb 5, p1)
```

**Interpretation:**
| Item | Normalized Due Date | Priority | Estimate |
|------|---------------------|----------|----------|
| Tax filing | 2026-04-15 | 0 | - |
| Dentist appointment | 2026-03-20 | - | - |
| Renew license | 2026-06-15 | - | - |
| Submit report | 2026-01-10 | 1 | 120 min |
| Pick up dry cleaning | 2026-01-13 | - | - |
| Call mom | 2026-02-15 | - | - |
| Buy groceries | 2026-01-15 | - | - |
| Team meeting | 2026-02-05 | 1 | - |

All dates normalized to ISO 8601 internally. Dates can be specified with or without the `due` keyword. Day-first formats (`15 February`) are also supported.

### Example 9: Complete Document with Scheme

**todoosy.settings.md:**
```markdown
# Timezone

America/New_York

# Priorities

p0 - Urgent
p1 - High
p2 - Normal
p3 - Backlog
```

**todoosy.md:**
```markdown
# Work

Sprint tasks for this week.

- Deploy hotfix (due 2026-01-07, p0, 1h)
  Critical security patch.
- Code review (p2, 2h)
  Review Sarah's PR.

## Backend

- Optimize database queries (p2, 4h)
- Add caching layer (p3, 1d)

# Personal

- Gym (due 01/08/26)
- Read book (p3)

# Misc

- Look into new todo apps
- Random idea from shower
```

### Example 10: Multi-File Organization with Custom Misc Location

**todoosy.settings.md:**
```markdown
# Timezone

America/New_York

# Misc

inbox.md/Inbox
```

**work.md:**
```markdown
# Work Projects

- Project Alpha (p1)
- Project Beta (p2)
```

**inbox.md:**
```markdown
# Quick Notes

Some context about incoming items.

- Review meeting notes

# Inbox

- Random thought to process
- Quick idea from shower
- New item to categorize
```

**Interpretation:**
- The misc section is in `inbox.md` under the heading `# Inbox`
- `work.md` has no misc section requirement (linter won't warn)
- `inbox.md` requires `# Inbox` to be the final heading (linter will warn if not)

---

## Ambiguities and Non-Goals

The following are explicitly **out of scope** for version 0.1:

### Recurrence

Recurring tasks (e.g., "every Monday", "daily") are not supported. Each task instance must be created manually.

**Rationale:** Recurrence rules add significant complexity to parsing and require decisions about instance generation timing.

### Workflow States Beyond Progress

The built-in progress states (`done`, `deleted`, `in progress`, `blocked`) cover basic task tracking. Advanced workflow states (e.g., "waiting for review", "in QA") are not specified beyond the extensibility provided by the scheme file's Progress section.

**Rationale:** Workflow semantics vary widely between users. Basic progress tracking is supported via progress tokens.

### Multi-File Vaults

The specification supports organizing todos across multiple `.md` files with a configurable misc section location (Section 7.5). However, the following are not specified:
- Linking between files
- Vault-wide queries
- File organization conventions
- File discovery mechanisms

**Rationale:** Full multi-file support requires decisions about relative paths and cross-file references. The current support allows organizing content across files while maintaining a single designated misc section.

### Conflict-Free Merges

When todoosy files are synced via cloud storage (e.g., Google Drive), conflicts are resolved by last-write-wins at the file level. There is no line-level or item-level merge strategy.

**Rationale:** Robust merging requires either CRDT-based approaches or operational transforms, which are beyond the scope of a file format spec.

### Tags and Labels

Arbitrary tagging (e.g., `#context`, `@person`) is not specified. Priority levels serve as the primary categorization mechanism.

**Rationale:** Tag syntax could conflict with Markdown headings. This may be addressed in a future version.

### Time-of-Day

Due dates do not include time components. All due dates are day-level granularity interpreted in the scheme file's timezone.

**Rationale:** Time-of-day adds complexity and is often unnecessary for personal task management.

---

## Conformance

A conforming **parser** MUST:
- Correctly identify all items (headings and list-items)
- Build the hierarchy according to Section 2
- Extract comments according to Section 3
- Parse and normalize all metadata tokens according to Section 4
- Recognize the `# Misc` section according to Section 5

A conforming **formatter** MUST:
- Output valid CommonMark
- Indent list-item comments correctly
- Use 2 spaces per indentation level
- Position `# Misc` at EOF

A conforming **linter** MUST:
- Warn on incorrectly indented list-item comments
- Warn on content appearing after `# Misc`
- Warn on unrecognized date formats in `due` tokens

A conforming **query engine** MUST:
- Implement the Upcoming view per Section 6.1
- Respect scheme file priority ordering when present
