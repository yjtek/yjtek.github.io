# yjtek.github.io

Personal blog built with [Quarto](https://quarto.org/) and published automatically via GitHub Actions.

## Writing a New Post (`.ipynb`)

1. Create a folder under `posts/YYYY-MM-DD-your-slug/index.ipynb`.
2. Add a **Raw** cell at the top of the notebook with YAML frontmatter:
   ```yaml
   ---
   title: "Your Post Title"
   description: "Short one-line summary"
   date: "2026-12-13"
   categories: [python, data-science]
   ---
   ```
3. Run your notebook cells locally so outputs/plots are saved inside the `.ipynb` (CI runs with `execute: enabled: false`).
4. Commit and push to `master` — GitHub Actions renders and deploys to `https://yjtek.github.io/`.
