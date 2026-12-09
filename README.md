# Vivekadrishti

| Folder | Responsibility |
|---|---|
| Scriptures | Scripture readers, chapter indexes, Advaita books and source data |
| Articles | Essays, original PDFs and article imagery |
| Other | Indology, philosophy and Sanskrit learning |
| Website | Homepage, search, error page and general assets |
| Code | CSS, JavaScript, templates, build scripts, tests and maintenance records |

Each category contains a `public/` directory with original relative URL paths. In a fresh checkout run `python3 Code/build_site.py` to assemble the disposable `site/` output and temporary compatibility mirrors required by the existing tests. Edit the five source folders, not generated outputs. The build refuses to overwrite existing paths. Use a fresh checkout for another build.

`Code/root-variants/` preserves nonidentical legacy root files and the root-only stylesheet for exact reconstruction. `Code/docs/` retains the original maintenance records. No scripture, PDF, original source data, unique asset, or Git history has been intentionally deleted.

**Deployment prerequisite:** GitHub Pages must be configured to use GitHub Actions, not branch-root publication, before merging. This repository no longer commits the root website. The existing workflow publishes the assembled and validated `site/` artifact. Do not merge until this setting and the PR checks have been verified.
