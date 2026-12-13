# 🗂️ Smart File Organizer

A Python command-line tool that cleans up a messy folder (like Downloads) by sorting files into category folders, using rules you can change in a simple JSON file.

It previews changes before touching anything, catches duplicate files by their content, keeps going when a single file fails, and writes a log and a report after every run.

---

## ✨ Features

- **Configurable rules**: categories and file extensions live in `rules.json`, so you can add or change them without editing code
- **Dry-run mode**: `--dry-run` shows exactly what would move, and moves nothing
- **Duplicate detection**: files with identical contents (checked with a SHA-256 hash) go to a `Duplicates/` folder. This includes copies of files sorted in earlier runs.
- **Safe renaming**: if a different file already has the same name, the new one is saved as `report (1).pdf` and nothing is overwritten
- **Error handling**: a locked or unreadable file is logged and skipped, and the rest of the run continues
- **Logging and reports**: a detailed log file, an on-screen summary, and a JSON report of every file's outcome
- **No dependencies**: uses only the Python standard library

---

## 🚀 Quick start

Requires **Python 3.8+**.

```bash
git clone https://github.com/KavyaShree2010/smart-file-organizer.git
cd smart-file-organizer

# 1. Preview first
python -m organizer ~/Downloads --dry-run

# 2. Apply it
python -m organizer ~/Downloads
```

### Options

| Option | What it does |
|---|---|
| `folder` | The folder to organise (required) |
| `-n`, `--dry-run` | Preview changes without moving anything |
| `-c`, `--config FILE` | Use a different rules file (default: `rules.json`) |
| `--report-dir DIR` | Where to save logs and reports (default: `./reports`) |
| `-v`, `--verbose` | Show every action in the terminal |

---

## 📸 Example

**Before**

```
Downloads/
├── holiday.jpg
├── holiday (copy).jpg      ← same photo, saved twice
├── Resume_Kavya.pdf
├── budget.xlsx
├── lecture.mp4
├── project.zip
└── mystery.xyz
```

**Run**

```
$ python -m organizer Downloads
WARNING: Duplicate: holiday (copy).jpg (same content as Images/holiday.jpg)

============================================
 Run summary
============================================
 Files found     : 7
 Moved           : 6
 Duplicates      : 1
 Skipped         : 0
 Errors          : 0
--------------------------------------------
   Images                  1
   Spreadsheets            1
   Videos                  1
   Others                  1
   Archives                1
   Documents               1
============================================

Report saved to reports/report_20261213_235241.json
Log saved to    reports/organizer_20261213.log
```

**After**

```
Downloads/
├── Archives/project.zip
├── Documents/Resume_Kavya.pdf
├── Duplicates/holiday (copy).jpg
├── Images/holiday.jpg
├── Others/mystery.xyz
├── Spreadsheets/budget.xlsx
└── Videos/lecture.mp4
```

---

## ⚙️ Customising the rules

Edit `rules.json`:

```json
{
  "categories": {
    "Images": [".jpg", ".png"],
    "College Notes": [".pdf", ".docx"]
  },
  "other_folder": "Others",
  "duplicates_folder": "Duplicates",
  "ignore": ["desktop.ini", ".ds_store"]
}
```

- Files with an extension not listed go to `other_folder`
- Files named in `ignore`, and hidden files, are left where they are
- The tool stops with a clear message if the file isn't valid JSON or an extension is listed under two categories

---

## 🧠 How it works

1. **Load rules**: `rules.json` is turned into a lookup table (`.jpg` → `Images`)
2. **Index existing files**: files already in category folders are recorded, so new copies of them are caught
3. **Sort each file** (oldest first, so the original is kept and later copies count as duplicates):
   - compare its size with known files, and hash only those with the same size (this is fast)
   - if the contents match, move it to `Duplicates/`; otherwise move it to its category folder with a name that's free
   - if something goes wrong, log it and move on to the next file
4. **Report**: print a summary, save a JSON report, and write everything to the log file

---

## 📁 Project structure

```
smart-file-organizer/
├── organizer/
│   ├── cli.py        # command-line options and logging setup
│   ├── config.py     # loads and validates rules.json
│   ├── core.py       # sorting, duplicate detection, error handling
│   └── report.py     # summary and JSON report
├── tests/
│   └── test_organizer.py
├── rules.json        # default sorting rules
└── README.md
```

---

## 🧪 Tests

```bash
pip install pytest
python -m pytest
```

The tests cover sorting, dry-run, both kinds of duplicates, renaming on name clashes, errors that don't stop a run, and invalid config files.

---

## 🛠️ Tech

Python 3 · argparse · pathlib · shutil · hashlib · logging · pytest
