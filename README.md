# FPGADocs

Build review and publication PDFs from versioned Markdown, Typst and engineering data. The offline builder runs without a synthesis tool or a board. This first development version targets the GBA-Zynq7020 manuals.

## Run locally

Install Python 3.11 or newer and a CJK font such as Noto Sans CJK SC or Microsoft YaHei. Install this directory in a virtual environment.

```sh
python -m pip install .
fpgadocs examples/manual.toml --out out
python -m unittest discover -s tests
```

The output contains A4 portrait PDFs, bookmarks and per-book JSON records. The record links input SHA-256 values to the output digest and page count. Use a clean output directory after changing fonts or system libraries. For identical toolchains the rendered Typst source and existing PDF digest determine cache reuse.

## Source contract

Paths are relative to the manifest folder. Supply one Markdown file per book. Each level-one heading starts a page and appears in the contents. Lower headings share one style. The supported subset includes paragraphs, emphasis, simple lists, links to HTTP(S), fenced code, block quotes and tables. Nested lists, arbitrary HTML and inline images are outside the current subset.

- `::include relative.md | Exact heading` selects one level-two section. Source images are omitted so the editor can insert reviewed figures.
- `::figure drawing.svg | Caption` embeds a reviewed vector figure.
- `::csv measurements.csv` inserts a measurement table.
- `{{release.version}}` reads a value from the JSON file configured with `facts`.

Use trusted, reviewed project inputs. The publication switch requires approved=true, an explicit empty pending list and matching revisions for all declared languages. This checks editorial declarations. It cannot verify rights, experimental scope or the truth of a technical conclusion.

## Routed reports

The first adapter targets Vivado 2025.2.1 7-series post-route reports. Stage timing_summary.rpt, per-mode summaries renamed by profile, and hold_util_after.rpt from the same hardware run in a dedicated directory.

```sh
python -m fpgadocs.vivado reports routed.json --release verification-summary.json
```

The adapter compares setup and hold margins to the release record. Review design identity, exceptional paths, clock scenarios and provenance before publication. Keep raw reports outside public sources until reviewed.

## 中文说明

本项目提供独立的 FPGA 手册构建工具。安装后使用上方命令生成示例。每册保留源文件摘要、PDF 摘要和页数。支持章节复用、双语清单、矢量图、测量表格和布局布线报告。审阅稿与正式版分开生成。发布前须由维护者复核证据、排版、图像使用权限和中英文一致性。
