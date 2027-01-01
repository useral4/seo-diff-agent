# SEO Diff Agent

Review a static site release with a Codex skill and a standalone Python 3.10+ checker.
No dependencies. The checker works offline. Codex is optional and uses its own model service.

## Quick start

Run from the repository root:

    python seo_diff.py examples/before examples/after
    python seo_diff.py examples/before examples/before --json
    python -m unittest -v

The first command intentionally exits 1. The sample loses its title, gains a robots
noindex directive and changes its canonical URL. The second prints an empty list.

Replace the two paths with UTF-8 HTML export directories, baseline first.
Keep private builds outside this repository. For a Codex review open this repository
in Codex and ask: "$seo-diff Compare examples/before and examples/after".
Use only data you are allowed to share with the model.

## Release checks

Exit 1 flags a removed HTML path, a newly observed noindex (including none),
or a lost title. Missing H1, description and canonical or a changed canonical
require review. New pages are checked for all fields. Existing unchanged defects
are skipped. Exit 0 allows review items. Exit 2 indicates invalid input.

The checker compares relative filenames, not deployed URLs. It does not evaluate
JavaScript, HTTP headers, redirects, robots.txt or actual search indexing.
Confirm intended route changes and bot-specific directives before blocking a release.

## По-русски

Откройте папку проекта в Codex и напишите «$seo-diff Сравни examples/before и examples/after».
Для своего сайта укажите пути к двум папкам с HTML до и после изменений.
Для локальной проверки без ИИ выполните первую команду выше с этими путями.
Код 1 означает, что есть изменения для проверки перед публикацией.

## Contributing

Include a minimal synthetic HTML pair and a regression test with fixes.
Do not attach private exports. Licensed under MIT.
