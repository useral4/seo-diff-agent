# SEO Diff Agent

[Русская документация](README.ru.md) · [Interactive example](https://useral4.github.io/seo-diff-agent/report.html) · [Test runs](https://github.com/useral4/seo-diff-agent/actions)

Catch SEO regressions before deploying static HTML. The Python CLI has no runtime dependencies. Compare exports offline, inspect a single build, or sample a public HTTPS site. Optional Codex review is separate from the checker.

![Sample report with two errors and a canonical change](https://raw.githubusercontent.com/useral4/seo-diff-agent/main/docs/preview.png)

## Install

Python 3.10+ and Git, preferably in a virtual environment:

    python -m pip install git+https://github.com/useral4/seo-diff-agent.git@v1.0.0

Alternatively install the wheel from [Releases](https://github.com/useral4/seo-diff-agent/releases). For a source checkout run these commands from the repository root:

    python seo_diff.py examples/before examples/after --html review.html
    python seo_diff.py examples/before examples/before --json
    python -m unittest -v

The first command intentionally exits 1. Open review.html to see a new noindex, a missing title and a changed canonical. Choose a new filename each time. The second prints an empty list.

## Choose a mode

    seo-diff before after --json
    seo-diff --audit after --html audit.html
    seo-diff --live https://example.org/ --limit 5 --html sample.html

* Diff matches UTF-8 HTML exports by relative filename. Removed paths, newly observed noindex (robots, googlebot or yandex) and lost titles are errors. Lost H1, description or canonical and changed canonical are review signals. A new page is checked for all fields. Existing unchanged defects are skipped.
* Audit checks missing fields, duplicate titles and descriptions, basic JSON-LD syntax and top-level type/graph presence, robots.txt and sitemap.xml at the root and unresolved internal anchors. A missing file may have a server route. This is not a rich result validator.
* Live is for authorized, public HTTPS sites only. GET requests stay on the same host, skip query strings and use a 3 MB body cap. Budget is 1–50 requests plus robots and one sitemap allowance. Redirect hops consume the budget. The tool consults robots.txt and waits at least one second between requests. A redirect to a different host stops that branch. Only sampled paths are checked. Do not use with untrusted URLs or on sites that change state on GET.
* No JavaScript rendering, HTTP X-Robots-Tag analysis, canonical resolution or search index checks. A directive for one bot may be deliberate. Verify against the deployed URL.

Exit 0 allows review items, 1 indicates errors, 2 invalid inputs, 3 incomplete checks without errors. Reports contain paths. Keep private reports out of public repositories.

## GitHub Actions

After producing two builds in your workflow, add these steps before deployment. An error stops the job. The repository's own workflow runs tests on Windows and Linux.

~~~yaml
- uses: actions/setup-python@v5
  with:
    python-version: '3.13'
- run: python -m pip install git+https://github.com/useral4/seo-diff-agent.git@v1.0.0
- run: seo-diff baseline/ candidate/ --json
~~~

## AI review

Open a checkout in Codex and ask “$seo-diff Compare examples/before and examples/after. Prioritize fixes and give verification steps.” The included skill guides analysis. It requires your own Codex access. Only use data you may share with the service. No AI request occurs during a CLI run.

## Field notes and contributions

[Sample run and limitations](field-notes.md) · [Changes](CHANGELOG.md)

Please open an issue with the command, expected result and minimal synthetic HTML. Omit private paths, exports and credentials. Include a regression test with fixes. MIT licensed.
