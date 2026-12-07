# hyper³labs Research & Learning

A template for a static research and learning library covering geometry, representation learning, vision-language models, and retrieval. Quarto provides the reading layouts, global search, math, cross-references, citations, and theme switch. A small Python build step validates sources and generates the series and publication indexes before rendering.

## Local development

Install [Quarto 1.11.9](https://quarto.org/docs/download/), Python 3.12 or later, and Node.js 24 if running browser tests. Put Quarto on your PATH.

```sh
python -m pip install -r requirements.txt
python scripts/validate_content.py
python scripts/build.py --preview
```

Open [the preview](http://127.0.0.1:4200/). Preview includes drafts and proposed series, and takes a snapshot on startup. Restart after changing source content or metadata. Keep the preview local.

```sh
python scripts/build.py
```

The validated production artifact is written to `_site/`. The builder stages reviewed documents and public assets before calling Quarto. Build and preview through the Python command so the staging logic runs.

## Repository map

```text
.github/                   Pull request, validation, and Pages deployment
.impeccable/surfaces/       Editorial surface brief
_quarto.yml                Quarto configuration and main navigation
_metadata.yml              Shared document metadata
index.qmd, about.qmd, contributors.qmd, 404.html
series/
  index.qmd                Series directory
articles/, paper-reviews/, tutorials/
  index.qmd                Publication indexes
  posts/_metadata.yml      Shared settings for future posts
demos/poincare-ball/       SVG interaction, explanation, Plotly notebook
assets/                    Diagram, styles for citations, fonts, browser module
styles/                    Typography, palettes, and responsive CSS
config/                    Organization URLs and contributor records
templates/, scripts/       Authoring templates and publishing tools
tests/                     Python and Playwright checks
PRODUCT.md, DESIGN.md, AGENTS.md, CONTRIBUTING.md
LICENSE, CONTENT_LICENSE.md
```

The template contains no series or posts. Use the scaffolding commands to create content when you are ready.

## Create a series and chapter

```sh
python scripts/new_series.py --slug hyperbolic-optimization --title "Hyperbolic Optimization"
python scripts/new_post.py --series hyperbolic-optimization --chapter 1 --title "Optimization on manifolds"
```

In `series.yml`, write the description, learning objectives, prerequisites, intended audience, and difficulty. Add approved contributor IDs and, if available, a cover with alt text. Put references in the series bibliography. The directory slug is the series ID. Navigation follows the numeric chapter field and skips drafts, so publication date and directory names can remain stable.

## Publish the first reviewed article

```sh
python scripts/new_post.py --type articles --title "Your first article"
```

Write the article in `articles/posts/your-first-article/index.qmd`. Add reviewed contributor IDs in `config/authors.yml` and reference them in the page. Fill in the description, categories, difficulty, reading time, and ISO publication date. Use `--type paper-reviews` or `--type tutorials` for the other collections. Set `draft: false` once the work is ready for review and publication. For chapters, also set the series status to `published`. Then run the validator and production build, preview the article, and open a pull request. Follow the [editorial review process](CONTRIBUTING.md).

## Metadata

| Field | Owner | Purpose |
| --- | --- | --- |
| `title`, `description`, `date`, `date-modified`, `categories`, `draft` | Quarto | Standard document identity, publication and discovery |
| `toc`, `number-sections`, `code-copy`, `bibliography`, `csl`, `image`, `image-alt` | Quarto | Layout, publishing, citation and preview options |
| `authors` | Platform | Contributor IDs expanded to Quarto’s native `author` objects |
| `series`, `chapter` | Platform | Series ID and positive chapter number |
| `difficulty`, `reading-minutes` | Platform | Reading metadata. Difficulty is Beginner, Intermediate, or Advanced |
| `id`, `acknowledgments`, `downloads` | Platform | Optional distinct ID, contributor IDs, and explicitly public local downloads |

Contributor records accept names, profile URLs, optional ORCIDs, and affiliations. Add only information approved for publication. Put images in the page’s `images/` or `assets/` folder. Put downloadable notebooks or data under the page folder and list those files in `downloads`. Global assets are public by design.

## Mathematics, citations and code

- Use `$...$` for inline math and `$$...$$` for display math. Assign IDs such as `{#eq-metric}`, `{#fig-disk}` or `{#tbl-distances}` and link via `@eq-metric`, `@fig-disk` or `@tbl-distances`. Use definition, theorem, proof, lemma, and corollary blocks from [Quarto cross-references](https://quarto.org/docs/authoring/cross-references.html).
- Cite reviewed sources with `[@key]`. A chapter uses the series bibliography when it contains sources. A standalone document can set `bibliography: references.bib` and an optional vetted `csl`. Use explicit heading IDs for stable links.
- Provide a caption and meaningful alt text for figures. Use Quarto’s `column-page` layout class where a figure needs extra width. SVG and Mermaid work for schematics. Provide equivalent text for insights conveyed by charts.
- Use fenced code blocks for syntax highlighting, line numbers, and copying. Quarto supports `code-fold` for computational examples. Keep the build execution-free and commit reviewed static figures and outputs. For computational work, run notebooks in a separate environment that includes the relevant libraries, such as Plotly, NumPy, Matplotlib, PyTorch, or TensorFlow.
- The [demo source](demos/poincare-ball/index.qmd) shows a responsive labeled figure, native inputs and text results. Run `python scripts/draw_disk.py` to regenerate the plate. The downloadable notebook plots the same function using Plotly.

## Test

```sh
python -m unittest discover -s tests -p "test_*.py"
python scripts/build.py --site-url https://example.com/Hyperbolic_Blog_Post/
python tests/build_fixture.py
npm ci
npx playwright install chromium
npm test
```

The test build uses a reserved example domain for metadata. The browser serves the artifact at a local repository subpath. Browser fixtures render a test article and mixed-status chapters into a separate artifact. Screenshots for phone and desktop in both themes are written to `test-results/`.

## Design changes

Read [PRODUCT.md](PRODUCT.md) and [DESIGN.md](DESIGN.md), then use the [Impeccable skill](https://impeccable.style/) for scoped typography, layout, or accessibility work. Load the project context, use the relevant playbook, inspect the real render at phone and desktop widths, and verify both themes. Update DESIGN.md when a durable design decision changes.

Chapter banners can show a three.js scene behind the title. Its source is `scripts/hero/hyperbolic-hero.mjs`. After editing it, run `npm ci` once and then `npm run build:hero`, and commit the regenerated `assets/js/hyperbolic-hero.js`. The site build itself stays free of JavaScript tooling.

## Deploy on GitHub Pages

A repository administrator sets **Settings → Pages → Source** to **GitHub Actions**. Once the organization has approved publication and the change is merged, the publish workflow reads the configured base URL from GitHub Pages, validates and renders the site, then uploads and deploys `_site/`. The Pages URL appears in the workflow’s environment. A repository URL would have the form `https://hyper3labs.github.io/Hyperbolic_Blog_Post/`. Confirm the repository visibility and the organization’s Pages access settings before launch. [GitHub Pages publishing source](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)

An approved custom domain can be configured in Pages and DNS in a separate change. GitHub Actions uses the resulting URL for the sitemap, RSS, canonical links and sharing previews. For a non-Actions render, specify `--site-url` or set `public_url` in `config/site.yml`. With no confirmed URL those absolute discovery URLs are omitted. The test URL above is for verification.

## Troubleshooting

- A draft disappears in production by design. For local review, use `--preview`.
- If a series is missing, check its status and ensure at least one chapter is reviewed and published.
- For broken URLs under Pages, use relative document links and use the full Pages base URL when building. The production validator checks local paths, rendered anchors, and indexing artifacts.
- If math does not typeset, check the browser’s access to Quarto’s MathJax CDN. Large ML libraries and network access to research sources are unnecessary for the build.
- Before the public launch, review the organization’s editorial copy, contributor attributions, and [content license](CONTENT_LICENSE.md).
