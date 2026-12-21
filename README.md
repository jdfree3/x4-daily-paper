# The Godfrey Gazette (x4-daily-paper)

Daily newspaper editions for an Xteink X4 Pro. A scheduled Claude task writes `editions/latest/` each morning following `TASK.md` and `config.json`. A reader app on the device fetches `editions/latest/index.json`.

## Pictures

After each edition is pushed, `.github/workflows/pictures.yml` adds a Pixabay photo to every story and section. It needs one repository secret, `PIXABAY_KEY` (Settings, Secrets and variables, Actions, New repository secret). Never commit the key. To redo a day by hand, run the "Add pictures" workflow and type the date.
