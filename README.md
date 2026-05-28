# codeindex-exploration-20260528

This repo is a learning experiment by Steven Li based on [scheidydude/codeindex](https://github.com/scheidydude/codeindex).

It is not affiliated with the original project. It records one day's experiment with the codebase.

## What's different from upstream

3 files changed, approximately 150 lines added (LOC delta ~+150, no deletions).

- **Added `codeindex/analyzers/terraform_analyzer.py`** – A new analyzer that extracts resources, data sources, module calls, and outputs from `.tf` files using regex. It creates one node per Terraform resource/data/output and links module calls to their local source directories when the source path is relative.
- **Modified `codeindex/analyzers/python_analyzer.py`** – Added an import of `terraform_analyzer` and extended the `analyze()` function to also collect Terraform files, merge their nodes, links, and metadata into the output. The function now returns combined results for Python and Terraform files.
- **Added `benchmark/test_terraform_analyzer.py`** – Two test cases: one that builds a minimal Terraform project (one resource, one data source, one module, one output, plus a linked module directory) and checks node counts and link existence, and one empty-directory case that verifies the analyzer returns nothing.

## Status

This repo is not maintained. Issues filed here will not be addressed. If you want the maintained version of the project, use [the upstream repo](https://github.com/scheidydude/codeindex).

If something here is useful, port it upstream yourself or open an issue on the upstream repo with a link to this work.



## License

The original LICENSE file is preserved verbatim in this repository.

## Upstream attribution

Original project: scheidydude/codeindex
Upstream commit at fork time: e1b4146404b99681a4c77bc2484d70f4d09fc697
