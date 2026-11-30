# How to use this repository

A plain-language guide for working on this project together.

## One-time setup (each of you does this once)

### 1. Give your colleague access (repository owner only)
On [github.com/JDbourdon24/elnino-forecast](https://github.com/JDbourdon24/elnino-forecast), go to **Settings → Collaborators → Add people** and enter their GitHub username. They'll get an email and need to accept the invite.

### 2. Install the tools
- **Git:** [git-scm.com](https://git-scm.com). On Mac, it's usually already there.
- **Python with Jupyter:** if you already ran the course notebooks, you have this.
- **Easiest option:** also install **GitHub Desktop** ([desktop.github.com](https://desktop.github.com)). It replaces typing Git commands with buttons.

### 3. Download the project to your computer (this is called "cloning")
- **GitHub Desktop:** File → Clone repository → pick `elnino-forecast` → choose a folder → Clone.
- **Terminal:**
  ```bash
  git clone https://github.com/JDbourdon24/elnino-forecast.git
  cd elnino-forecast
  pip install -r requirements.txt
  ```

The data files are included in `data/`, so there's nothing else to download.

### 4. Check that it works
Open `notebooks/01_data_and_target.ipynb` in Jupyter or VS Code and click **Run All**. If the plots appear, you're ready.

---

## Every time you work (the routine)

Think of GitHub as a shared folder that only syncs when you tell it to.

| When | What to do | GitHub Desktop | Terminal |
|---|---|---|---|
| **1. Before you start** | Get your colleague's latest changes | **Fetch origin**, then **Pull** | `git pull` |
| **2. Work** | Edit notebooks, run code | Nothing to do | Nothing to do |
| **3. Save a checkpoint** | Record what you changed, with a short message | Tick the files, write a message ("Add Ridge model"), click **Commit to main** | `git add .` then `git commit -m "Add Ridge model"` |
| **4. Share it** | Send your checkpoints to GitHub | **Push origin** | `git push` |

**Pull before you start, push when you finish.** That's 90% of it.

---

## Three rules so you don't break each other's work

### 1. Each person works in their own notebook
Git is bad at merging two versions of the same notebook. So split the work like this:
- Person A: `02_regression_models.ipynb`
- Person B: `03_classification.ipynb`

Never edit the same notebook at the same time. If you need to, tell each other first.

### 2. Shared code lives in `src/utils.py`. Tell your colleague before changing it
Both of you use it, so a change there affects everyone's notebooks.

### 3. Commit small and often
Use clear messages like "Add k-NN analogue model" (not "stuff").

---

## If something goes wrong

- **"Push rejected" or "updates were rejected":** your colleague pushed first. **Pull**, then **Push** again.
- **"Merge conflict" on a notebook:** you both edited the same file. The simplest fix is to keep one version and copy your cells into it by hand. Rule 1 prevents this.
- **Unsure about anything:** don't force anything. Ask for help and include the exact error message.

---

## Where things are

| Folder / file | What's in it |
|---|---|
| `final.ipynb` | **The notebook we hand in**: everything in one place |
| `README.md` | Project summary, current scores, known data issues |
| `docs/ElNino_project_work_plan.docx` | Step-by-step plan, task tracker, decisions to take |
| `data/` | The three data files from Zenodo (don't edit them) |
| `notebooks/` | One notebook per stage of the project |
| `src/utils.py` | Shared functions: loading, ONI, features, splits, scoring |
